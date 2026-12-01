from datetime import date, timedelta
from unittest import mock

from django.test import override_settings

from apps.assistant.parser import parse
from apps.bookings.models import Booking
from apps.rooms.models import Room, RoomCategory, RoomUnit
from .base import BaseAPITest

URL = "/api/assistant/chat/"


class AssistantParserTests(BaseAPITest):
    def test_parse_vietnamese_and_english(self):
        today = date(2026, 12, 1)
        s = parse("Tìm phòng Đà Lạt 20/12 - 22/12 cho 2 người lớn 1 bé, mang theo chó, dưới 1 triệu", today)
        self.assertEqual(s["city"], "Đà Lạt")
        self.assertEqual((s["check_in"], s["check_out"]), (date(2026, 12, 20), date(2026, 12, 22)))
        self.assertEqual((s["adults"], s["children"], s["pets"], s["max_price"]), (2, 1, True, 1_000_000))
        e = parse("cheap entire place in saigon this weekend for 4 people with a pool", today)
        self.assertEqual((e["city"], e["adults"], e["room_type"], e["ordering"]),
                         ("TP. Hồ Chí Minh", 4, "entire", "price_per_night"))
        self.assertIn("Hồ bơi", e["amenities"])
        self.assertIn("cancel", parse("chính sách hủy phòng?")["_faq"])
        self.assertNotIn("pets", parse("phòng cho 3 khách"))     # “cho” không phải “chó”


@override_settings(GEMINI_API_KEY="")
class AssistantChatTests(BaseAPITest):
    def setUp(self):
        super().setUp()
        self.room2 = Room.objects.create(host=self.host, title="Villa Đà Nẵng", description="x", address="2",
                                         city="Đà Nẵng", price_per_night=2_000_000, max_guests=8,
                                         allow_pets=True, status=Room.Status.APPROVED)
        c = RoomCategory.objects.create(room=self.room2, name="Nguyên căn", price_per_night=2_000_000, max_guests=8)
        RoomUnit.objects.create(category=c, code="V1")

    def test_search_returns_real_rooms_and_keeps_state(self):
        r = self.client.post(URL, {"message": "Đà Nẵng cho 2 người dưới 1 triệu", "lang": "vi"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual([x["id"] for x in r.data["rooms"]], [self.room.id])
        self.assertTrue(r.data["rooms"][0]["url"].startswith(f"/rooms/{self.room.id}"))
        self.assertEqual(r.data["engine"], "rules")
        # câu tiếp theo chỉ nói thêm yêu cầu -> giữ ngữ cảnh cũ (thành phố) và lọc tiếp
        r2 = self.client.post(URL, {"message": "có cho mang chó không, ngân sách tới 3 triệu", "lang": "vi",
                                    "state": r.data["state"]}, format="json")
        self.assertEqual(r2.data["state"]["city"], "Đà Nẵng")
        self.assertEqual([x["id"] for x in r2.data["rooms"]], [self.room2.id])

    def test_dates_respect_availability_and_english_reply(self):
        ci, co = date.today() + timedelta(days=10), date.today() + timedelta(days=12)
        Booking.objects.create(guest=self.guest, room=self.room, category=self.cat, check_in=ci, check_out=co,
                               num_guests=1, nights=2, price_per_night=500000, total_price=1000000,
                               status=Booking.Status.PAID)
        msg = f"Da Nang {ci:%d/%m/%Y} to {co:%d/%m/%Y} for 2 people"
        r = self.client.post(URL, {"message": msg, "lang": "en"}, format="json")
        self.assertEqual([x["id"] for x in r.data["rooms"]], [self.room2.id])   # phòng 1 đã kín
        self.assertIn("I found", r.data["reply"])

    def test_faq_and_room_context(self):
        r = self.client.post(URL, {"message": "Hủy phòng có được hoàn tiền không?"}, format="json")
        self.assertIn("hoàn 100%", r.data["reply"])
        r = self.client.post(URL, {"message": "phòng này giá bao nhiêu?", "room_id": self.room.id}, format="json")
        self.assertIn("Phòng tiêu chuẩn", r.data["reply"])
        self.assertEqual(self.client.post(URL, {"message": ""}, format="json").status_code, 400)

    @override_settings(GEMINI_API_KEY="test-key")
    def test_gemini_used_when_configured_and_falls_back(self):
        fake = mock.MagicMock()
        fake.__enter__.return_value.read.return_value = (
            b'{"candidates":[{"content":{"parts":[{"text":"Goi y tu Gemini"}]}}]}')
        with mock.patch("urllib.request.urlopen", return_value=fake) as op:
            r = self.client.post(URL, {"message": "Đà Nẵng 2 người"}, format="json")
        self.assertEqual((r.data["reply"], r.data["engine"]), ("Goi y tu Gemini", "gemini"))
        sent = op.call_args[0][0]
        self.assertEqual(sent.get_header("X-goog-api-key"), "test-key")       # khóa ở header, không ở URL
        self.assertNotIn("test-key", sent.full_url)
        self.assertTrue(r.data["rooms"])                                       # thẻ phòng vẫn từ CSDL
        with mock.patch("urllib.request.urlopen", side_effect=OSError("down")):
            r = self.client.post(URL, {"message": "Đà Nẵng 2 người"}, format="json")
        self.assertEqual(r.data["engine"], "rules")
