"""Chủ nhà chỉ được quản lý căn hộ, đơn đặt phòng, đánh giá và doanh thu của chính mình."""
from datetime import date, timedelta

from apps.accounts.models import User
from apps.bookings.models import Booking
from apps.reviews.models import Review
from apps.rooms.models import Room

from .base import BaseAPITest


class HostOwnershipTests(BaseAPITest):
    def setUp(self):
        super().setUp()
        self.host2 = User.objects.create_user("host2@test.vn", self.password, full_name="Host 2",
                                              role=User.Role.HOST)
        self.room2 = Room.objects.create(host=self.host2, title="Phòng của host2", description="x",
                                         address="2 XYZ", city="Huế", price_per_night=400000,
                                         max_guests=2, status=Room.Status.APPROVED)
        ci = date.today() + timedelta(days=5)
        self.bk2 = Booking.objects.create(guest=self.guest, room=self.room2, check_in=ci,
                                          check_out=ci + timedelta(days=1), nights=1,
                                          price_per_night=400000, total_price=420000)

    def test_host_lists_only_own_rooms(self):
        self.login(self.host)
        titles = [r["title"] for r in self.client.get("/api/host/rooms/").data["results"]]
        self.assertEqual(titles, ["Phòng test"])

    def test_host_cannot_touch_other_host_room(self):
        self.login(self.host)
        url = f"/api/host/rooms/{self.room2.id}/"
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.patch(url, {"title": "hack"}).status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)
        self.assertEqual(self.client.post(f"{url}toggle-visibility/").status_code, 404)
        self.assertEqual(self.client.post(f"{url}blocked-dates/",
                                          {"start_date": "2030-01-01", "end_date": "2030-01-02"}).status_code, 404)
        self.room2.refresh_from_db()
        self.assertEqual(self.room2.title, "Phòng của host2")

    def test_host_cannot_handle_other_host_booking(self):
        self.login(self.host)
        self.assertEqual(self.client.get("/api/host/bookings/").data["count"], 0)
        self.assertEqual(self.client.post(f"/api/host/bookings/{self.bk2.id}/confirm/").status_code, 404)
        self.assertEqual(self.client.post(f"/api/host/bookings/{self.bk2.id}/reject/").status_code, 404)
        self.bk2.refresh_from_db()
        self.assertEqual(self.bk2.status, Booking.Status.PENDING)

    def test_host_cannot_reply_review_of_other_room(self):
        self.bk2.status = Booking.Status.COMPLETED
        self.bk2.save()
        rv = Review.objects.create(booking=self.bk2, room=self.room2, guest=self.guest,
                                   rating=5, comment="Tốt")
        self.login(self.host)
        self.assertEqual(self.client.post(f"/api/reviews/{rv.id}/reply/", {"reply": "x"}).status_code, 403)
        self.assertEqual(self.client.get("/api/reviews/mine-as-host/").data["count"], 0)

    def test_report_scoped_to_own_rooms_even_with_host_id(self):
        self.login(self.host)
        r = self.client.get(f"/api/reports/revenue/by-room/?year={date.today().year}&host_id={self.host2.id}")
        self.assertEqual([x["title"] for x in r.data["rooms"]], ["Phòng test"])

    def test_admin_sees_all_rooms(self):
        self.login(self.admin)
        self.assertEqual(self.client.get("/api/host/rooms/").data["count"], 2)
        self.assertEqual(self.client.get("/api/admin/rooms/").data["count"], 2)
