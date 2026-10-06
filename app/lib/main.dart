import 'package:flutter/material.dart';

import 'screens/home_screen.dart';
import 'theme/swupa_theme.dart';

void main() {
  runApp(const SwupaApp());
}

class SwupaApp extends StatelessWidget {
  const SwupaApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Swupa',
      debugShowCheckedModeBanner: false,
      theme: SwupaTheme.light(),
      darkTheme: SwupaTheme.dark(),
      themeMode: ThemeMode.system,
      home: const HomeScreen(),
    );
  }
}
