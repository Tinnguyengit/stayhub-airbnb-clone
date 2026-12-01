from django.contrib import admin

from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ["id", "room", "guest", "check_in", "check_out", "total_price", "status"]
    list_filter = ["status"]
    search_fields = ["room__title", "guest__email"]
    date_hierarchy = "check_in"
