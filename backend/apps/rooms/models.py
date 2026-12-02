from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models

from apps.common.models import TimeStampedModel


class Amenity(models.Model):
    """Tiện ích của phòng (Wifi, Bếp, Điều hòa...)."""

    name = models.CharField("Tên tiện ích", max_length=100, unique=True)
    icon = models.CharField("Biểu tượng", max_length=50, blank=True)

    class Meta:
        verbose_name = "Tiện ích"
        verbose_name_plural = "Tiện ích"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Room(TimeStampedModel):
    """Phòng / căn hộ dịch vụ do chủ nhà đăng."""

    class RoomType(models.TextChoices):
        ENTIRE = "entire", "Toàn bộ căn hộ"
        PRIVATE = "private", "Phòng riêng"
        SHARED = "shared", "Phòng chung"

    class Status(models.TextChoices):
        PENDING = "pending", "Chờ duyệt"
        APPROVED = "approved", "Đã duyệt"
        REJECTED = "rejected", "Bị từ chối"
        HIDDEN = "hidden", "Đã ẩn"

    host = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="rooms", verbose_name="Chủ nhà")
    title = models.CharField("Tiêu đề", max_length=200)
    description = models.TextField("Mô tả")
    room_type = models.CharField(max_length=10, choices=RoomType.choices,
                                 default=RoomType.ENTIRE)
    address = models.CharField("Địa chỉ", max_length=255)
    city = models.CharField("Thành phố", max_length=100, db_index=True)
    # Liên kết Google Maps chủ nhà dán vào (tùy chọn). Bỏ trống -> tìm theo địa chỉ + thành phố.
    map_url = models.URLField("Liên kết Google Maps", max_length=500, blank=True, default="")
    price_per_night = models.DecimalField("Giá / đêm", max_digits=12, decimal_places=0,
                                          validators=[MinValueValidator(Decimal("1"))])
    cleaning_fee = models.DecimalField("Phí dọn dẹp", max_digits=12, decimal_places=0,
                                       default=0)
    max_guests = models.PositiveSmallIntegerField("Số khách tối đa", default=2)
    bedrooms = models.PositiveSmallIntegerField("Phòng ngủ", default=1)
    beds = models.PositiveSmallIntegerField("Giường", default=1)
    bathrooms = models.PositiveSmallIntegerField("Phòng tắm", default=1)
    amenities = models.ManyToManyField(Amenity, blank=True, related_name="rooms")
    status = models.CharField(max_length=10, choices=Status.choices,
                              default=Status.PENDING, db_index=True)
    reject_reason = models.CharField(max_length=255, blank=True)
    # Chính sách lưu trú
    allow_pets = models.BooleanField("Cho phép thú cưng", default=False)
    allow_children = models.BooleanField("Cho phép trẻ em dưới 17 tuổi", default=True)
    # Phương án thanh toán do chủ nhà quy định
    accept_vnpay = models.BooleanField("Nhận thanh toán VNPay", default=True)
    accept_bank_transfer = models.BooleanField("Nhận chuyển khoản (VietQR)", default=False)
    accept_pay_at_property = models.BooleanField("Cho thanh toán khi đến nơi", default=False)

    class Meta:
        verbose_name = "Phòng"
        verbose_name_plural = "Phòng"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    @property
    def cover_image(self):
        imgs = list(self.images.all())
        cover = next((i for i in imgs if i.is_cover), None)
        return cover or (imgs[0] if imgs else None)

    @property
    def is_public(self):
        return self.status == self.Status.APPROVED

    @property
    def payment_methods(self):
        """Các phương án thanh toán khách được chọn cho căn hộ này
        (giao giữa lựa chọn của chủ nhà và công tắc chung ENABLED_PAYMENT_METHODS)."""
        from django.conf import settings
        out = []
        if self.accept_vnpay:
            out.append("vnpay")
        if self.accept_bank_transfer and getattr(self.host, "payout", None) \
                and self.host.payout.has_bank_account:
            out.append("bank")
        if self.accept_pay_at_property:
            out.append("cash")
        return [m for m in out if m in settings.ENABLED_PAYMENT_METHODS]


    # ---------------- Bản đồ ----------------
    @property
    def map_query(self):
        parts = [self.address]
        if self.city and self.city.lower() not in (self.address or "").lower():
            parts.append(self.city)               # địa chỉ đã có tên thành phố thì không lặp lại
        return ", ".join(p for p in parts + ["Việt Nam"] if p)

    @property
    def map_link(self):
        """Mở Google Maps: ưu tiên liên kết chủ nhà dán, không có thì tìm theo địa chỉ."""
        from urllib.parse import quote
        return self.map_url or f"https://www.google.com/maps/search/?api=1&query={quote(self.map_query)}"

    @property
    def map_embed(self):
        """Khung bản đồ nhúng (không cần API key). Liên kết có tọa độ @lat,lng thì dùng tọa độ."""
        import re
        from urllib.parse import quote
        m = re.search(r"@(-?\d+\.\d+),(-?\d+\.\d+)", self.map_url or "") or \
            re.search(r"[?&](?:q|query|ll)=(-?\d+\.\d+),\s*(-?\d+\.\d+)", self.map_url or "")
        q = f"{m.group(1)},{m.group(2)}" if m else self.map_query
        return f"https://maps.google.com/maps?q={quote(q)}&z=16&output=embed"

