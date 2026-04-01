import 'package:flutter/material.dart';
import '../theme.dart';

class SectionCard extends StatelessWidget {
  const SectionCard({
    super.key,
    required this.child,
    this.title,
    this.subtitle,
    this.actions,
  });

  final String? title;
  final String? subtitle;
  final Widget child;
  final List<Widget>? actions;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.only(left: 24, right: 16, top: 20, bottom: 20),
      decoration: BoxDecoration(
        color: StitchDesignSystem.surfaceContainer,
        borderRadius: BorderRadius.circular(8),
        border: Border(
          left: BorderSide(
            color: StitchDesignSystem.primaryContainer.withOpacity(0.5),
            width: 3,
          ),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (title != null ||
              subtitle != null ||
              (actions?.isNotEmpty ?? false))
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      if (title != null)
                        Text(
                          title!,
                          style: StitchDesignSystem.spaceGroteskStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      if (subtitle != null)
                        Padding(
                          padding: const EdgeInsets.only(top: 4),
                          child: Text(
                            subtitle!,
                            style: StitchDesignSystem.interStyle(
                              color: StitchDesignSystem.outlineVariant,
                              fontSize: 14,
                              fontWeight: FontWeight.w500,
                            ),
                          ),
                        ),
                    ],
                  ),
                ),
                ...?actions,
              ],
            ),
          if (title != null ||
              subtitle != null ||
              (actions?.isNotEmpty ?? false))
            const SizedBox(height: 16),
          child,
        ],
      ),
    );
  }
}

class QueryShell extends StatelessWidget {
  const QueryShell({
    super.key,
    required this.title,
    required this.subtitle,
    required this.controls,
    required this.onSubmit,
    required this.loading,
    required this.submitLabel,
    required this.result,
    this.error,
    this.topContent,
  });

  final String title;
  final String subtitle;
  final List<Widget> controls;
  final VoidCallback onSubmit;
  final bool loading;
  final String submitLabel;
  final String? error;
  final Widget result;
  final Widget? topContent;

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SectionCard(
            title: title,
            subtitle: subtitle,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Wrap(spacing: 12, runSpacing: 12, children: controls),
                if (topContent case final Widget content) content,
                const SizedBox(height: 16),
                Wrap(
                  spacing: 12,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    FilledButton.icon(
                      onPressed: loading ? null : onSubmit,
                      icon: loading
                          ? const SizedBox(
                              width: 16,
                              height: 16,
                              child: CircularProgressIndicator(strokeWidth: 2, color: StitchDesignSystem.onPrimaryContainer),
                            )
                          : const Icon(Icons.play_arrow_rounded),
                      label: Text(loading ? 'Running...' : submitLabel),
                    ),
                    if (error != null)
                      Text(
                        error!,
                        style: StitchDesignSystem.interStyle(
                          color: StitchDesignSystem.primary,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          result,
        ],
      ),
    );
  }
}

class PlaceholderResult extends StatelessWidget {
  const PlaceholderResult({super.key, required this.message});

  final String message;

  @override
  Widget build(BuildContext context) {
    return SectionCard(
      title: 'Results',
      child: Container(
        width: double.infinity,
        padding: const EdgeInsets.all(24),
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(8),
          color: StitchDesignSystem.surfaceContainerLow,
        ),
        child: Text(
          message,
          textAlign: TextAlign.center,
          style: StitchDesignSystem.interStyle(
            fontSize: 16, 
            color: StitchDesignSystem.outlineVariant,
          ),
        ),
      ),
    );
  }
}

class Top10Leaderboard extends StatelessWidget {
  const Top10Leaderboard({
    super.key,
    required this.title,
    required this.drivers,
    this.emphasizeTop3 = true,
  });

  final String title;
  final List<Map<String, dynamic>> drivers;
  final bool emphasizeTop3;

