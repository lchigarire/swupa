from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from marketplace.views import CategoryViewSet, ListingViewSet

router = DefaultRouter()
router.register("categories", CategoryViewSet)
router.register("listings", ListingViewSet, basename="listing")

admin.site.site_header = "Swupa admin"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include(router.urls)),
]
