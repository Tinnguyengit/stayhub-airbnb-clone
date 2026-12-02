from decimal import Decimal
from django.conf import settings
from rest_framework import serializers

from apps.accounts.serializers import PublicUserSerializer

from .models import Amenity, BlockedDate, CategoryImage, PriceRule, Room, RoomCategory, RoomImage, RoomUnit


class AmenitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Amenity
        fields = ["id", "name", "icon"]


class RoomImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = RoomImage
        fields = ["id", "image", "caption", "is_cover", "order"]
        read_only_fields = ["id", "image"]


class BlockedDateSerializer(serializers.ModelSerializer):
    class Meta:
        model = BlockedDate
        fields = ["id", "start_date", "end_date", "reason"]

    def validate(self, attrs):
        if attrs["start_date"] > attrs["end_date"]:
            raise serializers.ValidationError("Ngày bắt đầu phải trước ngày kết thúc.")
        return attrs


class RoomUnitSerializer(serializers.ModelSerializer):
    class Meta:
        model = RoomUnit
        fields = ["id", "code", "floor", "is_active"]


class PriceRuleSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True, default=None)

    class Meta:
        model = PriceRule
        fields = ["id", "room", "category", "category_name", "name", "start_date", "end_date", "adjust_percent"]

    def validate(self, attrs):
        room = attrs.get("room", getattr(self.instance, "room", None))
        user = self.context["request"].user
        if room is None or (room.host_id != user.id and not user.is_admin_role):
            raise serializers.ValidationError({"room": "Không tìm thấy căn hộ."})
        cat = attrs.get("category", getattr(self.instance, "category", None))
        if cat is not None and cat.room_id != room.id:
            raise serializers.ValidationError({"category": "Loại phòng không thuộc căn hộ này."})
        s = attrs.get("start_date", getattr(self.instance, "start_date", None))
        e = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if s and e and e < s:
            raise serializers.ValidationError({"end_date": "Ngày kết thúc phải sau ngày bắt đầu."})
        return attrs


class CategoryImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoryImage
        fields = ["id", "image", "order"]
        read_only_fields = ["id", "image"]


class RoomCategorySerializer(serializers.ModelSerializer):
    """Loại phòng (công khai): kèm số phòng cụ thể đang mở bán và ảnh riêng của loại phòng."""

    kind_display = serializers.CharField(source="get_kind_display", read_only=True)
    unit_count = serializers.SerializerMethodField()
    images = CategoryImageSerializer(many=True, read_only=True)

    class Meta:
        model = RoomCategory
        fields = ["id", "name", "kind", "kind_display", "price_per_night", "tax_rate", "extra_fee",
                  "max_guests", "beds", "area", "unit_count", "description", "view", "bathroom_items",
                  "room_amenities", "smoking_allowed", "images", "weekend_rate", "occupancy_prices"]

    def validate_occupancy_prices(self, v):
        if v in (None, ""):
            return {}
        if not isinstance(v, dict):
            raise serializers.ValidationError("Phải là bảng {số khách: giá}.")
        out = {}
        for k, price in v.items():
            if price in (None, "", 0, "0"):
                continue
            try:
                n, p = int(k), int(Decimal(str(price)))
            except (ValueError, ArithmeticError):
                raise serializers.ValidationError("Số khách và giá phải là số.")
            if n < 1 or n > 50 or p < 1:
                raise serializers.ValidationError("Số khách từ 1 và giá phải lớn hơn 0.")
            out[str(n)] = p
        return out

    @staticmethod
    def _clean_list(items):
        if items in (None, ""):
            return []
        if not isinstance(items, list):
            raise serializers.ValidationError("Phải là danh sách.")
        out = []
        for x in items:
            x = str(x).strip()[:60]
            if x and x not in out:
                out.append(x)
        if len(out) > 40:
            raise serializers.ValidationError("Tối đa 40 mục.")
        return out

    def validate_bathroom_items(self, v):
        return self._clean_list(v)

    def validate_room_amenities(self, v):
        return self._clean_list(v)

    def get_unit_count(self, obj) -> int:
        return sum(1 for u in obj.units.all() if u.is_active)


