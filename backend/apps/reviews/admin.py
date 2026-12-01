from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ["room", "guest", "rating", "is_visible", "created_at"]
    list_filter = ["rating", "is_visible"]
    search_fields = ["comment", "room__title", "guest__email"]
