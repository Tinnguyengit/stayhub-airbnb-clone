from django.core import mail
from django.test import override_settings

from apps.accounts.models import PasswordResetCode
from .base import BaseAPITest

URL, CONFIRM = "/api/auth/password-reset/", "/api/auth/password-reset/confirm/"


class PasswordResetTests(BaseAPITest):
    @override_settings(PASSWORD_RESET_DEMO=True, EMAIL_ENABLED=False)
    def test_demo_flow_and_one_time_code(self):
        r = self.client.post(URL, {"email": self.guest.email})
        self.assertEqual(r.status_code, 200)
        code = r.data["demo_code"]
        self.assertRegex(code, r"^\d{6}$")
        self.assertNotEqual(PasswordResetCode.objects.get().code_hash, code)  # chỉ lưu bản băm
        r = self.client.post(CONFIRM, {"email": self.guest.email, "code": code, "new_password": "moi123"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.post("/api/auth/login/", {"email": self.guest.email, "password": "moi123"}).status_code, 200)
        # mã chỉ dùng được một lần
        r = self.client.post(CONFIRM, {"email": self.guest.email, "code": code, "new_password": "khac123"})
        self.assertEqual(r.status_code, 400)

    @override_settings(PASSWORD_RESET_DEMO=False, EMAIL_ENABLED=True,
                       EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_email_sent_and_unknown_email_same_response(self):
        r1 = self.client.post(URL, {"email": self.guest.email})
        r2 = self.client.post(URL, {"email": "khongco@test.vn"})
        self.assertEqual(r1.data, r2.data)               # không lộ email nào tồn tại
        self.assertNotIn("demo_code", r1.data)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Mã đặt lại mật khẩu", mail.outbox[0].body)
        # gửi lại ngay bị chặn 60 giây
        self.assertEqual(self.client.post(URL, {"email": self.guest.email}).status_code, 400)

    @override_settings(PASSWORD_RESET_DEMO=True, EMAIL_ENABLED=False)
    def test_lock_after_five_wrong_codes(self):
        code = self.client.post(URL, {"email": self.guest.email}).data["demo_code"]
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(5):
            self.assertEqual(self.client.post(CONFIRM, {"email": self.guest.email, "code": wrong, "new_password": "moi123"}).status_code, 400)
        r = self.client.post(CONFIRM, {"email": self.guest.email, "code": code, "new_password": "moi123"})
        self.assertEqual(r.status_code, 400)
