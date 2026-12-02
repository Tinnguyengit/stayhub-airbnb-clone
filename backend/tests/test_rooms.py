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


class GoogleMapsLinkTests(BaseAPITest):
    """Liên kết Google Maps của chỗ ở: tự tìm theo địa chỉ hoặc dùng liên kết chủ nhà dán."""

    def test_default_link_and_embed_from_address(self):
        r = self.client.get(f"/api/rooms/{self.room.id}/")
        self.assertTrue(r.data["map_link"].startswith("https://www.google.com/maps/search/?api=1&query="))
        self.assertIn("1%20ABC", r.data["map_link"])
        self.assertIn("output=embed", r.data["map_embed"])

    def test_host_sets_google_maps_url(self):
        self.login(self.host)
        url = f"/api/host/rooms/{self.room.id}/"
        bad = self.client.patch(url, {"map_url": "https://evil.example.com/maps"}, format="json")
        self.assertEqual(bad.status_code, 400)
        link = "https://www.google.com/maps/place/Cau+Rong/@16.0612,108.2272,17z"
        r = self.client.patch(url, {"map_url": link}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data["map_link"], link)
        self.assertIn("16.0612%2C108.2272", r.data["map_embed"])   # nhúng theo tọa độ
        ok = self.client.patch(url, {"map_url": "https://maps.app.goo.gl/AbCdEf123"}, format="json")
        self.assertEqual(ok.status_code, 200)


class TaxAndFeeTests(BaseAPITest):
    """Mỗi loại phòng có thuế (%) và phí/đêm riêng do chủ nhà nhập; giá sửa được khi căn hộ có 1 loại phòng."""

    def test_quote_and_booking_include_tax_and_fee(self):
        self.cat.tax_rate = 8; self.cat.extra_fee = 50000; self.cat.save()
        r = self.client.get(f"/api/rooms/{self.room.id}/quote/", {"check_in": d(10), "check_out": d(12), "category_id": self.cat.id})
        self.assertEqual(r.data["subtotal"], 1000000)          # 500.000 × 2 đêm
        self.assertEqual(r.data["tax"], 80000)                 # 8%
        self.assertEqual(r.data["extra_fee"], 100000)          # 50.000 × 2 đêm
        self.assertEqual(r.data["total"], 1000000 + 50000 + 50000 + 80000 + 100000)  # + dọn dẹp + dịch vụ 5%
        self.login(self.guest)
        b = self.client.post("/api/bookings/", {"room_id": self.room.id, "category_id": self.cat.id, "check_in": d(10),
                                                "check_out": d(12), "adults": 1, "payment_method": "vnpay"})
        self.assertEqual(b.status_code, 201, b.content)
        self.assertEqual((int(b.data["tax_amount"]), int(b.data["extra_fee"]), int(b.data["total_price"])), (80000, 100000, 1280000))

    def test_host_sets_price_tax_fee_on_create_and_edit(self):
        from .base import make_image
        self.login(self.host)
        r = self.client.post("/api/host/rooms/", {"title": "Mới", "description": "x", "address": "1 A", "city": "Huế",
                                                  "price_per_night": 700000, "max_guests": 2, "tax_rate": "10",
                                                  "extra_fee": "30000", "images": [make_image()]}, format="multipart")
        self.assertEqual(r.status_code, 201, r.content)
        cat = r.data["categories"][0]
        self.assertEqual((float(cat["tax_rate"]), int(cat["extra_fee"]), int(cat["price_per_night"])), (10.0, 30000, 700000))
        # 1 loại phòng: sửa giá / thuế / phí ở form căn hộ áp vào loại phòng
        r = self.client.patch(f"/api/host/rooms/{r.data['id']}/", {"price_per_night": 650000, "tax_rate": "8", "extra_fee": "0"}, format="json")
        cat = r.data["categories"][0]
        self.assertEqual((int(r.data["price_per_night"]), int(cat["price_per_night"]), float(cat["tax_rate"]), int(cat["extra_fee"])), (650000, 650000, 8.0, 0))
        self.assertEqual(self.client.patch(f"/api/host/rooms/{r.data['id']}/", {"tax_rate": "120"}, format="json").status_code, 400)


