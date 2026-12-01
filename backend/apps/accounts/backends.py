from django.contrib.auth.backends import ModelBackend

from .models import User


def matching_accounts(email, password, role=None):
    """Các tài khoản đang hoạt động có email này và đúng mật khẩu (lọc theo vai trò nếu có)."""
    qs = User.objects.filter(email__iexact=(email or "").strip(), is_active=True)
    if role:
        qs = qs.filter(role=role)
    return [u for u in qs if u.check_password(password)]


class EmailRoleBackend(ModelBackend):
    """Đăng nhập bằng email; một email có thể có nhiều tài khoản khác vai trò.
    Dùng cho trang Django admin: ưu tiên tài khoản quản trị."""

    def authenticate(self, request, username=None, password=None, email=None, role=None, **kwargs):
        users = matching_accounts(email or username, password, role)
        if len(users) > 1:
            users = [u for u in users if u.is_staff or u.role == User.Role.ADMIN] or users[:1]
        return users[0] if users else None
