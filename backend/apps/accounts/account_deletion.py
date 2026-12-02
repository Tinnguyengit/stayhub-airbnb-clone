"""
Chủ tài khoản tự xóa tài khoản của mình (quản trị viên chỉ có quyền khóa / mở khóa).

- Phải nhập đúng mật khẩu; tài khoản quản trị không tự xóa được.
- Còn đơn đang hoạt động (chờ xác nhận / giữ chỗ / đã thanh toán chưa hoàn thành) thì không cho xóa:
  khách phải hủy hoặc ở xong, chủ nhà phải xử lý xong đơn của các căn hộ.
- Chưa từng có giao dịch -> xóa hẳn khỏi CSDL (kèm căn hộ, ảnh, thông báo...).
- Đã có lịch sử đặt phòng / thanh toán (cần giữ cho đối soát, báo cáo doanh thu của chủ nhà khác)
  -> ẩn danh: xóa thông tin cá nhân, đổi email, mật khẩu không dùng được, khóa vĩnh viễn,
  ẩn mọi căn hộ; email và số điện thoại được giải phóng để đăng ký lại.
"""
import uuid

from django.db import transaction
from django.utils import timezone

from apps.common.exceptions import DomainError

from .models import User


def _blacklist_tokens(user):
    try:
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
        for t in OutstandingToken.objects.filter(user=user):
            BlacklistedToken.objects.get_or_create(token=t)
    except Exception:       # bảng token chưa có (môi trường thử) – bỏ qua
        pass


def active_bookings(user):
    from apps.bookings.models import Booking
    qs = Booking.objects.filter(status__in=Booking.ACTIVE_STATUSES)
    return qs.filter(guest=user) if user.role == User.Role.GUEST else qs.filter(room__host=user)


@transaction.atomic
def delete_account(user, password):
    """Trả về "deleted" (xóa hẳn) hoặc "anonymized" (ẩn danh vì còn lịch sử giao dịch)."""
    user = User.objects.select_for_update().get(pk=user.pk)
    if not password or not user.check_password(password):
        raise DomainError("Mật khẩu không đúng.", "wrong_password")
    if user.role == User.Role.ADMIN or user.is_superuser:
        raise DomainError("Tài khoản quản trị viên không thể tự xóa.", "admin_cannot_delete")
    n = active_bookings(user).count()
    if n:
        msg = (f"Bạn còn {n} đơn đặt phòng đang hoạt động – hãy hủy hoặc hoàn tất trước khi xóa tài khoản."
               if user.role == User.Role.GUEST else
               f"Các căn hộ của bạn còn {n} đơn đặt phòng đang hoạt động – hãy xử lý xong trước khi xóa tài khoản.")
        raise DomainError(msg, "active_bookings")

    from apps.bookings.models import Booking
    from apps.payments.models import Payment
    has_history = (Booking.objects.filter(guest=user).exists()
                   or Booking.objects.filter(room__host=user).exists()
                   or Payment.objects.filter(user=user).exists())
    _blacklist_tokens(user)
    if user.avatar:
        user.avatar.delete(save=False)
    if not has_history:
        user.delete()
        return "deleted"

    # Ẩn danh, giữ lịch sử giao dịch
    from apps.notifications.models import Notification
    user.rooms.update(status="hidden")
    Notification.objects.filter(user=user).delete()
    if hasattr(user, "payout"):
        user.payout.delete()
    user.reset_codes.all().delete()
    user.email = f"deleted-{user.pk}-{uuid.uuid4().hex[:8]}@deleted.stayhub"
    user.full_name = "Tài khoản đã xóa"
    user.phone = ""
    user.bio = ""
    user.avatar = None
    user.is_active = False
    user.deleted_at = timezone.now()
    user.set_unusable_password()
    user.save()
    return "anonymized"
