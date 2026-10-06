from rest_framework import serializers

from .models import Bid, Category, Listing


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug", "parent"]


class BidSerializer(serializers.ModelSerializer):
    bidder = serializers.SerializerMethodField()

    class Meta:
        model = Bid
        fields = ["amount_cents", "is_automatic", "created_at", "bidder"]

    def get_bidder(self, bid):
        # Show bidders as initials only, never full names.
        name = bid.bidder.get_full_name() or bid.bidder.username
        return "".join(part[0] for part in name.split()[:2]).upper()


class ListingSerializer(serializers.ModelSerializer):
    seller_name = serializers.CharField(source="seller.get_full_name", read_only=True)
    seller_verified = serializers.BooleanField(source="seller.is_verified_seller", read_only=True)
    reserve_met = serializers.BooleanField(read_only=True)

    class Meta:
        model = Listing
        fields = [
            "id", "title", "description", "condition", "city", "format", "status", "currency",
            "start_price_cents", "current_price_cents", "bid_count", "reserve_met", "buy_now_price_cents",
            "is_negotiable", "starts_at", "ends_at", "category", "seller", "seller_name", "seller_verified",
            "created_at",
        ]
        read_only_fields = ["status", "current_price_cents", "bid_count", "seller", "created_at"]


class PlaceBidSerializer(serializers.Serializer):
    max_cents = serializers.IntegerField(min_value=1)
