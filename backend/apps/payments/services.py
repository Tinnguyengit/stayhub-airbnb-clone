import json
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.bookings.models import Booking
from apps.common.exceptions import DomainError

from apps.notifications.services import NotificationService

from .gateways import gateway_for, get_gateway
from .models import Payment
from .vietqr import BANK_BY_BIN, build_payload


class PaymentService:

    @staticmethod
    def create_payment_url(booking, user, client_ip, bank_code=""):
        if booking.guest_id != user.id:
            raise DomainError("Bạn không có quyền thanh toán đơn này.", "forbidden", 403)
        PaymentService._require_payable(booking, Booking.PaymentMethod.VNPAY)
        gateway = get_gateway(booking.room.host)
        txn_ref = f"{booking.id}{timezone.now().strftime('%y%m%d%H%M%S%f')[:16]}"
        payment = Payment.objects.create(booking=booking, user=user, amount=booking.total_price,
                                         method=gateway.method, txn_ref=txn_ref)
        return payment, gateway.build_payment_url(payment, client_ip, bank_code)

    @staticmethod
    @transaction.atomic
    def process_result(params: dict):
        """
        Xử lý dữ liệu VNPay trả về (dùng chung cho IPN và Return URL, idempotent).
        Trả về (RspCode, Message, payment) theo đặc tả IPN của VNPay.
        """
        txn_ref = params.get("vnp_TxnRef", "")
        payment = Payment.objects.select_for_update().filter(txn_ref=txn_ref).first()
        if payment is None:
            return "01", "Order not found", None
        if not gateway_for(payment.method, payment.booking.room.host).verify_signature(params):
            return "97", "Invalid signature", payment
        try:
            amount = Decimal(params.get("vnp_Amount", "0")) / 100
        except Exception:
            amount = Decimal("-1")
        if amount != payment.amount:
            return "04", "Invalid amount", payment
        if payment.status != Payment.Status.PENDING:
            return "02", "Order already confirmed", payment

        success = (params.get("vnp_ResponseCode") == "00"
                   and params.get("vnp_TransactionStatus", "00") == "00")
        payment.response_code = params.get("vnp_ResponseCode", "")
        payment.transaction_no = params.get("vnp_TransactionNo", "")
        payment.bank_code = params.get("vnp_BankCode", "")
        payment.raw_response = json.dumps(params, ensure_ascii=False)
        if success:
            payment.status, payment.paid_at = Payment.Status.SUCCESS, timezone.now()
            booking = payment.booking
            if booking.status == Booking.Status.CONFIRMED:
                booking.mark_paid()
                NotificationService.payment_done(booking)
        else:
            payment.status = Payment.Status.FAILED
        payment.save()
        return "00", "Confirm Success", payment

    @staticmethod
    def _require_payable(booking, method):
        if booking.status != Booking.Status.CONFIRMED:
            raise DomainError("Đơn không ở trạng thái chờ thanh toán (có thể đã thanh toán, "
                              "đã hủy hoặc hết thời gian giữ chỗ).")
        if booking.payment_method != method:
            raise DomainError(f"Đơn này chọn phương thức “{booking.get_payment_method_display()}”.")
        if method == Booking.PaymentMethod.VNPAY and method not in settings.ENABLED_PAYMENT_METHODS:
            raise DomainError("Thanh toán VNPay đang tạm ngưng – vui lòng hủy đơn và đặt lại bằng chuyển khoản.",
                              "method_disabled")

    @staticmethod
    def bank_transfer_info(booking, user):
        """Thông tin chuyển khoản + chuỗi VietQR (có sẵn số tiền, nội dung) cho đơn."""
        if booking.guest_id != user.id:
            raise DomainError("Bạn không có quyền xem đơn này.", "forbidden", 403)
        PaymentService._require_payable(booking, Booking.PaymentMethod.BANK)
        payout = getattr(booking.room.host, "payout", None)
        if not payout or not payout.has_bank_account:
            raise DomainError("Chủ nhà chưa khai báo tài khoản ngân hàng.")
        content = f"STAYHUB DP{booking.id}"
        amount = int(booking.total_price)
        return {
            "booking_id": booking.id, "amount": amount, "content": content,
            "bank_bin": payout.bank_bin,
            "bank_name": payout.bank_name or BANK_BY_BIN.get(payout.bank_bin, {}).get("name", ""),
            "account_no": payout.account_no, "account_name": payout.account_name,
            "qr_payload": build_payload(payout.bank_bin, payout.account_no, amount, content),
            "hold_expires_at": booking.hold_expires_at,
        }

    @staticmethod
    @transaction.atomic
    def complete_bank_transfer(booking, user):
        """
        Khách bấm “Hoàn thành thanh toán” sau khi quét VietQR. Ở phạm vi đề tài, hệ thống ghi nhận
        theo xác nhận của khách (không đối soát sao kê ngân hàng) và thông báo cho chủ nhà kiểm tra.
        """
        booking = Booking.objects.select_for_update().get(pk=booking.pk)
        if booking.guest_id != user.id:
            raise DomainError("Bạn không có quyền thanh toán đơn này.", "forbidden", 403)
        PaymentService._require_payable(booking, Booking.PaymentMethod.BANK)
        now = timezone.now()
        payment = Payment.objects.create(
            booking=booking, user=user, amount=booking.total_price, method=Payment.Method.BANK,
            txn_ref=f"QR{booking.id}{now.strftime('%y%m%d%H%M%S%f')[:16]}",
            status=Payment.Status.SUCCESS, paid_at=now, transaction_no=f"STAYHUB DP{booking.id}")
        booking.mark_paid()
        NotificationService.payment_done(booking, by_guest_claim=True)
        return payment

    @staticmethod
    @transaction.atomic
    def collect_cash(booking, host):
        """Chủ nhà xác nhận đã thu tiền khi khách đến (phương án thanh toán tại chỗ)."""
        booking = Booking.objects.select_for_update().get(pk=booking.pk)
        PaymentService._require_payable(booking, Booking.PaymentMethod.CASH)
        now = timezone.now()
        payment = Payment.objects.create(
            booking=booking, user=booking.guest, amount=booking.total_price,
            method=Payment.Method.CASH, txn_ref=f"CS{booking.id}{now.strftime('%y%m%d%H%M%S%f')[:16]}",
            status=Payment.Status.SUCCESS, paid_at=now)
        booking.mark_paid()
        return payment

    @staticmethod
    def refund(booking, percent):
        """Hoàn tiền theo chính sách hủy (mô phỏng – VNPay refund API cần đăng ký riêng)."""
        payment = booking.payments.filter(status=Payment.Status.SUCCESS).first()
        if not payment:
            return Decimal(0)
        payment.refund_amount = (payment.amount * percent / 100).quantize(Decimal("1"))
        payment.status = Payment.Status.REFUNDED
        payment.refunded_at = timezone.now()
        payment.save(update_fields=["refund_amount", "status", "refunded_at", "updated_at"])
        return payment.refund_amount
