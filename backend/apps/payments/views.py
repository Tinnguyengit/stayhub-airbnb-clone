from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import permissions, serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.bookings.models import Booking
from apps.common.permissions import IsHost

from .services import PaymentService

VNPAY_MESSAGES = {
    "00": "Giao dịch thành công",
    "07": "Trừ tiền thành công nhưng giao dịch bị nghi ngờ",
    "09": "Thẻ/Tài khoản chưa đăng ký InternetBanking",
    "10": "Xác thực thông tin thẻ/tài khoản không đúng quá 3 lần",
    "11": "Đã hết hạn chờ thanh toán",
    "12": "Thẻ/Tài khoản bị khóa",
    "13": "Nhập sai mật khẩu OTP",
    "24": "Khách hàng hủy giao dịch",
    "51": "Tài khoản không đủ số dư",
    "65": "Vượt quá hạn mức giao dịch trong ngày",
    "75": "Ngân hàng thanh toán đang bảo trì",
    "79": "Nhập sai mật khẩu thanh toán quá số lần quy định",
    "99": "Lỗi không xác định",
}


def client_ip(request):
    fwd = request.META.get("HTTP_X_FORWARDED_FOR")
    return fwd.split(",")[0].strip() if fwd else request.META.get("REMOTE_ADDR", "127.0.0.1")


class CreateVNPayPaymentView(APIView):
    """POST /api/payments/vnpay/create/ {booking_id, bank_code?} → {payment_url}"""

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=inline_serializer("CreatePayment", {
        "booking_id": serializers.IntegerField(),
        "bank_code": serializers.CharField(required=False)}), responses=OpenApiTypes.OBJECT)
    def post(self, request):
        booking = get_object_or_404(Booking, pk=request.data.get("booking_id"))
        payment, url = PaymentService.create_payment_url(
            booking, request.user, client_ip(request), request.data.get("bank_code", ""))
        return Response({"payment_url": url, "txn_ref": payment.txn_ref,
                         "method": payment.method})


class VNPayReturnView(APIView):
    """
    GET /api/payments/vnpay/return/?vnp_...  – Frontend gọi lại sau khi VNPay
    redirect về, để xác minh chữ ký và hiển thị kết quả.
    """

    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        params = request.query_params.dict()
        code, message, payment = PaymentService.process_result(params)
        resp_code = params.get("vnp_ResponseCode", "99")
        ok = code in ("00", "02") and payment is not None and payment.status == "success"
        return Response({
            "success": ok,
            "rsp_code": code,
            "response_code": resp_code,
            "message": VNPAY_MESSAGES.get(resp_code, message) if code in ("00", "02") else message,
            "booking_id": payment.booking_id if payment else None,
            "amount": int(payment.amount) if payment else None,
            "transaction_no": params.get("vnp_TransactionNo"),
            "bank_code": params.get("vnp_BankCode"),
        })


class VNPayIPNView(APIView):
    """GET /api/payments/vnpay/ipn/ – VNPay server gọi (server-to-server)."""

    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        code, message, _ = PaymentService.process_result(request.query_params.dict())
        return Response({"RspCode": code, "Message": message})


# ---------------- Chuyển khoản VietQR ----------------
class PaymentMethodsView(APIView):
    """GET /api/payments/methods/ – các phương thức thanh toán đang mở trên toàn hệ thống."""

    permission_classes = [permissions.AllowAny]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        from django.conf import settings
        return Response({"enabled": settings.ENABLED_PAYMENT_METHODS})


class BankListView(APIView):
    """GET /api/payments/banks/ – danh sách ngân hàng (mã BIN) để chủ nhà chọn."""

    permission_classes = [permissions.AllowAny]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        from .vietqr import BANKS
        return Response(BANKS)


class BankQRView(APIView):
    """GET /api/payments/bank/qr/?booking_id= – thông tin chuyển khoản + chuỗi VietQR."""

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        booking = get_object_or_404(Booking.objects.select_related("room__host__payout"),
                                    pk=request.query_params.get("booking_id"))
        return Response(PaymentService.bank_transfer_info(booking, request.user))


class BankCompleteView(APIView):
    """POST /api/payments/bank/complete/ {booking_id} – khách xác nhận đã chuyển khoản."""

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=inline_serializer("BankComplete", {"booking_id": serializers.IntegerField()}),
                   responses=OpenApiTypes.OBJECT)
    def post(self, request):
        booking = get_object_or_404(Booking, pk=request.data.get("booking_id"))
        payment = PaymentService.complete_bank_transfer(booking, request.user)
        return Response({"success": True, "booking_id": booking.id, "amount": int(payment.amount),
                         "message": "Đặt phòng hoàn tất! Chủ nhà đã nhận được thông báo thanh toán."})


# ---------------- Thông tin nhận tiền của chủ nhà ----------------
class HostPayoutSerializer(serializers.Serializer):
    bank_bin = serializers.CharField(required=False, allow_blank=True, max_length=10)
    bank_name = serializers.CharField(required=False, allow_blank=True, max_length=100)
    account_no = serializers.RegexField(r"^[0-9]{4,30}$", required=False, allow_blank=True,
                                        error_messages={"invalid": "Số tài khoản chỉ gồm chữ số."})
    account_name = serializers.CharField(required=False, allow_blank=True, max_length=100)
    vnpay_tmn_code = serializers.CharField(required=False, allow_blank=True, max_length=20)
    vnpay_hash_secret = serializers.CharField(required=False, allow_blank=True, max_length=100,
                                              write_only=True)

    def validate_bank_bin(self, v):
        from .vietqr import BANK_BY_BIN
        if v and v not in BANK_BY_BIN:
            raise serializers.ValidationError("Ngân hàng không hợp lệ.")
        return v

    def validate_account_name(self, v):
        from .vietqr import ascii_upper
        return ascii_upper(v)


def payout_data(p):
    return {"bank_bin": p.bank_bin, "bank_name": p.bank_name, "account_no": p.account_no,
            "account_name": p.account_name, "vnpay_tmn_code": p.vnpay_tmn_code,
            "vnpay_configured": p.has_vnpay, "bank_configured": p.has_bank_account}


class HostPayoutView(APIView):
    """GET/PUT /api/host/payout/ – chủ nhà khai báo tài khoản ngân hàng và VNPay riêng."""

    permission_classes = [IsHost]

    def _obj(self, user):
        from apps.accounts.models import HostPayout
        return HostPayout.objects.get_or_create(user=user)[0]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        return Response(payout_data(self._obj(request.user)))

    @extend_schema(request=HostPayoutSerializer, responses=OpenApiTypes.OBJECT)
    def put(self, request):
        s = HostPayoutSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        p = self._obj(request.user)
        data = dict(s.validated_data)
        if "vnpay_hash_secret" in data and data["vnpay_hash_secret"] == "" \
                and data.get("vnpay_tmn_code"):
            data.pop("vnpay_hash_secret")       # để trống = giữ secret cũ
        if data.get("bank_bin") and not data.get("bank_name"):
            from .vietqr import BANK_BY_BIN
            data["bank_name"] = BANK_BY_BIN[data["bank_bin"]]["name"]
        for k, v in data.items():
            setattr(p, k, v)
        if not p.vnpay_tmn_code:
            p.vnpay_hash_secret = ""
        p.save()
        return Response(payout_data(p))
