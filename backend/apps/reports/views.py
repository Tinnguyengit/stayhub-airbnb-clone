import csv
from datetime import date

from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.permissions import IsHost

from .services import RevenueReportService

YEAR = OpenApiParameter("year", int, description="Năm (mặc định năm hiện tại)")
MONTH = OpenApiParameter("month", int, description="Tháng 1–12 (bỏ trống = cả năm)")
HOST = OpenApiParameter("host_id", int, description="(Admin) lọc theo chủ nhà")


def _int(v, default=None):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


class _BaseReportView(APIView):
    permission_classes = [IsHost]

    def service(self, request):
        return RevenueReportService(request.user, _int(request.query_params.get("host_id")))

    def year(self, request):
        return _int(request.query_params.get("year"), date.today().year)


class RevenueMonthlyView(_BaseReportView):
    """GET /api/reports/revenue/monthly/?year=2026 – doanh thu 12 tháng."""

    @extend_schema(parameters=[YEAR, HOST], responses=OpenApiTypes.OBJECT)
    def get(self, request):
        return Response(self.service(request).monthly(self.year(request)))


class RevenueByRoomView(_BaseReportView):
    """GET /api/reports/revenue/by-room/?year=2026&month=10[&export=csv]"""

    @extend_schema(parameters=[YEAR, MONTH, HOST], responses=OpenApiTypes.OBJECT)
    def get(self, request):
        month = _int(request.query_params.get("month"))
        data = self.service(request).by_room(self.year(request), month)
        if request.query_params.get("export") == "csv":
            resp = HttpResponse(content_type="text/csv; charset=utf-8")
            resp["Content-Disposition"] = (
                f'attachment; filename="doanh-thu-{data["year"]}-{month or "ca-nam"}.csv"')
            resp.write("﻿")  # BOM để Excel đọc đúng tiếng Việt
            w = csv.writer(resp)
            w.writerow(["Mã phòng", "Tên phòng", "Thành phố", "Số đơn", "Số đêm",
                        "Tỉ lệ lấp đầy (%)", "Điểm TB", "Doanh thu (VND)"])
            for r in data["rooms"]:
                w.writerow([r["room_id"], r["title"], r["city"], r["bookings"], r["nights"],
                            r["occupancy_rate"], r["avg_rating"] or "", r["revenue"]])
            w.writerow(["", "TỔNG", "", "", "", "", "", data["total_revenue"]])
            return resp
        return Response(data)


class DashboardSummaryView(_BaseReportView):
    """GET /api/reports/summary/ – số liệu tổng quan cho dashboard."""

    @extend_schema(parameters=[HOST], responses=OpenApiTypes.OBJECT)
    def get(self, request):
        return Response(self.service(request).summary())
