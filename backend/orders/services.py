"""Order lifecycle: create → pay (escrow) → hand over with code → complete or dispute."""
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import Dispute, Order, Payment, Payout, SellerLedgerEntry


class OrderError(Exception):
    """A rule of the order flow was broken; the message is safe to show the user."""


def commission_for(price_cents):
    """Swupa's fee in cents, rounded half up. 8% of US$150.00 is US$12.00."""
    bps = settings.SWUPA["COMMISSION_BPS"]
    return (price_cents * bps + 5000) // 10000


def new_handover_code():
    return f"{secrets.randbelow(10_000):04d}"


def create_order(*, listing, buyer, price_cents, source, payment_method=Order.PaymentMethod.ONLINE):
    if buyer == listing.seller:
        raise OrderError("You can't buy your own item.")
    return Order.objects.create(
        listing=listing,
        buyer=buyer,
        seller=listing.seller,
        source=source,
        price_cents=price_cents,
        commission_cents=commission_for(price_cents),
        payment_method=payment_method,
        handover_code=new_handover_code(),
        pay_by=timezone.now() + timedelta(hours=settings.SWUPA["PAYMENT_WINDOW_HOURS"]),
    )


@transaction.atomic
def record_payment(*, order, reference, method, amount_cents, succeeded, raw=None):
    """Handle a payment-provider callback. Safe to call twice with the same reference."""
    payment, created = Payment.objects.select_for_update().get_or_create(
        reference=reference,
        defaults={"order": order, "method": method, "amount_cents": amount_cents, "raw_response": raw or {}},
    )
    if not created and payment.status != Payment.Status.PENDING:
        return payment  # already processed: a repeated webhook changes nothing

    order = Order.objects.select_for_update().get(pk=order.pk)
    if not succeeded:
        payment.status = Payment.Status.FAILED
        payment.save(update_fields=["status"])
        return payment
    if amount_cents < order.amount_due_online_cents:
        payment.status = Payment.Status.FAILED
        payment.save(update_fields=["status"])
        raise OrderError("Payment is less than the amount due.")

    payment.status = Payment.Status.SUCCEEDED
    payment.save(update_fields=["status"])
    if order.status == Order.Status.AWAITING_PAYMENT:
        order.status = Order.Status.PAID
        order.paid_at = timezone.now()
        order.save(update_fields=["status", "paid_at"])
    return payment


@transaction.atomic
def confirm_handover(*, order, seller, code):
    """The seller types the buyer's 4-digit code at the meet-up."""
    order = Order.objects.select_for_update().get(pk=order.pk)
    if seller != order.seller:
        raise OrderError("Only the seller can confirm the handover.")
    if order.status != Order.Status.PAID:
        raise OrderError("This order isn't ready for handover.")
    if not secrets.compare_digest(code.strip(), order.handover_code):
        raise OrderError("That code doesn't match. Ask the buyer to check it.")
    order.status = Order.Status.HANDED_OVER
    order.handed_over_at = timezone.now()
    order.save(update_fields=["status", "handed_over_at"])
    return order


@transaction.atomic
def open_dispute(*, order, buyer, reason):
    order = Order.objects.select_for_update().get(pk=order.pk)
    if buyer != order.buyer:
        raise OrderError("Only the buyer can open a dispute.")
    if order.status not in (Order.Status.PAID, Order.Status.HANDED_OVER):
        raise OrderError("This order can't be disputed.")
    if order.status == Order.Status.HANDED_OVER:
        window = timedelta(hours=settings.SWUPA["DISPUTE_WINDOW_HOURS"])
        if timezone.now() > order.handed_over_at + window:
            raise OrderError("The 48-hour window to report a problem has passed.")
    order.status = Order.Status.DISPUTED
    order.save(update_fields=["status"])
    return Dispute.objects.create(order=order, opened_by=buyer, reason=reason)


@transaction.atomic
def complete_order(order, *, payout_destination=""):
    """Release escrow: mark complete and queue the seller's payout (none for cash sales)."""
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.status not in (Order.Status.HANDED_OVER, Order.Status.DISPUTED):
        raise OrderError("Only a handed-over or disputed order can be completed.")
    order.status = Order.Status.COMPLETED
    order.completed_at = timezone.now()
    order.save(update_fields=["status", "completed_at"])
    if order.seller_payout_cents:
        Payout.objects.get_or_create(
            order=order,
            defaults={
                "seller": order.seller,
                "amount_cents": order.seller_payout_cents,
                "destination": payout_destination,
            },
        )
    return order


@transaction.atomic
def resolve_dispute(*, dispute, refund_buyer, note=""):
    """Admin decision after reviewing evidence from both sides."""
    dispute = Dispute.objects.select_for_update().get(pk=dispute.pk)
    if dispute.status != Dispute.Status.OPEN:
        raise OrderError("This dispute is already resolved.")
    dispute.resolution_note = note
    dispute.resolved_at = timezone.now()
    if refund_buyer:
        dispute.status = Dispute.Status.REFUNDED
        order = Order.objects.select_for_update().get(pk=dispute.order_id)
        order.status = Order.Status.REFUNDED
        order.save(update_fields=["status"])
        # The refund itself is sent through the payment provider by the payments integration.
    else:
        dispute.status = Dispute.Status.RELEASED
        complete_order(dispute.order)
    dispute.save(update_fields=["status", "resolution_note", "resolved_at"])
    return dispute


def release_due_orders(now=None):
    """Run every few minutes: complete handed-over orders whose dispute window has closed."""
    now = now or timezone.now()
    cutoff = now - timedelta(hours=settings.SWUPA["DISPUTE_WINDOW_HOURS"])
    due = Order.objects.filter(status=Order.Status.HANDED_OVER, handed_over_at__lte=cutoff)
    released = 0
    for order in due:
        complete_order(order)
        released += 1
    return released


def seller_balance_cents(seller):
    from django.db.models import Sum

    return SellerLedgerEntry.objects.filter(seller=seller).aggregate(total=Sum("amount_cents"))["total"] or 0
