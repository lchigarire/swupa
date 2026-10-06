from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from marketplace import services as market
from marketplace.tests.factories import fixed, user
from orders import services
from orders.models import Order, Payout


class OrderFlowTests(TestCase):
    def setUp(self):
        self.seller, self.buyer = user("tendai"), user("farai")
        listing = fixed(self.seller, price=15_000, negotiable=False)
        self.order = market.buy_now(listing_id=listing.pk, buyer=self.buyer)

    def pay(self, ref="PN-1", amount=None):
        return services.record_payment(
            order=self.order, reference=ref, method="ecocash",
            amount_cents=amount if amount is not None else self.order.amount_due_online_cents, succeeded=True,
        )

    def test_commission_is_eight_percent_rounded(self):
        self.assertEqual(services.commission_for(15_000), 1_200)
        self.assertEqual(services.commission_for(33_000), 2_640)
        self.assertEqual(services.commission_for(1_006), 80)

    def test_handover_code_is_four_digits(self):
        self.assertRegex(self.order.handover_code, r"^\d{4}$")

    def test_repeated_webhook_is_harmless(self):
        self.pay()
        self.pay()
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.PAID)
        self.assertEqual(self.order.payments.count(), 1)

    def test_underpayment_is_refused(self):
        with self.assertRaises(services.OrderError):
            self.pay(amount=100)

    def test_wrong_code_is_refused_and_right_code_hands_over(self):
        self.pay()
        with self.assertRaises(services.OrderError):
            services.confirm_handover(order=self.order, seller=self.seller, code="xxxx")
        order = services.confirm_handover(order=self.order, seller=self.seller, code=self.order.handover_code)
        self.assertEqual(order.status, Order.Status.HANDED_OVER)

    def test_seller_is_paid_after_the_dispute_window(self):
        self.pay()
        services.confirm_handover(order=self.order, seller=self.seller, code=self.order.handover_code)
        self.assertEqual(services.release_due_orders(now=timezone.now() + timedelta(hours=47)), 0)
        self.assertEqual(services.release_due_orders(now=timezone.now() + timedelta(hours=49)), 1)
        payout = Payout.objects.get(order=self.order)
        self.assertEqual(payout.amount_cents, 15_000 - 1_200)

    def test_dispute_then_refund(self):
        self.pay()
        dispute = services.open_dispute(order=self.order, buyer=self.buyer, reason="Screen cracked")
        services.resolve_dispute(dispute=dispute, refund_buyer=True)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.REFUNDED)
        self.assertFalse(Payout.objects.filter(order=self.order).exists())


class CashSaleTests(TestCase):
    def test_cash_buyer_pays_only_the_deposit_online_and_seller_gets_no_payout(self):
        seller, buyer = user("tendai"), user("farai")
        listing = fixed(seller, price=33_000, negotiable=False)
        order = market.buy_now(listing_id=listing.pk, buyer=buyer, payment_method=Order.PaymentMethod.CASH)
        self.assertEqual(order.amount_due_online_cents, 2_640)  # US$26.40 deposit
        self.assertEqual(order.cash_at_meetup_cents, 30_360)  # US$303.60 in cash
        self.assertEqual(order.seller_payout_cents, 0)
