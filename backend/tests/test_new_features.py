"""Kiểm thử các tính năng: loại phòng, xếp phòng, trẻ em/thú cưng, 3 phương án thanh toán,
VietQR, thông báo, giữ chỗ hết hạn, thông tin nhận tiền của chủ nhà."""
from datetime import timedelta

from django.utils import timezone

from apps.accounts.models import HostPayout, User
from apps.bookings.models import Booking
from apps.notifications.models import Notification
from apps.payments.vietqr import parse_payload
from apps.rooms.models import Room, RoomCategory, RoomUnit

from .base import BaseAPITest, d


class NewFeatureTests(BaseAPITest):
    def setUp(self):
        super().setUp()
        # Thêm loại “Phòng đôi” có 2 phòng cụ thể
        self.double = RoomCategory.objects.create(room=self.room, name="Phòng đôi", kind="double",
                                                  price_per_night=700000, max_guests=2)
        self.d1 = RoomUnit.objects.create(category=self.double, code="P201")
        self.d2 = RoomUnit.objects.create(category=self.double, code="P202")

    def book(self, user=None, ci=5, co=7, **extra):
        self.login(user or self.guest)
        data = {"room_id": self.room.id, "category_id": self.double.id, "check_in": d(ci),
                "check_out": d(co), "adults": 2, **extra}
        return self.client.post("/api/bookings/", data, format="json")

    def test_category_capacity_by_unit_count(self):
        """Loại phòng có 2 phòng → 2 đơn trùng ngày được nhận, đơn thứ 3 bị từ chối 409."""
        self.assertEqual(self.book(self.guest).status_code, 201)
        self.assertEqual(self.book(self.guest2).status_code, 201)
        r = self.book(self.guest, ci=6, co=8)
        self.assertEqual(r.status_code, 409)
        # Loại phòng khác vẫn còn trống
        r = self.client.get(f"/api/rooms/{self.room.id}/availability/?check_in={d(5)}&check_out={d(7)}")
        free = {x["name"]: x["free_units"] for x in r.data}
        self.assertEqual(free, {"Phòng tiêu chuẩn": 1, "Phòng đôi": 0})
        self.assertEqual(r.data[1]["total"], 700000 * 2 + 50000 + 70000)

    def test_category_required_and_guest_limits(self):
        self.login(self.guest)
        r = self.client.post("/api/bookings/", {"room_id": self.room.id, "check_in": d(5),
                                                "check_out": d(7)})
        self.assertEqual(r.data["code"], "category_required")
        self.assertEqual(self.book(adults=2, children=1).status_code, 400)   # vượt sức chứa 2

    def test_children_and_pets_policy(self):
        self.room.allow_children, self.room.allow_pets = False, False
        self.room.save()
        self.assertEqual(self.book(adults=1, children=1).data["code"], "children_not_allowed")
        self.assertEqual(self.book(has_pets=True).data["code"], "pets_not_allowed")
        self.room.allow_children, self.room.allow_pets = True, True
        self.room.save()
        r = self.book(adults=1, children=1, has_pets=True)
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual((r.data["children"], r.data["has_pets"]), (1, True))
        # Bộ lọc tìm kiếm
        self.logout()
        self.assertEqual(self.client.get("/api/rooms/?pets=true&children=1").data["count"], 1)
        self.room.allow_pets = False
        self.room.save()
        self.assertEqual(self.client.get("/api/rooms/?pets=true").data["count"], 0)

    def test_payment_method_must_be_allowed_by_host(self):
        self.assertEqual(self.book(payment_method="cash").data["code"], "method_not_allowed")
        self.assertEqual(self.book(payment_method="bank").data["code"], "method_not_allowed")

    def test_bank_transfer_vietqr_flow(self):
        HostPayout.objects.create(user=self.host, bank_bin="970436", bank_name="Vietcombank",
                                  account_no="1023456789", account_name="NGUYEN VAN HOST")
        self.room.accept_bank_transfer = True
        self.room.save()
        r = self.book(payment_method="bank")
        bid = r.data["id"]
        self.assertEqual(r.data["status"], "confirmed")
        qr = self.client.get(f"/api/payments/bank/qr/?booking_id={bid}").data
        info = parse_payload(qr["qr_payload"])
        self.assertTrue(info["crc_ok"])
        self.assertEqual((info["bin"], info["account_no"], info["amount"]),
                         ("970436", "1023456789", int(r.data["total_price"])))
        self.assertEqual(info["content"], f"STAYHUB DP{bid}")
        # Khách khác không xem được
        self.login(self.guest2)
        self.assertEqual(self.client.get(f"/api/payments/bank/qr/?booking_id={bid}").status_code, 403)
        # Khách bấm “Hoàn thành thanh toán” → đặt phòng hoàn tất, chủ nhà có thông báo
        self.login(self.guest)
        r = self.client.post("/api/payments/bank/complete/", {"booking_id": bid})
        self.assertTrue(r.data["success"])
        self.assertEqual(Booking.objects.get(pk=bid).status, "paid")
        self.assertEqual(self.client.post("/api/payments/bank/complete/", {"booking_id": bid}).status_code, 400)
        kinds = list(Notification.objects.filter(user=self.host).values_list("kind", flat=True))
        self.assertEqual(sorted(kinds), ["new_booking", "payment"])

    def test_pay_at_property_and_assign_unit(self):
        self.room.accept_pay_at_property = True
        self.room.save()
        bid = self.book(payment_method="cash").data["id"]
        bid2 = self.book(self.guest2, payment_method="cash").data["id"]
        self.login(self.host)
        # Thông báo chủ nhà
        self.assertEqual(self.client.get("/api/notifications/unread-count/").data["count"], 2)
        free = self.client.get(f"/api/host/bookings/{bid}/free-units/").data
        self.assertEqual([u["code"] for u in free], ["P201", "P202"])
        r = self.client.post(f"/api/host/bookings/{bid}/assign-unit/", {"unit_id": self.d1.id})
        self.assertEqual(r.data["unit"]["code"], "P201")
        # Không xếp trùng phòng cho đơn trùng ngày; phòng không thuộc loại phòng → 409
        self.assertEqual(self.client.post(f"/api/host/bookings/{bid2}/assign-unit/",
                                          {"unit_id": self.d1.id}).status_code, 409)
        self.assertEqual(self.client.post(f"/api/host/bookings/{bid2}/assign-unit/",
                                          {"unit_id": self.unit.id}).status_code, 409)
        self.assertEqual([u["code"] for u in self.client.get(f"/api/host/bookings/{bid2}/free-units/").data],
                         ["P202"])
        # Khách nhận thông báo đã xếp phòng
        self.assertTrue(Notification.objects.filter(user=self.guest, kind="assigned").exists())
        # Thu tiền tại chỗ → đã thanh toán, có doanh thu
        r = self.client.post(f"/api/host/bookings/{bid}/collect-cash/")
        self.assertEqual(r.data["status"], "paid")
        self.assertEqual(r.data["payment"]["method"], "cash")
        self.client.post("/api/notifications/read-all/")
        self.assertEqual(self.client.get("/api/notifications/unread-count/").data["count"], 0)

    def test_unpaid_online_booking_expires(self):
        bid = self.book().data["id"]
        Booking.objects.filter(pk=bid).update(created_at=timezone.now() - timedelta(minutes=31))
        self.assertEqual(self.book(self.guest2).status_code, 201)
        self.assertEqual(self.book(self.guest2).status_code, 201)   # phòng của đơn hết hạn được trả lại
        self.assertEqual(Booking.objects.get(pk=bid).status, "cancelled")

    def test_host_payout_settings_and_category_ownership(self):
        self.login(self.host)
        r = self.client.put("/api/host/payout/", {"bank_bin": "970422", "account_no": "0901234567",
                                                  "account_name": "Nguyễn Văn Hồng",
                                                  "vnpay_tmn_code": "ABC12345",
                                                  "vnpay_hash_secret": "SECRETKEY"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual((r.data["bank_name"], r.data["account_name"]), ("MB Bank", "NGUYEN VAN HONG"))
        self.assertTrue(r.data["vnpay_configured"])
        self.assertNotIn("vnpay_hash_secret", r.data)
        self.assertEqual(self.client.put("/api/host/payout/", {"account_no": "12ab"}).status_code, 400)
        # Chủ nhà tạo loại phòng kèm danh sách số phòng
        r = self.client.post("/api/host/categories/", {"room": self.room.id, "name": "Gia đình",
                                                       "kind": "family", "price_per_night": 400000,
                                                       "max_guests": 4, "unit_codes": ["p301", "P302"]},
                             format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual([u["code"] for u in r.data["units"]], ["P301", "P302"])
        self.assertEqual(Room.objects.get(pk=self.room.id).price_per_night, 400000)   # “giá từ”
        # Chủ nhà khác không thấy / không sửa được
        other = User.objects.create_user("h2@test.vn", self.password, full_name="H2", role=User.Role.HOST)
        self.login(other)
        self.assertEqual(self.client.get("/api/host/categories/").data, [])
        self.assertEqual(self.client.patch(f"/api/host/categories/{self.double.id}/",
                                           {"price_per_night": 1}).status_code, 404)
        r = self.client.post("/api/host/categories/", {"room": self.room.id, "name": "X",
                                                       "price_per_night": 1, "max_guests": 1})
        self.assertEqual(r.status_code, 400)
        # Khách không vào được API của chủ nhà
        self.login(self.guest)
        self.assertEqual(self.client.get("/api/host/payout/").status_code, 403)


from django.test import override_settings as _ovr


@_ovr(ENABLED_PAYMENT_METHODS=["bank"])
class BankOnlySwitchTests(BaseAPITest):
    """Công tắc chung: VNPay tạm tắt, chỉ nhận chuyển khoản – cờ của chủ nhà vẫn giữ nguyên."""

    def setUp(self):
        super().setUp()
        from apps.accounts.models import HostPayout
        HostPayout.objects.create(user=self.host, bank_bin="970436", bank_name="Vietcombank",
                                  account_no="0123456789", account_name="HOST")
        self.room.accept_vnpay = True
        self.room.accept_bank_transfer = True
        self.room.save()

    def test_vnpay_hidden_but_flag_kept(self):
        r = self.client.get(f"/api/rooms/{self.room.id}/")
        self.assertEqual(r.data["payment_methods"], ["bank"])
        self.room.refresh_from_db()
        self.assertTrue(self.room.accept_vnpay)
        self.assertEqual(self.client.get("/api/payments/methods/").data["enabled"], ["bank"])

    def test_booking_with_vnpay_rejected(self):
        self.login(self.guest)
        r = self.client.post("/api/bookings/", {"room_id": self.room.id, "check_in": d(10), "check_out": d(12),
                                                "adults": 1, "payment_method": "vnpay"})
        self.assertEqual(r.status_code, 400)
        r = self.client.post("/api/bookings/", {"room_id": self.room.id, "check_in": d(10), "check_out": d(12),
                                                "adults": 1, "payment_method": "bank"})
        self.assertEqual(r.status_code, 201)


class CheckOutTests(BaseAPITest):
    """Chủ nhà xác nhận khách trả phòng -> đơn hoàn thành, phòng trống trở lại."""

    def _paid(self, ci, co):
        return Booking.objects.create(guest=self.guest, room=self.room, category=self.cat, unit=self.unit,
                                      check_in=ci, check_out=co, num_guests=1, nights=(co - ci).days,
                                      price_per_night=500000, total_price=500000 * (co - ci).days,
                                      status=Booking.Status.PAID)

    def test_early_check_out_frees_remaining_nights(self):
        from datetime import date as _d
        today = _d.today()
        b = self._paid(today - timedelta(days=1), today + timedelta(days=3))
        self.login(self.guest2)
        r = self.client.post("/api/bookings/", {"room_id": self.room.id, "check_in": str(today + timedelta(days=1)),
                                                "check_out": str(today + timedelta(days=2)), "adults": 1, "payment_method": "vnpay"})
        self.assertEqual(r.status_code, 409)                  # đang có khách ở
        self.login(self.host)
        r = self.client.post(f"/api/host/bookings/{b.id}/check-out/")
        self.assertEqual((r.status_code, r.data["status"]), (200, "completed"))
        b.refresh_from_db()
        self.assertEqual(b.check_out, today)
        self.assertIsNotNone(b.checked_out_at)
        self.assertTrue(Notification.objects.filter(user=self.guest, booking=b, kind="system").exists())
        self.login(self.guest2)
        r = self.client.post("/api/bookings/", {"room_id": self.room.id, "check_in": str(today + timedelta(days=1)),
                                                "check_out": str(today + timedelta(days=2)), "adults": 1, "payment_method": "vnpay"})
        self.assertEqual(r.status_code, 201)                  # phòng đã trống

    def test_check_out_rules(self):
        from datetime import date as _d
        today = _d.today()
        future = self._paid(today + timedelta(days=5), today + timedelta(days=7))
        self.login(self.host)
        self.assertEqual(self.client.post(f"/api/host/bookings/{future.id}/check-out/").status_code, 400)  # chưa đến
        due = self._paid(today - timedelta(days=2), today)
        self.assertEqual(self.client.get("/api/host/bookings/?in_house=1").data["count"], 1)
        self.assertGreaterEqual(self.client.get("/api/notifications/badges/").data["bookings"], 1)
        self.login(self.guest2)
        self.assertIn(self.client.post(f"/api/host/bookings/{due.id}/check-out/").status_code, (403, 404))
