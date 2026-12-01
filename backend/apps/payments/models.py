from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel


class Payment(TimeStampedModel):
    """Giao dịch thanh toán cho một đơn đặt phòng."""

    class Method(models.TextChoices):
        VNPAY = "vnpay", "VNPay"
        MOCK = "mock", "Mô phỏng"
        BANK = "bank", "Chuyển khoản VietQR"
        CASH = "cash", "Tiền mặt tại chỗ"

    class Status(models.TextChoices):
        PENDING = "pending", "Chờ thanh toán"
        SUCCESS = "success", "Thành công"
        FAILED = "failed", "Thất bại"
        REFUNDED = "refunded", "Đã hoàn tiền"

    booking = models.ForeignKey("bookings.Booking", on_delete=models.PROTECT,
                                related_name="payments")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                             related_name="payments")
    amount = models.DecimalField(max_digits=14, decimal_places=0)
    method = models.CharField(max_length=10, choices=Method.choices, default=Method.VNPAY)
    txn_ref = models.CharField("Mã giao dịch (vnp_TxnRef)", max_length=50, unique=True)
    status = models.CharField(max_length=10, choices=Status.choices,
                              default=Status.PENDING, db_index=True)
    transaction_no = models.CharField("Mã GD VNPay", max_length=50, blank=True)
    bank_code = models.CharField(max_length=20, blank=True)
    response_code = models.CharField(max_length=5, blank=True)
    raw_response = models.TextField(blank=True)
    paid_at = models.DateTimeField(null=True, blank=True, db_index=True)
    refund_amount = models.DecimalField(max_digits=14, decimal_places=0, default=0)
    refunded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Thanh toán"
        verbose_name_plural = "Thanh toán"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.txn_ref} – {self.amount}đ – {self.get_status_display()}"

    @property
    def net_amount(self):
        """Doanh thu thực nhận = số tiền đã trả − số tiền hoàn."""
        return self.amount - self.refund_amount
