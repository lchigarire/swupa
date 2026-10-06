from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from . import services
from .models import Category, Listing
from .serializers import BidSerializer, CategorySerializer, ListingSerializer, PlaceBidSerializer


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class ListingViewSet(viewsets.ReadOnlyModelViewSet):
    """Browse active listings. Filters: ?category=<id>&city=Harare&format=auction"""

    serializer_class = ListingSerializer

    def get_queryset(self):
        qs = Listing.objects.filter(status=Listing.Status.ACTIVE).select_related("seller")
        params = self.request.query_params
        if params.get("category"):
            qs = qs.filter(category_id=params["category"])
        if params.get("city"):
            qs = qs.filter(city__iexact=params["city"])
        if params.get("format"):
            qs = qs.filter(format=params["format"])
        return qs

    @action(detail=True, methods=["get"])
    def bids(self, request, pk=None):
        listing = self.get_object()
        return Response(BidSerializer(listing.bids.select_related("bidder")[:50], many=True).data)

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAuthenticated])
    def bid(self, request, pk=None):
        data = PlaceBidSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        try:
            listing = services.place_bid(listing_id=pk, bidder=request.user, max_cents=data.validated_data["max_cents"])
        except services.MarketplaceError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            {
                "you_lead": listing.high_bidder_id == request.user.pk,
                "current_price_cents": listing.current_price_cents,
                "ends_at": listing.ends_at,
            }
        )

    @action(detail=True, methods=["post"], url_path="buy-now", permission_classes=[permissions.IsAuthenticated])
    def buy_now(self, request, pk=None):
        try:
            order = services.buy_now(listing_id=pk, buyer=request.user)
        except services.MarketplaceError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"order_id": order.pk, "amount_due_cents": order.amount_due_online_cents}, status=201)
