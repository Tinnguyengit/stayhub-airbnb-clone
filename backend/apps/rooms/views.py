import os

from django.conf import settings

from django.db import transaction
from django.db.models import Avg, Count, Q
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.common.exceptions import DomainError
from apps.common.management.commands.seed_catalog import CITY_SLUGS
from apps.common.permissions import IsAdminRole, IsHost

from .filters import RoomFilter
from .models import Amenity, BlockedDate, CategoryImage, PriceRule, Room, RoomCategory, RoomImage, RoomUnit
from .serializers import (AmenitySerializer, BlockedDateSerializer, HostRoomCategorySerializer, PriceRuleSerializer,
                          RoomDetailSerializer, RoomImageSerializer,
                          RoomListSerializer, RoomWriteSerializer)
from .services import AvailabilityService, PricingService


def annotate_rating(qs):
    return qs.annotate(avg_rating=Avg("reviews__rating"),
                       review_count=Count("reviews", distinct=True))


class AmenityViewSet(viewsets.ModelViewSet):
    """/api/amenities/ – ai cũng xem được; chỉ admin thêm/sửa/xóa."""

    queryset = Amenity.objects.all()
    serializer_class = AmenitySerializer
    pagination_class = None

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.AllowAny()]
        return [IsAdminRole()]


