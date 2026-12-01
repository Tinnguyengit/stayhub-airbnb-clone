from django.conf import settings
from django.db import models


class Notification(models.Model):
    """Thông báo trong ứng dụng (chuông trên thanh điều hướng)."""

    class Kind(models.TextChoices):
        NEW_BOOKING = "new_booking", "Đơn đặt phòng mới"
        PAYMENT = "payment", "Thanh toán"
        ASSIGNED = "assigned", "Đã xếp phòng"
        CANCELLED = "cancelled", "Hủy đặt phòng"
        SYSTEM = "system", "Hệ thống"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="notifications")
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.SYSTEM)
    title = models.CharField(max_length=200)
    message = models.CharField(max_length=500, blank=True)
    booking = models.ForeignKey("bookings.Booking", on_delete=models.CASCADE, null=True,
                                blank=True, related_name="notifications")
    link = models.CharField(max_length=200, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Thông báo"
        verbose_name_plural = "Thông báo"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} – {self.title}"
