import 'package:flutter/material.dart';

import '../theme.dart';
import '../services/f1_api_client.dart';
import '../widgets/common.dart';

class PodiumPage extends StatefulWidget {
  const PodiumPage({super.key, required this.baseUrl});

  final String baseUrl;

  @override
  State<PodiumPage> createState() => _PodiumPageState();
}

class _PodiumPageState extends State<PodiumPage> {
  final _seasonController = TextEditingController(text: '2026');
  final _roundController = TextEditingController(text: '1');
  final _iterationsController = TextEditingController(text: '12000');

  bool _useNextRace = true;
  bool _loading = false;
  String? _error;
  Map<String, dynamic>? _result;

  @override
  void dispose() {
    _seasonController.dispose();
    _roundController.dispose();
    _iterationsController.dispose();
    super.dispose();
  }

  Future<void> _predictPodium() async {
    setState(() {
      _loading = true;
      _error = null;
    });

    try {
      final payload = <String, dynamic>{
        'season': toInt(_seasonController.text, 2026),
        'iterations': toInt(_iterationsController.text, 12000),
      };
      if (!_useNextRace) {
        payload['round_number'] = toInt(_roundController.text, 1);
      }

      final data = await F1ApiClient(
        widget.baseUrl,
      ).postJson('/predict/podium', payload);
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
      title: 'Podium Prediction',
      subtitle: 'Ranks likely top-3 finishers with podium probabilities.',
      controls: [
        smallNumberField(_seasonController, 'Season'),
        SizedBox(
          width: 190,
          child: SwitchListTile.adaptive(
            contentPadding: EdgeInsets.zero,
            title: const Text('Use Next Race'),
            value: _useNextRace,
            onChanged: (value) {
              setState(() {
                _useNextRace = value;
              });
            },
          ),
        ),
        if (!_useNextRace) smallNumberField(_roundController, 'Round'),
        smallNumberField(_iterationsController, 'Iterations'),
      ],
      onSubmit: _predictPodium,
      loading: _loading,
      submitLabel: 'Run Podium Forecast',
      error: _error,
      result: _result == null
          ? const PlaceholderResult(
              message: 'Run a podium forecast to view top-3 probability board.',
            )
          : _PodiumResult(data: _result!),
    );
  }
}

class _PodiumResult extends StatelessWidget {
  const _PodiumResult({required this.data});

  final Map<String, dynamic> data;

  @override
  Widget build(BuildContext context) {
    final podium = (data['podium'] as List<dynamic>? ?? <dynamic>[])
        .map((entry) => Map<String, dynamic>.from(entry as Map))
        .toList();
    final challengers = (data['challengers'] as List<dynamic>? ?? <dynamic>[])
        .map((entry) => Map<String, dynamic>.from(entry as Map))
        .toList();

    final eventName = '${data['event_name'] ?? 'Unknown Event'}';
    final roundLabel = data['round_number']?.toString() ?? '-';

    return Column(
      children: [
        SectionCard(
          title: 'Projected Podium',
          subtitle: 'Round $roundLabel  |  $eventName',
          child: Column(
            children: [
              for (int i = 0; i < podium.length; i++)
                _PodiumSpotlightTile(driver: podium[i], place: i + 1),
            ],
          ),
        ),
        const SizedBox(height: 12),
        Top10Leaderboard(
          title: 'Race Top 10 Probability Board',
          drivers: challengers,
        ),
      ],
    );
  }
}

class _PodiumSpotlightTile extends StatelessWidget {
  const _PodiumSpotlightTile({required this.driver, required this.place});

  final Map<String, dynamic> driver;
  final int place;

  @override
  Widget build(BuildContext context) {
    final label = switch (place) {
      1 => 'P1',
      2 => 'P2',
      3 => 'P3',
      _ => 'P$place',
    };
    final teamColor = parseHexColor('${driver['team_color_hex'] ?? '#A0A0A0'}');
    final winProb = toDouble('${driver['win_probability'] ?? 0}', 0) * 100;
    final podiumProb =
        toDouble('${driver['podium_probability'] ?? 0}', 0) * 100;

    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      decoration: BoxDecoration(
        color: StitchDesignSystem.surfaceContainerHighest,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: StitchDesignSystem.outlineVariant.withOpacity(0.3)),
      ),
      child: Row(
        children: [
          Container(
            width: 42,
            height: 74,
            decoration: const BoxDecoration(
              color: StitchDesignSystem.primaryContainer,
              borderRadius: BorderRadius.horizontal(
                left: Radius.circular(8),
              ),
            ),
            alignment: Alignment.center,
            child: RotatedBox(
              quarterTurns: 3,
              child: Text(
                label,
                style: StitchDesignSystem.spaceGroteskStyle(fontSize: 14, fontWeight: FontWeight.w700),
              ),
            ),
          ),
          Expanded(
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
              child: Row(
                children: [
                  Container(
                    width: 4,
                    height: 42,
                    decoration: BoxDecoration(
                      color: teamColor,
                      borderRadius: BorderRadius.circular(999),
                    ),
                  ),
                  const SizedBox(width: 8),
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
                  const SizedBox(width: 10),
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Text(
                        'WIN ${winProb.toStringAsFixed(1)}%',
                        style: StitchDesignSystem.jetBrainsMonoStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'TOP3 ${podiumProb.toStringAsFixed(1)}%',
                        style: StitchDesignSystem.jetBrainsMonoStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
