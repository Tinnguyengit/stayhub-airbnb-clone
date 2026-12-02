"""
Tầng dịch vụ (Service layer) cho nghiệp vụ phòng:
- AvailabilityService: kiểm tra phòng trống theo LOẠI PHÒNG (số phòng cụ thể còn trống),
  chống trùng lịch, kiểm tra xếp phòng cụ thể.
- PricingService: tính tiền theo số đêm và giá của loại phòng.
"""
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.apps import apps
from django.conf import settings
from django.db.models import Count, F, IntegerField, OuterRef, Q, Subquery, Sum, Value
from django.db.models.functions import Coalesce

from apps.common.exceptions import DomainError


def _model(app, name):
    return apps.get_model(app, name)


class AvailabilityService:
    """Hai khoảng [a1, a2) và [b1, b2) giao nhau khi a1 < b2 và b1 < a2."""

    @staticmethod
    def _booking_model():
        return _model("bookings", "Booking")

    @classmethod
    def _overlap(cls, check_in, check_out, exclude_id=None, **filters):
        Booking = cls._booking_model()
        qs = Booking.objects.filter(status__in=Booking.BLOCKING_STATUSES,
                                    check_in__lt=check_out, check_out__gt=check_in, **filters)
        return qs.exclude(pk=exclude_id) if exclude_id else qs

    @classmethod
    def overlapping_bookings(cls, room, check_in, check_out, exclude_id=None):
        return cls._overlap(check_in, check_out, exclude_id, room=room)

    @staticmethod
    def overlapping_blocks(room, check_in, check_out):
        # BlockedDate dùng khoảng đóng [start, end] → đêm cuối là end
        return room.blocked_dates.filter(start_date__lt=check_out, end_date__gte=check_in)

    # ---------- theo loại phòng ----------
    @staticmethod
    def unit_count(category):
        return category.units.filter(is_active=True).count()

    @classmethod
    def free_count(cls, category, check_in, check_out, exclude_id=None):
        """Số phòng cụ thể còn trống của loại phòng trong khoảng ngày."""
        if cls.overlapping_blocks(category.room, check_in, check_out).exists():
            return 0
        # mỗi đơn chiếm `rooms_count` phòng của loại phòng
        busy = cls._overlap(check_in, check_out, exclude_id, category=category) \
            .aggregate(n=Sum("rooms_count"))["n"] or 0
        return max(cls.unit_count(category) - busy, 0)

    @classmethod
    def category_available(cls, category, check_in, check_out, exclude_id=None, need=1):
        return category.is_active and cls.free_count(category, check_in, check_out, exclude_id) >= max(need, 1)

    @classmethod
    def is_available(cls, room, check_in, check_out, exclude_id=None):
        """Căn hộ còn ít nhất một phòng trống (ở bất kỳ loại phòng nào)."""
        cats = list(room.categories.filter(is_active=True))
        if not cats:   # căn hộ chưa khai báo loại phòng → coi cả căn là 1 phòng
            return not (cls.overlapping_bookings(room, check_in, check_out, exclude_id).exists()
                        or cls.overlapping_blocks(room, check_in, check_out).exists())
        return any(cls.category_available(c, check_in, check_out, exclude_id) for c in cats)

    @classmethod
    def free_units(cls, booking):
        """Các phòng cụ thể có thể xếp cho đơn (không trùng lịch với đơn khác đã được xếp)."""
        RoomUnit = _model("rooms", "RoomUnit")
        others = cls._overlap(booking.check_in, booking.check_out, booking.id, category=booking.category)
        busy_multi = RoomUnit.objects.filter(assigned_bookings__in=others).values("id")
        busy_single = others.filter(unit__isnull=False).values("unit_id")
        return RoomUnit.objects.filter(category=booking.category, is_active=True) \
            .exclude(id__in=busy_multi).exclude(id__in=busy_single).order_by("code")

    @staticmethod
    def validate_dates(check_in: date, check_out: date):
        if check_in >= check_out:
            raise DomainError("Ngày trả phòng phải sau ngày nhận phòng.", "invalid_dates")
        if check_in < date.today():
            raise DomainError("Không thể đặt phòng cho ngày trong quá khứ.", "past_date")
        if (check_out - check_in).days > 90:
            raise DomainError("Chỉ được đặt tối đa 90 đêm.", "too_long")

    @classmethod
    def unavailable_ranges(cls, room):
        """
        Các khoảng ngày đã KÍN (mọi loại phòng đều hết) – để tô xám trên lịch.
        Duyệt từng đêm trong 180 ngày tới: đêm kín khi bị chặn hoặc không loại phòng nào còn trống.
        """
        Booking = cls._booking_model()
        today = date.today()
        horizon = today + timedelta(days=180)
        cats = list(room.categories.filter(is_active=True).annotate(
            n=Count("units", filter=Q(units__is_active=True))))
        bookings = list(Booking.objects.filter(room=room, check_out__gt=today, check_in__lt=horizon,
                                               status__in=Booking.BLOCKING_STATUSES)
                        .values("category_id", "check_in", "check_out", "rooms_count"))
        blocks = list(room.blocked_dates.filter(end_date__gte=today).values("start_date", "end_date"))
        ranges = [{"start": b["start_date"], "end": b["end_date"], "type": "blocked"} for b in blocks]

        def night_full(d):
            if not cats:
                return any(b["check_in"] <= d < b["check_out"] for b in bookings)
            for c in cats:
                used = sum(b["rooms_count"] or 1 for b in bookings
                           if b["category_id"] == c.id and b["check_in"] <= d < b["check_out"])
                if used < c.n:
                    return False
            return True

        start = None
        d = today
        while d <= horizon:
            full = night_full(d)
            if full and start is None:
                start = d
            if not full and start is not None:
                ranges.append({"start": start, "end": d - timedelta(days=1), "type": "booked"})
                start = None
            d += timedelta(days=1)
        if start is not None:
            ranges.append({"start": start, "end": horizon, "type": "booked"})
        return sorted(ranges, key=lambda r: r["start"])

    @classmethod
    def filter_available_rooms(cls, queryset, check_in, check_out, need=1):
        """Giữ lại căn hộ còn ít nhất một loại phòng có đủ `need` phòng trống trong khoảng ngày."""
        Booking = cls._booking_model()
        RoomCategory = _model("rooms", "RoomCategory")
        RoomUnit = _model("rooms", "RoomUnit")
        units = (RoomUnit.objects.filter(category=OuterRef("pk"), is_active=True)
                 .values("category").annotate(n=Count("id")).values("n"))
        busy = (Booking.objects.filter(category=OuterRef("pk"), status__in=Booking.BLOCKING_STATUSES,
                                       check_in__lt=check_out, check_out__gt=check_in)
                .values("category").annotate(n=Sum("rooms_count")).values("n"))
        free_cats = (RoomCategory.objects.filter(is_active=True)
                     .annotate(u=Coalesce(Subquery(units, output_field=IntegerField()), Value(0)),
                               b=Coalesce(Subquery(busy, output_field=IntegerField()), Value(0)))
                     .filter(u__gte=F("b") + max(need, 1)).values("room_id"))
        busy_block = _model("rooms", "BlockedDate").objects.filter(
            start_date__lt=check_out, end_date__gte=check_in).values("room_id")
        return queryset.filter(id__in=free_cats).exclude(id__in=busy_block)


