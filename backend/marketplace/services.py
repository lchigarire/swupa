"""Bidding, Buy It Now and negotiation rules.

Every function that changes a listing locks its row first (select_for_update), so two
bids arriving in the same millisecond are processed one after the other. On PostgreSQL
this is a real row lock; SQLite serialises whole transactions instead.
"""
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from orders.models import Order
from orders.services import create_order

from .models import Bid, Listing, MaxBid, Offer


class MarketplaceError(Exception):
    """A rule was broken; the message is safe to show the user."""


# --- Bidding ---------------------------------------------------------------

# (price below, increment): how much the next bid must beat the current price by.
INCREMENTS = [
    (1_000, 25),  # under US$10: US$0.25
    (5_000, 100),  # under US$50: US$1
    (20_000, 200),  # under US$200: US$2
    (50_000, 500),  # under US$500: US$5
    (200_000, 1_000),  # under US$2,000: US$10
]
TOP_INCREMENT = 2_500  # US$25 from US$2,000 up


def bid_increment(price_cents):
    for below, step in INCREMENTS:
        if price_cents < below:
            return step
    return TOP_INCREMENT


def minimum_next_bid(listing):
    if listing.bid_count == 0:
        return listing.start_price_cents
    return listing.current_price_cents + bid_increment(listing.current_price_cents)


def _visible_price(listing, leader_max, runner_up_max):
    """The price shown: just enough to beat the runner-up, never above the leader's max."""
    if runner_up_max is None:
        price = listing.start_price_cents
    else:
        price = min(leader_max, runner_up_max + bid_increment(runner_up_max))
    # If the leader's max covers the reserve, jump straight to it so the reserve shows as met.
    reserve = listing.reserve_price_cents
    if reserve and leader_max >= reserve and price < reserve:
        price = reserve
    return price


@transaction.atomic
def place_bid(*, listing_id, bidder, max_cents, now=None):
    """Place (or raise) a bidder's maximum and update the visible price.

    Returns the updated Listing. The bidder sees whether they lead via listing.high_bidder.
    """
    now = now or timezone.now()
    listing = Listing.objects.select_for_update().get(pk=listing_id)

    if listing.format != Listing.Format.AUCTION:
        raise MarketplaceError("This item isn't an auction.")
    if listing.status != Listing.Status.ACTIVE or (listing.ends_at and listing.ends_at <= now):
        raise MarketplaceError("This auction has ended.")
    if bidder == listing.seller:
        raise MarketplaceError("You can't bid on your own item.")

    existing = MaxBid.objects.filter(listing=listing, bidder=bidder).first()
    is_leader = listing.high_bidder_id == bidder.pk

    if is_leader:
        if max_cents <= existing.max_cents:
            raise MarketplaceError("To raise your maximum, enter more than your current maximum.")
    elif max_cents < minimum_next_bid(listing):
        raise MarketplaceError(f"Bid at least US${minimum_next_bid(listing) / 100:,.2f}.")

    if existing:
        existing.max_cents = max_cents
        existing.save(update_fields=["max_cents", "updated_at"])
    else:
        MaxBid.objects.create(listing=listing, bidder=bidder, max_cents=max_cents)

    # Highest max wins; on a tie, whoever set it first.
    ranked = list(MaxBid.objects.filter(listing=listing).order_by("-max_cents", "created_at", "id")[:2])
    leader = ranked[0]
    runner_up_max = ranked[1].max_cents if len(ranked) > 1 else None
    old_price = listing.current_price_cents
    new_price = _visible_price(listing, leader.max_cents, runner_up_max)

    if not is_leader and leader.bidder_id != bidder.pk:
        # The challenger lost to the leader's proxy: record their bid, then the automatic reply.
        Bid.objects.create(listing=listing, bidder=bidder, amount_cents=max_cents)
        Bid.objects.create(listing=listing, bidder=leader.bidder, amount_cents=new_price, is_automatic=True)
        listing.bid_count += 2
    elif new_price != old_price or listing.bid_count == 0:
        Bid.objects.create(listing=listing, bidder=leader.bidder, amount_cents=new_price)
        listing.bid_count += 1

    listing.current_price_cents = new_price
    listing.high_bidder_id = leader.bidder_id

    # Anti-sniping: a bid in the final window extends the auction.
    window = timedelta(seconds=settings.SWUPA["ANTI_SNIPE_WINDOW_SECONDS"])
    if listing.ends_at and listing.ends_at - now <= window:
        listing.ends_at = now + timedelta(seconds=settings.SWUPA["ANTI_SNIPE_EXTENSION_SECONDS"])

    listing.save(update_fields=["current_price_cents", "high_bidder", "bid_count", "ends_at", "updated_at"])
    return listing


@transaction.atomic
def close_auction(*, listing_id, now=None):
    """Called by a scheduled job when ends_at passes. Returns the Order, or None if unsold."""
    now = now or timezone.now()
    listing = Listing.objects.select_for_update().get(pk=listing_id)
    if listing.status != Listing.Status.ACTIVE or listing.ends_at > now:
        return None
    if listing.high_bidder is None or not listing.reserve_met:
        listing.status = Listing.Status.ENDED
        listing.save(update_fields=["status", "updated_at"])
        return None
    listing.status = Listing.Status.SOLD
    listing.save(update_fields=["status", "updated_at"])
    return create_order(
        listing=listing, buyer=listing.high_bidder, price_cents=listing.current_price_cents, source=Order.Source.AUCTION
    )


