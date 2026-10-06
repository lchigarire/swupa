from django.test import TestCase

from marketplace import services
from marketplace.models import Listing, Offer

from .factories import fixed, user


class NegotiationTests(TestCase):
    def setUp(self):
        self.seller, self.buyer = user("rudo"), user("farai")
        self.listing = fixed(self.seller, price=24_000)

    def offer(self, cents, **kw):
        return services.make_offer(listing_id=self.listing.pk, buyer=self.buyer, amount_cents=cents, **kw)

    def test_full_three_rounds_then_final(self):
        o1 = self.offer(20_000)  # round 1, buyer
        s1 = services.respond_to_offer(offer_id=o1.pk, responder=self.seller, action="counter", counter_cents=22_500)
        b2 = services.respond_to_offer(offer_id=s1.pk, responder=self.buyer, action="counter", counter_cents=21_500)
        s2 = services.respond_to_offer(offer_id=b2.pk, responder=self.seller, action="counter", counter_cents=22_000)
        b3 = services.respond_to_offer(offer_id=s2.pk, responder=self.buyer, action="counter", counter_cents=21_800)
        s3 = services.respond_to_offer(offer_id=b3.pk, responder=self.seller, action="counter", counter_cents=21_900)
        self.assertEqual((b2.round, b3.round, s3.round), (2, 3, 3))
        with self.assertRaisesMessage(services.MarketplaceError, "final round"):
            services.respond_to_offer(offer_id=s3.pk, responder=self.buyer, action="counter", counter_cents=21_850)

    def test_accepting_is_binding_and_creates_an_order(self):
        o1 = self.offer(20_000)
        s1 = services.respond_to_offer(offer_id=o1.pk, responder=self.seller, action="counter", counter_cents=22_500)
        order = services.respond_to_offer(offer_id=s1.pk, responder=self.buyer, action="accept")
        self.assertEqual(order.price_cents, 22_500)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.status, Listing.Status.SOLD)

    def test_only_the_other_side_can_respond(self):
        o1 = self.offer(20_000)
        with self.assertRaises(services.MarketplaceError):
            services.respond_to_offer(offer_id=o1.pk, responder=self.buyer, action="accept")

    def test_auto_decline_and_auto_accept(self):
        listing = fixed(self.seller, auto_decline_below_cents=18_000, auto_accept_from_cents=23_000)
        low = services.make_offer(listing_id=listing.pk, buyer=self.buyer, amount_cents=15_000)
        self.assertEqual(low.status, Offer.Status.DECLINED)
        order = services.make_offer(listing_id=listing.pk, buyer=user("tino"), amount_cents=23_000)
        self.assertEqual(order.price_cents, 23_000)

    def test_swap_offers_skip_the_automatic_rules(self):
        listing = fixed(self.seller, auto_decline_below_cents=18_000)
        swap = services.make_offer(listing_id=listing.pk, buyer=self.buyer, amount_cents=8_000, swap_item="iPhone 11, 64 GB")
        self.assertEqual(swap.status, Offer.Status.PENDING)

    def test_non_negotiable_listing_refuses_offers(self):
        listing = fixed(self.seller, negotiable=False)
        with self.assertRaises(services.MarketplaceError):
            services.make_offer(listing_id=listing.pk, buyer=self.buyer, amount_cents=20_000)
