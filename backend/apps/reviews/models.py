from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.common.models import TimeStampedModel


class Review(TimeStampedModel):
    """Đánh giá sau khi ở – mỗi đơn đặt phòng chỉ được đánh giá 1 lần."""

    booking = models.OneToOneField("bookings.Booking", on_delete=models.CASCADE,
                                   related_name="review")
    room = models.ForeignKey("rooms.Room", on_delete=models.CASCADE, related_name="reviews")
    guest = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                              related_name="reviews")
    rating = models.PositiveSmallIntegerField(
        "Số sao", validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField("Nhận xét")
    host_reply = models.TextField("Phản hồi của chủ nhà", blank=True)
    replied_at = models.DateTimeField(null=True, blank=True)
    is_visible = models.BooleanField("Hiển thị", default=True)

    class Meta:
        verbose_name = "Đánh giá"
        verbose_name_plural = "Đánh giá"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.rating}★ – {self.room} – {self.guest}"