class RoomViewSet(viewsets.ReadOnlyModelViewSet):
    """
    /api/rooms/ – Danh sách phòng công khai (đã duyệt) + bộ lọc tìm kiếm.
    Query: location, city, min_price, max_price, guests, bedrooms, room_type,
           amenities=1,2, check_in, check_out, search, ordering.
    """

    permission_classes = [permissions.AllowAny]
    filterset_class = RoomFilter
    search_fields = ["title", "city", "address", "description"]
    ordering_fields = ["price_per_night", "created_at", "avg_rating"]
    ordering = ["-created_at"]

    def get_queryset(self):
        qs = Room.objects.filter(status=Room.Status.APPROVED) \
            .select_related("host", "host__payout") \
            .prefetch_related("images", "amenities", "categories__units", "categories__images")
        return annotate_rating(qs)

    def get_serializer_class(self):
        return RoomListSerializer if self.action == "list" else RoomDetailSerializer

    @action(detail=False, methods=["get"])
    def cities(self, request):
        """Các điểm đến nổi bật: thành phố, số phòng, ảnh đại diện, giá thấp nhất."""
        from django.db.models import Min
        rows = (Room.objects.filter(status=Room.Status.APPROVED).values("city")
                .annotate(count=Count("id"), min_price=Min("price_per_night"))
                .order_by("-count", "city"))
        result = []
        for r in rows:
            room = (Room.objects.filter(status=Room.Status.APPROVED, city=r["city"])
                    .prefetch_related("images").first())
            img = room.cover_image if room else None
            url = request.build_absolute_uri(img.image.url) if img else None
            slug = CITY_SLUGS.get(r["city"])
            if slug and os.path.exists(os.path.join(settings.MEDIA_ROOT, "cities", f"{slug}.jpg")):
                url = request.build_absolute_uri(f"{settings.MEDIA_URL}cities/{slug}.jpg")
            result.append({"city": r["city"], "count": r["count"], "min_price": int(r["min_price"]),
                           "image": url})
        return Response(result)

    @action(detail=False, methods=["get"])
    def stats(self, request):
        """Số liệu công khai cho trang chủ."""
        from apps.accounts.models import User
        from apps.reviews.models import Review
        rooms = Room.objects.filter(status=Room.Status.APPROVED)
        return Response({
            "rooms": rooms.count(),
            "cities": rooms.values("city").distinct().count(),
            "hosts": User.objects.filter(role=User.Role.HOST, is_active=True).count(),
            "reviews": Review.objects.filter(is_visible=True).count(),
            "avg_rating": round(Review.objects.filter(is_visible=True)
                                .aggregate(v=Avg("rating"))["v"] or 0, 2),
        })

    @action(detail=True, methods=["get"], url_path="unavailable-dates")
    def unavailable_dates(self, request, pk=None):
        """Các khoảng ngày đã có người đặt / bị chặn – để vô hiệu hóa trên lịch."""
        return Response(AvailabilityService.unavailable_ranges(self.get_object()))

    @staticmethod
    def _dates(request):
        from datetime import date
        try:
            ci = date.fromisoformat(request.query_params["check_in"])
            co = date.fromisoformat(request.query_params["check_out"])
        except (KeyError, ValueError):
            raise DomainError("Thiếu hoặc sai định dạng check_in / check_out.")
        AvailabilityService.validate_dates(ci, co)
        return ci, co

    @action(detail=True, methods=["get"], url_path="quote")
    def quote(self, request, pk=None):
        """Báo giá + kiểm tra trống: ?check_in=YYYY-MM-DD&check_out=YYYY-MM-DD[&category_id=]"""
        from apps.bookings.models import Booking
        room = self.get_object()
        ci, co = self._dates(request)
        Booking.expire_unpaid()
        cat_id = request.query_params.get("category_id")
        cat = room.categories.filter(pk=cat_id, is_active=True).first() if cat_id else None
        try:
            n_rooms = max(1, min(int(request.query_params.get("rooms") or 1), 10))
        except ValueError:
            n_rooms = 1
        try:
            guests = max(1, int(request.query_params.get("guests") or 0)) if request.query_params.get("guests") else None
        except ValueError:
            guests = None
        data = PricingService.quote(room, ci, co, cat, n_rooms, guests).as_dict()
        data["available"] = (AvailabilityService.category_available(cat, ci, co) if cat
                             else AvailabilityService.is_available(room, ci, co))
        if cat:
            data["category_id"] = cat.id
            data["free_units"] = AvailabilityService.free_count(cat, ci, co)
            data["available"] = data["free_units"] >= n_rooms
            data["rooms"] = n_rooms
        return Response(data)

    @action(detail=True, methods=["get"], url_path="availability")
    def availability(self, request, pk=None):
        """Từng loại phòng: giá, sức chứa, số phòng còn trống trong khoảng ngày."""
        from apps.bookings.models import Booking
        room = self.get_object()
        ci, co = self._dates(request)
        Booking.expire_unpaid()
        try:
            n_rooms = max(1, min(int(request.query_params.get("rooms") or 1), 10))
            guests = int(request.query_params.get("guests") or 0) or None
        except ValueError:
            n_rooms, guests = 1, None
        out = []
        for c in room.categories.filter(is_active=True):
            q = PricingService.quote(room, ci, co, c, n_rooms, guests).as_dict()
            out.append({"category_id": c.id, "name": c.name, "max_guests": c.max_guests,
                        "price_per_night": int(c.price_per_night), "avg_price": q["price_per_night"],
                        "base_price": q["base_price"], "nightly": q["nightly"], "subtotal": q["subtotal"],
                        "tax": q["tax"], "extra_fee": q["extra_fee"], "cleaning_fee": q["cleaning_fee"],
                        "service_fee": q["service_fee"], "total": q["total"],
                        "nights": q["nights"], "free_units": AvailabilityService.free_count(c, ci, co),
                        "unit_count": AvailabilityService.unit_count(c)})
        return Response(out)


