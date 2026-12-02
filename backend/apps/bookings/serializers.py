from rest_framework import serializers

from apps.accounts.serializers import PublicUserSerializer
from apps.rooms.serializers import RoomListSerializer

from .models import Booking


class BookingCreateSerializer(serializers.Serializer):
    room_id = serializers.IntegerField()
    category_id = serializers.IntegerField(required=False, allow_null=True)
    check_in = serializers.DateField()
    check_out = serializers.DateField()
    num_guests = serializers.IntegerField(min_value=1, required=False)   # tương thích cũ
    adults = serializers.IntegerField(min_value=1, required=False)
    children = serializers.IntegerField(min_value=0, max_value=10, default=0)
    has_pets = serializers.BooleanField(default=False)
    rooms = serializers.IntegerField(min_value=1, max_value=10, default=1)
    payment_method = serializers.ChoiceField(choices=Booking.PaymentMethod.choices, required=False)
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)


class BookingSerializer(serializers.ModelSerializer):
    room = RoomListSerializer(read_only=True)
    category = serializers.SerializerMethodField()
    unit = serializers.SerializerMethodField()
    units = serializers.SerializerMethodField()
    payment_method_display = serializers.CharField(source="get_payment_method_display", read_only=True)
    hold_expires_at = serializers.DateTimeField(read_only=True)
    guest = PublicUserSerializer(read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    can_review = serializers.BooleanField(read_only=True)
    payment = serializers.SerializerMethodField()
    review_id = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = ["id", "room", "guest", "category", "unit", "units", "rooms_count", "check_in", "check_out",
                  "num_guests", "adults", "children", "has_pets", "nights",
                  "price_per_night", "cleaning_fee", "service_fee", "extra_fee", "tax_amount", "total_price",
                  "status", "status_display", "payment_method", "payment_method_display",
                  "hold_expires_at", "note", "cancel_reason", "can_review",
                  "payment", "review_id", "created_at", "confirmed_at", "assigned_at", "checked_out_at",
                  "cancelled_at"]

    def get_category(self, obj) -> dict | None:
        c = obj.category
        return {"id": c.id, "name": c.name, "kind": c.kind} if c else None

    def get_unit(self, obj) -> dict | None:
        u = obj.unit
        return {"id": u.id, "code": u.code, "floor": u.floor} if u else None

    def get_units(self, obj) -> list[dict]:
        us = sorted(obj.units.all(), key=lambda u: u.code) or ([obj.unit] if obj.unit else [])
        back = {u.id for u in obj.returned_units.all()}
        return [{"id": u.id, "code": u.code, "floor": u.floor, "returned": u.id in back} for u in us]

    def get_payment(self, obj) -> dict | None:
        p = obj.payments.order_by("-created_at").first()
        if not p:
            return None
        return {"id": p.id, "status": p.status, "method": p.method, "amount": int(p.amount),
                "refund_amount": int(p.refund_amount), "paid_at": p.paid_at,
                "transaction_no": p.transaction_no, "bank_code": p.bank_code}

    def get_review_id(self, obj) -> int | None:
        return getattr(getattr(obj, "review", None), "id", None)


class ReasonSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True)
