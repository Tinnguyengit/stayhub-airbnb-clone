from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ["txn_ref", "booking", "user", "amount", "method", "status", "paid_at"]
    list_filter = ["status", "method"]
    search_fields = ["txn_ref", "transaction_no", "user__email"]
    readonly_fields = ["raw_response"]
