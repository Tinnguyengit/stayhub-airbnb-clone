from django.urls import path

from .views import DashboardSummaryView, RevenueByRoomView, RevenueMonthlyView

urlpatterns = [
    path("revenue/monthly/", RevenueMonthlyView.as_view(), name="revenue-monthly"),
    path("revenue/by-room/", RevenueByRoomView.as_view(), name="revenue-by-room"),
    path("summary/", DashboardSummaryView.as_view(), name="report-summary"),
]
