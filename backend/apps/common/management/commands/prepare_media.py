"""
python manage.py prepare_media
Nén sẵn toàn bộ ảnh mẫu vào MEDIA_ROOT (seed/… và cities/…). Dùng ở bước build khi deploy:
máy chủ miễn phí không giữ tệp ghi lúc chạy, nên ảnh cần có sẵn trong bản build.
"""
import os

from django.core.management.base import BaseCommand

from .seed_data import SEED_IMAGES, Command as SeedCommand, seed_media


class Command(BaseCommand):
    help = "Chuẩn bị ảnh mẫu trong thư mục media"

    def handle(self, *args, **opts):
        n = 0
        for group in sorted(os.listdir(SEED_IMAGES)):
            d = os.path.join(SEED_IMAGES, group)
            if not os.path.isdir(d) or group.startswith("_"):
                continue
            for f in sorted(os.listdir(d)):
                if f.lower().endswith(".jpg"):
                    seed_media(os.path.join(d, f))
                    n += 1
        SeedCommand()._copy_city_images()
        self.stdout.write(self.style.SUCCESS(f"Đã chuẩn bị {n} ảnh mẫu."))
