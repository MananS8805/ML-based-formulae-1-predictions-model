import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

class StitchDesignSystem {
  // Colors
  static const Color background = Color(0xFF131318);
  static const Color surface = Color(0xFF131318); // Base for the track layer
  static const Color surfaceContainerLow = Color(0xFF1b1b20);
  static const Color surfaceContainer = Color(0xFF1f1f25);
  static const Color surfaceContainerHighest = Color(0xFF35343a);
  static const Color surfaceVariant = Color(0xFF35343a);
  
  static const Color primaryContainer = Color(0xFFe10600); // Racing Red
  static const Color inversePrimary = Color(0xFFc00500);
  static const Color primary = Color(0xFFffb4a8); // Used for active borders
  static const Color onPrimaryContainer = Color(0xFFfff2f0);
  
  static const Color secondary = Color(0xFFfff9ef);
  static const Color onSecondary = Color(0xFF3a3000);
  
  static const Color tertiary = Color(0xFF00e639);
  static const Color tertiaryContainer = Color(0xFF00821c); // Probability gradients
  
  static const Color outlineVariant = Color(0xFF5e3f3a); // Ghost borders
  static const Color surfaceContainerLowest = Color(0xFF0e0e13);
  static const Color surfaceDim = Color(0xFF131318);
  
  // Custom Gradients
  static const LinearGradient primaryGradient = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [primaryContainer, inversePrimary],
  );

  static const LinearGradient probabilityGradient = LinearGradient(
    begin: Alignment.centerLeft,
    end: Alignment.centerRight,
    colors: [tertiary, tertiaryContainer],
  );

  // Typography Builders
  static TextStyle spaceGroteskStyle({
    double? fontSize,
    FontWeight? fontWeight,
    Color? color,
    double? letterSpacing,
  }) {
    return GoogleFonts.spaceGrotesk(
      fontSize: fontSize,
      fontWeight: fontWeight,
      color: color ?? Colors.white,
      letterSpacing: letterSpacing,
    );
  }

  static TextStyle interStyle({
    double? fontSize,
    FontWeight? fontWeight,
    Color? color,
    double? letterSpacing,
  }) {
    return GoogleFonts.inter(
      fontSize: fontSize,
      fontWeight: fontWeight,
      color: color ?? Colors.white,
      letterSpacing: letterSpacing,
    );
  }

  static TextStyle jetBrainsMonoStyle({
    double? fontSize,
    FontWeight? fontWeight,
    Color? color,
    double? letterSpacing,
  }) {
    return GoogleFonts.jetBrainsMono(
      fontSize: fontSize,
      fontWeight: fontWeight,
      color: color ?? Colors.white,
      letterSpacing: letterSpacing,
    );
  }

  // Theme Data Generation
  static ThemeData get themeData {
    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      scaffoldBackgroundColor: background,
      colorScheme: const ColorScheme.dark(
        primary: primary,
        primaryContainer: primaryContainer,
        secondary: secondary,
        tertiary: tertiary,
        tertiaryContainer: tertiaryContainer,
        surface: surface,
        surfaceContainerLow: surfaceContainerLow,
        surfaceContainer: surfaceContainer,
        surfaceContainerHighest: surfaceContainerHighest,
        onPrimaryContainer: onPrimaryContainer,
        onSecondary: onSecondary,
        outlineVariant: outlineVariant,
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: primaryContainer,
          foregroundColor: onPrimaryContainer,
          textStyle: interStyle(fontWeight: FontWeight.w700, fontSize: 16),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(4), // Kinetic Triggers: 4px
          ),
          elevation: 0,
        ),
      ),
      switchTheme: SwitchThemeData(
        thumbColor: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.selected)) {
            return primary;
          }
          return const Color(0xFFaf8781); // outline
        }),
        trackColor: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.selected)) {
            return inversePrimary.withOpacity(0.5);
          }
          return surfaceContainerHighest;
        }),
      ),
      tabBarTheme: TabBarThemeData(
        dividerColor: Colors.transparent,
        indicatorSize: TabBarIndicatorSize.tab,
        labelStyle: spaceGroteskStyle(
          fontSize: 12,
          fontWeight: FontWeight.w700,
          letterSpacing: 0.4,
        ),
        unselectedLabelStyle: spaceGroteskStyle(
          fontSize: 12,
          fontWeight: FontWeight.w600,
          letterSpacing: 0.4,
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: surfaceContainerLowest,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(8), // Command Entry
          borderSide: const BorderSide(color: outlineVariant, width: 1.2), // Ghost border
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(8),
          borderSide: const BorderSide(color: outlineVariant, width: 1.2),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(8),
          borderSide: const BorderSide(color: primary, width: 2.0), // Focus state
        ),
        labelStyle: interStyle(color: const Color(0xFFe9bcb5)), // on_surface_variant
        hintStyle: interStyle(color: outlineVariant),
      ),
      textTheme: TextTheme(
        displayLarge: spaceGroteskStyle(fontSize: 56, fontWeight: FontWeight.bold),
        displayMedium: spaceGroteskStyle(fontSize: 45, fontWeight: FontWeight.bold),
        displaySmall: spaceGroteskStyle(fontSize: 36, fontWeight: FontWeight.bold),
        headlineLarge: spaceGroteskStyle(fontSize: 32, fontWeight: FontWeight.bold),
        headlineMedium: spaceGroteskStyle(fontSize: 28, fontWeight: FontWeight.bold),
        headlineSmall: spaceGroteskStyle(fontSize: 24, fontWeight: FontWeight.bold),
        titleLarge: interStyle(fontSize: 22, fontWeight: FontWeight.w600),
        titleMedium: interStyle(fontSize: 16, fontWeight: FontWeight.w600),
        titleSmall: interStyle(fontSize: 14, fontWeight: FontWeight.w600),
        bodyLarge: interStyle(fontSize: 16, fontWeight: FontWeight.w400),
        bodyMedium: interStyle(fontSize: 14, fontWeight: FontWeight.w400),
        bodySmall: interStyle(fontSize: 12, fontWeight: FontWeight.w400),
        labelLarge: jetBrainsMonoStyle(fontSize: 14, fontWeight: FontWeight.w600),
        labelMedium: jetBrainsMonoStyle(fontSize: 12, fontWeight: FontWeight.w600),
        labelSmall: jetBrainsMonoStyle(fontSize: 11, fontWeight: FontWeight.w600),
      ),
    );
  }
}