class HostRoomViewSet(viewsets.ModelViewSet):
    """/api/host/rooms/ – Chủ nhà quản lý phòng của mình (CRUD + ảnh + lịch)."""

    permission_classes = [IsHost]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filterset_fields = ["status"]
    search_fields = ["title", "city"]

    def get_queryset(self):
        qs = Room.objects.prefetch_related("images", "amenities", "categories__units", "categories__images") \
            .select_related("host", "host__payout")
        if getattr(self, "swagger_fake_view", False):
            return qs.none()
        if not self.request.user.is_admin_role:
            qs = qs.filter(host=self.request.user)
        return annotate_rating(qs).order_by("-created_at")

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return RoomWriteSerializer
        return RoomListSerializer if self.action == "list" else RoomDetailSerializer

    def _save_images(self, room, files):
        current = RoomImage.objects.filter(room=room).count()
        if current + len(files) > settings.MAX_ROOM_IMAGES:
            raise DomainError(f"Mỗi phòng tối đa {settings.MAX_ROOM_IMAGES} ảnh.")
        has_cover = RoomImage.objects.filter(room=room, is_cover=True).exists()
        for i, f in enumerate(files):
            RoomImage.objects.create(room=room, image=f, order=current + i,
                                     is_cover=(not has_cover and i == 0))

    @transaction.atomic
    def perform_create(self, serializer):
        images = serializer.validated_data.pop("images", [])
        tax = serializer.validated_data.pop("tax_rate", 0) or 0
        fee = serializer.validated_data.pop("extra_fee", 0) or 0
        room = serializer.save(host=self.request.user, status=Room.Status.PENDING)
        self._save_images(room, images)
        # Loại phòng mặc định: nguyên căn, 1 phòng – chủ nhà bổ sung loại phòng khác sau
        cat = RoomCategory.objects.create(
            room=room, name="Nguyên căn" if room.room_type == Room.RoomType.ENTIRE else "Phòng tiêu chuẩn",
            kind=RoomCategory.Kind.ENTIRE if room.room_type == Room.RoomType.ENTIRE else RoomCategory.Kind.DOUBLE,
            price_per_night=room.price_per_night, max_guests=room.max_guests, tax_rate=tax, extra_fee=fee)
        RoomUnit.objects.create(category=cat, code="P01")

    @transaction.atomic
    def perform_update(self, serializer):
        images = serializer.validated_data.pop("images", [])
        tax = serializer.validated_data.pop("tax_rate", None)
        fee = serializer.validated_data.pop("extra_fee", None)
        room = serializer.instance
        extra = {}
        if room.status == Room.Status.REJECTED:   # sửa xong gửi duyệt lại
            extra = {"status": Room.Status.PENDING, "reject_reason": ""}
        room = serializer.save(**extra)
        # Căn hộ chỉ có MỘT loại phòng: giá / thuế / phí sửa ở form căn hộ áp thẳng vào loại phòng đó.
        # Nhiều loại phòng: giá, thuế, phí sửa riêng ở từng loại phòng (giá căn hộ = giá thấp nhất).
        cats = list(room.categories.filter(is_active=True))
        if len(cats) == 1:
            cat, changed = cats[0], []
            if "price_per_night" in serializer.validated_data and cat.price_per_night != room.price_per_night:
                cat.price_per_night = room.price_per_night; changed.append("price_per_night")
            if tax is not None: cat.tax_rate = tax; changed.append("tax_rate")
            if fee is not None: cat.extra_fee = fee; changed.append("extra_fee")
            if changed: cat.save(update_fields=changed)
        PricingService.sync_room_price(room)
        if images:
            self._save_images(room, images)

    def perform_destroy(self, instance):
        # Đơn đặt phòng tham chiếu căn hộ bằng khóa ngoại PROTECT (giữ lịch sử doanh thu)
        if instance.bookings.exists():
            raise DomainError("Căn hộ đã có đơn đặt phòng – chỉ có thể ẩn căn hộ, không thể xóa.",
                              "room_has_bookings")
        instance.delete()

    @extend_schema(request={"multipart/form-data": {"type": "object", "properties": {
        "images": {"type": "array", "items": {"type": "string", "format": "binary"}}}}})
    @action(detail=True, methods=["post"], url_path="images")
    def upload_images(self, request, pk=None):
        """Tải lên nhiều ảnh cùng lúc (field 'images')."""
        room = self.get_object()
        files = request.FILES.getlist("images")
        if not files:
            raise DomainError("Chưa chọn ảnh nào.")
        s = RoomWriteSerializer(context={"request": request}, partial=True)
        s.validate_images(files)
        self._save_images(room, files)
        return Response(RoomImageSerializer(RoomImage.objects.filter(room=room).all(), many=True,
                                            context={"request": request}).data,
                        status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["delete"], url_path=r"images/(?P<image_id>\d+)")
    def delete_image(self, request, pk=None, image_id=None):
        room = self.get_object()
        if RoomImage.objects.filter(room=room).count() <= 1:
            raise DomainError("Phòng phải có ít nhất 1 ảnh.")
        img = RoomImage.objects.filter(room=room, pk=image_id).first()
        if not img:
            return Response(status=status.HTTP_404_NOT_FOUND)
        was_cover = img.is_cover
        if not img.image.name.startswith("seed/"):   # ảnh mẫu dùng chung, không xóa tệp
            img.image.delete(save=False)
        img.delete()
        if was_cover:
            first = RoomImage.objects.filter(room=room).first()
            first.is_cover = True
            first.save(update_fields=["is_cover"])
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"], url_path=r"images/(?P<image_id>\d+)/set-cover")
    def set_cover(self, request, pk=None, image_id=None):
        room = self.get_object()
        if not RoomImage.objects.filter(room=room, pk=image_id).exists():
            return Response(status=status.HTTP_404_NOT_FOUND)
        RoomImage.objects.filter(room=room).update(is_cover=False)
        RoomImage.objects.filter(room=room, pk=image_id).update(is_cover=True)
        return Response({"detail": "Đã đặt ảnh bìa."})

    @action(detail=True, methods=["post"], url_path="toggle-visibility")
    def toggle_visibility(self, request, pk=None):
        """Ẩn / hiện phòng (chỉ áp dụng cho phòng đã duyệt)."""
        room = self.get_object()
        if room.status == Room.Status.APPROVED:
            room.status = Room.Status.HIDDEN
        elif room.status == Room.Status.HIDDEN:
            room.status = Room.Status.APPROVED
        else:
            raise DomainError("Chỉ ẩn/hiện được phòng đã được duyệt.")
        room.save(update_fields=["status"])
        return Response({"status": room.status})

    @action(detail=True, methods=["get", "post"], url_path="blocked-dates")
    def blocked_dates(self, request, pk=None):
        room = self.get_object()
        if request.method == "GET":
            return Response(BlockedDateSerializer(room.blocked_dates.all(), many=True).data)
        s = BlockedDateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        from datetime import timedelta
        ci, co = s.validated_data["start_date"], s.validated_data["end_date"] + timedelta(days=1)
        if AvailabilityService.overlapping_bookings(room, ci, co).exists():
            raise DomainError("Khoảng ngày này đã có khách đặt.")
        s.save(room=room)
        return Response(s.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["delete"], url_path=r"blocked-dates/(?P<block_id>\d+)")
    def delete_blocked_date(self, request, pk=None, block_id=None):
        room = self.get_object()
        BlockedDate.objects.filter(room=room, pk=block_id).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class HostCategoryViewSet(viewsets.ModelViewSet):
    """
    /api/host/categories/?room=<id> – Chủ nhà quản lý LOẠI PHÒNG của căn hộ mình
    (phòng đơn, đôi, gia đình...) và danh sách PHÒNG CỤ THỂ (unit_codes: P101, P102...).
    """

    serializer_class = HostRoomCategorySerializer
    permission_classes = [IsHost]
    filterset_fields = ["room"]
    pagination_class = None

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return RoomCategory.objects.none()
        qs = RoomCategory.objects.select_related("room").prefetch_related("units", "images")
        if not self.request.user.is_admin_role:
            qs = qs.filter(room__host=self.request.user)
        return qs

    MAX_CATEGORY_IMAGES = 12

    @extend_schema(request={"multipart/form-data": {"type": "object", "properties": {
        "images": {"type": "array", "items": {"type": "string", "format": "binary"}}}}})
    @action(detail=True, methods=["post"], url_path="images")
    def upload_images(self, request, pk=None):
        """Tải ảnh riêng cho loại phòng (field 'images', nhiều ảnh)."""
        cat = self.get_object()
        files = request.FILES.getlist("images")
        if not files:
            raise DomainError("Chưa chọn ảnh nào.")
        current = cat.images.count()
        if current + len(files) > self.MAX_CATEGORY_IMAGES:
            raise DomainError(f"Mỗi loại phòng tối đa {self.MAX_CATEGORY_IMAGES} ảnh.")
        RoomWriteSerializer(context={"request": request}, partial=True).validate_images(files)
        for i, f in enumerate(files):
            CategoryImage.objects.create(category=cat, image=f, order=current + i)
        cat = self.get_queryset().get(pk=cat.pk)
        return Response(self.get_serializer(cat).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["delete"], url_path=r"images/(?P<image_id>\d+)")
    def delete_image(self, request, pk=None, image_id=None):
        cat = self.get_object()
        img = cat.images.filter(pk=image_id).first()
        if not img:
            raise DomainError("Không tìm thấy ảnh.", "not_found", 404)
        img.image.delete(save=False)
        img.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @staticmethod
    def _sync_units(category, codes):
        existing = {u.code: u for u in category.units.all()}
        for code in codes:
            u = existing.pop(code, None)
            if u is None:
                RoomUnit.objects.create(category=category, code=code)
            elif not u.is_active:
                u.is_active = True
                u.save(update_fields=["is_active"])
        for u in existing.values():           # số phòng bị bỏ khỏi danh sách
            if u.bookings.exists():
                u.is_active = False            # còn lịch sử đặt phòng → chỉ ngừng bán
                u.save(update_fields=["is_active"])
            else:
                u.delete()

    @transaction.atomic
    def perform_create(self, serializer):
        codes = serializer.validated_data.pop("unit_codes", None) or ["P01"]
        cat = serializer.save()
        self._sync_units(cat, codes)
        PricingService.sync_room_price(cat.room)

    @transaction.atomic
    def perform_update(self, serializer):
        codes = serializer.validated_data.pop("unit_codes", None)
        cat = serializer.save()
        if codes is not None:
            self._sync_units(cat, codes)
        PricingService.sync_room_price(cat.room)

    def perform_destroy(self, instance):
        if instance.bookings.exists():
            raise DomainError("Loại phòng đã có đơn đặt – hãy tắt mở bán thay vì xóa.")
        if instance.room.categories.count() <= 1:
            raise DomainError("Căn hộ phải có ít nhất một loại phòng.")
        room = instance.room
        instance.delete()
        PricingService.sync_room_price(room)


