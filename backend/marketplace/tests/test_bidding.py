from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from marketplace import services
from marketplace.models import Listing
from orders.models import Order

from .factories import auction, user


class BidIncrementTests(TestCase):
    def test_increments_grow_with_price(self):
        self.assertEqual(services.bid_increment(900), 25)
        self.assertEqual(services.bid_increment(4_999), 100)
        self.assertEqual(services.bid_increment(31_000), 500)
        self.assertEqual(services.bid_increment(500_000), 2_500)


class ProxyBiddingTests(TestCase):
    def setUp(self):
        self.seller, self.ann, self.ben = user("seller"), user("ann"), user("ben")
        self.listing = auction(self.seller, start=10_000)  # US$100

    def bid(self, who, cents):
        return services.place_bid(listing_id=self.listing.pk, bidder=who, max_cents=cents)

    def test_first_bid_shows_start_price_not_the_maximum(self):
        listing = self.bid(self.ann, 30_000)
        self.assertEqual(listing.current_price_cents, 10_000)
        self.assertEqual(listing.high_bidder, self.ann)
        self.assertEqual(listing.bid_count, 1)

    def test_challenger_below_leaders_max_loses_and_price_rises_one_step(self):
        self.bid(self.ann, 30_000)
        listing = self.bid(self.ben, 20_000)
        self.assertEqual(listing.high_bidder, self.ann)
        self.assertEqual(listing.current_price_cents, 20_000 + 500)  # US$200 + US$5 step
        self.assertEqual(listing.bid_count, 3)

    def test_challenger_above_leaders_max_takes_the_lead(self):
        self.bid(self.ann, 30_000)
        listing = self.bid(self.ben, 40_000)
        self.assertEqual(listing.high_bidder, self.ben)
        self.assertEqual(listing.current_price_cents, 30_500)

    def test_price_never_exceeds_the_winners_maximum(self):
        self.bid(self.ann, 30_000)
        listing = self.bid(self.ben, 30_200)  # beats Ann by less than one step
        self.assertEqual(listing.high_bidder, self.ben)
        self.assertEqual(listing.current_price_cents, 30_200)

    def test_tie_goes_to_whoever_bid_first(self):
        self.bid(self.ann, 30_000)
        listing = self.bid(self.ben, 30_000)
        self.assertEqual(listing.high_bidder, self.ann)
        self.assertEqual(listing.current_price_cents, 30_000)

    def test_bid_below_minimum_is_rejected(self):
        self.bid(self.ann, 30_000)
        self.bid(self.ben, 20_000)  # price now US$205
        with self.assertRaisesMessage(services.MarketplaceError, "Bid at least US$210.00"):
            self.bid(self.ben, 20_600)

    def test_seller_cannot_bid(self):
        with self.assertRaises(services.MarketplaceError):
            self.bid(self.seller, 50_000)

    def test_leader_can_raise_maximum_without_moving_price(self):
        self.bid(self.ann, 30_000)
        listing = self.bid(self.ann, 50_000)
        self.assertEqual(listing.current_price_cents, 10_000)
        self.assertEqual(listing.bid_count, 1)

    def test_reserve_jumps_price_when_leaders_max_covers_it(self):
        listing = auction(self.seller, start=10_000, reserve=25_000)
        listing = services.place_bid(listing_id=listing.pk, bidder=self.ann, max_cents=30_000)
        self.assertEqual(listing.current_price_cents, 25_000)
        self.assertTrue(listing.reserve_met)


class AuctionTimingTests(TestCase):
    def setUp(self):
        self.seller, self.ann = user("seller"), user("ann")

    def test_bid_in_last_two_minutes_extends_the_auction(self):
        listing = auction(self.seller, ends_in=timedelta(seconds=30))
        now = timezone.now()
        listing = services.place_bid(listing_id=listing.pk, bidder=self.ann, max_cents=10_000, now=now)
        self.assertEqual(listing.ends_at, now + timedelta(seconds=120))

    def test_no_bids_after_the_end(self):
        listing = auction(self.seller, ends_in=timedelta(seconds=-1))
        with self.assertRaisesMessage(services.MarketplaceError, "ended"):
            services.place_bid(listing_id=listing.pk, bidder=self.ann, max_cents=10_000)

    def test_closing_with_a_winner_creates_an_order(self):
        listing = auction(self.seller)
        services.place_bid(listing_id=listing.pk, bidder=self.ann, max_cents=15_000)
        order = services.close_auction(listing_id=listing.pk, now=timezone.now() + timedelta(hours=3))
        self.assertEqual(order.buyer, self.ann)
        self.assertEqual(order.price_cents, 10_000)
        self.assertEqual(order.source, Order.Source.AUCTION)

    def test_closing_below_reserve_ends_unsold(self):
        listing = auction(self.seller, reserve=50_000)
        services.place_bid(listing_id=listing.pk, bidder=self.ann, max_cents=20_000)
        self.assertIsNone(services.close_auction(listing_id=listing.pk, now=timezone.now() + timedelta(hours=3)))
        listing.refresh_from_db()
        self.assertEqual(listing.status, Listing.Status.ENDED)


class BuyNowTests(TestCase):
    def setUp(self):
        self.seller, self.ann, self.ben = user("seller"), user("ann"), user("ben")

    def test_buy_now_sells_immediately(self):
        listing = auction(self.seller, buy_now=38_000)
        order = services.buy_now(listing_id=listing.pk, buyer=self.ann)
        self.assertEqual(order.price_cents, 38_000)
        listing.refresh_from_db()
        self.assertEqual(listing.status, Listing.Status.SOLD)

    def test_buy_now_closes_after_a_bid_meets_the_reserve(self):
        listing = auction(self.seller, buy_now=38_000)
        services.place_bid(listing_id=listing.pk, bidder=self.ben, max_cents=12_000)
        with self.assertRaises(services.MarketplaceError):
            services.buy_now(listing_id=listing.pk, buyer=self.ann)
