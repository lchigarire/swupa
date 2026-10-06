import 'package:flutter_test/flutter_test.dart';
import 'package:google_fonts/google_fonts.dart';

import 'package:swupa/widgets/listing_card.dart';

void main() {
  setUpAll(() => GoogleFonts.config.allowRuntimeFetching = false);

  test('prices format as US dollars', () {
    expect(const ListingPreview(title: 'x', priceCents: 31000).price, 'US\$310');
    expect(const ListingPreview(title: 'x', priceCents: 2640).price, 'US\$26.40');
  });
}
