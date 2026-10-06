import 'package:flutter/material.dart';

/// Swupa colour tokens, copied from design/tokens.json (the design system).
///
/// Rules from the brand book:
/// - brandOrange is for big brand moments; buttons use [action] (white text passes contrast).
/// - [trust] and [trustSoft] mean "your money is protected" and nothing else.
/// - Urgency (ending soon, outbid) uses [orangeText], not red. [danger] is for errors only.
class SwupaColors extends ThemeExtension<SwupaColors> {
  const SwupaColors({
    required this.brandOrange,
    required this.inkOnOrange,
    required this.brandNavy,
    required this.action,
    required this.onAction,
    required this.orangeText,
    required this.orangeSoft,
    required this.trust,
    required this.trustSoft,
    required this.danger,
    required this.surface,
    required this.surfaceRaised,
    required this.ink,
    required this.inkMuted,
    required this.hairline,
    required this.controlBorder,
  });

  final Color brandOrange;
  final Color inkOnOrange;
  final Color brandNavy;
  final Color action;
  final Color onAction;
  final Color orangeText;
  final Color orangeSoft;
  final Color trust;
  final Color trustSoft;
  final Color danger;
  final Color surface;
  final Color surfaceRaised;
  final Color ink;
  final Color inkMuted;
  final Color hairline;
  final Color controlBorder;

  static const light = SwupaColors(
    brandOrange: Color(0xFFFF5A1F),
    inkOnOrange: Color(0xFF0E1B2E),
    brandNavy: Color(0xFF0E1B2E),
    action: Color(0xFFC73A08),
    onAction: Color(0xFFFFFFFF),
    orangeText: Color(0xFFC73A08),
    orangeSoft: Color(0xFFFFE6DA),
    trust: Color(0xFF12805C),
    trustSoft: Color(0xFFE3F5EE),
    danger: Color(0xFFB42318),
    surface: Color(0xFFFFFFFF),
    surfaceRaised: Color(0xFFF5F6F8),
    ink: Color(0xFF0E1B2E),
    inkMuted: Color(0xFF5A6474),
    hairline: Color(0xFFE3E6EB),
    controlBorder: Color(0xFF7A8494),
  );

  static const dark = SwupaColors(
    brandOrange: Color(0xFFFF6A33),
    inkOnOrange: Color(0xFF0B1320),
    brandNavy: Color(0xFF22324A),
    action: Color(0xFFFF6A33),
    onAction: Color(0xFF0B1320),
    orangeText: Color(0xFFFF7A4D),
    orangeSoft: Color(0xFF3A1E12),
    trust: Color(0xFF3DD598),
    trustSoft: Color(0xFF0F2A22),
    danger: Color(0xFFF97066),
    surface: Color(0xFF0B1320),
    surfaceRaised: Color(0xFF121C2B),
    ink: Color(0xFFF2F4F7),
    inkMuted: Color(0xFFA3ADBB),
    hairline: Color(0xFF243042),
    controlBorder: Color(0xFF6B778A),
  );

  @override
  SwupaColors copyWith() => this;

  @override
  SwupaColors lerp(ThemeExtension<SwupaColors>? other, double t) {
    if (other is! SwupaColors) return this;
    Color l(Color a, Color b) => Color.lerp(a, b, t)!;
    return SwupaColors(
      brandOrange: l(brandOrange, other.brandOrange),
      inkOnOrange: l(inkOnOrange, other.inkOnOrange),
      brandNavy: l(brandNavy, other.brandNavy),
      action: l(action, other.action),
      onAction: l(onAction, other.onAction),
      orangeText: l(orangeText, other.orangeText),
      orangeSoft: l(orangeSoft, other.orangeSoft),
      trust: l(trust, other.trust),
      trustSoft: l(trustSoft, other.trustSoft),
      danger: l(danger, other.danger),
      surface: l(surface, other.surface),
      surfaceRaised: l(surfaceRaised, other.surfaceRaised),
      ink: l(ink, other.ink),
      inkMuted: l(inkMuted, other.inkMuted),
      hairline: l(hairline, other.hairline),
      controlBorder: l(controlBorder, other.controlBorder),
    );
  }
}

extension SwupaColorsX on BuildContext {
  SwupaColors get swupa => Theme.of(this).extension<SwupaColors>()!;
}
