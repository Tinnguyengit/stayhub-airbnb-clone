"""Trợ lý tư vấn đặt phòng.

Luôn hoạt động không cần dịch vụ ngoài: hiểu yêu cầu bằng `parser.parse`, tìm căn hộ thật
trong CSDL (đúng bộ lọc của trang tìm kiếm, kể cả phòng trống theo ngày), trả lời câu hỏi
thường gặp. Nếu cấu hình GEMINI_API_KEY, câu trả lời được Google Gemini viết lại tự nhiên
hơn – nhưng Gemini chỉ được dùng dữ liệu căn hộ do hệ thống tìm ra (không bịa phòng).
"""
import json
import logging
import urllib.request
from datetime import date
from urllib.parse import urlencode

from django.conf import settings
from django.db.models import Avg, Count

from apps.rooms.filters import RoomFilter
from apps.rooms.models import Amenity, Room
from apps.rooms.services import AvailabilityService

from .parser import parse

log = logging.getLogger(__name__)

SLOT_KEYS = ["city", "check_in", "check_out", "nights", "adults", "children", "pets", "rooms",
             "min_price", "max_price", "room_type", "amenities", "ordering"]

T = {
    "vi": {
        "greet": "Xin chào! Mình là trợ lý StayHub. Bạn muốn đi đâu, ngày nào và mấy người? Ví dụ: “Đà Lạt 20–22/12, 2 người lớn 1 bé, dưới 1 triệu”.",
        "thanks": "Rất vui được giúp bạn! Cần gì thêm cứ nhắn mình nhé.",
        "reset": "Đã xóa các tiêu chí cũ. Bạn muốn tìm chỗ ở như thế nào?",
        "found": "Mình tìm được {n} chỗ ở phù hợp{crit}. Đây là {k} gợi ý tốt nhất:",
        "none": "Chưa có chỗ ở nào khớp{crit}. Bạn thử nới ngân sách, đổi ngày hoặc bỏ bớt yêu cầu nhé.",
        "ask_city": "Bạn muốn đi thành phố nào? StayHub có chỗ ở tại {cities}.",
        "ask_dates": "Cho mình biết ngày nhận và trả phòng để kiểm tra phòng còn trống nhé.",
        "ask_guests": "Đi mấy người lớn, có trẻ em hay thú cưng không?",
        "fallback": "Mình chưa hiểu rõ yêu cầu. Bạn có thể nói điểm đến, ngày, số khách và ngân sách – ví dụ “Nha Trang cuối tuần này, 4 người, có hồ bơi”.",
        "room_intro": "Về “{title}” ({city}):",
        "room_cat": "• {name}: {price}/đêm, tối đa {g} khách",
        "room_policy": "Trẻ em dưới 17 tuổi: {kids}. Thú cưng: {pets}. Thanh toán: {pay}.",
        "yes": "được nhận", "no": "không nhận",
        "pay": {"vnpay": "VNPay", "bank": "chuyển khoản VietQR", "cash": "trả tại chỗ"},
        "crit": {"city": "tại {v}", "dates": "từ {a} đến {b}", "nights": "{v} đêm", "guests": "{v} khách", "rooms": "{v} phòng",
                 "kids": "có trẻ em", "pets": "cho thú cưng", "max": "dưới {v}/đêm", "min": "từ {v}/đêm",
                 "type": {"entire": "nguyên căn", "private": "phòng riêng", "shared": "phòng chung"},
                 "am": "có {v}"},
        "faq": {
            "payment": "Khách thanh toán theo phương án chủ nhà cho phép: chuyển khoản bằng mã VietQR (app ngân hàng tự điền số tiền, nội dung), VNPay, hoặc trả tại chỗ. Đơn chuyển khoản/VNPay được giữ 30 phút để bạn thanh toán.",
            "cancel": "Hủy trước ngày nhận phòng từ 3 ngày: hoàn 100%; 1–2 ngày: hoàn 50%; trong ngày nhận phòng: không hoàn. Đơn chưa thanh toán hủy miễn phí – vào “Chuyến đi của tôi” để hủy.",
            "checkin": "Nhận phòng từ 14:00, trả phòng trước 12:00. Chủ nhà sẽ xếp số phòng cụ thể và báo cho bạn trong mục thông báo.",
            "howto": "Cách đặt: chọn căn hộ → chọn loại phòng, ngày, số khách → chọn phương thức thanh toán → “Đặt phòng”. Còn phòng là giữ chỗ ngay, không cần chờ chủ nhà duyệt.",
            "password": "Quên mật khẩu? Ở trang Đăng nhập bấm “Quên mật khẩu?”, nhập email để nhận mã 6 số rồi đặt mật khẩu mới.",
            "host": "Muốn cho thuê? Đăng ký tài khoản vai trò Chủ nhà, đăng căn hộ kèm ảnh, loại phòng; quản trị viên duyệt xong là căn hộ hiển thị. Nhớ khai báo tài khoản ngân hàng ở mục “Nhận thanh toán”.",
            "contact": "Bạn có thể liên hệ hỗ trợ qua email hotro@stayhub.vn hoặc hotline 1900 0000.",
        },
        "sugg_start": ["Đà Lạt cuối tuần này, 2 người", "Phòng có hồ bơi ở Phú Quốc", "Chính sách hủy phòng?"],
        "sugg_more": ["Rẻ hơn", "Có hồ bơi", "Cho thú cưng", "Tìm lại từ đầu"],
        "see_all": "Xem tất cả kết quả",
    },
    "en": {
        "greet": "Hi! I'm the StayHub assistant. Where would you like to go, when, and how many guests? e.g. “Da Lat Dec 20–22, 2 adults 1 kid, under 1 million”.",
        "thanks": "Happy to help! Message me anytime if you need anything else.",
        "reset": "Cleared your previous criteria. What kind of stay are you looking for?",
        "found": "I found {n} matching stays{crit}. Here are the top {k}:",
        "none": "No stays match{crit} yet. Try a higher budget, other dates or fewer requirements.",
        "ask_city": "Which city would you like to visit? StayHub has stays in {cities}.",
        "ask_dates": "Tell me your check-in and check-out dates so I can check availability.",
        "ask_guests": "How many adults? Any children or pets?",
        "fallback": "I didn't quite get that. Tell me the destination, dates, guests and budget – e.g. “Nha Trang this weekend, 4 people, with a pool”.",
        "room_intro": "About “{title}” ({city}):",
        "room_cat": "• {name}: {price}/night, up to {g} guests",
        "room_policy": "Children under 17: {kids}. Pets: {pets}. Payment: {pay}.",
        "yes": "allowed", "no": "not allowed",
        "pay": {"vnpay": "VNPay", "bank": "VietQR bank transfer", "cash": "pay at property"},
        "crit": {"city": "in {v}", "dates": "from {a} to {b}", "nights": "{v} nights", "guests": "{v} guests", "rooms": "{v} rooms",
                 "kids": "with children", "pets": "pet-friendly", "max": "under {v}/night", "min": "from {v}/night",
                 "type": {"entire": "entire place", "private": "private room", "shared": "shared room"},
                 "am": "with {v}"},
        "faq": {
            "payment": "You pay with the methods the host allows: VietQR bank transfer (your banking app fills in amount and note), VNPay, or pay at the property. Online bookings are held for 30 minutes while you pay.",
            "cancel": "Cancel 3+ days before check-in: 100% refund; 1–2 days: 50%; on check-in day: no refund. Unpaid bookings can be cancelled for free in “My trips”.",
            "checkin": "Check-in from 14:00, check-out before 12:00. The host assigns your room number and notifies you.",
            "howto": "To book: open a stay → pick a room type, dates and guests → choose a payment method → “Book”. If a room is free it is held instantly – no host approval needed.",
            "password": "Forgot your password? On the Login page click “Forgot password?”, enter your email to get a 6-digit code, then set a new password.",
            "host": "Want to host? Register with the Host role, list your place with photos and room types; it goes live after admin approval. Add your bank account under “Payouts”.",
            "contact": "Contact support at hotro@stayhub.vn or hotline 1900 0000.",
        },
        "sugg_start": ["Da Lat this weekend, 2 people", "Stay with a pool in Phu Quoc", "Cancellation policy?"],
        "sugg_more": ["Cheaper", "With a pool", "Pet-friendly", "Start over"],
        "see_all": "See all results",
    },
}


