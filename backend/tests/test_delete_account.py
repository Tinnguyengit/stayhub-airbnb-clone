"""Chủ tài khoản tự xóa tài khoản; quản trị viên chỉ khóa / mở khóa."""
from datetime import timedelta

from apps.accounts.models import User
from apps.bookings.models import Booking
from apps.rooms.models import Room

from .base import BaseAPITest


class DeleteAccountTests(BaseAPITest):
    URL = "/api/auth/delete-account/"

    def _booking(self, status, days=5):
        from datetime import date
        ci = date.today() + timedelta(days=days)
        return Booking.objects.create(guest=self.guest, room=self.room, category=self.cat, unit=self.unit,
                                      check_in=ci, check_out=ci + timedelta(days=1), num_guests=1, nights=1,
                                      price_per_night=500000, total_price=500000, status=status)

    def test_new_account_is_removed_completely(self):
        u = User.objects.create_user("moi@test.vn", self.password, full_name="Mới")
        self.login(u)
        self.assertEqual(self.client.post(self.URL, {"password": "sai"}).status_code, 400)   # sai mật khẩu
        r = self.client.post(self.URL, {"password": self.password})
        self.assertEqual((r.status_code, r.data["result"]), (200, "deleted"))
        self.assertFalse(User.objects.filter(pk=u.pk).exists())
        # token cũ không dùng được nữa, đăng ký lại cùng email được
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)
        self.client.credentials()
        r = self.client.post("/api/auth/register/", {"email": "moi@test.vn", "password": "Matkhau123",
                                                     "full_name": "Mới lại", "role": "guest"})
        self.assertEqual(r.status_code, 201, r.content)

    def test_active_booking_blocks_then_history_is_anonymized(self):
        b = self._booking(Booking.Status.PAID)
        self.login(self.guest)
        r = self.client.post(self.URL, {"password": self.password})
        self.assertEqual((r.status_code, r.data.get("code")), (400, "active_bookings"))
        b.status = Booking.Status.COMPLETED; b.save()
        r = self.client.post(self.URL, {"password": self.password})
        self.assertEqual(r.data["result"], "anonymized")
        g = User.objects.get(pk=self.guest.pk)
        self.assertFalse(g.is_active); self.assertIsNotNone(g.deleted_at)
        self.assertEqual(g.full_name, "Tài khoản đã xóa"); self.assertNotEqual(g.email, "guest@test.vn")
        self.assertTrue(Booking.objects.filter(pk=b.pk).exists())          # lịch sử vẫn giữ cho chủ nhà
        self.client.credentials()
        self.assertEqual(self.client.post("/api/auth/login/", {"email": "guest@test.vn", "password": self.password}).status_code, 401)
        # quản trị viên không mở khóa / sửa được tài khoản đã xóa, cũng không có API xóa
        self.login(self.admin)
        self.assertEqual(self.client.patch(f"/api/admin/users/{g.pk}/", {"is_active": True}, format="json").status_code, 400)
        self.assertEqual(self.client.delete(f"/api/admin/users/{self.guest2.pk}/").status_code, 405)

    def test_host_rooms_hidden_and_admin_cannot_self_delete(self):
        self._booking(Booking.Status.COMPLETED, days=-5)
        self.login(self.host)
        r = self.client.post(self.URL, {"password": self.password})
        self.assertEqual(r.data["result"], "anonymized")
        self.assertEqual(Room.objects.get(pk=self.room.pk).status, Room.Status.HIDDEN)
        self.login(self.admin)
        self.assertEqual(self.client.post(self.URL, {"password": self.password}).status_code, 400)
