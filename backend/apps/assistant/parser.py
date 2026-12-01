"""Hiểu yêu cầu đặt phòng bằng tiếng Việt / tiếng Anh (không cần mô hình AI ngoài).

Trích các "ô" (slot): thành phố, ngày nhận/trả, số đêm, người lớn, trẻ em, thú cưng,
ngân sách mỗi đêm, loại chỗ ở, tiện ích, cách sắp xếp; và nhận diện câu hỏi thường gặp.
"""
import re
import unicodedata
from datetime import date, timedelta


def fold(text: str) -> str:
    """Bỏ dấu, chữ thường: 'Đà Lạt' -> 'da lat'."""
    t = unicodedata.normalize("NFD", text.lower().replace("đ", "d").replace("Đ", "d"))
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip()


CITY_ALIASES = {
    "Hà Nội": ["ha noi", "hanoi", "hn", "thu do"],
    "TP. Hồ Chí Minh": ["ho chi minh", "hcm", "tphcm", "tp hcm", "sai gon", "saigon", "sg"],
    "Đà Nẵng": ["da nang", "danang"],
    "Đà Lạt": ["da lat", "dalat"],
    "Nha Trang": ["nha trang", "nhatrang"],
    "Hội An": ["hoi an", "hoian"],
    "Phú Quốc": ["phu quoc", "phuquoc"],
    "Sa Pa": ["sa pa", "sapa"],
}

AMENITY_WORDS = {
    "Hồ bơi": ["ho boi", "be boi", "pool", "swimming"],
    "Wifi": ["wifi", "wi-fi", "internet"],
    "Bếp": ["bep", "nau an", "kitchen", "cook"],
    "Chỗ đỗ xe": ["do xe", "dau xe", "bai xe", "parking", "o to", "car park"],
    "Điều hòa": ["dieu hoa", "may lanh", "air con", "aircon", "air conditioning"],
    "Máy giặt": ["may giat", "washing", "washer", "laundry"],
    "Bữa sáng": ["bua sang", "an sang", "breakfast"],
    "Phòng gym": ["gym", "the hinh", "fitness"],
    "Bồn tắm": ["bon tam", "bathtub", "bath tub"],
    "Ban công": ["ban cong", "balcony"],
}

FAQ_WORDS = {
    "payment": ["thanh toan", "tra tien", "chuyen khoan", "vnpay", "vietqr", "qr", "tien mat", "payment", "pay ", "transfer", "cash"],
    "cancel": ["huy", "hoan tien", "refund", "cancel"],
    "checkin": ["gio nhan phong", "nhan phong luc", "check-in time", "check in time", "gio tra phong", "check-out time", "checkout time"],
    "howto": ["cach dat", "dat phong nhu the nao", "lam sao de dat", "huong dan dat", "how to book", "how do i book"],
    "password": ["quen mat khau", "doi mat khau", "forgot password", "reset password", "mat khau"],
    "host": ["dang phong", "lam chu nha", "cho thue phong cua toi", "become a host", "list my", "chu nha"],
    "contact": ["lien he", "ho tro", "hotline", "contact", "support", "email"],
}

GREETING = ["xin chao", "chao ban", "chao", "hello", "hi ", "hey", "alo"]
THANKS = ["cam on", "thanks", "thank you", "tks"]


def _money(num: str, unit: str) -> int:
    v = float(num.replace(",", ".")) if re.fullmatch(r"\d+([.,]\d{1,2})?", num) else float(num.replace(".", "").replace(",", ""))
    unit = (unit or "").strip()
    if unit in ("tr", "trieu", "m", "million", "millions", "cu"):
        v *= 1_000_000
    elif unit in ("k", "nghin", "ngan", "ng", "thousand"):
        v *= 1_000
    elif v < 10_000:          # "500" không đơn vị -> hiểu là nghìn đồng
        v *= 1_000
    return int(v)


def _date(d: int, m: int, y: int | None, today: date) -> date | None:
    try:
        out = date(y or today.year, m, d)
    except ValueError:
        return None
    if y is None and out < today:
        out = date(out.year + 1, m, d)
    return out


