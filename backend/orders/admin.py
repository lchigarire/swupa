from django.contrib import admin

from .models import Dispute, Order, Payment, Payout, Review, SellerLedgerEntry


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "listing", "buyer", "seller", "price_cents", "payment_method", "status", "created_at")
    list_filter = ("status", "payment_method", "source")
    exclude = ("handover_code",)  # staff never need to see a buyer's code


@admin.register(Dispute)
class DisputeAdmin(admin.ModelAdmin):
    list_display = ("order", "opened_by", "status", "created_at")
    list_filter = ("status",)


admin.site.register(Payment)
admin.site.register(Payout)
admin.site.register(Review)
admin.site.register(SellerLedgerEntry)