  @override
  Widget build(BuildContext context) {
    final top10 = drivers.take(10).toList();
    return SectionCard(
      title: title,
      child: Column(
        children: [
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
            decoration: BoxDecoration(
              color: StitchDesignSystem.surfaceContainerHighest,
              borderRadius: BorderRadius.circular(4),
            ),
            child: Row(
              children: [
                SizedBox(
                  width: 34,
                  child: Text(
                    'POS',
                    style: StitchDesignSystem.jetBrainsMonoStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.w700,
                      color: StitchDesignSystem.secondary,
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    'DRIVER',
                    style: StitchDesignSystem.jetBrainsMonoStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.w700,
                      color: StitchDesignSystem.secondary,
                    ),
                  ),
                ),
                SizedBox(
                  width: 72,
                  child: Text(
                    'WIN',
                    textAlign: TextAlign.right,
                    style: StitchDesignSystem.jetBrainsMonoStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.w700,
                      color: StitchDesignSystem.secondary,
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                SizedBox(
                  width: 72,
                  child: Text(
                    'TOP3',
                    textAlign: TextAlign.right,
                    style: StitchDesignSystem.jetBrainsMonoStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.w700,
                      color: StitchDesignSystem.secondary,
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 8),
          for (int index = 0; index < top10.length; index++)
            _LeaderboardRow(
              rank: index + 1,
              driver: top10[index],
              highlight: emphasizeTop3 && index < 3,
            ),
        ],
      ),
    );
  }
}

class _LeaderboardRow extends StatelessWidget {
  const _LeaderboardRow({
    required this.rank,
    required this.driver,
    required this.highlight,
  });

  final int rank;
  final Map<String, dynamic> driver;
  final bool highlight;

  @override
  Widget build(BuildContext context) {
    final teamColor = parseHexColor('${driver['team_color_hex'] ?? '#A0A0A0'}');
    final winProb = toDouble('${driver['win_probability'] ?? 0}', 0) * 100;
    final podiumProb =
        toDouble('${driver['podium_probability'] ?? 0}', 0) * 100;

    return Container(
      margin: const EdgeInsets.only(bottom: 6),
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
      decoration: BoxDecoration(
        color: highlight ? StitchDesignSystem.surfaceContainerHighest : StitchDesignSystem.surfaceContainerLow,
        borderRadius: BorderRadius.circular(4),
        border: Border.all(color: StitchDesignSystem.outlineVariant.withOpacity(0.15)), // Ghost Border Fallback
      ),
      child: Row(
        children: [
          SizedBox(
            width: 34,
            child: Text(
              '$rank',
              style: StitchDesignSystem.jetBrainsMonoStyle(
                fontSize: 14,
                fontWeight: FontWeight.w700,
                color: highlight ? StitchDesignSystem.secondary : Colors.white,
              ),
            ),
          ),
          Container(
            width: 4,
            height: 34,
            decoration: BoxDecoration(
              color: teamColor,
              borderRadius: BorderRadius.circular(2),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '${driver['driver_code']}  ${driver['driver_name']}',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: StitchDesignSystem.interStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w700,
                  ),
                ),
                Text(
                  '${driver['team_name']}',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: StitchDesignSystem.interStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w500,
                    color: StitchDesignSystem.outlineVariant,
                  ),
                ),
              ],
            ),
          ),
          SizedBox(
            width: 72,
            child: Text(
              '${winProb.toStringAsFixed(1)}%',
              textAlign: TextAlign.right,
              style: StitchDesignSystem.jetBrainsMonoStyle(fontSize: 13, fontWeight: FontWeight.w700),
            ),
          ),
          const SizedBox(width: 10),
          SizedBox(
            width: 72,
            child: Text(
              '${podiumProb.toStringAsFixed(1)}%',
              textAlign: TextAlign.right,
              style: StitchDesignSystem.jetBrainsMonoStyle(fontSize: 13, fontWeight: FontWeight.w700),
            ),
          ),
        ],
      ),
    );
  }
}

class DriverProbabilityTile extends StatelessWidget {
  const DriverProbabilityTile({
    super.key,
    required this.driver,
    this.highlight = false,
  });

  final Map<String, dynamic> driver;
  final bool highlight;