AMENITY_EN = {"Hồ bơi": "pool", "Wifi": "Wi-Fi", "Bếp": "kitchen", "Chỗ đỗ xe": "parking", "Điều hòa": "air conditioning",
              "Máy giặt": "washer", "Bữa sáng": "breakfast", "Phòng gym": "gym", "Bồn tắm": "bathtub", "Ban công": "balcony",
              "TV": "TV", "Cho phép thú cưng": "pets allowed"}


def vnd(v) -> str:
    return f"{int(v):,}".replace(",", ".") + " ₫"


def _dump(slots: dict) -> dict:
    return {k: (v.isoformat() if isinstance(v, date) else v) for k, v in slots.items() if v not in (None, "", [])}


def _load(state) -> dict:
    out = {}
    if not isinstance(state, dict):
        return out
    for k in SLOT_KEYS:
        v = state.get(k)
        if v in (None, "", []):
            continue
        if k in ("check_in", "check_out"):
            try:
                v = date.fromisoformat(str(v))
            except ValueError:
                continue
        elif k in ("nights", "adults", "children", "rooms", "min_price", "max_price"):
            try:
                v = int(v)
            except (TypeError, ValueError):
                continue
        elif k == "pets":
            v = bool(v)
        elif k == "amenities":
            v = [str(x) for x in v][:5] if isinstance(v, list) else []
        else:
            v = str(v)[:40]
        out[k] = v
    return out