# --- Buy It Now --------------------------------------------------------------


@transaction.atomic
def buy_now(*, listing_id, buyer, payment_method=Order.PaymentMethod.ONLINE, now=None):
    now = now or timezone.now()
    listing = Listing.objects.select_for_update().get(pk=listing_id)
    if listing.buy_now_price_cents is None:
        raise MarketplaceError("This item has no Buy It Now price.")
    if listing.status != Listing.Status.ACTIVE or (listing.ends_at and listing.ends_at <= now):
        raise MarketplaceError("This item is no longer available.")
    if listing.format == Listing.Format.AUCTION and listing.reserve_met and listing.bid_count > 0:
        raise MarketplaceError("Buy It Now closed once bidding passed the reserve.")
    listing.status = Listing.Status.SOLD
    listing.save(update_fields=["status", "updated_at"])
    return create_order(
        listing=listing,
        buyer=buyer,
        price_cents=listing.buy_now_price_cents,
        source=Order.Source.BUY_NOW,
        payment_method=payment_method,
    )


# --- Negotiation ---------------------------------------------------------------


def _expiry(now):
    return now + timedelta(hours=settings.SWUPA["OFFER_EXPIRY_HOURS"])


@transaction.atomic
def make_offer(*, listing_id, buyer, amount_cents, swap_item="", message="", now=None):
    """A buyer opens a negotiation (round 1). Applies the seller's automatic accept/decline rules."""
    now = now or timezone.now()
    listing = Listing.objects.select_for_update().get(pk=listing_id)
    if listing.format != Listing.Format.FIXED or not listing.is_negotiable:
        raise MarketplaceError("This item isn't open to offers.")
    if listing.status != Listing.Status.ACTIVE:
        raise MarketplaceError("This item is no longer available.")
    if buyer == listing.seller:
        raise MarketplaceError("You can't make an offer on your own item.")
    if Offer.objects.filter(listing=listing, buyer=buyer, status=Offer.Status.PENDING, expires_at__gt=now).exists():
        raise MarketplaceError("You already have an offer waiting for a reply.")

    offer = Offer.objects.create(
        listing=listing, buyer=buyer, amount_cents=amount_cents, swap_item=swap_item, message=message,
        expires_at=_expiry(now),
    )
    if not swap_item:  # automatic rules only judge plain cash offers
        if listing.auto_decline_below_cents and amount_cents < listing.auto_decline_below_cents:
            offer.status = Offer.Status.DECLINED
            offer.save(update_fields=["status"])
        elif listing.auto_accept_from_cents and amount_cents >= listing.auto_accept_from_cents:
            return _accept(offer, listing)
    return offer


@transaction.atomic
def respond_to_offer(*, offer_id, responder, action, counter_cents=None, message="", now=None):
    """action: "accept", "decline" or "counter". Returns the Order on accept, else the Offer."""
    now = now or timezone.now()
    offer = Offer.objects.select_for_update().select_related("listing").get(pk=offer_id)
    listing = Listing.objects.select_for_update().get(pk=offer.listing_id)

    # The other side of whoever made this offer must respond.
    expected = offer.buyer if offer.from_seller else listing.seller
    if responder != expected:
        raise MarketplaceError("It's not your turn to respond to this offer.")
    if offer.status != Offer.Status.PENDING:
        raise MarketplaceError("This offer has already been answered.")
    if offer.expires_at <= now:
        offer.status = Offer.Status.EXPIRED
        offer.save(update_fields=["status"])
        raise MarketplaceError("This offer has expired.")
    if listing.status != Listing.Status.ACTIVE:
        raise MarketplaceError("This item is no longer available.")

    if action == "accept":
        return _accept(offer, listing)
    if action == "decline":
        offer.status = Offer.Status.DECLINED
        offer.save(update_fields=["status"])
        return offer
    if action == "counter":
        if counter_cents is None:
            raise MarketplaceError("Enter your counter-offer.")
        next_round = offer.round + (1 if offer.from_seller else 0)  # a round = buyer offer + seller reply
        if next_round > settings.SWUPA["MAX_OFFER_ROUNDS"] or (
            offer.from_seller and offer.round >= settings.SWUPA["MAX_OFFER_ROUNDS"]
        ):
            raise MarketplaceError("That was the final round. Accept or decline.")
        offer.status = Offer.Status.COUNTERED
        offer.save(update_fields=["status"])
        return Offer.objects.create(
            listing=listing,
            buyer=offer.buyer,
            from_seller=not offer.from_seller,
            round=next_round,
            amount_cents=counter_cents,
            message=message,
            parent=offer,
            expires_at=_expiry(now),
        )
    raise MarketplaceError("Unknown action.")


def _accept(offer, listing):
    """Accepting is binding: the item is sold and the buyer must pay within the payment window."""
    offer.status = Offer.Status.ACCEPTED
    offer.save(update_fields=["status"])
    Offer.objects.filter(listing=listing, status=Offer.Status.PENDING).exclude(pk=offer.pk).update(
        status=Offer.Status.DECLINED
    )
    listing.status = Listing.Status.SOLD
    listing.save(update_fields=["status", "updated_at"])
    return create_order(listing=listing, buyer=offer.buyer, price_cents=offer.amount_cents, source=Order.Source.OFFER)
