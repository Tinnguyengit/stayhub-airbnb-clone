import re

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


def normalize_phone(value: str) -> str:
    """Chuẩn hóa số điện thoại để so trùng: chỉ giữ chữ số, +84/84 -> 0. VD '+84 901 000 001' -> '0901000001'."""
    digits = re.sub(r"\D", "", value or "")
    if digits.startswith("84") and len(digits) >= 11:
        digits = "0" + digits[2:]
    return digits


class UserManager(BaseUserManager):
    """Đăng nhập bằng email thay vì username."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra):
        if not email:
            raise ValueError("Email là bắt buộc")
        email = self.normalize_email(email).strip().lower()
        user = self.model(email=email, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("role", User.Role.ADMIN)
        return self._create_user(email, password, **extra)


class User(AbstractUser):
    class Role(models.TextChoices):
        GUEST = "guest", "Khách thuê"
        HOST = "host", "Chủ nhà"
        ADMIN = "admin", "Quản trị viên"

    username = None
    # Một email / số điện thoại chỉ được dùng cho MỘT tài khoản của mỗi vai trò
    # (có thể vừa là khách thuê vừa là chủ nhà với cùng email) – xem Meta.constraints
    email = models.EmailField("Email", db_index=True)
    full_name = models.CharField("Họ tên", max_length=150)
    phone = models.CharField("Số điện thoại", max_length=20, blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    bio = models.TextField("Giới thiệu", blank=True)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.GUEST)
    # Chủ tài khoản tự xóa (xem account_deletion.py). Quản trị viên chỉ khóa/mở khóa, không xóa.
    deleted_at = models.DateTimeField("Đã xóa lúc", null=True, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    objects = UserManager()

    class Meta:
        verbose_name = "Người dùng"
        verbose_name_plural = "Người dùng"
        constraints = [models.UniqueConstraint(fields=["email", "role"], name="uniq_user_email_role")]

    def save(self, *args, **kwargs):
        self.email = (self.email or "").strip().lower()
        self.phone = normalize_phone(self.phone)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.full_name} <{self.email}>"

    @property
    def is_guest(self):
        return self.role == self.Role.GUEST

    @property
    def is_host(self):
        return self.role == self.Role.HOST

    @property
    def is_admin_role(self):
        return self.role == self.Role.ADMIN or self.is_superuser


class HostPayout(models.Model):
    """Thông tin nhận tiền của chủ nhà: tài khoản ngân hàng (VietQR) và VNPay riêng."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="payout")
    bank_bin = models.CharField("Mã BIN ngân hàng", max_length=10, blank=True)
    bank_name = models.CharField("Ngân hàng", max_length=100, blank=True)
    account_no = models.CharField("Số tài khoản", max_length=30, blank=True)
    account_name = models.CharField("Tên chủ tài khoản", max_length=100, blank=True)
    vnpay_tmn_code = models.CharField("VNPay TMN code", max_length=20, blank=True)
    vnpay_hash_secret = models.CharField("VNPay hash secret", max_length=100, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Thông tin nhận tiền"
        verbose_name_plural = "Thông tin nhận tiền"

    def __str__(self):
        return f"Nhận tiền – {self.user}"

    @property
    def has_bank_account(self):
        return bool(self.bank_bin and self.account_no and self.account_name)

    @property
    def has_vnpay(self):
        return bool(self.vnpay_tmn_code and self.vnpay_hash_secret)


class PasswordResetCode(models.Model):
    """Mã OTP 6 số để đặt lại mật khẩu (chỉ lưu bản băm, hết hạn sau 15 phút, tối đa 5 lần nhập sai)."""

    TTL_MINUTES = 15
    MAX_ATTEMPTS = 5
    RESEND_SECONDS = 60

    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="reset_codes")
    code_hash = models.CharField(max_length=128)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    used = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    @property
    def is_usable(self):
        from django.utils import timezone
        return not self.used and self.attempts < self.MAX_ATTEMPTS and self.expires_at > timezone.now()
