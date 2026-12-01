"""Báo cáo doanh thu theo tháng và theo phòng."""
import calendar
from datetime import date

from django.db.models import Avg, Count, DecimalField, F, Q, Sum, Value
from django.db.models.functions import Coalesce, ExtractMonth

from apps.bookings.models import Booking
from apps.payments.models import Payment
from apps.rooms.models import Room

REVENUE_STATUSES = [Payment.Status.SUCCESS, Payment.Status.REFUNDED]
NET = Sum(F("amount") - F("refund_amount"), output_field=DecimalField(max_digits=16, decimal_places=0))


class RevenueReportService:
    """Doanh thu = tổng (số tiền đã thanh toán − số tiền hoàn) theo ngày thanh toán."""

    def __init__(self, user, host_id=None):
        self.user = user
        self.host_id = None if not user.is_admin_role else host_id
        self.scope_all = user.is_admin_role and not host_id

    # ------ phạm vi dữ liệu ------
    def _payments(self):
        qs = Payment.objects.filter(status__in=REVENUE_STATUSES, paid_at__isnull=False)
        if not self.scope_all:
            qs = qs.filter(booking__room__host_id=self.host_id or self.user.id)
        return qs

    def _rooms(self):
        qs = Room.objects.all()
        if not self.scope_all:
            qs = qs.filter(host_id=self.host_id or self.user.id)
        return qs

    # ------ báo cáo ------
    def monthly(self, year: int):
        rows = (self._payments().filter(paid_at__year=year)
                .annotate(month=ExtractMonth("paid_at")).values("month")
                .annotate(revenue=NET, bookings=Count("booking", distinct=True),
                          nights=Sum("booking__nights"))
                .order_by("month"))
        by_month = {r["month"]: r for r in rows}
        result = []
        for m in range(1, 13):
            r = by_month.get(m, {})
            result.append({"month": m, "label": f"T{m}",
                           "revenue": int(r.get("revenue") or 0),
                           "bookings": r.get("bookings") or 0,
                           "nights": r.get("nights") or 0})
        return {"year": year, "total_revenue": sum(x["revenue"] for x in result),
                "total_bookings": sum(x["bookings"] for x in result), "months": result}

    def by_room(self, year: int, month: int | None = None):
        pays = self._payments().filter(paid_at__year=year)
        if month:
            pays = pays.filter(paid_at__month=month)
            days = calendar.monthrange(year, month)[1]
        else:
            days = 366 if calendar.isleap(year) else 365
        agg = {r["booking__room"]: r for r in
               pays.values("booking__room").annotate(
                   revenue=NET, bookings=Count("booking", distinct=True),
                   nights=Sum(F("booking__nights") * F("booking__rooms_count")))}
        rows = []
        rooms = self._rooms().annotate(
            avg_rating=Avg("reviews__rating"),
            units=Count("categories__units", filter=Q(categories__units__is_active=True), distinct=True))
        for room in rooms.order_by("id"):
            a = agg.get(room.id, {})
            nights = a.get("nights") or 0
            capacity = days * max(room.units, 1)     # số đêm-phòng có thể bán trong kỳ
            rows.append({
                "room_id": room.id, "title": room.title, "city": room.city,
                "revenue": int(a.get("revenue") or 0), "bookings": a.get("bookings") or 0,
                "nights": nights, "units": room.units,
                "occupancy_rate": round(min(nights / capacity, 1) * 100, 1),
                "avg_rating": round(room.avg_rating, 2) if room.avg_rating else None,
            })
        rows.sort(key=lambda r: r["revenue"], reverse=True)
        return {"year": year, "month": month, "total_revenue": sum(r["revenue"] for r in rows),
                "rooms": rows}

    def summary(self):
        today = date.today()
        pays = self._payments()
        bookings = Booking.objects.all() if self.scope_all else \
            Booking.objects.filter(room__host_id=self.host_id or self.user.id)
        zero = Value(0, output_field=DecimalField(max_digits=16, decimal_places=0))
        return {
            "total_revenue": int(pays.aggregate(v=Coalesce(NET, zero))["v"]),
            "month_revenue": int(pays.filter(paid_at__year=today.year, paid_at__month=today.month)
                                 .aggregate(v=Coalesce(NET, zero))["v"]),
            "total_bookings": bookings.count(),
            "pending_bookings": bookings.filter(status=Booking.Status.PENDING).count(),
            "unassigned_bookings": bookings.filter(
                status__in=[Booking.Status.CONFIRMED, Booking.Status.PAID], unit__isnull=True,
                category__isnull=False, check_out__gte=today).count(),
            "awaiting_payment": bookings.filter(status=Booking.Status.CONFIRMED).count(),
            "upcoming_bookings": bookings.filter(status=Booking.Status.PAID,
                                                 check_in__gte=today).count(),
            "total_rooms": self._rooms().count(),
            "avg_rating": round(self._rooms().aggregate(v=Avg("reviews__rating"))["v"] or 0, 2),
        }
