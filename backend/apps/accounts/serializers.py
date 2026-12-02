from django.contrib.auth import password_validation
from rest_framework import serializers
from django.contrib.auth.models import update_last_login
from rest_framework import exceptions
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .backends import matching_accounts
from .models import User, normalize_phone

ROLE_VI = {"guest": "khách thuê", "host": "chủ nhà", "admin": "quản trị viên"}


def email_taken(email, role, exclude_id=None):
    qs = User.objects.filter(email__iexact=(email or "").strip(), role=role)
    return qs.exclude(pk=exclude_id).exists() if exclude_id else qs.exists()


def phone_taken(phone, role, exclude_id=None):
    p = normalize_phone(phone)
    if not p:
        return False
    qs = User.objects.filter(phone=p, role=role)
    return qs.exclude(pk=exclude_id).exists() if exclude_id else qs.exists()


def validate_phone_format(value):
    p = normalize_phone(value)
    if value and not (9 <= len(p) <= 11):
        raise serializers.ValidationError("Số điện thoại không hợp lệ.")
    return p


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "full_name", "phone", "avatar", "bio", "role",
                  "date_joined", "is_active"]
        read_only_fields = ["id", "email", "role", "date_joined", "is_active"]

    def validate_phone(self, value):
        p = validate_phone_format(value)
        if self.instance and phone_taken(p, self.instance.role, self.instance.pk):
            raise serializers.ValidationError(
                f"Số điện thoại này đã được dùng cho một tài khoản {ROLE_VI[self.instance.role]} khác.")
        return p


class PublicUserSerializer(serializers.ModelSerializer):
    """Thông tin công khai (hiển thị chủ nhà / người đánh giá)."""

    class Meta:
        model = User
        fields = ["id", "full_name", "avatar", "date_joined"]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    role = serializers.ChoiceField(
        choices=[User.Role.GUEST, User.Role.HOST], default=User.Role.GUEST
    )

    class Meta:
        model = User
        fields = ["email", "password", "full_name", "phone", "role"]
        validators = []   # tự kiểm tra trùng theo vai trò trong validate() để báo lỗi rõ ràng

    def validate_password(self, value):
        password_validation.validate_password(value)
        return value

    def validate_email(self, value):
        return value.strip().lower()

    def validate_phone(self, value):
        return validate_phone_format(value)

    def validate(self, attrs):
        """Chỉ so trùng với các tài khoản CÙNG vai trò (khách với khách, chủ nhà với chủ nhà)."""
        role = attrs.get("role", User.Role.GUEST)
        errors = {}
        if email_taken(attrs["email"], role):
            errors["email"] = f"Email này đã được đăng ký cho một tài khoản {ROLE_VI[role]}."
        if phone_taken(attrs.get("phone"), role):
            errors["phone"] = f"Số điện thoại này đã được đăng ký cho một tài khoản {ROLE_VI[role]}."
        if errors:
            raise serializers.ValidationError(errors)
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField()
    new_password = serializers.CharField(min_length=6)

    def validate_old_password(self, value):
        if not self.context["request"].user.check_password(value):
            raise serializers.ValidationError("Mật khẩu cũ không đúng.")
        return value


class LoginSerializer(TokenObtainPairSerializer):
    """Trả về cặp token JWT kèm thông tin người dùng; nhúng role vào payload."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        token["full_name"] = user.full_name
        return token

    role = serializers.ChoiceField(choices=User.Role.choices, required=False, allow_blank=True)

    def validate(self, attrs):
        """Một email có thể có nhiều tài khoản khác vai trò: nếu mật khẩu khớp nhiều tài khoản,
        yêu cầu người dùng chọn vai trò muốn đăng nhập."""
        users = matching_accounts(attrs.get("email"), attrs.get("password"), attrs.get("role") or None)
        if not users:
            raise exceptions.AuthenticationFailed("Email hoặc mật khẩu không đúng.", "no_active_account")
        if len(users) > 1:
            raise serializers.ValidationError({"code": "role_required", "roles": sorted(u.role for u in users),
                                               "detail": "Email này có nhiều tài khoản – hãy chọn vai trò để đăng nhập."})
        self.user = users[0]
        refresh = self.get_token(self.user)
        update_last_login(None, self.user)
        return {"refresh": str(refresh), "access": str(refresh.access_token),
                "user": UserSerializer(self.user).data}


class AdminUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "full_name", "phone", "role", "is_active",
                  "date_joined", "last_login", "deleted_at"]
        read_only_fields = ["id", "email", "date_joined", "last_login", "deleted_at"]

    def validate(self, attrs):
        u = self.instance
        if u and u.deleted_at:
            raise serializers.ValidationError({"detail": "Tài khoản này đã bị chủ tài khoản xóa, không thể thay đổi."})
        role = attrs.get("role", u.role if u else None)
        if u and role != u.role:
            if email_taken(u.email, role, u.pk):
                raise serializers.ValidationError({"role": f"Email này đã có tài khoản {ROLE_VI[role]} khác."})
            if phone_taken(u.phone, role, u.pk):
                raise serializers.ValidationError({"role": f"Số điện thoại này đã có tài khoản {ROLE_VI[role]} khác."})
        return attrs


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()
    role = serializers.ChoiceField(choices=User.Role.choices, required=False, allow_blank=True)


class AvailabilitySerializer(serializers.Serializer):
    email = serializers.CharField(required=False, allow_blank=True)
    phone = serializers.CharField(required=False, allow_blank=True)
    role = serializers.ChoiceField(choices=[User.Role.GUEST, User.Role.HOST], default=User.Role.GUEST)


class PasswordResetConfirmSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.RegexField(r"^\s*\d{6}\s*$", error_messages={"invalid": "Mã gồm 6 chữ số."})
    new_password = serializers.CharField(min_length=6)
    role = serializers.ChoiceField(choices=User.Role.choices, required=False, allow_blank=True)
