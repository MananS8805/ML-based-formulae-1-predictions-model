import 'package:flutter/material.dart';

import '../theme.dart';
import '../services/f1_api_client.dart';
import '../widgets/common.dart';

class TelemetryPage extends StatefulWidget {
  const TelemetryPage({super.key, required this.baseUrl});

  final String baseUrl;

  @override
  State<TelemetryPage> createState() => _TelemetryPageState();
}

class _TelemetryPageState extends State<TelemetryPage> {
  final _seasonController = TextEditingController(text: '2026');
  final _roundController = TextEditingController(text: '1');

  bool _loading = false;
  String? _error;
  Map<String, dynamic>? _result;

  @override
  void dispose() {
    _seasonController.dispose();
    _roundController.dispose();
    super.dispose();
  }

  Future<void> _loadTelemetry() async {
    setState(() {
      _loading = true;
      _error = null;
    });

    try {
      final season = toInt(_seasonController.text, 2026);
      final round = toInt(_roundController.text, 1);
      final data = await F1ApiClient(widget.baseUrl).getJson(
        '/session/telemetry',
        query: {'season': '$season', 'round_number': '$round'},
      );
      if (!mounted) {
        return;
      }
      setState(() {
        _result = data;
      });
    } catch (error) {
      if (!mounted) {
        return;
      }
      setState(() {
        _error = error.toString();
      });
    } finally {
      if (mounted) {
        setState(() {
          _loading = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return QueryShell(
      title: 'Session Telemetry',
      subtitle: 'Inspect weather snapshot and per-driver pace summary.',
      controls: [
        smallNumberField(_seasonController, 'Season'),
        smallNumberField(_roundController, 'Round'),
      ],
      onSubmit: _loadTelemetry,
      loading: _loading,
      submitLabel: 'Fetch Telemetry',
      error: _error,
      result: _result == null
          ? const PlaceholderResult(
              message: 'Load telemetry to view weather and driver pace.',
            )
          : _TelemetryResult(data: _result!),
    );
  }
}

class _TelemetryResult extends StatelessWidget {
  const _TelemetryResult({required this.data});

  final Map<String, dynamic> data;

  @override
  Widget build(BuildContext context) {
    final weather =
        (data['weather'] as Map<String, dynamic>? ?? <String, dynamic>{});
    final drivers = (data['drivers'] as List<dynamic>? ?? <dynamic>[])
        .cast<Map<String, dynamic>>();

    return SectionCard(
      title: 'Telemetry: ${data['event_name'] ?? 'Unknown Session'}',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            spacing: 10,
            runSpacing: 10,
            children: [
              for (final entry in weather.entries)
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 12,
                    vertical: 6,
                  ),
                  decoration: BoxDecoration(
                    color: StitchDesignSystem.surfaceContainerHighest,
                    borderRadius: BorderRadius.circular(4),
                  ),
                  child: Text(
                    '${entry.key}: ${entry.value}',
                    style: StitchDesignSystem.jetBrainsMonoStyle(fontWeight: FontWeight.w700, fontSize: 13),
                  ),
                ),
            ],
          ),
          const SizedBox(height: 16),
          for (final driver in drivers)
            Container(
              margin: const EdgeInsets.only(bottom: 8),
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: StitchDesignSystem.surfaceContainerLow,
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: StitchDesignSystem.outlineVariant.withOpacity(0.15)),
              ),
              child: Row(
                children: [
                  SizedBox(
                    width: 70,
                    child: Text(
                      '${driver['driver_code']}',
                      style: StitchDesignSystem.spaceGroteskStyle(fontWeight: FontWeight.w700, fontSize: 18),
                    ),
                  ),
                  Expanded(
                    child: Text(
                      'Speed ${driver['average_speed_kph']} kph | '
                      'Lap ${driver['avg_lap_time_seconds']} s | '
                      '${driver['dominant_compound']} | '
                      'Stints ${driver['stint_count']}',
                      style: StitchDesignSystem.interStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.w500,
                        color: StitchDesignSystem.outlineVariant,
                      ),
                    ),
                  ),
                ],
              ),
            ),
        ],
      ),
    );
  }
}
