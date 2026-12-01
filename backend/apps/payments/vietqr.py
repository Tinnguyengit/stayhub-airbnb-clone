"""
Sinh chuỗi mã QR chuyển khoản theo chuẩn VietQR (NAPAS, dựa trên EMVCo Merchant-Presented QR).
App ngân hàng quét mã sẽ tự điền: ngân hàng nhận, số tài khoản, số tiền và nội dung chuyển khoản.
Chuỗi được sinh hoàn toàn tại máy chủ, không gọi dịch vụ bên ngoài.
"""
import unicodedata

# Mã BIN (Bank Identification Number) của một số ngân hàng phổ biến tại Việt Nam
BANKS = [
    {"bin": "970436", "code": "VCB", "name": "Vietcombank"},
    {"bin": "970415", "code": "ICB", "name": "VietinBank"},
    {"bin": "970418", "code": "BIDV", "name": "BIDV"},
    {"bin": "970405", "code": "VBA", "name": "Agribank"},
    {"bin": "970407", "code": "TCB", "name": "Techcombank"},
    {"bin": "970422", "code": "MB", "name": "MB Bank"},
    {"bin": "970416", "code": "ACB", "name": "ACB"},
    {"bin": "970432", "code": "VPB", "name": "VPBank"},
    {"bin": "970423", "code": "TPB", "name": "TPBank"},
    {"bin": "970403", "code": "STB", "name": "Sacombank"},
    {"bin": "970441", "code": "VIB", "name": "VIB"},
    {"bin": "970437", "code": "HDB", "name": "HDBank"},
    {"bin": "970443", "code": "SHB", "name": "SHB"},
    {"bin": "970448", "code": "OCB", "name": "OCB"},
    {"bin": "970426", "code": "MSB", "name": "MSB"},
    {"bin": "970440", "code": "SEAB", "name": "SeABank"},
    {"bin": "970431", "code": "EIB", "name": "Eximbank"},
    {"bin": "970449", "code": "LPB", "name": "LPBank"},
    {"bin": "970428", "code": "NAB", "name": "Nam A Bank"},
    {"bin": "970454", "code": "VCCB", "name": "Bản Việt (BVBank)"},
    {"bin": "970412", "code": "PVCB", "name": "PVcomBank"},
    {"bin": "970427", "code": "VAB", "name": "VietABank"},
    {"bin": "970429", "code": "SCB", "name": "SCB"},
    {"bin": "963388", "code": "TIMO", "name": "Timo"},
    {"bin": "546034", "code": "CAKE", "name": "CAKE by VPBank"},
]
BANK_BY_BIN = {b["bin"]: b for b in BANKS}


def ascii_upper(text: str) -> str:
    """Bỏ dấu tiếng Việt, viết hoa – app ngân hàng hiển thị ổn định nhất với ASCII."""
    text = text.replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return "".join(c for c in text.upper() if c.isalnum() or c == " ").strip()


def _tlv(tag: str, value: str) -> str:
    return f"{tag}{len(value):02d}{value}"


def crc16_ccitt(data: str) -> str:
    """CRC-16/CCITT-FALSE (đa thức 0x1021, giá trị đầu 0xFFFF) theo EMVCo."""
    crc = 0xFFFF
    for byte in data.encode("utf-8"):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return f"{crc:04X}"


def build_payload(bank_bin: str, account_no: str, amount: int | None = None, content: str = "") -> str:
    """Chuỗi VietQR động (có số tiền) chuyển khoản nhanh 24/7 tới tài khoản."""
    beneficiary = _tlv("00", bank_bin) + _tlv("01", account_no)
    merchant = _tlv("00", "A000000727") + _tlv("01", beneficiary) + _tlv("02", "QRIBFTTA")
    parts = [
        _tlv("00", "01"),                      # Payload format indicator
        _tlv("01", "12" if amount else "11"),  # 12 = QR động (dùng 1 lần), 11 = tĩnh
        _tlv("38", merchant),                  # Thông tin tài khoản thụ hưởng NAPAS
        _tlv("53", "704"),                     # Mã tiền tệ VND
    ]
    if amount:
        parts.append(_tlv("54", str(int(amount))))
    parts.append(_tlv("58", "VN"))
    if content:
        parts.append(_tlv("62", _tlv("08", ascii_upper(content)[:50])))
    data = "".join(parts) + "6304"
    return data + crc16_ccitt(data)


def parse_payload(payload: str) -> dict:
    """Giải mã chuỗi VietQR (dùng để kiểm thử)."""
    def read(s):
        out, i = {}, 0
        while i < len(s):
            tag, ln = s[i:i + 2], int(s[i + 2:i + 4])
            out[tag] = s[i + 4:i + 4 + ln]
            i += 4 + ln
        return out
    top = read(payload)
    merchant = read(top["38"])
    benef = read(merchant["01"])
    return {"bin": benef["00"], "account_no": benef["01"], "amount": int(top.get("54", 0) or 0),
            "content": read(top["62"]).get("08", "") if "62" in top else "",
            "crc_ok": crc16_ccitt(payload[:-4]) == payload[-4:]}