class RoomCategory(models.Model):
    """Loại phòng trong một căn hộ / cơ sở lưu trú (phòng đơn, phòng đôi, gia đình...)."""

    class Kind(models.TextChoices):
        SINGLE = "single", "Phòng đơn"
        DOUBLE = "double", "Phòng đôi"
        TWIN = "twin", "Phòng 2 giường"
        FAMILY = "family", "Phòng gia đình"
        DORM = "dorm", "Giường tập thể"
        SUITE = "suite", "Suite / Căn hộ"
        ENTIRE = "entire", "Nguyên căn"

    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="categories",
                             verbose_name="Căn hộ")
    name = models.CharField("Tên loại phòng", max_length=100)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.DOUBLE)
    price_per_night = models.DecimalField("Giá / đêm", max_digits=12, decimal_places=0,
                                          validators=[MinValueValidator(Decimal("1"))])
    max_guests = models.PositiveSmallIntegerField("Sức chứa", default=2)
    beds = models.CharField("Giường", max_length=100, blank=True)
    area = models.PositiveSmallIntegerField("Diện tích (m²)", null=True, blank=True)
    # Thuế và phí riêng của từng loại phòng do chủ nhà nhập
    tax_rate = models.DecimalField("Thuế (%)", max_digits=5, decimal_places=2, default=0,
                                   validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("100"))])
    extra_fee = models.DecimalField("Phí / đêm / phòng", max_digits=12, decimal_places=0, default=0,
                                    validators=[MinValueValidator(Decimal("0"))])
    # Giá theo ngày / theo số khách
    weekend_rate = models.DecimalField("Tăng giá cuối tuần (%)", max_digits=5, decimal_places=2, default=0,
                                       validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("500"))])
    # {"1": 450000, "2": 600000}: giá / đêm khi mỗi phòng có đúng n khách (bỏ trống = giá chuẩn)
    occupancy_prices = models.JSONField("Giá theo số khách", default=dict, blank=True)
    # Thông tin chi tiết hiển thị cho khách (giống Booking.com)
    description = models.TextField("Mô tả loại phòng", blank=True)
    view = models.CharField("Hướng tầm nhìn", max_length=100, blank=True)
    bathroom_items = models.JSONField("Trong phòng tắm riêng", default=list, blank=True)
    room_amenities = models.JSONField("Tiện nghi trong phòng", default=list, blank=True)
    smoking_allowed = models.BooleanField("Cho phép hút thuốc", default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Loại phòng"
        verbose_name_plural = "Loại phòng"
        ordering = ["price_per_night", "id"]

    def __str__(self):
        return f"{self.room} – {self.name}"


class RoomUnit(models.Model):
    """Một phòng cụ thể (P101, P102...) thuộc một loại phòng – chủ nhà xếp cho khách."""

    category = models.ForeignKey(RoomCategory, on_delete=models.CASCADE, related_name="units",
                                 verbose_name="Loại phòng")
    code = models.CharField("Số phòng", max_length=20)
    floor = models.CharField("Tầng", max_length=10, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Phòng cụ thể"
        verbose_name_plural = "Phòng cụ thể"
        ordering = ["code"]
        constraints = [models.UniqueConstraint(fields=["category", "code"], name="uniq_unit_code")]

    def __str__(self):
        return f"{self.code} ({self.category.name})"


class CategoryImage(models.Model):
    """Ảnh riêng của một loại phòng (mỗi loại phòng có view / tiện nghi khác nhau)."""

    category = models.ForeignKey(RoomCategory, on_delete=models.CASCADE, related_name="images",
                                 verbose_name="Loại phòng")
    image = models.ImageField(upload_to="categories/%Y/%m/")
    order = models.PositiveSmallIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Ảnh loại phòng"
        verbose_name_plural = "Ảnh loại phòng"
        ordering = ["order", "id"]


class RoomImage(models.Model):
    """Một phòng có nhiều hình ảnh (quan hệ 1-n)."""

    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="rooms/%Y/%m/")
    caption = models.CharField(max_length=200, blank=True)
    is_cover = models.BooleanField("Ảnh bìa", default=False)
    order = models.PositiveSmallIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Hình ảnh phòng"
        verbose_name_plural = "Hình ảnh phòng"
        ordering = ["-is_cover", "order", "id"]

    def __str__(self):
        return f"Ảnh #{self.pk} – {self.room}"


class PriceRule(models.Model):
    """Giá theo mùa / ngày lễ – tết: tăng (hoặc giảm) % giá trong khoảng ngày [start_date, end_date].
    category = None -> áp cho mọi loại phòng của căn hộ."""

    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="price_rules")
    category = models.ForeignKey(RoomCategory, on_delete=models.CASCADE, null=True, blank=True,
                                 related_name="price_rules", verbose_name="Loại phòng")
    name = models.CharField("Tên dịp", max_length=100)
    start_date = models.DateField()
    end_date = models.DateField()
    adjust_percent = models.DecimalField("Điều chỉnh (%)", max_digits=6, decimal_places=2,
                                         validators=[MinValueValidator(Decimal("-90")), MaxValueValidator(Decimal("500"))])

    class Meta:
        verbose_name = "Giá theo mùa / ngày lễ"
        verbose_name_plural = "Giá theo mùa / ngày lễ"
        ordering = ["start_date"]

    def __str__(self):
        return f"{self.name} {self.start_date}→{self.end_date} {self.adjust_percent:+}%"


class BlockedDate(models.Model):
    """Khoảng ngày chủ nhà chặn (không cho đặt), [start_date, end_date]."""

    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="blocked_dates")
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.CharField(max_length=200, blank=True)

    class Meta:
        verbose_name = "Ngày bị chặn"
        verbose_name_plural = "Ngày bị chặn"
        ordering = ["start_date"]

    def __str__(self):
        return f"{self.room} chặn {self.start_date} → {self.end_date}"