class AssistantService:
    @classmethod
    def reply(cls, message: str, lang: str = "vi", state=None, history=None, room_id=None, request=None):
        lang = lang if lang in T else "vi"
        L = T[lang]
        new = parse(message)
        slots = {} if new.get("_reset") else _load(state)
        has_new = any(k in new for k in SLOT_KEYS)
        # Gợi ý nhanh “Rẻ hơn / Cheaper”: giảm ngân sách hoặc sắp theo giá
        if message.strip().lower() in ("rẻ hơn", "cheaper"):
            slots["ordering"] = "price_per_night"
            if slots.get("max_price"):
                slots["max_price"] = int(slots["max_price"] * 0.75)
            has_new = True
        for k in SLOT_KEYS:
            if k in new:
                if k == "amenities":
                    slots[k] = sorted(set(slots.get(k, [])) | set(new[k]))
                else:
                    slots[k] = new[k]
        if "check_in" in new:
            slots.pop("nights", None)
        elif slots.get("check_in") and new.get("nights"):
            from datetime import timedelta
            slots["check_out"] = slots["check_in"] + timedelta(days=new["nights"])
            slots.pop("nights", None)

        parts, rooms, total, search_url = [], [], None, None
        if new.get("_reset"):
            parts.append(L["reset"])
        if new.get("_greet") and not has_new:
            parts.append(L["greet"])
        if new.get("_thanks") and not has_new:
            parts.append(L["thanks"])
        for f in new.get("_faq", []):
            parts.append(L["faq"][f])

        # Đang xem một căn hộ và hỏi về nó (không nêu thành phố khác)
        if room_id and "city" not in new and not new.get("_faq") and not new.get("_reset"):
            info = cls._room_info(room_id, slots, L)
            if info:
                parts.append(info)

        if has_new or (slots and not parts):
            rooms, total, search_url = cls._search(slots, request)
            crit = cls._criteria(slots, L)
            crit_txt = (" " + ", ".join(crit)) if crit else ""
            if rooms:
                parts.append(L["found"].format(n=total, crit=crit_txt, k=len(rooms)))
            else:
                parts.append(L["none"].format(crit=crit_txt))
            follow = []
            if not slots.get("city"):
                follow.append(L["ask_city"].format(cities=", ".join(cls._cities())))
            elif not slots.get("check_in"):
                follow.append(L["ask_dates"])
            elif not slots.get("adults"):
                follow.append(L["ask_guests"])
            parts.extend(follow[:1])

        if not parts:
            parts.append(L["fallback"])

        text = "\n\n".join(parts)
        engine = "rules"
        if getattr(settings, "GEMINI_API_KEY", ""):
            ai = cls._gemini(message, lang, slots, rooms, text, history)
            if ai:
                text, engine = ai, "gemini"
        return {
            "reply": text,
            "rooms": rooms,
            "total": total,
            "search_url": search_url,
            "state": _dump(slots),
            "suggestions": L["sugg_more"] if rooms else L["sugg_start"],
            "see_all": L["see_all"],
            "engine": engine,
        }

    # ------------------------------------------------------------------ tìm kiếm
    @staticmethod
    def _cities():
        return sorted(set(Room.objects.filter(status=Room.Status.APPROVED).values_list("city", flat=True)))

    @staticmethod
    def _query(slots: dict) -> dict:
        q = {}
        if slots.get("city"):
            q["location"] = slots["city"]
        if slots.get("check_in") and slots.get("check_out"):
            q["check_in"], q["check_out"] = slots["check_in"].isoformat(), slots["check_out"].isoformat()
        guests = (slots.get("adults") or 0) + (slots.get("children") or 0)
        if guests:
            q["guests"] = guests
        if slots.get("children"):
            q["children"] = slots["children"]
        if (slots.get("rooms") or 1) > 1:
            q["rooms"] = slots["rooms"]
        if slots.get("pets"):
            q["pets"] = "true"
        for k in ("min_price", "max_price", "room_type", "ordering"):
            if slots.get(k):
                q[k] = slots[k]
        if slots.get("amenities"):
            ids = list(Amenity.objects.filter(name__in=slots["amenities"]).values_list("id", flat=True))
            if ids:
                q["amenities"] = ",".join(map(str, ids))
        return q

    @classmethod
    def _search(cls, slots, request):
        q = cls._query(slots)
        base = Room.objects.filter(status=Room.Status.APPROVED).prefetch_related("images", "categories")
        fq = {k: v for k, v in q.items() if k != "ordering"}
        qs = RoomFilter(fq, queryset=base).qs.annotate(
            avg_rating=Avg("reviews__rating"), review_count=Count("reviews", distinct=True))
        order = q.get("ordering") or "-avg_rating"
        qs = qs.order_by(order if order != "-avg_rating" else "-avg_rating", "price_per_night")
        guests = (slots.get("adults") or 0) + (slots.get("children") or 0)
        need = max(slots.get("rooms") or 1, 1)
        per_room = -(-guests // need) if guests else 0
        # Chọn loại phòng rẻ nhất đủ sức chứa (và còn trống) cho từng căn; giá phải nằm trong ngân sách
        picked = []
        for r in qs[:60]:
            cats = [c for c in r.categories.all() if c.is_active and c.max_guests >= max(per_room, 1)]
            if slots.get("check_in") and slots.get("check_out"):
                cats = [c for c in cats if AvailabilityService.category_available(
                    c, slots["check_in"], slots["check_out"], need=need)]
            elif need > 1:
                cats = [c for c in cats if AvailabilityService.unit_count(c) >= need]
            if need > 1 and not cats:
                continue
            best = min(cats, key=lambda c: c.price_per_night) if cats else None
            price = best.price_per_night if best else r.price_per_night
            if slots.get("max_price") and price > slots["max_price"]:
                continue
            if slots.get("min_price") and price < slots["min_price"]:
                continue
            picked.append((r, best))
        if q.get("ordering") == "price_per_night":
            picked.sort(key=lambda x: x[1].price_per_night if x[1] else x[0].price_per_night)
        total = len(picked)
        rooms = []
        for r, best in picked[:3]:
            img = r.cover_image
            url = img.image.url if img else None
            if url and request:
                url = request.build_absolute_uri(url)
            params = {k: q[k] for k in ("check_in", "check_out") if k in q}
            if guests:
                params["guests"] = guests
            if slots.get("children"):
                params["children"] = slots["children"]
            if slots.get("pets"):
                params["pets"] = "true"
            if need > 1:
                params["rooms"] = need
            rooms.append({
                "id": r.id, "title": r.title, "city": r.city, "image": url,
                "price": int(best.price_per_night if best else r.price_per_night),
                "category": best.name if best else None,
                "rating": round(r.avg_rating, 2) if r.avg_rating else None,
                "reviews": r.review_count,
                "allow_pets": r.allow_pets, "allow_children": r.allow_children,
                "payment_methods": r.payment_methods,
                "url": f"/rooms/{r.id}" + (("?" + urlencode(params)) if params else ""),
            })
        search_url = "/?" + urlencode({k: v for k, v in q.items()}) if q else "/"
        return rooms, total, search_url

    @staticmethod
    def _criteria(slots, L):
        c, out = L["crit"], []
        if slots.get("city"):
            out.append(c["city"].format(v=slots["city"]))
        if slots.get("check_in") and slots.get("check_out"):
            out.append(c["dates"].format(a=slots["check_in"].strftime("%d/%m"), b=slots["check_out"].strftime("%d/%m")))
        elif slots.get("nights"):
            out.append(c["nights"].format(v=slots["nights"]))
        g = (slots.get("adults") or 0) + (slots.get("children") or 0)
        if g:
            out.append(c["guests"].format(v=g))
        if (slots.get("rooms") or 1) > 1:
            out.append(c["rooms"].format(v=slots["rooms"]))
        if slots.get("children"):
            out.append(c["kids"])
        if slots.get("pets"):
            out.append(c["pets"])
        if slots.get("room_type"):
            out.append(c["type"][slots["room_type"]])
        if slots.get("max_price"):
            out.append(c["max"].format(v=vnd(slots["max_price"])))
        if slots.get("min_price"):
            out.append(c["min"].format(v=vnd(slots["min_price"])))
        if slots.get("amenities"):
            names = [AMENITY_EN.get(a, a) if L is T["en"] else a for a in slots["amenities"]]
            out.append(c["am"].format(v=", ".join(names).lower()))
        return out

    @staticmethod
    def _room_info(room_id, slots, L):
        r = Room.objects.filter(pk=room_id, status=Room.Status.APPROVED).prefetch_related("categories").first()
        if not r:
            return None
        lines = [L["room_intro"].format(title=r.title, city=r.city)]
        for c in r.categories.all():
            if c.is_active:
                lines.append(L["room_cat"].format(name=c.name, price=vnd(c.price_per_night), g=c.max_guests))
        pay = ", ".join(L["pay"][m] for m in r.payment_methods) or "—"
        lines.append(L["room_policy"].format(kids=L["yes"] if r.allow_children else L["no"],
                                             pets=L["yes"] if r.allow_pets else L["no"], pay=pay))
        return "\n".join(lines)

    # ------------------------------------------------------------------ Gemini
    @staticmethod
    def _gemini(message, lang, slots, rooms, draft, history):
        key = settings.GEMINI_API_KEY
        model = getattr(settings, "GEMINI_MODEL", "gemini-2.5-flash")
        system = (
            "You are the friendly booking assistant of StayHub, a Vietnamese homestay/apartment rental website. "
            f"Always answer in {'Vietnamese' if lang == 'vi' else 'English'}, concisely (max ~90 words), plain text, no markdown tables. "
            "Only recommend stays from the JSON list ROOMS provided by the system; never invent stays, prices or policies. "
            "The website already shows the room cards below your message, so summarise why they fit and ask at most one follow-up question "
            "(destination, dates, guests or budget) if something important is missing. "
            "If the user asks something unrelated to travel or StayHub, politely steer back. "
            "Facts: payment by VietQR bank transfer, VNPay or pay at property (host decides); online bookings held 30 minutes; "
            "cancellation 3+ days before check-in 100% refund, 1-2 days 50%, same day none; check-in 14:00, check-out 12:00."
        )
        ctx = json.dumps({"criteria": _dump(slots), "rooms": [
            {k: r[k] for k in ("title", "city", "price", "category", "rating", "allow_pets", "allow_children", "payment_methods")}
            for r in rooms], "system_draft_answer": draft}, ensure_ascii=False)
        contents = []
        for h in (history or [])[-6:]:
            if isinstance(h, dict) and h.get("text"):
                contents.append({"role": "user" if h.get("role") == "user" else "model",
                                 "parts": [{"text": str(h["text"])[:500]}]})
        contents.append({"role": "user", "parts": [{"text": f"{message}\n\nROOMS/CONTEXT: {ctx}"}]})
        body = json.dumps({"systemInstruction": {"parts": [{"text": system}]}, "contents": contents,
                           "generationConfig": {"temperature": 0.5, "maxOutputTokens": 400}}).encode()
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            data=body, headers={"Content-Type": "application/json", "x-goog-api-key": key}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read())
            text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"]).strip()
            return text or None
        except Exception:  # noqa: BLE001 – lỗi mạng / hết hạn mức -> dùng câu trả lời theo luật
            log.warning("Gemini không phản hồi, dùng câu trả lời theo luật", exc_info=True)
            return None
