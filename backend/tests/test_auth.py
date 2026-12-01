from .base import BaseAPITest


class AuthTests(BaseAPITest):
    def test_register_login_me_logout(self):
        r = self.client.post("/api/auth/register/", {"email": "new@test.vn", "password": "abc123",
                                                     "full_name": "Người mới", "role": "host"})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["user"]["role"], "host")
        self.assertIn("access", r.data)

        tokens = self.client.post("/api/auth/login/", {"email": "new@test.vn",
                                                       "password": "abc123"}).data
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        self.assertEqual(self.client.get("/api/auth/me/").data["email"], "new@test.vn")

        r = self.client.post("/api/auth/refresh/", {"refresh": tokens["refresh"]})
        self.assertEqual(r.status_code, 200)
        new_refresh = r.data["refresh"]
        self.assertEqual(self.client.post("/api/auth/logout/", {"refresh": new_refresh}).status_code, 205)
        # refresh token đã bị blacklist
        self.assertEqual(self.client.post("/api/auth/refresh/", {"refresh": new_refresh}).status_code, 401)

    def test_cannot_register_as_admin(self):
        r = self.client.post("/api/auth/register/", {"email": "x@test.vn", "password": "abc123",
                                                     "full_name": "X", "role": "admin"})
        self.assertEqual(r.status_code, 400)

    def test_wrong_password(self):
        r = self.client.post("/api/auth/login/", {"email": self.guest.email, "password": "sai"})
        self.assertEqual(r.status_code, 401)

    def test_protected_endpoint_requires_token(self):
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)
        self.assertEqual(self.client.get("/api/host/rooms/").status_code, 401)

    def test_role_permissions(self):
        self.login(self.guest)
        self.assertEqual(self.client.get("/api/host/rooms/").status_code, 403)
        self.assertEqual(self.client.get("/api/admin/users/").status_code, 403)
        self.login(self.admin)
        self.assertEqual(self.client.get("/api/admin/users/").status_code, 200)
