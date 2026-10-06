import 'package:flutter/material.dart';

import '../theme/swupa_colors.dart';
import '../theme/swupa_theme.dart';

/// Sample data until the app talks to the API (GET /api/v1/listings/).
class ListingPreview {
  const ListingPreview({
    required this.title,
    required this.priceCents,
    this.timeLeft,
    this.bids,
    this.badge,
    this.icon = Icons.smartphone_rounded,
  });

  final String title;
  final int priceCents;
  final String? timeLeft;
  final int? bids;
  final String? badge;
  final IconData icon;

  String get price => 'US\$${(priceCents / 100).toStringAsFixed(priceCents % 100 == 0 ? 0 : 2)}';
}

class ListingCard extends StatelessWidget {
  const ListingCard({super.key, required this.listing, this.width, this.onTap});

  final ListingPreview listing;
  final double? width;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final c = context.swupa;
    return SizedBox(
      width: width,
      child: Card(
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.all(8),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Stack(
                  children: [
                    Container(
                      height: 128,
                      decoration: BoxDecoration(
                        color: c.orangeSoft,
                        borderRadius: BorderRadius.circular(16),
                      ),
                      alignment: Alignment.center,
                      // Replace with the seller's first photo once listings have images.
                      child: Icon(listing.icon, size: 56, color: c.ink),
                    ),
                    if (listing.timeLeft != null || listing.badge != null)
                      Positioned(
                        left: 8,
                        top: 8,
                        child: _Chip(text: listing.timeLeft ?? listing.badge!, urgent: listing.timeLeft != null),
                      ),
                  ],
                ),
                Padding(
                  padding: const EdgeInsets.fromLTRB(4, 8, 4, 4),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(listing.title,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: c.inkMuted)),
                      Text(listing.price, style: SwupaTheme.price(context, size: 22)),
                      if (listing.bids != null)
                        Text('${listing.bids} bids',
                            style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: c.inkMuted)),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _Chip extends StatelessWidget {
  const _Chip({required this.text, required this.urgent});

  final String text;
  final bool urgent;

  @override
  Widget build(BuildContext context) {
    final c = context.swupa;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: urgent ? c.surface : c.brandNavy,
        borderRadius: BorderRadius.circular(10),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (urgent) ...[
            Icon(Icons.timer_outlined, size: 13, color: c.orangeText),
            const SizedBox(width: 4),
          ],
          Text(text,
              style: TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w800,
                color: urgent ? c.orangeText : Colors.white,
              )),
        ],
      ),
    );
  }
}
