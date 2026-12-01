from django.contrib import admin

from .models import Amenity, BlockedDate, Room, RoomCategory, RoomImage, RoomUnit


class RoomImageInline(admin.TabularInline):
    model = RoomImage
    extra = 0


class RoomCategoryInline(admin.TabularInline):
    model = RoomCategory
    extra = 0


class RoomUnitInline(admin.TabularInline):
    model = RoomUnit
    extra = 0


@admin.register(RoomCategory)
class RoomCategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "room", "kind", "price_per_night", "max_guests", "is_active"]
    inlines = [RoomUnitInline]


class BlockedDateInline(admin.TabularInline):
    model = BlockedDate
    extra = 0


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ["title", "host", "city", "price_per_night", "status", "created_at"]
    list_filter = ["status", "room_type", "city"]
    search_fields = ["title", "city", "host__email"]
    inlines = [RoomCategoryInline, RoomImageInline, BlockedDateInline]
    filter_horizontal = ["amenities"]
    actions = ["approve"]

    @admin.action(description="Duyệt các phòng đã chọn")
    def approve(self, request, queryset):
        queryset.update(status=Room.Status.APPROVED)


admin.site.register(Amenity)
