"""
Cổng thanh toán – áp dụng tính đa hình (Polymorphism) và Strategy pattern:
PaymentGateway là lớp trừu tượng; VNPayGateway và MockGateway là các
cài đặt cụ thể. PaymentService chỉ làm việc với interface PaymentGateway.
"""
import hashlib
import hmac
import urllib.parse
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings

VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")


class PaymentGateway(ABC):
    method: str

    @abstractmethod
    def build_payment_url(self, payment, client_ip, bank_code=""):
        """Tạo URL chuyển hướng người dùng sang trang thanh toán."""

    @abstractmethod
    def verify_signature(self, params: dict) -> bool:
        """Kiểm tra chữ ký dữ liệu cổng thanh toán trả về."""


class VNPayGateway(PaymentGateway):
    """Tích hợp VNPay phiên bản 2.1.0 (chữ ký HMAC-SHA512)."""

    method = "vnpay"

    def __init__(self, config=None):
        cfg = config or settings.VNPAY
        self.tmn_code = cfg["TMN_CODE"]
        self.hash_secret = cfg["HASH_SECRET"]
        self.payment_url = cfg["PAYMENT_URL"]
        self.return_url = cfg["RETURN_URL"]
        self.version = cfg.get("VERSION", "2.1.0")

    # ---- tiện ích ký ----
    @staticmethod
    def _query_string(params: dict, skip_empty=True) -> str:
        # Theo code mẫu VNPay: sắp xếp key, giá trị encode bằng quote_plus
        items = sorted((k, v) for k, v in params.items()
                       if not (skip_empty and v in (None, "")))
        return "&".join(f"{k}={urllib.parse.quote_plus(str(v))}" for k, v in items)

    def _sign(self, data: str) -> str:
        return hmac.new(self.hash_secret.encode(), data.encode(), hashlib.sha512).hexdigest()

    def _base_params(self, payment, client_ip, bank_code=""):
        now = datetime.now(VN_TZ)
        return {
            "vnp_Version": self.version,
            "vnp_Command": "pay",
            "vnp_TmnCode": self.tmn_code,
            "vnp_Amount": int(payment.amount) * 100,  # VNPay yêu cầu nhân 100
            "vnp_CurrCode": "VND",
            "vnp_TxnRef": payment.txn_ref,
            "vnp_OrderInfo": f"Thanh toan dat phong {payment.booking_id}",
            "vnp_OrderType": "other",
            "vnp_Locale": "vn",
            "vnp_ReturnUrl": self.return_url,
            "vnp_IpAddr": client_ip or "127.0.0.1",
            "vnp_CreateDate": now.strftime("%Y%m%d%H%M%S"),
            "vnp_ExpireDate": (now + timedelta(minutes=15)).strftime("%Y%m%d%H%M%S"),
            "vnp_BankCode": bank_code,
        }

    def build_payment_url(self, payment, client_ip, bank_code=""):
        query = self._query_string(self._base_params(payment, client_ip, bank_code))
        return f"{self.payment_url}?{query}&vnp_SecureHash={self._sign(query)}"

    def verify_signature(self, params: dict) -> bool:
        params = dict(params)
        received = params.pop("vnp_SecureHash", "")
        params.pop("vnp_SecureHashType", None)
        data = {k: v for k, v in params.items() if k.startswith("vnp_")}
        expected = self._sign(self._query_string(data, skip_empty=False))
        return hmac.compare_digest(expected.lower(), str(received).lower())


class MockGateway(VNPayGateway):
    """
    Cổng giả lập dùng khi CHƯA cấu hình VNPAY_TMN_CODE / VNPAY_HASH_SECRET.
    Bỏ qua trang VNPay, sinh luôn kết quả 'thành công' có chữ ký hợp lệ rồi
    chuyển thẳng về trang return của frontend – giúp demo không cần mạng.
    """

    method = "mock"

    def __init__(self):
        super().__init__({**settings.VNPAY, "TMN_CODE": "MOCK",
                          "HASH_SECRET": "mock-secret-key"})

    def build_payment_url(self, payment, client_ip, bank_code=""):
        now = datetime.now(VN_TZ)
        result = {
            "vnp_Amount": int(payment.amount) * 100,
            "vnp_BankCode": bank_code or "NCB",
            "vnp_OrderInfo": f"Thanh toan dat phong {payment.booking_id}",
            "vnp_PayDate": now.strftime("%Y%m%d%H%M%S"),
            "vnp_ResponseCode": "00",
            "vnp_TmnCode": self.tmn_code,
            "vnp_TransactionNo": now.strftime("%H%M%S%f")[:8],
            "vnp_TransactionStatus": "00",
            "vnp_TxnRef": payment.txn_ref,
        }
        query = self._query_string(result)
        return f"{self.return_url}?{query}&vnp_SecureHash={self._sign(query)}"


def _host_config(host):
    payout = getattr(host, "payout", None) if host else None
    if payout and payout.has_vnpay:
        return {**settings.VNPAY, "TMN_CODE": payout.vnpay_tmn_code,
                "HASH_SECRET": payout.vnpay_hash_secret}
    return None


def get_gateway(host=None) -> PaymentGateway:
    """
    Factory: ưu tiên VNPay riêng của chủ nhà (nếu chủ nhà đã khai báo TMN code / hash secret),
    sau đó đến VNPay cấu hình chung của hệ thống, cuối cùng là cổng mô phỏng.
    """
    cfg = _host_config(host)
    if cfg:
        return VNPayGateway(cfg)
    if settings.VNPAY.get("TMN_CODE") and settings.VNPAY.get("HASH_SECRET"):
        return VNPayGateway()
    return MockGateway()


def gateway_for(method: str, host=None) -> PaymentGateway:
    """Cổng dùng để xác minh kết quả của một giao dịch đã tạo."""
    if method == "mock":
        return MockGateway()
    cfg = _host_config(host)
    return VNPayGateway(cfg) if cfg else VNPayGateway()
