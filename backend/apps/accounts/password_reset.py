"""Quên mật khẩu: gửi mã OTP qua email, xác nhận mã và đặt mật khẩu mới."""
import hashlib
import hmac
import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .models import PasswordResetCode, User

log = logging.getLogger(__name__)
GENERIC = "Nếu email đã đăng ký, mã xác nhận gồm 6 chữ số đã được gửi tới hộp thư (hiệu lực 15 phút)."


def _hash(code: str) -> str:
    return hmac.new(settings.SECRET_KEY.encode(), code.encode(), hashlib.sha256).hexdigest()


def _accounts(email, role=None):
    qs = User.objects.filter(email__iexact=(email or "").strip(), is_active=True)
    return list(qs.filter(role=role) if role else qs)


class PasswordResetService:
    @staticmethod
    def request(email: str, role: str | None = None) -> dict:
        """Luôn trả cùng một thông điệp để không lộ email nào đã đăng ký.
        Nếu email có nhiều tài khoản (khác vai trò) thì yêu cầu chọn vai trò."""
        result = {"detail": GENERIC}
        users = _accounts(email, role)
        if len(users) > 1:
            raise ValidationError({"code": "role_required", "roles": sorted(u.role for u in users),
                                   "detail": "Email này có nhiều tài khoản – hãy chọn tài khoản cần đặt lại mật khẩu."})
        user = users[0] if users else None
        if not user:
            return result
        last = user.reset_codes.first()
        if last and (timezone.now() - last.created_at).total_seconds() < PasswordResetCode.RESEND_SECONDS:
            raise ValidationError({"detail": "Vui lòng đợi 60 giây trước khi gửi lại mã."})
        code = f"{secrets.randbelow(10**6):06d}"
        with transaction.atomic():
            user.reset_codes.filter(used=False).update(used=True)   # vô hiệu mã cũ
            PasswordResetCode.objects.create(
                user=user, code_hash=_hash(code),
                expires_at=timezone.now() + timedelta(minutes=PasswordResetCode.TTL_MINUTES))
        sent = False
        if settings.EMAIL_ENABLED:
            try:
                send_mail(
                    "StayHub - Mã đặt lại mật khẩu",
                    f"Xin chào {user.full_name},\n\nMã đặt lại mật khẩu StayHub của bạn là: {code}\n"
                    f"Mã có hiệu lực trong {PasswordResetCode.TTL_MINUTES} phút. "
                    "Nếu bạn không yêu cầu, hãy bỏ qua email này.\n\nStayHub",
                    None, [user.email])
                sent = True
            except Exception:  # noqa: BLE001 - không để lỗi SMTP làm hỏng API
                log.exception("Gửi email đặt lại mật khẩu thất bại")
        if not sent and settings.PASSWORD_RESET_DEMO:
            # Chế độ demo (chưa cấu hình email): trả mã về để thử nghiệm luồng
            result["demo_code"] = code
            result["detail"] = "Máy chủ chưa cấu hình email – chế độ demo hiển thị mã xác nhận ngay trên màn hình."
        return result

    @staticmethod
    def confirm(email: str, code: str, new_password: str, role: str | None = None) -> None:
        bad = "Mã xác nhận không đúng hoặc đã hết hạn."
        error = None
        with transaction.atomic():   # lỗi được ném SAU khi commit để giữ số lần nhập sai
            users = _accounts(email, role)
            user = users[0] if len(users) == 1 else None
            rc = user.reset_codes.select_for_update().filter(used=False).first() if user else None
            if not rc or not rc.is_usable:
                error = bad
            elif not hmac.compare_digest(rc.code_hash, _hash(code.strip())):
                rc.attempts += 1
                rc.save(update_fields=["attempts"])
                left = PasswordResetCode.MAX_ATTEMPTS - rc.attempts
                error = (f"Mã xác nhận không đúng (còn {left} lần thử)." if left > 0
                         else "Nhập sai quá 5 lần, vui lòng yêu cầu mã mới.")
            else:
                rc.used = True
                rc.save(update_fields=["used"])
                user.set_password(new_password)
                user.save(update_fields=["password"])
        if error:
            raise ValidationError({"code": error})
