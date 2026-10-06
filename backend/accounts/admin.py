from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import SellerVerification, User


@admin.register(User)
class SwupaUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Swupa", {"fields": ("phone", "city", "is_verified_seller", "preferred_language")}),)
    list_display = ("username", "phone", "city", "is_verified_seller", "is_staff")
    search_fields = ("username", "phone", "first_name", "last_name")


@admin.register(SellerVerification)
class SellerVerificationAdmin(admin.ModelAdmin):
    list_display = ("user", "status", "submitted_at", "reviewed_at")
    list_filter = ("status",)
