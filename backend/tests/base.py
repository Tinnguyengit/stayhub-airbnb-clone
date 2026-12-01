import io
from datetime import date, timedelta

from django.test import override_settings
from PIL import Image
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.rooms.models import Room, RoomCategory, RoomUnit


def make_image(name="a.jpg"):
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), (200, 100, 50)).save(buf, "JPEG")
    buf.seek(0)
    buf.name = name
    return buf


def d(days):
    return (date.today() + timedelta(days=days)).isoformat()


@override_settings(ENABLED_PAYMENT_METHODS=["vnpay", "bank", "cash"], VNPAY={"TMN_CODE": "", "HASH_SECRET": "", "PAYMENT_URL": "x",
                          "RETURN_URL": "http://localhost:5173/payment/vnpay-return",
                          "VERSION": "2.1.0"})
class BaseAPITest(APITestCase):
    password = "secret123"

    def setUp(self):
        self.host = User.objects.create_user("host@test.vn", self.password, full_name="Host",
                                             role=User.Role.HOST)
        self.guest = User.objects.create_user("guest@test.vn", self.password, full_name="Guest")
        self.guest2 = User.objects.create_user("guest2@test.vn", self.password, full_name="G2")
        self.admin = User.objects.create_superuser("admin@test.vn", self.password,
                                                   full_name="Admin")
        self.room = Room.objects.create(host=self.host, title="Phòng test", description="x",
                                        address="1 ABC", city="Đà Nẵng", price_per_night=500000,
                                        cleaning_fee=50000, max_guests=3,
                                        status=Room.Status.APPROVED)
        # Căn hộ test có 1 loại phòng, 1 phòng cụ thể (giữ nguyên ngữ nghĩa “cả căn”)
        self.cat = RoomCategory.objects.create(room=self.room, name="Phòng tiêu chuẩn",
                                               price_per_night=500000, max_guests=3)
        self.unit = RoomUnit.objects.create(category=self.cat, code="P01")

    def login(self, user):
        r = self.client.post("/api/auth/login/", {"email": user.email, "password": self.password})
        self.assertEqual(r.status_code, 200, r.content)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
        return r.data

    def logout(self):
        self.client.credentials()