class CategoryDetailsTests(BaseAPITest):
    def test_host_saves_room_type_details_shown_publicly(self):
        self.login(self.host)
        r = self.client.patch(f"/api/host/categories/{self.cat.id}/", {
            "description": "Phòng rộng, có ghế sofa", "view": "Nhìn ra thành phố",
            "bathroom_items": ["Bồn tắm", "Máy sấy tóc", "Bồn tắm", " "], "room_amenities": ["Máy điều hòa", "Minibar"],
            "smoking_allowed": False}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data["bathroom_items"], ["Bồn tắm", "Máy sấy tóc"])      # bỏ trùng, bỏ trống
        self.logout()
        c = self.client.get(f"/api/rooms/{self.room.id}/").data["categories"][0]
        self.assertEqual((c["view"], c["room_amenities"], c["smoking_allowed"]), ("Nhìn ra thành phố", ["Máy điều hòa", "Minibar"], False))

    def test_category_images_upload_and_delete(self):
        from .base import make_image
        self.login(self.host)
        url = f"/api/host/categories/{self.cat.id}/images/"
        r = self.client.post(url, {"images": [make_image("a.jpg"), make_image("b.jpg")]}, format="multipart")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(len(r.data["images"]), 2)
        img_id = r.data["images"][0]["id"]
        self.logout()
        c = self.client.get(f"/api/rooms/{self.room.id}/").data["categories"][0]
        self.assertEqual(len(c["images"]), 2)
        self.login(self.guest2)
        self.assertIn(self.client.post(url, {"images": [make_image()]}, format="multipart").status_code, (403, 404))
        self.login(self.host)
        self.assertEqual(self.client.delete(f"{url}{img_id}/").status_code, 204)
        self.assertEqual(len(self.client.get(f"/api/host/categories/{self.cat.id}/").data["images"]), 1)


class DynamicPricingTests(BaseAPITest):
    """Giá theo ngày (cuối tuần, mùa / lễ – tết) và theo số khách / phòng."""

    def _next(self, weekday):
        from datetime import date, timedelta
        d = date.today() + timedelta(days=7)
        while d.weekday() != weekday:
            d += timedelta(days=1)
        return d

    def test_weekend_holiday_and_occupancy_prices(self):
        from datetime import timedelta
        from apps.rooms.models import PriceRule
        self.cat.weekend_rate = 20; self.cat.occupancy_prices = {"1": 400000}; self.cat.save()
        thu = self._next(3)                                    # đêm thứ Năm, Sáu, Bảy
        q = lambda **kw: self.client.get(f"/api/rooms/{self.room.id}/quote/", {"check_in": thu.isoformat(),
            "check_out": (thu + timedelta(days=3)).isoformat(), "category_id": self.cat.id, **kw}).data
        r = q(guests=2)
        self.assertEqual([n["price"] for n in r["nightly"]], [500000, 600000, 600000])   # +20% thứ 6, 7
        self.assertEqual(r["subtotal"], 1700000)
        r = q(guests=1)                                        # 1 khách: giá riêng 400.000
        self.assertEqual([n["price"] for n in r["nightly"]], [400000, 480000, 480000])
        # dịp lễ ghi đè cuối tuần
        PriceRule.objects.create(room=self.room, name="Lễ", start_date=thu + timedelta(days=1),
                                 end_date=thu + timedelta(days=1), adjust_percent=50)
        r = q(guests=2)
        self.assertEqual([(n["price"], n["label"]) for n in r["nightly"]], [(500000, ""), (750000, "Lễ"), (600000, "Cuối tuần")])
        # đặt phòng lưu đúng tổng
        self.login(self.guest)
        b = self.client.post("/api/bookings/", {"room_id": self.room.id, "category_id": self.cat.id, "check_in": thu.isoformat(),
                                                "check_out": (thu + timedelta(days=3)).isoformat(), "adults": 2, "payment_method": "vnpay"})
        self.assertEqual(b.status_code, 201, b.content)
        self.assertEqual(int(b.data["total_price"]), 1850000 + 50000 + 92500)   # phòng + dọn dẹp + dịch vụ 5%

    def test_host_manages_price_rules_and_occupancy(self):
        self.login(self.host)
        r = self.client.post("/api/host/price-rules/", {"room": self.room.id, "name": "Tết", "start_date": d(30),
                                                         "end_date": d(37), "adjust_percent": "40"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(len(self.client.get(f"/api/host/price-rules/?room={self.room.id}").data), 1)
        self.assertEqual(self.client.post("/api/host/price-rules/", {"room": self.room.id, "name": "x", "start_date": d(5),
                                          "end_date": d(3), "adjust_percent": "10"}, format="json").status_code, 400)
        r = self.client.patch(f"/api/host/categories/{self.cat.id}/", {"occupancy_prices": {"1": "350000", "2": ""},
                                                                      "weekend_rate": "15"}, format="json")
        self.assertEqual((r.data["occupancy_prices"], float(r.data["weekend_rate"])), ({"1": 350000}, 15.0))
        self.logout()
        self.assertEqual(self.client.get(f"/api/rooms/{self.room.id}/").data["price_rules"][0]["name"], "Tết")
        self.login(self.guest2)
        self.assertEqual(self.client.post("/api/host/price-rules/", {"room": self.room.id, "name": "x", "start_date": d(5),
                                          "end_date": d(6), "adjust_percent": "10"}, format="json").status_code, 403)
