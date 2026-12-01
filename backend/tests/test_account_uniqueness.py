from apps.accounts.models import User
from .base import BaseAPITest

REG = "/api/auth/register/"


class AccountUniquenessTests(BaseAPITest):
    def reg(self, email, phone, role, password="matkhau123"):
        return self.client.post(REG, {"email": email, "password": password, "full_name": "A",
                                      "phone": phone, "role": role})

    def test_same_email_phone_allowed_across_roles_but_not_same_role(self):
        self.assertEqual(self.reg("an@test.vn", "0901 234 567", "guest").status_code, 201)
        # cùng vai trò -> báo trùng cả email và SĐT (SĐT viết khác định dạng vẫn bị nhận ra)
        r = self.reg("AN@test.vn", "+84 901234567", "guest")
        self.assertEqual(r.status_code, 400)
        self.assertIn("email", r.data["errors"] if "errors" in r.data else r.data)
        # khác vai trò (chủ nhà) -> được phép
        self.assertEqual(self.reg("an@test.vn", "0901234567", "host").status_code, 201)
        self.assertEqual(User.objects.filter(email="an@test.vn").count(), 2)
        self.assertEqual(set(User.objects.filter(email="an@test.vn").values_list("phone", flat=True)), {"0901234567"})

    def test_check_availability_endpoint(self):
        self.reg("binh@test.vn", "0912000999", "host")
        r = self.client.post("/api/auth/check-availability/", {"email": "binh@test.vn", "phone": "0912 000 999", "role": "host"})
        self.assertEqual(r.data, {"email_taken": True, "phone_taken": True})
        r = self.client.post("/api/auth/check-availability/", {"email": "binh@test.vn", "phone": "0912000999", "role": "guest"})
        self.assertEqual(r.data, {"email_taken": False, "phone_taken": False})

    def test_login_with_multiple_accounts_requires_role(self):
        self.reg("chi@test.vn", "", "guest", "chung123")
        self.reg("chi@test.vn", "", "host", "chung123")
        r = self.client.post("/api/auth/login/", {"email": "chi@test.vn", "password": "chung123"})
        self.assertEqual(r.status_code, 400)
        body = str(r.data)
        self.assertIn("role_required", body)
        r = self.client.post("/api/auth/login/", {"email": "chi@test.vn", "password": "chung123", "role": "host"})
        self.assertEqual((r.status_code, r.data["user"]["role"]), (200, "host"))
        self.assertEqual(self.client.post("/api/auth/login/", {"email": "chi@test.vn", "password": "sai"}).status_code, 401)

    def test_profile_phone_conflict_only_same_role(self):
        self.reg("dung@test.vn", "0988000111", "guest")
        self.login(self.guest)
        r = self.client.patch("/api/auth/me/", {"phone": "0988 000 111"})
        self.assertEqual(r.status_code, 400)
        self.login(self.host)
        self.assertEqual(self.client.patch("/api/auth/me/", {"phone": "0988000111"}).status_code, 200)
