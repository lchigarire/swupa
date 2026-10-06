from django.contrib import admin

from .models import Bid, Category, Listing, ListingPhoto, MaxBid, Offer, Watch


class PhotoInline(admin.TabularInline):
    model = ListingPhoto
    extra = 0


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ("title", "seller", "format", "status", "current_price_cents", "buy_now_price_cents", "ends_at")
    list_filter = ("format", "status", "category", "city")
    search_fields = ("title", "imei", "seller__username")
    inlines = [PhotoInline]


admin.site.register(Category)
admin.site.register(Bid)
admin.site.register(MaxBid)
admin.site.register(Offer)
admin.site.register(Watch)
