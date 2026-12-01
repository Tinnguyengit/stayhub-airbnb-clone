from drf_spectacular.utils import extend_schema
from rest_framework import mixins, permissions, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "kind", "title", "message", "booking", "link", "is_read", "created_at"]


class NotificationViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """/api/notifications/ – thông báo của người đang đăng nhập."""

    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Notification.objects.none()
        return Notification.objects.filter(user=self.request.user)

    @action(detail=False, methods=["get"], url_path="unread-count")
    def unread_count(self, request):
        return Response({"count": self.get_queryset().filter(is_read=False).count()})

    @extend_schema(request=None)
    @action(detail=True, methods=["post"], url_path="read")
    def mark_read(self, request, pk=None):
        self.get_queryset().filter(pk=pk).update(is_read=True)
        return Response({"detail": "ok"})

    @extend_schema(request=None)
    @action(detail=False, methods=["post"], url_path="read-all")
    def read_all(self, request):
        n = self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({"updated": n})

    @action(detail=False, methods=["get"])
    def badges(self, request):
        """Số đếm hiển thị cạnh menu quản lý: việc chủ nhà / quản trị viên cần xử lý."""
        from datetime import date

        from apps.bookings.models import Booking
        from apps.reviews.models import Review
        from apps.rooms.models import Room

        u, today, out = request.user, date.today(), {}
        if u.role == "host":
            Booking.expire_unpaid()
            mine = Booking.objects.filter(room__host=u)
            out["bookings"] = mine.filter(status__in=[Booking.Status.CONFIRMED, Booking.Status.PAID],
                                          unit__isnull=True, category__isnull=False,
                                          check_out__gte=today).count()      # đơn mới cần xếp phòng
            out["bookings"] += mine.filter(status=Booking.Status.PAID, check_out__lte=today).count()  # cần xác nhận trả phòng
            out["reviews"] = Review.objects.filter(room__host=u, host_reply="").count()   # chưa phản hồi
            out["rooms"] = Room.objects.filter(host=u, status=Room.Status.REJECTED).count()  # bị từ chối cần sửa
        if u.role == "admin" or u.is_superuser:
            out["admin_rooms"] = Room.objects.filter(status=Room.Status.PENDING).count()  # chờ duyệt
        out["notifications"] = self.get_queryset().filter(is_read=False).count()
        return Response(out)
