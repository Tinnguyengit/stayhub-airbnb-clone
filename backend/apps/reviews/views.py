from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.bookings.models import Booking
from apps.common.exceptions import DomainError
from apps.common.permissions import IsAdminRole

from .models import Review
from .serializers import ReplySerializer, ReviewSerializer


class ReviewViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin,
                    mixins.CreateModelMixin, viewsets.GenericViewSet):
    """
    /api/reviews/?room=<id>  – xem đánh giá của phòng (công khai)
    POST /api/reviews/        – khách thuê đánh giá sau khi ở
    POST /api/reviews/{id}/reply/ – chủ nhà phản hồi
    GET  /api/reviews/mine-as-host/ – đánh giá các phòng của chủ nhà
    """

    serializer_class = ReviewSerializer
    filterset_fields = ["room", "rating"]
    ordering = ["-created_at"]

    def get_queryset(self):
        return Review.objects.filter(is_visible=True).select_related("guest", "room")

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def create(self, request, *args, **kwargs):
        Booking.auto_complete()
        return super().create(request, *args, **kwargs)

    @extend_schema(request=ReplySerializer)
    @action(detail=True, methods=["post"])
    def reply(self, request, pk=None):
        review = Review.objects.select_related("room").get(pk=self.get_object().pk)
        if review.room.host_id != request.user.id:
            raise DomainError("Chỉ chủ nhà của phòng mới được phản hồi.", "forbidden", 403)
        s = ReplySerializer(data=request.data)
        s.is_valid(raise_exception=True)
        review.host_reply, review.replied_at = s.validated_data["reply"], timezone.now()
        review.save(update_fields=["host_reply", "replied_at", "updated_at"])
        return Response(ReviewSerializer(review, context={"request": request}).data)

    @action(detail=False, methods=["get"], url_path="mine-as-host")
    def mine_as_host(self, request):
        qs = self.filter_queryset(self.get_queryset().filter(room__host=request.user))
        page = self.paginate_queryset(qs)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)


class AdminReviewViewSet(mixins.ListModelMixin, mixins.DestroyModelMixin,
                         viewsets.GenericViewSet):
    """/api/admin/reviews/ – Quản trị viên ẩn/hiện hoặc xóa đánh giá vi phạm."""

    queryset = Review.objects.select_related("guest", "room").all()
    serializer_class = ReviewSerializer
    permission_classes = [IsAdminRole]
    filterset_fields = ["room", "rating", "is_visible"]
    search_fields = ["comment", "guest__email", "room__title"]

    @action(detail=True, methods=["post"], url_path="toggle-visibility")
    def toggle_visibility(self, request, pk=None):
        review = self.get_object()
        review.is_visible = not review.is_visible
        review.save(update_fields=["is_visible"])
        return Response({"is_visible": review.is_visible})
