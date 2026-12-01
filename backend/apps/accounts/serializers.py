from django.contrib.auth import password_validation
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "full_name", "phone", "avatar", "bio", "role",
                  "date_joined", "is_active"]
        read_only_fields = ["id", "email", "role", "date_joined", "is_active"]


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

    def validate_password(self, value):
        password_validation.validate_password(value)
        return value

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

    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = UserSerializer(self.user).data
        return data


class AdminUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "full_name", "phone", "role", "is_active",
                  "date_joined", "last_login"]
        read_only_fields = ["id", "email", "date_joined", "last_login"]


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.RegexField(r"^\s*\d{6}\s*$", error_messages={"invalid": "Mã gồm 6 chữ số."})
    new_password = serializers.CharField(min_length=6)
