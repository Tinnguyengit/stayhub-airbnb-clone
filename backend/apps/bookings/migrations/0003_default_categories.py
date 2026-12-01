"""Dữ liệu cũ: mỗi căn hộ chưa có loại phòng → tạo 1 loại phòng mặc định + 1 phòng cụ thể,
gắn các đơn đặt phòng cũ vào loại phòng đó."""
from django.db import migrations


def forwards(apps, schema_editor):
    Room = apps.get_model("rooms", "Room")
    RoomCategory = apps.get_model("rooms", "RoomCategory")
    RoomUnit = apps.get_model("rooms", "RoomUnit")
    Booking = apps.get_model("bookings", "Booking")
    for room in Room.objects.all():
        if RoomCategory.objects.filter(room=room).exists():
            continue
        cat = RoomCategory.objects.create(
            room=room, name="Nguyên căn" if room.room_type == "entire" else "Phòng tiêu chuẩn",
            kind="entire" if room.room_type == "entire" else "double",
            price_per_night=room.price_per_night, max_guests=room.max_guests)
        RoomUnit.objects.create(category=cat, code="P01")
        Booking.objects.filter(room=room, category__isnull=True).update(category=cat)


class Migration(migrations.Migration):
    dependencies = [
        ("bookings", "0002_booking_adults_booking_assigned_at_booking_category_and_more"),
        ("rooms", "0002_room_accept_bank_transfer_and_more"),
    ]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
