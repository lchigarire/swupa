import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import 'swupa_colors.dart';

/// Builds the Material theme from Swupa's tokens: Nunito for display and prices,
/// Plus Jakarta Sans for everything else, friendly 14px corners.
class SwupaTheme {
  static const radiusSm = 8.0;
  static const radiusMd = 14.0;
  static const radiusLg = 24.0;

  static ThemeData light() => _build(SwupaColors.light, Brightness.light);
  static ThemeData dark() => _build(SwupaColors.dark, Brightness.dark);

  /// Price style: big, black-weight Nunito. Use it for every price on a listing.
  static TextStyle price(BuildContext context, {double size = 24}) => GoogleFonts.nunito(
        fontSize: size,
        fontWeight: FontWeight.w900,
        color: context.swupa.ink,
        height: 1.15,
      );

  static ThemeData _build(SwupaColors c, Brightness brightness) {
    final base = GoogleFonts.plusJakartaSansTextTheme(
      brightness == Brightness.dark ? ThemeData.dark().textTheme : ThemeData.light().textTheme,
    ).apply(bodyColor: c.ink, displayColor: c.ink);

    final display = GoogleFonts.nunitoTextTheme(base);
    final textTheme = base.copyWith(
      displayLarge: display.displayLarge?.copyWith(fontSize: 40, fontWeight: FontWeight.w900),
      headlineMedium: display.headlineMedium?.copyWith(fontSize: 28, fontWeight: FontWeight.w800),
      headlineSmall: display.headlineSmall?.copyWith(fontSize: 22, fontWeight: FontWeight.w900),
      titleMedium: base.titleMedium?.copyWith(fontSize: 18, fontWeight: FontWeight.w700),
      bodyMedium: base.bodyMedium?.copyWith(fontSize: 15, height: 22 / 15),
      labelSmall: base.labelSmall?.copyWith(fontSize: 12, fontWeight: FontWeight.w500, color: c.inkMuted),
    );

    final scheme = ColorScheme(
      brightness: brightness,
      primary: c.action,
      onPrimary: c.onAction,
      secondary: c.brandNavy,
      onSecondary: Colors.white,
      error: c.danger,
      onError: Colors.white,
      surface: c.surface,
      onSurface: c.ink,
    );

    final rounded = RoundedRectangleBorder(borderRadius: BorderRadius.circular(radiusMd));

    return ThemeData(
      useMaterial3: true,
      brightness: brightness,
      colorScheme: scheme,
      scaffoldBackgroundColor: c.surfaceRaised,
      textTheme: textTheme,
      extensions: [c],
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: c.action,
          foregroundColor: c.onAction,
          minimumSize: const Size.fromHeight(52),
          shape: rounded,
          textStyle: GoogleFonts.plusJakartaSans(fontSize: 16, fontWeight: FontWeight.w800),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: c.ink,
          minimumSize: const Size.fromHeight(48),
          side: BorderSide(color: c.controlBorder),
          shape: rounded,
          textStyle: GoogleFonts.plusJakartaSans(fontSize: 15, fontWeight: FontWeight.w700),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: c.surfaceRaised,
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(radiusMd), borderSide: BorderSide.none),
        hintStyle: TextStyle(color: c.inkMuted),
      ),
      cardTheme: CardThemeData(
        color: c.surface,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(22)),
      ),
      dividerTheme: DividerThemeData(color: c.hairline, thickness: 1),
    );
  }
}
