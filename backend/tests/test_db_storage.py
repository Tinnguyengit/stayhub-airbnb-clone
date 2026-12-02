"""Ảnh tải lên được lưu trong CSDL (MEDIA_STORAGE=db) để không mất khi máy chủ Render khởi động lại."""
import io
import shutil
import tempfile

from django.test import override_settings
from PIL import Image

from apps.common.models import StoredFile

from .base import BaseAPITest, make_image

DB_STORAGES = {
    "default": {"BACKEND": "apps.common.storage.DatabaseStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}


class DatabaseStorageTests(BaseAPITest):
    def setUp(self):
        super().setUp()
        self.tmp = tempfile.mkdtemp()     # thư mục media trống = ổ đĩa vừa bị xóa
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_uploaded_images_survive_without_disk(self):
        with override_settings(STORAGES=DB_STORAGES, MEDIA_ROOT=self.tmp):
            self.login(self.host)
            big = io.BytesIO()
            Image.new("RGB", (3000, 2000), (10, 120, 200)).save(big, "JPEG", quality=95)
            big.seek(0); big.name = "phone.jpg"
            r = self.client.post("/api/host/rooms/", {
                "title": "Căn hộ đăng từ điện thoại", "description": "x", "address": "1 A", "city": "Huế",
                "price_per_night": 500000, "max_guests": 2, "images": [big, make_image("2.jpg")],
            }, format="multipart")
            self.assertEqual(r.status_code, 201, r.content)
            self.assertEqual(StoredFile.objects.count(), 2)
            shutil.rmtree(self.tmp, True)          # mô phỏng máy chủ khởi động lại: ổ đĩa trống

            url = r.data["images"][0]["image"]
            path = url[url.index("/media/"):]
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp["Content-Type"], "image/jpeg")
            im = Image.open(io.BytesIO(resp.content))
            self.assertLessEqual(max(im.size), 1600)   # ảnh lớn được thu nhỏ trước khi lưu

            # Xóa ảnh -> xóa luôn dòng trong CSDL
            room_id, img_id = r.data["id"], r.data["images"][1]["id"]
            self.assertEqual(self.client.delete(f"/api/host/rooms/{room_id}/images/{img_id}/").status_code, 204)
            self.assertEqual(StoredFile.objects.count(), 1)
            self.assertEqual(self.client.get("/media/khong-co.jpg").status_code, 404)
