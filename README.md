# Swupa

**Swoop in. Win it.** Zimbabwe's marketplace for auctions, Buy It Now and offers, with escrow and cash-at-meet-up built in.

| Folder | What's in it |
| --- | --- |
| `backend/` | Django + Django REST Framework API: accounts, listings, bidding, offers, orders, escrow |
| `app/` | Flutter app for Android, iOS and web, styled with Swupa's design system |
| `design/` | Logo files (SVG) and colour/type tokens (`tokens.json`) |
| `docs/` | Plan, decisions and links to the designs |

## Run the backend (Windows, PowerShell)

```powershell
cd backend
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py test          # 30 tests: bidding, offers, orders
python manage.py runserver
```

Then open http://127.0.0.1:8000/admin/ (admin panel) or http://127.0.0.1:8000/api/v1/listings/ (API).

SQLite is fine for trying things out. Use PostgreSQL (set `DATABASE_URL` in `.env`) before real users: bidding depends on row locks that only PostgreSQL enforces.

## Run the app

```powershell
cd app
flutter create . --org com.swupa --project-name swupa --platforms=android,ios,web
flutter pub get
flutter analyze
flutter run
```

`flutter create .` only adds the Android, iOS and web platform folders; it leaves `lib/`, `pubspec.yaml` and `assets/` alone. iOS builds need a Mac (or a cloud build service such as Codemagic).

## Business rules in code

All money is integer US cents. Settings live in `backend/config/settings.py` under `SWUPA`:

| Rule | Value | Where |
| --- | --- | --- |
| Commission | 8% | `orders/services.py` → `commission_for` |
| Proxy bidding, bid increments, reserve jump | eBay-style | `marketplace/services.py` → `place_bid` |
| Anti-sniping | bid in last 2 min adds 2 min | `place_bid` |
| Buy It Now | closes once bidding passes the reserve | `buy_now` |
| Negotiation | up to 3 rounds, 24 h expiry, binding acceptance, auto accept/decline, swap + cash | `make_offer`, `respond_to_offer` |
| Escrow | money held until the 4-digit handover code is entered; auto-release after 48 h | `orders/services.py` |
| Cash at meet-up | buyer pays only the commission online as a deposit | `Order.amount_due_online_cents` |
| Payment webhooks | idempotent by provider reference | `record_payment` |
