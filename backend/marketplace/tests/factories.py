from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone

from marketplace.models import Category, Listing

User = get_user_model()


def user(name):
    return User.objects.create_user(username=name, password="x", first_name=name.title())


def category():
    return Category.objects.get_or_create(slug="phones", defaults={"name": "Phones"})[0]


def auction(seller, start=10_000, reserve=None, buy_now=None, ends_in=timedelta(hours=2)):
    return Listing.objects.create(
        seller=seller, category=category(), title="iPhone 13", format=Listing.Format.AUCTION,
        status=Listing.Status.ACTIVE, start_price_cents=start, reserve_price_cents=reserve,
        buy_now_price_cents=buy_now, ends_at=timezone.now() + ends_in,
    )


def fixed(seller, price=24_000, negotiable=True, **kw):
    return Listing.objects.create(
        seller=seller, category=category(), title="Samsung A54", format=Listing.Format.FIXED,
        status=Listing.Status.ACTIVE, buy_now_price_cents=price, is_negotiable=negotiable, **kw,
    )