class AdminRoomViewSet(viewsets.ReadOnlyModelViewSet):
    """/api/admin/rooms/ – Quản trị viên kiểm duyệt phòng."""

    permission_classes = [IsAdminRole]
    filterset_fields = ["status", "city"]
    search_fields = ["title", "city", "host__email", "host__full_name"]

    def get_queryset(self):
        return annotate_rating(Room.objects.select_related("host")
                               .prefetch_related("images", "amenities")).order_by("-created_at")

    def get_serializer_class(self):
        return RoomListSerializer if self.action == "list" else RoomDetailSerializer

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        room = self.get_object()
        room.status, room.reject_reason = Room.Status.APPROVED, ""
        room.save(update_fields=["status", "reject_reason"])
        return Response({"status": room.status})

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        room = self.get_object()
        room.status = Room.Status.REJECTED
        room.reject_reason = request.data.get("reason", "")[:255]
        room.save(update_fields=["status", "reject_reason"])
        return Response({"status": room.status})


class HostPriceRuleViewSet(viewsets.ModelViewSet):
    """/api/host/price-rules/?room=<id> – Chủ nhà đặt giá theo mùa / ngày lễ – tết (tăng / giảm %)."""

    serializer_class = PriceRuleSerializer
    permission_classes = [IsHost]
    filterset_fields = ["room"]
    pagination_class = None

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return PriceRule.objects.none()
        qs = PriceRule.objects.select_related("category")
        if not self.request.user.is_admin_role:
            qs = qs.filter(room__host=self.request.user)
        return qs
