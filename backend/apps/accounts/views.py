from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import generics, serializers, mixins, permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.common.permissions import IsAdminRole

from .models import User
from .password_reset import PasswordResetService
from .serializers import (AvailabilitySerializer, PasswordResetConfirmSerializer, email_taken, phone_taken, PasswordResetRequestSerializer,
                          AdminUserSerializer, ChangePasswordSerializer,
                          LoginSerializer, RegisterSerializer, UserSerializer)


class RegisterView(generics.CreateAPIView):
    """POST /api/auth/register/ – Đăng ký tài khoản (khách thuê hoặc chủ nhà)."""

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        refresh["role"] = user.role
        return Response(
            {"user": UserSerializer(user).data,
             "access": str(refresh.access_token), "refresh": str(refresh)},
            status=status.HTTP_201_CREATED,
        )


class LoginView(TokenObtainPairView):
    """POST /api/auth/login/ – Đăng nhập, trả về access + refresh token."""

    serializer_class = LoginSerializer


class LogoutView(APIView):
    """POST /api/auth/logout/ – Đưa refresh token vào blacklist."""

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=inline_serializer("Logout", {"refresh": serializers.CharField()}),
                   responses={205: None})
    def post(self, request):
        try:
            RefreshToken(request.data.get("refresh")).blacklist()
        except (TokenError, TypeError):
            return Response({"detail": "Refresh token không hợp lệ."},
                            status=status.HTTP_400_BAD_REQUEST)
        return Response(status=status.HTTP_205_RESET_CONTENT)


class MeView(generics.RetrieveUpdateAPIView):
    """GET/PATCH /api/auth/me/ – Xem và cập nhật thông tin cá nhân."""

    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=ChangePasswordSerializer, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        s = ChangePasswordSerializer(data=request.data, context={"request": request})
        s.is_valid(raise_exception=True)
        request.user.set_password(s.validated_data["new_password"])
        request.user.save()
        return Response({"detail": "Đổi mật khẩu thành công."})


class DeleteAccountView(APIView):
    """POST /api/auth/delete-account/ – Chủ tài khoản tự xóa tài khoản (phải nhập mật khẩu)."""

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=inline_serializer("DeleteAccount", {"password": serializers.CharField()}),
                   responses=OpenApiTypes.OBJECT)
    def post(self, request):
        from .account_deletion import delete_account
        result = delete_account(request.user, request.data.get("password", ""))
        return Response({"result": result, "detail": "Tài khoản của bạn đã được xóa."})


class AdminUserViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin,
                       mixins.UpdateModelMixin, viewsets.GenericViewSet):
    """/api/admin/users/ – Quản trị viên xem, khóa/mở khóa, đổi vai trò người dùng.
    Không có thao tác xóa: chỉ chủ tài khoản mới tự xóa được tài khoản của mình."""

    queryset = User.objects.all().order_by("-date_joined")
    serializer_class = AdminUserSerializer
    permission_classes = [IsAdminRole]
    filterset_fields = ["role", "is_active"]
    search_fields = ["email", "full_name", "phone"]


class PasswordResetRequestView(APIView):
    """Bước 1 quên mật khẩu: gửi mã OTP 6 số tới email."""
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    @extend_schema(request=PasswordResetRequestSerializer, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        s = PasswordResetRequestSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return Response(PasswordResetService.request(s.validated_data["email"], s.validated_data.get("role") or None))


class PasswordResetConfirmView(APIView):
    """Bước 2: xác nhận mã OTP và đặt mật khẩu mới."""
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    @extend_schema(request=PasswordResetConfirmSerializer, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        s = PasswordResetConfirmSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        PasswordResetService.confirm(d["email"], d["code"], d["new_password"], d.get("role") or None)
        return Response({"detail": "Đặt lại mật khẩu thành công. Hãy đăng nhập bằng mật khẩu mới."})


class AccountAvailabilityView(APIView):
    """POST /api/auth/check-availability/ – email / SĐT đã có tài khoản CÙNG vai trò chưa (dùng cho form đăng ký)."""
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "availability"

    @extend_schema(request=AvailabilitySerializer, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        s = AvailabilitySerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        return Response({"email_taken": bool(d.get("email")) and email_taken(d["email"], d["role"]),
                         "phone_taken": bool(d.get("phone")) and phone_taken(d["phone"], d["role"])})
