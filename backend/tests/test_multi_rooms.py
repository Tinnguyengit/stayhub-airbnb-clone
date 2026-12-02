from datetime import date, timedelta

from apps.bookings.models import Booking
from apps.notifications.models import Notification
from apps.rooms.models import RoomCategory, RoomUnit
from .base import BaseAPITest


def d(n):
    return str(date.today() + timedelta(days=n))


class MultiRoomBookingTests(BaseAPITest):
    """Khách đặt nhiều phòng cùng một loại phòng trong một đơn."""

    def setUp(self):
        super().setUp()
        self.u2 = RoomUnit.objects.create(category=self.cat, code="P02")
        self.u3 = RoomUnit.objects.create(category=self.cat, code="P03")    # loại phòng có 3 phòng, 3 khách/phòng

    def book(self, user, rooms, adults=2, ci=10, co=12):
        self.login(user)
        return self.client.post("/api/bookings/", {"room_id": self.room.id, "check_in": d(ci), "check_out": d(co),
                                                   "adults": adults, "rooms": rooms, "payment_method": "vnpay"})

    def test_price_capacity_and_availability_count_rooms(self):
        r = self.book(self.guest, rooms=2, adults=5)
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["rooms_count"], 2)
        # 500.000 × 2 đêm × 2 phòng + phí dọn 50.000 × 2 + phí dịch vụ 5%
        self.assertEqual(int(r.data["total_price"]), 2_000_000 + 100_000 + 100_000)
        # còn 1 phòng -> đặt 2 phòng bị từ chối, 1 phòng thì được
        r = self.book(self.guest2, rooms=2)
        self.assertEqual(r.status_code, 409)
        self.assertIn("chỉ còn 1 phòng", r.data["detail"])
        self.assertEqual(self.book(self.guest2, rooms=1).status_code, 201)
        # vượt sức chứa: 7 người cho 2 phòng × 3 khách
        self.assertEqual(self.book(self.guest, rooms=2, adults=7, ci=20, co=21).status_code, 400)

    def test_host_must_assign_exact_number_of_rooms(self):
        bid = self.book(self.guest, rooms=2).data["id"]
        self.login(self.host)
        url = f"/api/host/bookings/{bid}/assign-unit/"
        self.assertEqual(self.client.post(url, {"unit_ids": [self.unit.id]}, format="json").status_code, 400)
        r = self.client.post(url, {"unit_ids": [self.unit.id, self.u3.id]}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual([u["code"] for u in r.data["units"]], ["P01", "P03"])
        # đơn khác trùng ngày chỉ còn xếp được P02
        bid2 = self.book(self.guest2, rooms=1).data["id"]
        self.login(self.host)
        free = [u["code"] for u in self.client.get(f"/api/host/bookings/{bid2}/free-units/").data]
        self.assertEqual(free, ["P02"])
        self.assertEqual(self.client.post(f"/api/host/bookings/{bid2}/assign-unit/", {"unit_id": self.unit.id}).status_code, 409)

    def test_search_filter_by_rooms(self):
        r = self.client.get(f"/api/rooms/?rooms=3&check_in={d(30)}&check_out={d(31)}")
        self.assertEqual(r.data["count"], 1)
        Booking.objects.create(guest=self.guest, room=self.room, category=self.cat, check_in=date.today() + timedelta(days=30),
                               check_out=date.today() + timedelta(days=31), rooms_count=2, num_guests=2, nights=1,
                               price_per_night=500000, total_price=1000000, status=Booking.Status.PAID)
        self.assertEqual(self.client.get(f"/api/rooms/?rooms=2&check_in={d(30)}&check_out={d(31)}").data["count"], 0)
        self.assertEqual(self.client.get(f"/api/rooms/?rooms=1&check_in={d(30)}&check_out={d(31)}").data["count"], 1)
        self.assertEqual(self.client.get("/api/rooms/?rooms=4").data["count"], 0)    # chỉ có 3 phòng


class PartialCheckOutTests(BaseAPITest):
    """Đơn nhiều phòng: chủ nhà xác nhận khách trả từng phòng hoặc tất cả phòng."""

    def setUp(self):
        super().setUp()
        from datetime import date as _d, timedelta as _td
        self.u2 = RoomUnit.objects.create(category=self.cat, code="P02")
        self.u3 = RoomUnit.objects.create(category=self.cat, code="P03")
        today = _d.today()
        self.b = Booking.objects.create(guest=self.guest, room=self.room, category=self.cat, unit=self.unit,
                                        rooms_count=3, check_in=today - _td(days=1), check_out=today + _td(days=2),
                                        num_guests=3, adults=3, nights=3, price_per_night=500000,
                                        total_price=4500000, status=Booking.Status.PAID)
        self.b.units.add(self.unit, self.u2, self.u3)
        self.url = f"/api/host/bookings/{self.b.id}/check-out/"
        self.today = today

    def test_return_some_rooms_then_all(self):
        self.login(self.host)
        r = self.client.post(self.url, {"unit_ids": [self.u2.id]}, format="json")
        self.assertEqual((r.status_code, r.data["status"]), (200, "paid"))       # còn 2 phòng đang ở
        self.assertEqual([u["code"] for u in r.data["units"] if u["returned"]], ["P02"])
        self.assertTrue(Notification.objects.filter(user=self.guest, title__contains="P02").exists())
        # trả lại phòng đã trả -> lỗi; đổi phòng sau khi đã trả một phần -> lỗi
        self.assertEqual(self.client.post(self.url, {"unit_ids": [self.u2.id]}, format="json").status_code, 400)
        self.assertEqual(self.client.post(f"/api/host/bookings/{self.b.id}/assign-unit/",
                                          {"unit_ids": [self.unit.id, self.u2.id, self.u3.id]}, format="json").status_code, 400)
        # chọn đủ các phòng còn lại -> đơn hoàn thành, trả sớm thì rút ngày trả phòng
        r = self.client.post(self.url, {"unit_ids": [self.unit.id, self.u3.id]}, format="json")
        self.assertEqual(r.data["status"], "completed")
        self.assertTrue(all(u["returned"] for u in r.data["units"]))
        self.b.refresh_from_db()
        self.assertEqual(self.b.check_out, self.today)

    def test_return_all_at_once(self):
        self.login(self.host)
        r = self.client.post(self.url)
        self.assertEqual(r.data["status"], "completed")
        self.assertEqual(self.b.returned_units.count(), 3)
        other = RoomUnit.objects.create(category=RoomCategory.objects.create(room=self.room, name="Khác", price_per_night=1, max_guests=1), code="X1")
        b2 = Booking.objects.create(guest=self.guest, room=self.room, category=self.cat, unit=self.unit, rooms_count=1,
                                    check_in=self.today, check_out=self.today + timedelta(days=1), num_guests=1, nights=1,
                                    price_per_night=1, total_price=1, status=Booking.Status.PAID)
        self.assertEqual(self.client.post(f"/api/host/bookings/{b2.id}/check-out/", {"unit_ids": [other.id]}, format="json").status_code, 400)