def parse(text: str, today: date | None = None) -> dict:
    today = today or date.today()
    raw = text or ""
    t = " " + fold(raw) + " "
    s: dict = {}

    # --- thành phố
    for city, keys in CITY_ALIASES.items():
        if any(re.search(rf"(?<![a-z]){re.escape(k)}(?![a-z])", t) for k in keys):
            s["city"] = city
            break

    # --- ngày: dd/mm(/yyyy) ... dd/mm
    dates = []
    for m in re.finditer(r"(?<!\d)(\d{1,2})[/\-.](\d{1,2})(?:[/\-.](\d{2,4}))?(?!\d)", t):
        y = int(m.group(3)) if m.group(3) else None
        if y and y < 100:
            y += 2000
        dv = _date(int(m.group(1)), int(m.group(2)), y, today)
        if dv:
            dates.append(dv)
    # "ngày 20 đến 23 tháng 12" / "20-23/12"
    m = re.search(r"(?<!\d)(\d{1,2})\s*(?:-|den|toi|to|~)\s*(\d{1,2})\s*(?:/|thang\s*)(\d{1,2})(?!\d)", t)
    if m and len(dates) < 2:
        a = _date(int(m.group(1)), int(m.group(3)), None, today)
        b = _date(int(m.group(2)), int(m.group(3)), None, today)
        if a and b:
            dates = [a, b]
    if any(k in t for k in ["ngay mai", "tomorrow"]):
        dates = dates or [today + timedelta(days=1)]
    if any(k in t for k in ["hom nay", "toi nay", "tonight", "today"]):
        dates = dates or [today]
    if any(k in t for k in ["cuoi tuan", "weekend"]):
        sat = today + timedelta(days=(5 - today.weekday()) % 7)
        if "tuan sau" in t or "next weekend" in t:
            sat += timedelta(days=7)
        dates = dates or [sat, sat + timedelta(days=2)]
    nights = None
    m = re.search(r"(\d{1,2})\s*(?:dem|night|nights|ngay \d+ dem)\b", t)
    if m:
        nights = int(m.group(1))
    else:
        m = re.search(r"(\d{1,2})\s*ngay\s*(\d{1,2})\s*dem", t)
        if m:
            nights = int(m.group(2))
    if dates:
        s["check_in"] = dates[0]
        if len(dates) > 1 and dates[1] > dates[0]:
            s["check_out"] = dates[1]
        elif nights:
            s["check_out"] = dates[0] + timedelta(days=nights)
        else:
            s["check_out"] = dates[0] + timedelta(days=1)
    elif nights:
        s["nights"] = nights

    # --- khách
    m = re.search(r"(\d{1,2})\s*(?:nguoi lon|adult|adults)", t)
    if m:
        s["adults"] = int(m.group(1))
    m = re.search(r"(\d{1,2})\s*(?:tre em|tre nho|be|chau|con|dua tre|child|children|kid|kids)\b", t)
    if m:
        s["children"] = int(m.group(1))
    elif re.search(r"\b(tre em|tre nho|em be|con nho|dua tre|children|kids|kid|baby)\b", t):
        s["children"] = s.get("children") or 1
    if "adults" not in s:
        m = re.search(r"(\d{1,2})\s*(?:nguoi|khach|people|persons|guests|guest|pax)\b", t)
        if m:
            s["adults"] = max(1, int(m.group(1)) - s.get("children", 0))
        elif re.search(r"\b(cap doi|hai vo chong|vo chong|couple|2 chung toi)\b", t):
            s["adults"] = 2
        elif re.search(r"\b(mot minh|1 minh|di mot minh|solo|alone)\b", t):
            s["adults"] = 1
    if (re.search(r"\b(thu cung|con cho|chu cho|cho meo|cun|con meo|meo|pet|pets|dog|dogs|cat|cats)\b", t)
            or re.search(r"\b(mang|dem|dan|kem|co|voi)( theo)? (cho|meo)\b", t)) and not re.search(r"\bkhong (mang|co) (thu cung|cho|meo)", t):
        s["pets"] = True

    # --- số phòng (không nhầm với “phòng ngủ” / “phòng tắm”)
    m = re.search(r"(\d{1,2})\s*(?:phong|can phong|rooms?)\b(?!\s*(?:ngu|tam|khach|bedroom))", t)
    if m and 1 <= int(m.group(1)) <= 10:
        s["rooms"] = int(m.group(1))

    # --- ngân sách mỗi đêm
    unit = r"(tr|trieu|k|nghin|ngan|million|m|cu|d|dong|vnd)?"
    m = re.search(rf"(?:duoi|toi da|khong qua|max|under|below|less than|up to|<=?|"
                  rf"(?:ngan sach|budget)(?:\s*(?:la|khoang|tam|toi|den|is|of))?|toi|den)"
                  rf"\s*(\d+(?:[.,]\d+)?)\s*{unit}\b(?!\s*[/\-.]\s*\d)", t)
    if m:
        s["max_price"] = _money(m.group(1), m.group(2) or "")
    m = re.search(rf"(?:tren|tu|it nhat|over|above|from|min)\s*(\d+(?:[.,]\d+)?)\s*{unit}\b(?!\s*(?:/|thang|-))", t)
    if m and not re.search(r"(tu|from)\s*\d{1,2}\s*[/\-.]", t):
        val = _money(m.group(1), m.group(2) or "")
        if val >= 100_000:
            s["min_price"] = val
    m = re.search(rf"(?:khoang|tam|around|about|~)\s*(\d+(?:[.,]\d+)?)\s*{unit}\b", t)
    if m and "max_price" not in s:
        v = _money(m.group(1), m.group(2) or "")
        if v >= 100_000:
            s["max_price"] = int(v * 1.25)
    if re.search(r"\b(re|gia re|re nhat|tiet kiem|binh dan|cheap|cheapest|budget|affordable)\b", t):
        s["ordering"] = "price_per_night"
    if any(k in t for k in ["sang trong", "cao cap", "luxury", "villa", "resort"]):
        s.setdefault("ordering", "-price_per_night")
    if any(k in t for k in ["danh gia cao", "tot nhat", "best", "top rated", "highly rated", "noi tieng"]):
        s["ordering"] = "-avg_rating"

    # --- loại chỗ ở
    if re.search(r"\b(nguyen can|ca can|toan bo|entire|whole|villa|can ho rieng)\b", t):
        s["room_type"] = "entire"
    elif re.search(r"\b(phong rieng|private room)\b", t):
        s["room_type"] = "private"
    elif re.search(r"\b(phong chung|giuong tap the|dorm|hostel|shared|backpacker)\b", t):
        s["room_type"] = "shared"

    # --- tiện ích
    am = [name for name, keys in AMENITY_WORDS.items() if any(k in t for k in keys)]
    if am:
        s["amenities"] = am

    # --- câu hỏi thường gặp / chào hỏi
    faq = [k for k, keys in FAQ_WORDS.items() if any(w in t for w in keys)]
    if faq:
        s["_faq"] = faq
    if any(t.strip().startswith(g.strip()) for g in GREETING) and len(t) < 30:
        s["_greet"] = True
    if any(w in t for w in THANKS):
        s["_thanks"] = True
    if re.search(r"\b(lam lai|bat dau lai|xoa|reset|start over|new search)\b", t):
        s["_reset"] = True
    return s
