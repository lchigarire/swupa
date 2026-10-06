import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:google_fonts/google_fonts.dart';

import '../theme/swupa_colors.dart';
import '../widgets/listing_card.dart';

/// Home screen, following "1 · Home" in the Swupa App Screens canvas.
class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  static const _endingSoon = [
    ListingPreview(title: 'iPhone 13, 128 GB', priceCents: 31000, timeLeft: '2h 14m', bids: 12),
    ListingPreview(
        title: 'HP EliteBook 840 G5', priceCents: 18500, timeLeft: '5h 40m', bids: 7, icon: Icons.laptop_rounded),
  ];

  static const _fresh = [
    ListingPreview(title: 'Samsung A54, 256 GB', priceCents: 24000, badge: 'Buy It Now'),
    ListingPreview(title: 'Hisense 43" smart TV', priceCents: 21000, badge: 'Negotiable', icon: Icons.tv_rounded),
  ];

  @override
  Widget build(BuildContext context) {
    final c = context.swupa;
    return Scaffold(
      body: SafeArea(
        bottom: false,
        child: ListView(
          padding: const EdgeInsets.only(bottom: 120),
          children: [
            _Header(),
            const SizedBox(height: 18),
            _Banner(),
            const SizedBox(height: 22),
            _SectionTitle('Ending soon', dot: true),
            SizedBox(
              height: 236,
              child: ListView.separated(
                scrollDirection: Axis.horizontal,
                padding: const EdgeInsets.symmetric(horizontal: 16),
                itemCount: _endingSoon.length,
                separatorBuilder: (_, __) => const SizedBox(width: 12),
                itemBuilder: (_, i) => ListingCard(listing: _endingSoon[i], width: 172),
              ),
            ),
            const SizedBox(height: 22),
            _SectionTitle('Fresh near you'),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: GridView.count(
                crossAxisCount: 2,
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                crossAxisSpacing: 12,
                mainAxisSpacing: 12,
                childAspectRatio: 0.82,
                children: [for (final l in _fresh) ListingCard(listing: l)],
              ),
            ),
          ],
        ),
      ),
      extendBody: true,
      bottomNavigationBar: _FloatingNav(color: c.brandNavy),
    );
  }
}

class _Header extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    final c = context.swupa;
    return Container(
      padding: const EdgeInsets.fromLTRB(16, 14, 16, 18),
      decoration: BoxDecoration(
        color: c.surface,
        borderRadius: const BorderRadius.vertical(bottom: Radius.circular(28)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              SvgPicture.asset('assets/images/swupa-wordmark.svg', height: 28, semanticsLabel: 'swupa'),
              const Spacer(),
              IconButton.filledTonal(
                onPressed: () {},
                tooltip: 'Notifications',
                icon: const Icon(Icons.notifications_none_rounded),
              ),
            ],
          ),
          const SizedBox(height: 14),
          const TextField(
            decoration: InputDecoration(
              hintText: 'Search phones, laptops, cars…',
              prefixIcon: Icon(Icons.search_rounded),
            ),
          ),
        ],
      ),
    );
  }
}

class _Banner extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    final c = context.swupa;
    return Container(
      margin: const EdgeInsets.symmetric(horizontal: 16),
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(color: c.brandNavy, borderRadius: BorderRadius.circular(24)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('ENDING TONIGHT',
              style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700, letterSpacing: .5, color: c.orangeText)),
          const SizedBox(height: 4),
          Text('Swoop in. Win it.',
              style: GoogleFonts.nunito(fontSize: 25, fontWeight: FontWeight.w900, color: Colors.white)),
          const SizedBox(height: 2),
          const Text('Phone auctions closing before 9 pm',
              style: TextStyle(fontSize: 13, color: Color(0xFFC9D0DA))),
        ],
      ),
    );
  }
}

class _SectionTitle extends StatelessWidget {
  const _SectionTitle(this.text, {this.dot = false});

  final String text;
  final bool dot;

  @override
  Widget build(BuildContext context) {
    final c = context.swupa;
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
      child: Row(
        children: [
          if (dot) ...[
            Container(width: 8, height: 8, decoration: BoxDecoration(color: c.brandOrange, shape: BoxShape.circle)),
            const SizedBox(width: 8),
          ],
          Text(text, style: Theme.of(context).textTheme.headlineSmall),
          const Spacer(),
          TextButton(onPressed: () {}, child: const Text('See all')),
        ],
      ),
    );
  }
}

class _FloatingNav extends StatelessWidget {
  const _FloatingNav({required this.color});

  final Color color;

  @override
  Widget build(BuildContext context) {
    final c = context.swupa;
    const muted = Color(0xFFC9D0DA);
    Widget item(IconData icon, String label, {bool active = false}) => Expanded(
          child: InkWell(
            onTap: () {},
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(icon, color: active ? c.orangeText : muted),
                const SizedBox(height: 3),
                Text(label,
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: active ? FontWeight.w800 : FontWeight.w600,
                      color: active ? const Color(0xFFFF7A4D) : muted,
                    )),
              ],
            ),
          ),
        );

    return SafeArea(
      child: Container(
        margin: const EdgeInsets.fromLTRB(12, 0, 12, 12),
        height: 68,
        decoration: BoxDecoration(color: color, borderRadius: BorderRadius.circular(24)),
        child: Row(
          children: [
            item(Icons.home_rounded, 'Home', active: true),
            item(Icons.bookmark_border_rounded, 'Watching'),
            Expanded(
              child: Center(
                child: Material(
                  color: c.brandOrange,
                  borderRadius: BorderRadius.circular(18),
                  child: InkWell(
                    borderRadius: BorderRadius.circular(18),
                    onTap: () {},
                    child: SizedBox(
                      width: 52,
                      height: 52,
                      child: Icon(Icons.add_rounded, size: 28, color: c.inkOnOrange, semanticLabel: 'Sell an item'),
                    ),
                  ),
                ),
              ),
            ),
            item(Icons.chat_bubble_outline_rounded, 'Messages'),
            item(Icons.person_outline_rounded, 'Me'),
          ],
        ),
      ),
    );
  }
}