  @override
  Widget build(BuildContext context) {
    final winProb = toDouble(
      '${driver['win_probability'] ?? 0}',
      0,
    ).clamp(0.0, 1.0).toDouble();
    final podiumProb = toDouble(
      '${driver['podium_probability'] ?? 0}',
      0,
    ).clamp(0.0, 1.0).toDouble();
    final colorHex =
        '${driver['team_color_hex'] ?? driver['team_color'] ?? '#A0A0A0'}';
    final accent = parseHexColor(colorHex);

    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(8),
        color: highlight ? StitchDesignSystem.surfaceContainerHighest : StitchDesignSystem.surfaceContainerLow,
        border: Border.all(color: StitchDesignSystem.outlineVariant.withOpacity(highlight ? 0.3 : 0.15), width: 1),
      ),
      child: Row(
        children: [
          Container(
            width: 4,
            height: 46,
            decoration: BoxDecoration(
              color: accent,
              borderRadius: BorderRadius.circular(2),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '${driver['driver_code']}  ${driver['driver_name']}',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: StitchDesignSystem.interStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w700,
                  ),
                ),
                Text(
                  '${driver['team_name']}',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: StitchDesignSystem.interStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w500,
                    color: StitchDesignSystem.outlineVariant,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 12),
          Column(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Text(
                'WIN ${(winProb * 100).toStringAsFixed(1)}%',
                style: StitchDesignSystem.jetBrainsMonoStyle(fontSize: 12, fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 4),
              Text(
                'TOP3 ${(podiumProb * 100).toStringAsFixed(1)}%',
                style: StitchDesignSystem.jetBrainsMonoStyle(fontSize: 12, fontWeight: FontWeight.w700),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class ProbabilityBar extends StatelessWidget {
  const ProbabilityBar({
    super.key,
    required this.label,
    required this.value,
    required this.color,
  });

  final String label;
  final double value;
  final Color color; // Ignored to use the tachometer design

  @override
  Widget build(BuildContext context) {
    final percentage = (value * 100).toStringAsFixed(1);
    return Row(
      children: [
        SizedBox(
          width: 64,
          child: Text(label, style: StitchDesignSystem.interStyle(fontWeight: FontWeight.w600, fontSize: 13)),
        ),
        Expanded(
          child: LayoutBuilder(
            builder: (context, constraints) {
              final width = constraints.maxWidth * value;
              return Container(
                height: 12,
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(2),
                  color: StitchDesignSystem.surfaceContainerLowest,
                ),
                child: Stack(
                  children: [
                    Container(
                      width: width,
                      decoration: BoxDecoration(
                        borderRadius: BorderRadius.circular(2),
                        gradient: StitchDesignSystem.probabilityGradient,
                      ),
                    ),
                    if (value > 0.0)
                      Positioned(
                        left: width - 2,
                        top: 0,
                        bottom: 0,
                        child: Container(
                          width: 2,
                          color: StitchDesignSystem.secondary,
                        ),
                      ),
                  ],
                ),
              );
            },
          ),
        ),
        const SizedBox(width: 12),
        SizedBox(
          width: 56,
          child: Text(
            '$percentage%',
            textAlign: TextAlign.right,
            style: StitchDesignSystem.jetBrainsMonoStyle(fontSize: 12, fontWeight: FontWeight.w700),
          ),
        ),
      ],
    );
  }
}

Widget smallNumberField(TextEditingController controller, String label) {
  return SizedBox(
    width: 130,
    child: TextField(
      controller: controller,
      keyboardType: const TextInputType.numberWithOptions(decimal: false),
      decoration: InputDecoration(labelText: label),
    ),
  );
}

Widget smallDecimalField(TextEditingController controller, String label) {
  return SizedBox(
    width: 130,
    child: TextField(
      controller: controller,
      keyboardType: const TextInputType.numberWithOptions(decimal: true),
      decoration: InputDecoration(labelText: label),
    ),
  );
}

Widget smallTextField(
  TextEditingController controller,
  String label, {
  double width = 130,
}) {
  return SizedBox(
    width: width,
    child: TextField(
      controller: controller,
      decoration: InputDecoration(labelText: label),
    ),
  );
}

int toInt(String value, int fallback) {
  return int.tryParse(value.trim()) ?? fallback;
}

double toDouble(String value, double fallback) {
  return double.tryParse(value.trim()) ?? fallback;
}

double? toNullableDouble(String value) {
  final trimmed = value.trim();
  if (trimmed.isEmpty) {
    return null;
  }
  return double.tryParse(trimmed);
}

Color parseHexColor(String value) {
  final normalized = value.replaceAll('#', '').trim();
  if (normalized.length == 6) {
    return Color(int.parse('FF$normalized', radix: 16));
  }
  if (normalized.length == 8) {
    return Color(int.parse(normalized, radix: 16));
  }
  return const Color(0xFFA0A0A0);
}

// Proxies to maintain compilation with unmigrated pages
TextStyle rajdhaniStyle({
  double? fontSize,
  FontWeight? fontWeight,
  Color? color,
}) {
  return StitchDesignSystem.interStyle(
    fontSize: fontSize,
    fontWeight: fontWeight,
    color: color,
  );
}

TextStyle orbitronStyle({
  double? fontSize,
  FontWeight? fontWeight,
  Color? color,
}) {
  return StitchDesignSystem.spaceGroteskStyle(
    fontSize: fontSize,
    fontWeight: fontWeight,
    color: color,
  );
}
