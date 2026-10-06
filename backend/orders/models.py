"""Orders, escrow payments, payouts, disputes and reviews. Money is integer US cents."""
from django.conf import settings
from django.db import models


class Order(models.Model):
    class PaymentMethod(models.TextChoices):
        ONLINE = "online", "Online, protected (escrow)"
        CASH = "cash", "Cash at meet-up (deposit online)"
        LAYBY = "layby", "Lay-by"

    class Status(models.TextChoices):
        AWAITING_PAYMENT = "awaiting_payment", "Awaiting payment"
        PAID = "paid", "Paid, held by Swupa"
        HANDED_OVER = "handed_over", "Handed over"
        COMPLETED = "completed", "Completed, seller paid"
        DISPUTED = "disputed", "Disputed"
        REFUNDED = "refunded", "Refunded"
        CANCELLED = "cancelled", "Cancelled"

    class Source(models.TextChoices):
        AUCTION = "auction", "Won auction"
        BUY_NOW = "buy_now", "Buy It Now"
        OFFER = "offer", "Accepted offer"

    listing = models.ForeignKey("marketplace.Listing", on_delete=models.PROTECT, related_name="orders")
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="purchases")
    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sales")
    source = models.CharField(max_length=10, choices=Source.choices)
    price_cents = models.PositiveIntegerField()
    commission_cents = models.PositiveIntegerField()
    payment_method = models.CharField(max_length=10, choices=PaymentMethod.choices, default=PaymentMethod.ONLINE)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AWAITING_PAYMENT)
    handover_code = models.CharField(max_length=4)
    pay_by = models.DateTimeField()
    paid_at = models.DateTimeField(null=True, blank=True)
    handed_over_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.pk}: {self.listing} to {self.buyer}"

    @property
    def amount_due_online_cents(self):
        """What the buyer pays through the app: everything, or just the deposit for cash sales."""
        if self.payment_method == self.PaymentMethod.CASH:
            return self.commission_cents
        return self.price_cents

    @property
    def cash_at_meetup_cents(self):
        if self.payment_method == self.PaymentMethod.CASH:
            return self.price_cents - self.commission_cents
        return 0

    @property
    def seller_payout_cents(self):
        if self.payment_method == self.PaymentMethod.CASH:
            return 0  # the seller already holds the cash
        return self.price_cents - self.commission_cents


class Payment(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"

    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="payments")
    provider = models.CharField(max_length=20, default="paynow")
    method = models.CharField(max_length=20, help_text="ecocash, onemoney, innbucks, card…")
    amount_cents = models.PositiveIntegerField()
    reference = models.CharField(max_length=100, unique=True, help_text="Provider reference; makes webhooks idempotent.")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    raw_response = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Payout(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SENT = "sent", "Sent"
        FAILED = "failed", "Failed"

    order = models.OneToOneField(Order, on_delete=models.PROTECT, related_name="payout")
    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="payouts")
    amount_cents = models.PositiveIntegerField()
    destination = models.CharField(max_length=40, help_text="e.g. the seller's EcoCash number")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    reference = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class SellerLedgerEntry(models.Model):
    """Prepaid balance for sellers taking cash without a buyer deposit (the InDrive-style fallback)."""

    class Kind(models.TextChoices):
        TOP_UP = "top_up", "Top-up"
        COMMISSION = "commission", "Commission on cash sale"
        ADJUSTMENT = "adjustment", "Adjustment"

    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="ledger")
    kind = models.CharField(max_length=12, choices=Kind.choices)
    amount_cents = models.IntegerField(help_text="Positive adds to the balance, negative takes from it.")
    order = models.ForeignKey(Order, null=True, blank=True, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)


class Dispute(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        REFUNDED = "refunded", "Resolved: buyer refunded"
        RELEASED = "released", "Resolved: seller paid"

    order = models.OneToOneField(Order, on_delete=models.PROTECT, related_name="dispute")
    opened_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    reason = models.TextField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    resolution_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)


class Review(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="reviews")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews_written")
    subject = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews_received")
    rating = models.PositiveSmallIntegerField(choices=[(i, str(i)) for i in range(1, 6)])
    comment = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["order", "author"], name="one_review_per_side")]
