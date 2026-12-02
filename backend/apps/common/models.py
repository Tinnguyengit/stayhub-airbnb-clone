from django.db import models


class TimeStampedModel(models.Model):
    """Lớp cơ sở trừu tượng: mọi entity kế thừa đều có created_at / updated_at."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class StoredFile(models.Model):
    """Tệp tải lên (ảnh căn hộ, ảnh đại diện) lưu thẳng trong CSDL.

    Máy chủ miễn phí (Render) không giữ tệp ghi lúc chạy: khi ngủ / khởi động lại / deploy là mất.
    Lưu nội dung ảnh vào PostgreSQL để mọi thiết bị luôn thấy ảnh (xem common/storage.py).
    """

    name = models.CharField("Đường dẫn", max_length=255, unique=True)
    content = models.BinaryField("Nội dung")
    content_type = models.CharField(max_length=100, default="application/octet-stream")
    size = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Tệp lưu trong CSDL"
        verbose_name_plural = "Tệp lưu trong CSDL"

    def __str__(self):
        return self.name
