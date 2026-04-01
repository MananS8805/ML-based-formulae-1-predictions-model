import 'package:flutter/material.dart';

import '../theme.dart';
import '../services/f1_api_client.dart';
import '../widgets/common.dart';

class WinnerPage extends StatefulWidget {
  const WinnerPage({super.key, required this.baseUrl});

  final String baseUrl;

  @override
  State<WinnerPage> createState() => _WinnerPageState();
}

class _WinnerPageState extends State<WinnerPage> {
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

  Future<void> _predictWinner() async {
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
      ).postJson('/predict/winner', payload);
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
      title: 'Winner Prediction',
      subtitle:
          'Predict race winner probability from FastF1 + Ergast + XGBoost + Monte Carlo.',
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
      onSubmit: _predictWinner,
      loading: _loading,
      submitLabel: 'Run Winner Forecast',
      error: _error,
      result: _result == null
          ? const PlaceholderResult(
              message: 'Run a winner forecast to view contenders.',
            )
          : _WinnerResult(data: _result!),
    );
  }
}

class _WinnerResult extends StatelessWidget {
  const _WinnerResult({required this.data});

  final Map<String, dynamic> data;

  @override
  Widget build(BuildContext context) {
    final winner = Map<String, dynamic>.from(
      (data['winner'] as Map<dynamic, dynamic>? ?? <dynamic, dynamic>{}),
    );
    final contenders = (data['contenders'] as List<dynamic>? ?? <dynamic>[])
        .map((entry) => Map<String, dynamic>.from(entry as Map))
        .toList();

    final eventName = '${data['event_name'] ?? 'Unknown Event'}';
    final roundLabel = data['round_number']?.toString() ?? '-';

    return Column(
      children: [
        SectionCard(
          title: 'Projected Winner',
          subtitle: 'Round $roundLabel  |  $eventName',
          child: winner.isEmpty
              ? Text(
                  'Winner data unavailable for this response.',
                  style: StitchDesignSystem.interStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w700,
                    color: StitchDesignSystem.outlineVariant,
                  ),
                )
              : DriverProbabilityTile(driver: winner, highlight: true),
        ),
        const SizedBox(height: 12),
        Top10Leaderboard(
          title: 'Race Top 10 Probability Board',
          drivers: contenders,
        ),
      ],
    );
  }
}
