"""Listings, bids and offers. All money is stored as integer US cents."""
from django.conf import settings
from django.db import models
from django.utils import timezone


class Category(models.Model):
    name = models.CharField(max_length=60)
    slug = models.SlugField(unique=True)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="children")

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Listing(models.Model):
    class Format(models.TextChoices):
        AUCTION = "auction", "Auction"
        FIXED = "fixed", "Fixed price"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        ACTIVE = "active", "Active"
        SOLD = "sold", "Sold"
        ENDED = "ended", "Ended unsold"
        CANCELLED = "cancelled", "Cancelled"

    class Condition(models.TextChoices):
        NEW = "new", "New"
        LIKE_NEW = "like_new", "Used, like new"
        EXCELLENT = "excellent", "Used, excellent"
        GOOD = "good", "Used, good"
        FAIR = "fair", "Used, fair"
        PARTS = "parts", "For parts"

    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="listings")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="listings")
    title = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    condition = models.CharField(max_length=12, choices=Condition.choices, default=Condition.GOOD)
    imei = models.CharField(max_length=20, blank=True, help_text="Phones only; checked against stolen-phone reports.")
    city = models.CharField(max_length=60, default="Harare")
    format = models.CharField(max_length=10, choices=Format.choices)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    currency = models.CharField(max_length=3, default="USD")

    # Auction pricing
    start_price_cents = models.PositiveIntegerField(null=True, blank=True)
    reserve_price_cents = models.PositiveIntegerField(null=True, blank=True)
    current_price_cents = models.PositiveIntegerField(null=True, blank=True)
    bid_count = models.PositiveIntegerField(default=0)
    high_bidder = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)

    # Buy It Now: the only price on a fixed listing; optional on an auction
    buy_now_price_cents = models.PositiveIntegerField(null=True, blank=True)

    # Negotiation (fixed-price listings)
    is_negotiable = models.BooleanField(default=False)
    auto_decline_below_cents = models.PositiveIntegerField(null=True, blank=True)
    auto_accept_from_cents = models.PositiveIntegerField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["ends_at", "-created_at"]
        indexes = [models.Index(fields=["status", "ends_at"]), models.Index(fields=["category", "status"])]
        constraints = [
            models.CheckConstraint(
                name="auction_has_start_price",
                condition=~models.Q(format="auction") | models.Q(start_price_cents__isnull=False),
            ),
            models.CheckConstraint(
                name="fixed_has_buy_now_price",
                condition=~models.Q(format="fixed") | models.Q(buy_now_price_cents__isnull=False),
            ),
        ]

    def __str__(self):
        return self.title

    @property
    def is_open(self):
        if self.status != self.Status.ACTIVE:
            return False
        return self.ends_at is None or self.ends_at > timezone.now()

    @property
    def reserve_met(self):
        if self.reserve_price_cents is None:
            return True
        return (self.current_price_cents or 0) >= self.reserve_price_cents


class ListingPhoto(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to="listings/")
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position"]


class MaxBid(models.Model):
    """A bidder's private maximum. Swupa bids on their behalf up to this amount (proxy bidding)."""

    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="max_bids")
    bidder = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="max_bids")
    max_cents = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)  # earlier max wins a tie
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["listing", "bidder"], name="one_max_bid_per_bidder")]


class Bid(models.Model):
    """The public bid history: one row each time the visible price moves."""

    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="bids")
    bidder = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bids")
    amount_cents = models.PositiveIntegerField()
    is_automatic = models.BooleanField(default=False, help_text="Placed by proxy bidding, not by hand.")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class Offer(models.Model):
    """One step in a negotiation: a buyer offer or a seller counter, up to MAX_OFFER_ROUNDS each way."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"
        COUNTERED = "countered", "Countered"
        EXPIRED = "expired", "Expired"

    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="offers")
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="offers")
    from_seller = models.BooleanField(default=False)
    round = models.PositiveSmallIntegerField(default=1)
    amount_cents = models.PositiveIntegerField()
    swap_item = models.CharField(
        max_length=200, blank=True, help_text='Swap-plus-cash, e.g. "iPhone 11, 64 GB" offered with the cash amount.'
    )
    message = models.CharField(max_length=300, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="counters")
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class Watch(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="watchers")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="watching")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["listing", "user"], name="one_watch_per_user")]
