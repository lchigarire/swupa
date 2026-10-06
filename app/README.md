# Swupa app (Flutter)

One codebase for Android, iOS and web.

- `lib/theme/` — Swupa colours (light and dark) and the Material theme built from `design/tokens.json`
- `lib/screens/home_screen.dart` — the home screen from the design canvas, using sample data
- `lib/widgets/listing_card.dart` — the listing card used across screens

First time on a new machine:

```powershell
flutter create . --org com.swupa --project-name swupa --platforms=android,ios,web
flutter pub get
flutter run
```

Next screens to build, in order: listing and bidding, checkout, handover code, make an offer, seller dashboard.