class HostRoomCategorySerializer(RoomCategorySerializer):
    """Chủ nhà quản lý loại phòng; `unit_codes` = danh sách số phòng (P101, P102...)."""

    room = serializers.PrimaryKeyRelatedField(queryset=Room.objects.all())
    units = RoomUnitSerializer(many=True, read_only=True)
    unit_codes = serializers.ListField(child=serializers.CharField(max_length=20), write_only=True,
                                       required=False)

    class Meta(RoomCategorySerializer.Meta):
        fields = RoomCategorySerializer.Meta.fields + ["room", "is_active", "units", "unit_codes"]

    def validate_room(self, room):
        user = self.context["request"].user
        if room.host_id != user.id and not user.is_admin_role:
            raise serializers.ValidationError("Không tìm thấy căn hộ.")
        return room

    def validate_unit_codes(self, codes):
        clean = []
        for c in codes:
            c = c.strip().upper()
            if c and c not in clean:
                clean.append(c)
        if not clean:
            raise serializers.ValidationError("Cần ít nhất 1 phòng cụ thể.")
        return clean


class _RatingMixin(serializers.Serializer):
    avg_rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()

    def get_avg_rating(self, obj) -> float | None:
        v = getattr(obj, "avg_rating", None)
        return round(float(v), 2) if v is not None else None

    def get_review_count(self, obj) -> int:
        return getattr(obj, "review_count", 0)


class RoomListSerializer(_RatingMixin, serializers.ModelSerializer):
    """Dạng rút gọn cho trang danh sách."""

    cover_image = serializers.SerializerMethodField()
    images = serializers.SerializerMethodField()
    host_name = serializers.CharField(source="host.full_name", read_only=True)
    room_type_display = serializers.CharField(source="get_room_type_display", read_only=True)

    class Meta:
        model = Room
        fields = ["id", "title", "city", "address", "room_type", "room_type_display",
                  "price_per_night", "max_guests", "bedrooms", "beds", "bathrooms",
                  "cover_image", "images", "host_name", "avg_rating", "review_count",
                  "allow_pets", "allow_children", "status", "created_at"]

    def get_images(self, obj) -> list[str]:
        """Tối đa 5 ảnh để trượt xem nhanh trên thẻ phòng."""
        request = self.context.get("request")
        imgs = sorted(obj.images.all(), key=lambda i: (not i.is_cover, i.order, i.id))[:5]
        return [request.build_absolute_uri(i.image.url) if request else i.image.url
                for i in imgs]

    def get_cover_image(self, obj) -> str | None:
        img = obj.cover_image
        if not img:
            return None
        request = self.context.get("request")
        return request.build_absolute_uri(img.image.url) if request else img.image.url


