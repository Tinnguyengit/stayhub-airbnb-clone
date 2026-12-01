from rest_framework import serializers

from apps.accounts.serializers import PublicUserSerializer
from apps.bookings.models import Booking

from .models import Review


class ReviewSerializer(serializers.ModelSerializer):
    guest = PublicUserSerializer(read_only=True)
    room_title = serializers.CharField(source="room.title", read_only=True)
    booking_id = serializers.PrimaryKeyRelatedField(
        source="booking", queryset=Booking.objects.all(), write_only=True)

    class Meta:
        model = Review
        fields = ["id", "booking_id", "room", "room_title", "guest", "rating", "comment",
                  "host_reply", "replied_at", "is_visible", "created_at"]
        read_only_fields = ["id", "room", "host_reply", "replied_at", "is_visible", "created_at"]

    def validate(self, attrs):
        booking = attrs["booking"]
        user = self.context["request"].user
        if booking.guest_id != user.id:
            raise serializers.ValidationError("Bạn chỉ được đánh giá đơn đặt phòng của mình.")
        if booking.status != Booking.Status.COMPLETED:
            raise serializers.ValidationError("Chỉ được đánh giá sau khi đã hoàn thành kỳ ở.")
        if Review.objects.filter(booking=booking).exists():
            raise serializers.ValidationError("Đơn này đã được đánh giá.")
        return attrs

    def create(self, validated_data):
        booking = validated_data["booking"]
        return Review.objects.create(room=booking.room, guest=booking.guest, **validated_data)


class ReplySerializer(serializers.Serializer):
    reply = serializers.CharField(max_length=2000)
