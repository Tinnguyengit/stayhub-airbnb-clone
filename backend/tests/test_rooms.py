from apps.rooms.models import Room

from .base import BaseAPITest, d, make_image


class RoomTests(BaseAPITest):
    def test_host_create_room_with_multiple_images(self):
        self.login(self.host)
        r = self.client.post("/api/host/rooms/", {
            "title": "Căn hộ mới", "description": "Mô tả", "address": "12 XYZ", "city": "Huế",
            "price_per_night": 700000, "max_guests": 2,
            "images": [make_image("1.jpg"), make_image("2.jpg"), make_image("3.jpg")],
        }, format="multipart")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(len(r.data["images"]), 3)
        self.assertEqual(r.data["status"], "pending")
        self.assertEqual(sum(1 for i in r.data["images"] if i["is_cover"]), 1)
        room_id = r.data["id"]

        # Phòng chờ duyệt chưa hiện công khai
        self.logout()
        self.assertEqual(self.client.get(f"/api/rooms/{room_id}/").status_code, 404)

        # Thêm ảnh, đổi ảnh bìa, xóa ảnh
        self.login(self.host)
        r = self.client.post(f"/api/host/rooms/{room_id}/images/",
                             {"images": [make_image("4.jpg")]}, format="multipart")
        self.assertEqual(len(r.data), 4)
        last = r.data[-1]["id"]
        self.client.post(f"/api/host/rooms/{room_id}/images/{last}/set-cover/")
        self.assertEqual(self.client.delete(f"/api/host/rooms/{room_id}/images/{last}/").status_code, 204)

        # Admin duyệt → hiện công khai
        self.login(self.admin)
        self.client.post(f"/api/admin/rooms/{room_id}/approve/")
        self.logout()
        r = self.client.get(f"/api/rooms/{room_id}/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.data["images"]), 3)
        self.assertTrue(any(i["is_cover"] for i in r.data["images"]))

    def test_create_room_requires_image(self):
        self.login(self.host)
        r = self.client.post("/api/host/rooms/", {"title": "A", "description": "B", "address": "C",
                                                  "city": "D", "price_per_night": 1},
                             format="multipart")
        self.assertEqual(r.status_code, 400)

    def test_host_cannot_edit_others_room(self):
        other = type(self.host).objects.create_user("h2@test.vn", "x12345", full_name="H2",
                                                    role="host")
        self.client.force_authenticate(other)
        self.assertEqual(self.client.patch(f"/api/host/rooms/{self.room.id}/",
                                           {"title": "hack"}).status_code, 404)

    def test_search_filters(self):
        Room.objects.create(host=self.host, title="Đắt", description="x", address="a",
                            city="Hà Nội", price_per_night=3000000, max_guests=8,
                            status=Room.Status.APPROVED)
        r = self.client.get("/api/rooms/?location=Hà Nội")
        self.assertEqual(r.data["count"], 1)
        r = self.client.get("/api/rooms/?max_price=1000000")
        self.assertEqual([x["title"] for x in r.data["results"]], ["Phòng test"])
        r = self.client.get("/api/rooms/?guests=5")
        self.assertEqual(r.data["count"], 1)

    def test_filter_by_dates_excludes_booked_room(self):
        self.login(self.guest)
        self.client.post("/api/bookings/", {"room_id": self.room.id, "check_in": d(5),
                                            "check_out": d(8)})
        self.logout()
        r = self.client.get(f"/api/rooms/?check_in={d(6)}&check_out={d(7)}")
        self.assertEqual(r.data["count"], 0)
        r = self.client.get(f"/api/rooms/?check_in={d(8)}&check_out={d(10)}")
        self.assertEqual(r.data["count"], 1)

    def test_quote(self):
        r = self.client.get(f"/api/rooms/{self.room.id}/quote/?check_in={d(1)}&check_out={d(3)}")
        self.assertEqual(r.data["nights"], 2)
        self.assertEqual(r.data["subtotal"], 1000000)
        self.assertEqual(r.data["service_fee"], 50000)
        self.assertEqual(r.data["total"], 1100000)
        self.assertTrue(r.data["available"])