class RoomDetailSerializer(_RatingMixin, serializers.ModelSerializer):
    host = PublicUserSerializer(read_only=True)
    images = RoomImageSerializer(many=True, read_only=True)
    amenities = AmenitySerializer(many=True, read_only=True)
    room_type_display = serializers.CharField(source="get_room_type_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    categories = serializers.SerializerMethodField()
    payment_methods = serializers.ListField(child=serializers.CharField(), read_only=True)
    map_link = serializers.CharField(read_only=True)
    price_rules = serializers.SerializerMethodField()
    map_embed = serializers.CharField(read_only=True)

    class Meta:
        model = Room
        fields = ["id", "host", "title", "description", "room_type", "room_type_display",
                  "address", "city", "map_url", "map_link", "map_embed", "price_per_night", "cleaning_fee", "max_guests",
                  "bedrooms", "beds", "bathrooms", "amenities", "images", "status",
                  "status_display", "reject_reason", "avg_rating", "review_count",
                  "allow_pets", "allow_children", "accept_vnpay", "accept_bank_transfer",
                  "accept_pay_at_property", "payment_methods", "categories", "price_rules",
                  "created_at", "updated_at"]

    def get_price_rules(self, obj) -> list[dict]:
        """Các dịp giá đặc biệt sắp tới (mùa du lịch, lễ – tết) để khách biết trước."""
        from datetime import date
        return [{"name": r.name, "start_date": r.start_date, "end_date": r.end_date, "category": r.category_id,
                 "adjust_percent": float(r.adjust_percent)}
                for r in obj.price_rules.filter(end_date__gte=date.today()).order_by("start_date")[:20]]

    def get_categories(self, obj) -> list[dict]:
        cats = [c for c in obj.categories.all() if c.is_active]
        return RoomCategorySerializer(cats, many=True).data


class RoomWriteSerializer(serializers.ModelSerializer):
    """Chủ nhà tạo / sửa phòng. Có thể gửi kèm nhiều ảnh (multipart field 'images')."""

    amenity_ids = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Amenity.objects.all(), source="amenities", required=False
    )
    images = serializers.ListField(
        child=serializers.ImageField(), write_only=True, required=False
    )
    # Khai báo rõ mặc định (form multipart bỏ trống checkbox → không bị hiểu là False)
    allow_pets = serializers.BooleanField(required=False, default=False)
    allow_children = serializers.BooleanField(required=False, default=True)
    accept_vnpay = serializers.BooleanField(required=False, default=True)
    accept_bank_transfer = serializers.BooleanField(required=False, default=False)
    accept_pay_at_property = serializers.BooleanField(required=False, default=False)
    # Không phải cột của căn hộ: áp vào loại phòng mặc định khi tạo / loại phòng duy nhất khi sửa
    tax_rate = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=100,
                                        required=False, write_only=True)
    extra_fee = serializers.DecimalField(max_digits=12, decimal_places=0, min_value=0,
                                         required=False, write_only=True)

    class Meta:
        model = Room
        fields = ["id", "title", "description", "room_type", "address", "city", "map_url",
                  "price_per_night", "cleaning_fee", "max_guests", "bedrooms", "beds",
                  "bathrooms", "amenity_ids", "images", "allow_pets", "allow_children",
                  "accept_vnpay", "accept_bank_transfer", "accept_pay_at_property", "tax_rate", "extra_fee"]

    def validate_map_url(self, url):
        from urllib.parse import urlparse
        if not url:
            return ""
        u = urlparse(url)
        host = (u.hostname or "").lower()
        ok = u.scheme in ("http", "https") and (
            host in ("maps.app.goo.gl", "goo.gl", "maps.google.com", "maps.google.com.vn")
            or (host.endswith("google.com") or host.endswith("google.com.vn")) and u.path.startswith("/maps"))
        if not ok or (host == "goo.gl" and not u.path.startswith("/maps")):
            raise serializers.ValidationError("Hãy dán liên kết Google Maps (google.com/maps/… hoặc maps.app.goo.gl/…).")
        return url

    def validate_images(self, files):
        max_mb = settings.MAX_IMAGE_SIZE_MB
        for f in files:
            if f.size > max_mb * 1024 * 1024:
                raise serializers.ValidationError(f"Ảnh '{f.name}' vượt quá {max_mb}MB.")
        return files

    def validate(self, attrs):
        if self.instance is None and not attrs.get("images"):
            raise serializers.ValidationError({"images": "Cần ít nhất 1 hình ảnh."})
        get = lambda k: attrs.get(k, getattr(self.instance, k, None) if self.instance else
                                  Room._meta.get_field(k).default)
        from django.conf import settings
        on = {"vnpay": get("accept_vnpay"), "bank": get("accept_bank_transfer"),
              "cash": get("accept_pay_at_property")}
        if not any(v for k, v in on.items() if k in settings.ENABLED_PAYMENT_METHODS):
            raise serializers.ValidationError({"accept_bank_transfer":
                "Cần bật ít nhất một phương án thanh toán đang được hệ thống cho phép "
                "(hiện tại: chuyển khoản ngân hàng)." if settings.ENABLED_PAYMENT_METHODS == ["bank"]
                else "Cần bật ít nhất một phương án thanh toán."})
        return attrs

    def to_representation(self, instance):
        return RoomDetailSerializer(instance, context=self.context).data
