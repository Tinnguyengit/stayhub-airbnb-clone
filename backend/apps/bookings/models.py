from datetime import date, timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.common.exceptions import DomainError
from apps.common.models import TimeStampedModel


class Booking(TimeStampedModel):
    """
    Đơn đặt phòng. Vòng đời (state machine):

        PENDING ──confirm──▶ CONFIRMED ──pay──▶ PAID ──complete──▶ COMPLETED
           │                    │                 │
           ├─reject─▶ REJECTED  └──cancel──┐      └──cancel (hoàn tiền)──┐
           └──────────cancel───────────────┴──────────────────────────▶ CANCELLED
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Chờ chủ nhà xác nhận"
        CONFIRMED = "confirmed", "Đã xác nhận – chờ thanh toán"
        PAID = "paid", "Đã thanh toán"
        COMPLETED = "completed", "Đã hoàn thành"
        CANCELLED = "cancelled", "Đã hủy"
        REJECTED = "rejected", "Bị từ chối"

    # Các trạng thái giữ chỗ (chặn người khác đặt trùng)
    BLOCKING_STATUSES = [Status.PENDING, Status.CONFIRMED, Status.PAID, Status.COMPLETED]
    # Các trạng thái chưa kết thúc
    ACTIVE_STATUSES = [Status.PENDING, Status.CONFIRMED, Status.PAID]

    class PaymentMethod(models.TextChoices):
        VNPAY = "vnpay", "VNPay"
        BANK = "bank", "Chuyển khoản ngân hàng (VietQR)"
        CASH = "cash", "Thanh toán khi đến nơi"

    ONLINE_METHODS = [PaymentMethod.VNPAY, PaymentMethod.BANK]
    HOLD_MINUTES = 30   # giữ chỗ cho đơn thanh toán trực tuyến

    guest = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                              related_name="bookings", verbose_name="Khách thuê")
    room = models.ForeignKey("rooms.Room", on_delete=models.PROTECT,
                             related_name="bookings", verbose_name="Phòng")
    category = models.ForeignKey("rooms.RoomCategory", on_delete=models.PROTECT, null=True,
                                 blank=True, related_name="bookings", verbose_name="Loại phòng")
    unit = models.ForeignKey("rooms.RoomUnit", on_delete=models.SET_NULL, null=True, blank=True,
                             related_name="bookings", verbose_name="Phòng được xếp")
    # Số phòng khách đặt (cùng một loại phòng); chủ nhà xếp đủ chừng ấy phòng cụ thể vào `units`.
    # `unit` giữ phòng đầu tiên để tương thích với các màn hình / báo cáo cũ.
    rooms_count = models.PositiveSmallIntegerField("Số phòng", default=1)
    units = models.ManyToManyField("rooms.RoomUnit", blank=True, related_name="assigned_bookings",
                                   verbose_name="Các phòng được xếp")
    # Đơn nhiều phòng: các phòng khách đã trả (chủ nhà xác nhận từng phòng hoặc tất cả)
    returned_units = models.ManyToManyField("rooms.RoomUnit", blank=True, related_name="returned_bookings",
                                            verbose_name="Các phòng khách đã trả")
    adults = models.PositiveSmallIntegerField("Người lớn", default=1)
    children = models.PositiveSmallIntegerField("Trẻ em dưới 17 tuổi", default=0)
    has_pets = models.BooleanField("Mang thú cưng", default=False)
    payment_method = models.CharField(max_length=10, choices=PaymentMethod.choices,
                                      default=PaymentMethod.VNPAY)
    assigned_at = models.DateTimeField(null=True, blank=True)
    checked_out_at = models.DateTimeField("Chủ nhà xác nhận trả phòng", null=True, blank=True)
    check_in = models.DateField("Ngày nhận phòng")
    check_out = models.DateField("Ngày trả phòng")
    num_guests = models.PositiveSmallIntegerField("Số khách", default=1)
    nights = models.PositiveSmallIntegerField()
    price_per_night = models.DecimalField(max_digits=12, decimal_places=0)
    cleaning_fee = models.DecimalField(max_digits=12, decimal_places=0, default=0)
    service_fee = models.DecimalField(max_digits=12, decimal_places=0, default=0)
    extra_fee = models.DecimalField("Phí loại phòng", max_digits=12, decimal_places=0, default=0)
    tax_amount = models.DecimalField("Thuế", max_digits=12, decimal_places=0, default=0)
    total_price = models.DecimalField("Tổng tiền", max_digits=14, decimal_places=0)
    status = models.CharField(max_length=10, choices=Status.choices,
                              default=Status.PENDING, db_index=True)
    note = models.CharField("Ghi chú của khách", max_length=500, blank=True)
    cancel_reason = models.CharField(max_length=255, blank=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Đặt phòng"
        verbose_name_plural = "Đặt phòng"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["room", "check_in", "check_out"]),
                   models.Index(fields=["category", "check_in", "check_out"])]

    def __str__(self):
        return f"#{self.pk} {self.room} ({self.check_in} → {self.check_out})"

    # ---------------- Chuyển trạng thái ----------------
    def _require(self, *allowed):
        if self.status not in allowed:
            raise DomainError(
                f"Không thể thực hiện khi đơn đang ở trạng thái '{self.get_status_display()}'.",
                "invalid_transition",
            )

    def confirm(self):
        self._require(self.Status.PENDING)
        self.status, self.confirmed_at = self.Status.CONFIRMED, timezone.now()
        self.save(update_fields=["status", "confirmed_at", "updated_at"])

    def reject(self, reason=""):
        self._require(self.Status.PENDING)
        self.status, self.cancel_reason = self.Status.REJECTED, reason[:255]
        self.save(update_fields=["status", "cancel_reason", "updated_at"])

    def mark_paid(self):
        self._require(self.Status.CONFIRMED)
        self.status = self.Status.PAID
        self.save(update_fields=["status", "updated_at"])

    def complete(self):
        self._require(self.Status.PAID)
        if self.check_out > date.today():
            raise DomainError("Chưa đến ngày trả phòng.")
        self.status = self.Status.COMPLETED
        self.save(update_fields=["status", "updated_at"])

    def check_out_guest(self, today=None, unit_ids=None):
        """Chủ nhà xác nhận khách đã trả phòng.

        - unit_ids = None (hoặc chọn đủ mọi phòng còn lại): trả TẤT CẢ phòng -> đơn HOÀN THÀNH;
          trả sớm thì rút ngày trả phòng về hôm nay để các đêm còn lại được bán cho khách khác.
        - Đơn nhiều phòng, chọn một phần: ghi nhận các phòng đó đã trả (phòng trống để dọn),
          đơn vẫn "đang ở" cho tới khi trả nốt phòng cuối cùng.
        Trả về danh sách mã các phòng vừa được xác nhận trả.
        """
        today = today or date.today()
        self._require(self.Status.PAID)
        if self.check_in > today:
            raise DomainError("Khách chưa đến ngày nhận phòng.")
        assigned = {u.id: u for u in self.units.all()} or ({self.unit_id: self.unit} if self.unit_id else {})
        returned = set(self.returned_units.values_list("id", flat=True))
        remaining = [i for i in assigned if i not in returned]
        if unit_ids:
            ids = {int(x) for x in unit_ids}
            bad = ids - set(assigned)
            if bad:
                raise DomainError("Phòng được chọn không thuộc đơn này.", "invalid_unit")
            if ids & returned:
                raise DomainError("Có phòng đã được xác nhận trả trước đó.", "already_returned")
            picked = [i for i in remaining if i in ids]
        else:
            picked = remaining
        if picked:
            self.returned_units.add(*picked)
        codes = [assigned[i].code for i in picked if assigned.get(i)]
        if unit_ids and len(picked) < len(remaining):
            return codes                      # còn phòng chưa trả -> đơn vẫn đang ở
        fields = ["status", "checked_out_at", "updated_at"]
        if self.check_out > today:
            self.check_out = max(today, self.check_in + timedelta(days=1))
            fields.append("check_out")
        self.status = self.Status.COMPLETED
        self.checked_out_at = timezone.now()
        self.save(update_fields=fields)
        return codes

    def cancel(self, reason=""):
        self._require(*self.ACTIVE_STATUSES)
        if self.check_in <= date.today():
            raise DomainError("Không thể hủy khi đã đến ngày nhận phòng.")
        self.status, self.cancel_reason = self.Status.CANCELLED, reason[:255]
        self.cancelled_at = timezone.now()
        self.save(update_fields=["status", "cancel_reason", "cancelled_at", "updated_at"])

    # ---------------- Tiện ích ----------------
    @property
    def can_review(self):
        return self.status == self.Status.COMPLETED and not hasattr(self, "review")

    def refund_percent(self, today=None):
        """Chính sách hủy: trước ≥ 3 ngày hoàn 100%, trước 1–2 ngày hoàn 50%."""
        days = (self.check_in - (today or date.today())).days
        return 100 if days >= 3 else 50 if days >= 1 else 0

    @property
    def hold_expires_at(self):
        if self.status == self.Status.CONFIRMED and self.payment_method in self.ONLINE_METHODS \
                and self.created_at:
            return self.created_at + timedelta(minutes=self.HOLD_MINUTES)
        return None

    @classmethod
    def expire_unpaid(cls):
        """Hủy các đơn thanh toán trực tuyến quá thời gian giữ chỗ mà chưa trả tiền."""
        limit = timezone.now() - timedelta(minutes=cls.HOLD_MINUTES)
        return cls.objects.filter(status=cls.Status.CONFIRMED, payment_method__in=cls.ONLINE_METHODS,
                                  created_at__lt=limit).update(
            status=cls.Status.CANCELLED, cancel_reason="Quá thời gian giữ chỗ chưa thanh toán",
            cancelled_at=timezone.now(), updated_at=timezone.now())

    @classmethod
    def auto_complete(cls):
        """Đơn đã thanh toán mà QUA ngày trả phòng (chủ nhà quên xác nhận) -> tự HOÀN THÀNH.
        Trong ngày trả phòng, chủ nhà tự bấm “Khách đã trả phòng”."""
        return cls.objects.filter(status=cls.Status.PAID,
                                  check_out__lt=date.today()).update(
            status=cls.Status.COMPLETED, updated_at=timezone.now())