@dataclass
class PriceQuote:
    nights: int
    price_per_night: Decimal
    subtotal: Decimal
    cleaning_fee: Decimal
    service_fee: Decimal
    total: Decimal
    extra_fee: Decimal = Decimal("0")       # phí loại phòng × số đêm × số phòng
    tax: Decimal = Decimal("0")             # thuế % của loại phòng tính trên tiền phòng
    tax_rate: Decimal = Decimal("0")
    fee_per_night: Decimal = Decimal("0")

    def as_dict(self):
        num = lambda v: (int(v) if v == v.to_integral_value() else float(v))
        return {k: (num(v) if isinstance(v, Decimal) else v) for k, v in self.__dict__.items()}


class PricingService:
    WEEKEND = (4, 5)          # đêm thứ Sáu, thứ Bảy (ngày nhận phòng của đêm đó)

    @staticmethod
    def occupancy_price(category, guests_per_room):
        """Giá chuẩn / đêm cho n khách / phòng: dùng giá chủ nhà đặt cho đúng n khách, không có thì giá chuẩn."""
        base = Decimal(str(category.price_per_night))
        prices = category.occupancy_prices or {}
        if guests_per_room:
            v = prices.get(str(int(guests_per_room)))
            if v not in (None, "", 0, "0"):
                return Decimal(str(v))
        return base

    @classmethod
    def nightly(cls, room, category, check_in, check_out, guests_per_room=None):
        """Giá từng đêm: giá theo số khách -> điều chỉnh mùa / lễ (ưu tiên luật của loại phòng) hoặc cuối tuần."""
        base = cls.occupancy_price(category, guests_per_room) if category else Decimal(str(room.price_per_night))
        rules = []
        if category is not None:
            rules = list(room.price_rules.filter(start_date__lte=check_out, end_date__gte=check_in)
                         .filter(Q(category__isnull=True) | Q(category=category)))
            rules.sort(key=lambda r: (r.category_id is None, -abs(r.adjust_percent)))   # luật riêng trước
        weekend = Decimal(str(category.weekend_rate)) if category else Decimal("0")
        out, d = [], check_in
        while d < check_out:
            rule = next((r for r in rules if r.start_date <= d <= r.end_date), None)
            if rule:
                pct, label = Decimal(str(rule.adjust_percent)), rule.name
            elif weekend and d.weekday() in cls.WEEKEND:
                pct, label = weekend, "Cuối tuần"
            else:
                pct, label = Decimal("0"), ""
            price = (base * (100 + pct) / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
            out.append({"date": d.isoformat(), "price": int(price), "label": label, "percent": float(pct)})
            d += timedelta(days=1)
        return base, out

    @classmethod
    def quote(cls, room, check_in, check_out, category=None, rooms=1, guests=None) -> PriceQuote:
        """Tiền phòng = tổng giá từng đêm (theo số khách / phòng, cuối tuần, mùa – lễ) × số phòng;
        phí dọn dẹp tính theo từng phòng; phí loại phòng = phí/đêm × số đêm × số phòng;
        thuế = % của loại phòng × tiền phòng; phí dịch vụ nền tảng = SERVICE_FEE_RATE × tiền phòng."""
        rooms = max(int(rooms or 1), 1)
        nights = (check_out - check_in).days
        if category is None:
            category = room.categories.filter(is_active=True).order_by("price_per_night").first()
        per_room = -(-int(guests) // rooms) if guests else None          # làm tròn lên
        base, nightly = cls.nightly(room, category, check_in, check_out, per_room)
        room_total = sum(Decimal(n["price"]) for n in nightly)
        subtotal = room_total * rooms
        price = (room_total / nights).quantize(Decimal("1"), rounding=ROUND_HALF_UP) if nights else base
        cleaning = Decimal(str(room.cleaning_fee)) * rooms
        rate = Decimal(str(settings.SERVICE_FEE_RATE))
        service_fee = (subtotal * rate).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        fee_night = Decimal(str(category.extra_fee)) if category else Decimal("0")
        tax_rate = Decimal(str(category.tax_rate)) if category else Decimal("0")
        extra = fee_night * nights * rooms
        tax = (subtotal * tax_rate / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        total = subtotal + cleaning + service_fee + extra + tax
        q = PriceQuote(nights, price, subtotal, cleaning, service_fee, total, extra, tax, tax_rate, fee_night)
        q.base_price = base
        q.nightly = nightly
        return q

    @staticmethod
    def sync_room_price(room):
        """Giá hiển thị của căn hộ = giá thấp nhất trong các loại phòng đang mở."""
        prices = list(room.categories.filter(is_active=True).values_list("price_per_night", flat=True))
        if prices and room.price_per_night != min(prices):
            room.price_per_night = min(prices)
            room.save(update_fields=["price_per_night"])
