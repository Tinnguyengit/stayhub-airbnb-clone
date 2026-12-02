from django.db import transaction
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import mixins, permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.common.exceptions import DomainError
from apps.common.permissions import IsGuest, IsHost

from .models import Booking
from .serializers import BookingCreateSerializer, BookingSerializer, ReasonSerializer
from .services import BookingService


def base_qs():
    return Booking.objects.select_related("room", "guest", "review", "category", "unit") \
        .prefetch_related("room__images", "payments", "units", "returned_units")


class BookingViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin,
                     mixins.CreateModelMixin, viewsets.GenericViewSet):
    """/api/bookings/ – Khách thuê đặt phòng, xem lịch sử, hủy đặt phòng."""

    serializer_class = BookingSerializer
    filterset_fields = ["status"]
    ordering = ["-created_at"]

    def get_permissions(self):
        if self.action == "create":
            return [IsGuest()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Booking.objects.none()
        Booking.expire_unpaid()
        Booking.auto_complete()
        return base_qs().filter(guest=self.request.user)

    @extend_schema(request=BookingCreateSerializer, responses=BookingSerializer)
    def create(self, request, *args, **kwargs):
        s = BookingCreateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        booking = BookingService.create_booking(guest=request.user, **s.validated_data)
        return Response(BookingSerializer(booking, context={"request": request}).data,
                        status=status.HTTP_201_CREATED)

    @extend_schema(request=ReasonSerializer)
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        booking = self.get_object()
        refund = BookingService.cancel_booking(booking, request.data.get("reason", ""))
        data = BookingSerializer(booking, context={"request": request}).data
        if refund is not None:
            data["refund_amount"] = int(refund)
        return Response(data)


class HostBookingViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin,
                         viewsets.GenericViewSet):
    """/api/host/bookings/ – Chủ nhà xem đơn đặt phòng, xếp phòng cụ thể, xác nhận đã thu tiền."""

    serializer_class = BookingSerializer
    permission_classes = [IsHost]
    filterset_fields = ["status", "room"]
    ordering = ["-created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Booking.objects.none()
        Booking.expire_unpaid()
        Booking.auto_complete()
        qs = base_qs()
        if not self.request.user.is_admin_role:
            qs = qs.filter(room__host=self.request.user)
        if self.request.query_params.get("in_house"):
            from datetime import date
            qs = qs.filter(status=Booking.Status.PAID, check_in__lte=date.today())   # khách đang ở / đến ngày trả
        if self.request.query_params.get("needs_assign"):
            from datetime import date
            qs = qs.filter(status__in=[Booking.Status.CONFIRMED, Booking.Status.PAID], unit__isnull=True,
                           category__isnull=False, check_out__gte=date.today())
        return qs

    def _respond(self, booking):
        return Response(BookingSerializer(booking, context={"request": self.request}).data)

    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        booking = self.get_object()
        booking.confirm()
        return self._respond(booking)

    @extend_schema(request=ReasonSerializer)
    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        booking = self.get_object()
        booking.reject(request.data.get("reason", ""))
        return self._respond(booking)

    @action(detail=True, methods=["get"], url_path="free-units")
    def free_units(self, request, pk=None):
        """Các phòng cụ thể còn trống có thể xếp cho đơn này."""
        from apps.rooms.services import AvailabilityService
        booking = self.get_object()
        if not booking.category_id:
            return Response([])
        return Response([{"id": u.id, "code": u.code, "floor": u.floor}
                         for u in AvailabilityService.free_units(booking)])

    @extend_schema(request=inline_serializer("AssignUnit", {"unit_id": serializers.IntegerField(required=False),
                                                           "unit_ids": serializers.ListField(child=serializers.IntegerField(), required=False)}))
    @action(detail=True, methods=["post"], url_path="assign-unit")
    def assign_unit(self, request, pk=None):
        booking = BookingService.assign_unit(self.get_object(), request.data.get("unit_id"),
                                             request.data.get("unit_ids"))
        return self._respond(base_qs().get(pk=booking.pk))

    @extend_schema(request=None)
    @action(detail=True, methods=["post"], url_path="collect-cash")
    def collect_cash(self, request, pk=None):
        """Đơn “thanh toán khi đến nơi”: chủ nhà xác nhận đã thu tiền."""
        from apps.payments.services import PaymentService
        booking = self.get_object()
        PaymentService.collect_cash(booking, request.user)
        return self._respond(base_qs().get(pk=booking.pk))

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        booking = self.get_object()
        booking.complete()
        return self._respond(booking)

    @extend_schema(request=inline_serializer("CheckOut", {"unit_ids": serializers.ListField(child=serializers.IntegerField(), required=False)}))
    @action(detail=True, methods=["post"], url_path="check-out")
    def check_out(self, request, pk=None):
        """Chủ nhà xác nhận khách đã trả phòng: unit_ids = các phòng đã trả (bỏ trống = trả tất cả).
        Trả hết phòng -> đơn hoàn thành."""
        from apps.notifications.services import NotificationService
        unit_ids = request.data.get("unit_ids") or None
        if unit_ids is not None and not isinstance(unit_ids, list):
            unit_ids = [unit_ids]
        with transaction.atomic():
            booking = Booking.objects.select_for_update().get(pk=self.get_object().pk)
            codes = booking.check_out_guest(unit_ids=unit_ids)
        NotificationService.checked_out(booking, codes)
        return self._respond(base_qs().get(pk=booking.pk))
