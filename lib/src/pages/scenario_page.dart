import 'package:flutter/material.dart';

import '../theme.dart';
import '../services/f1_api_client.dart';
import '../widgets/common.dart';

class ScenarioPage extends StatefulWidget {
  const ScenarioPage({super.key, required this.baseUrl});

  final String baseUrl;

  @override
  State<ScenarioPage> createState() => _ScenarioPageState();
}

class _ScenarioPageState extends State<ScenarioPage> {
  final _seasonController = TextEditingController(text: '2026');
  final _roundController = TextEditingController(text: '3');
  final _eventController = TextEditingController(text: 'Custom Wet Monaco');
  final _iterationsController = TextEditingController(text: '12000');
  final _lapsController = TextEditingController(text: '78');
  final _dnfController = TextEditingController(text: '0.008');
  final _safetyCarController = TextEditingController(text: '0.07');

  final _airTempController = TextEditingController(text: '18');
  final _trackTempController = TextEditingController(text: '21');
  final _humidityController = TextEditingController(text: '85');
  final _windController = TextEditingController(text: '5');
  final _rainfallController = TextEditingController(text: '1.0');

  final List<DriverFormControllers> _drivers = [];

  bool _loading = false;
  String? _error;
  Map<String, dynamic>? _result;
  String _circuitType = 'Street';

  @override
  void initState() {
    super.initState();
    _drivers.addAll([
      DriverFormControllers(
        code: 'LEC',
        name: 'Charles Leclerc',
        team: 'Ferrari',
        grid: '1',
        quali: '71.2',
        compound: 'INTERMEDIATE',
        form: '0.82',
        speed: '205.4',
      ),
      DriverFormControllers(
        code: 'NOR',
        name: 'Lando Norris',
        team: 'McLaren',
        grid: '2',
        quali: '71.5',
        compound: 'INTERMEDIATE',
        form: '0.77',
        speed: '204.1',
      ),
      DriverFormControllers(
        code: 'VER',
        name: 'Max Verstappen',
        team: 'Red Bull Racing',
        grid: '3',
        quali: '71.7',
        compound: 'INTERMEDIATE',
        form: '0.79',
        speed: '206.0',
      ),
    ]);
  }

  @override
  void dispose() {
    _seasonController.dispose();
    _roundController.dispose();
    _eventController.dispose();
    _iterationsController.dispose();
    _lapsController.dispose();
    _dnfController.dispose();
    _safetyCarController.dispose();
    _airTempController.dispose();
    _trackTempController.dispose();
    _humidityController.dispose();
    _windController.dispose();
    _rainfallController.dispose();
    for (final driver in _drivers) {
      driver.dispose();
    }
    super.dispose();
  }

  void _addDriver() {
    setState(() {
      _drivers.add(
        DriverFormControllers(
          code: 'DRV${_drivers.length + 1}',
          name: 'New Driver',
          team: 'Unknown',
          grid: '${_drivers.length + 1}',
          quali: '',
          compound: 'SOFT',
          form: '',
          speed: '',
        ),
      );
    });
  }

  void _removeDriver(int index) {
    if (_drivers.length <= 3) {
      return;
    }
    setState(() {
      final removed = _drivers.removeAt(index);
      removed.dispose();
    });
  }

  Future<void> _simulateScenario() async {
    if (_drivers.length < 3) {
      setState(() {
        _error = 'Scenario simulation requires at least 3 drivers.';
      });
      return;
    }

    setState(() {
      _loading = true;
      _error = null;
    });

    try {
      final payload = {
        'season': toInt(_seasonController.text, 2026),
        'round_number': toInt(_roundController.text, 3),
        'event_name': _eventController.text.trim(),
        'iterations': toInt(_iterationsController.text, 12000),
        'race_laps': toInt(_lapsController.text, 78),
        'dnf_probability_per_car_lap': toDouble(_dnfController.text, 0.008),
        'safety_car_probability_per_lap': toDouble(
          _safetyCarController.text,
          0.07,
        ),
        'circuit_type': _circuitType,
        'weather': {
          'air_temp': toDouble(_airTempController.text, 25),
          'track_temp': toDouble(_trackTempController.text, 35),
          'humidity': toDouble(_humidityController.text, 50),
          'wind_speed': toDouble(_windController.text, 8),
          'rainfall': toDouble(_rainfallController.text, 0),
        },
        'drivers': _drivers.map((driver) => driver.toJson()).toList(),
      };

      final data = await F1ApiClient(
        widget.baseUrl,
      ).postJson('/predict/scenario', payload);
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
    final compact = MediaQuery.sizeOf(context).width < 900;

    return QueryShell(
      title: 'Scenario Simulator',
      subtitle:
          'Create hypothetical race conditions and compare forecasted outcomes.',
      controls: [
        smallNumberField(_seasonController, 'Season'),
        smallNumberField(_roundController, 'Round'),
        smallNumberField(_iterationsController, 'Iterations'),
        smallNumberField(_lapsController, 'Race Laps'),
        smallDecimalField(_dnfController, 'DNF/lap'),
        smallDecimalField(_safetyCarController, 'Safety Car/lap'),
        SizedBox(
          width: 170,
          child: DropdownButtonFormField<String>(
            initialValue: _circuitType,
            items: const ['Street', 'Race', 'High-Speed']
                .map((type) => DropdownMenuItem(value: type, child: Text(type)))
                .toList(),
            onChanged: (value) {
              if (value == null) {
                return;
              }
              setState(() {
                _circuitType = value;
              });
            },
            decoration: const InputDecoration(labelText: 'Circuit Type'),
          ),
        ),
        SizedBox(
          width: compact ? double.infinity : 320,
          child: TextField(
            controller: _eventController,
            decoration: const InputDecoration(labelText: 'Event Name'),
          ),
        ),
      ],
      onSubmit: _simulateScenario,
      loading: _loading,
      submitLabel: 'Run Scenario Simulation',
      error: _error,
      topContent: Column(
        children: [
          const SizedBox(height: 12),
          SectionCard(
            title: 'Weather Inputs',
            child: Wrap(
              spacing: 10,
              runSpacing: 10,
              children: [
                smallDecimalField(_airTempController, 'Air Temp'),
                smallDecimalField(_trackTempController, 'Track Temp'),
                smallDecimalField(_humidityController, 'Humidity'),
                smallDecimalField(_windController, 'Wind Speed'),
                smallDecimalField(_rainfallController, 'Rainfall'),
              ],
            ),
          ),
          const SizedBox(height: 10),
          SectionCard(
            title: 'Driver Grid',
            actions: [
              FilledButton.tonalIcon(
                onPressed: _addDriver,
                icon: const Icon(Icons.add),
                label: const Text('Add Driver'),
              ),
            ],
            child: Column(
              children: [
                for (int i = 0; i < _drivers.length; i++)
                  DriverEditorCard(
                    index: i,
                    controllers: _drivers[i],
                    canRemove: _drivers.length > 3,
                    onRemove: () => _removeDriver(i),
                  ),
              ],
            ),
          ),
        ],
      ),
      result: _result == null
          ? const PlaceholderResult(
              message:
                  'Define a scenario and run simulation to view ranking output.',
            )
          : _ScenarioResult(data: _result!),
    );
  }
}

class _ScenarioResult extends StatelessWidget {
  const _ScenarioResult({required this.data});

  final Map<String, dynamic> data;

  @override
  Widget build(BuildContext context) {
    final ranking = (data['ranking'] as List<dynamic>)
        .cast<Map<String, dynamic>>();
    return SectionCard(
      title: 'Result: ${data['event_name'] ?? 'Custom Scenario'}',
      subtitle:
          'Laps ${data['race_laps']} | Iterations ${data['simulated_iterations']}',
      child: Column(
        children: [
          for (final driver in ranking) DriverProbabilityTile(driver: driver),
        ],
      ),
    );
  }
}

class DriverEditorCard extends StatelessWidget {
  const DriverEditorCard({
    super.key,
    required this.index,
    required this.controllers,
    required this.onRemove,
    required this.canRemove,
  });

  final int index;
  final DriverFormControllers controllers;
  final VoidCallback onRemove;
  final bool canRemove;

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: StitchDesignSystem.surfaceContainerLow,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: StitchDesignSystem.outlineVariant.withOpacity(0.3)),
      ),
      child: Column(
        children: [
          Row(
            children: [
              Text(
                'Driver ${index + 1}',
                style: StitchDesignSystem.spaceGroteskStyle(fontWeight: FontWeight.w700, fontSize: 18),
              ),
              const Spacer(),
              IconButton(
                onPressed: canRemove ? onRemove : null,
                icon: const Icon(Icons.delete_outline),
              ),
            ],
          ),
          Wrap(
            spacing: 10,
            runSpacing: 10,
            children: [
              smallTextField(controllers.codeController, 'Code', width: 100),
              smallTextField(controllers.nameController, 'Name', width: 220),
              smallTextField(controllers.teamController, 'Team', width: 180),
              smallTextField(
                controllers.compoundController,
                'Compound',
                width: 150,
              ),
              smallTextField(controllers.gridController, 'Grid', width: 95),
              smallTextField(
                controllers.qualiController,
                'Quali (s)',
                width: 110,
              ),
              smallTextField(controllers.formController, 'Form', width: 95),
              smallTextField(controllers.speedController, 'Speed', width: 110),
            ],
          ),
        ],
      ),
    );
  }
}

class DriverFormControllers {
  DriverFormControllers({
    required String code,
    required String name,
    required String team,
    required String grid,
    required String quali,
    required String compound,
    required String form,
    required String speed,
  }) : codeController = TextEditingController(text: code),
       nameController = TextEditingController(text: name),
       teamController = TextEditingController(text: team),
       gridController = TextEditingController(text: grid),
       qualiController = TextEditingController(text: quali),
       compoundController = TextEditingController(text: compound),
       formController = TextEditingController(text: form),
       speedController = TextEditingController(text: speed);

  final TextEditingController codeController;
  final TextEditingController nameController;
  final TextEditingController teamController;
  final TextEditingController gridController;
  final TextEditingController qualiController;
  final TextEditingController compoundController;
  final TextEditingController formController;
  final TextEditingController speedController;

  Map<String, dynamic> toJson() {
    return {
      'driver_code': codeController.text.trim(),
      'driver_name': nameController.text.trim(),
      'team_name': teamController.text.trim(),
      'grid_position': toDouble(gridController.text, 20),
      'quali_time_seconds': toNullableDouble(qualiController.text),
      'dominant_compound': compoundController.text.trim(),
      'form_index': toNullableDouble(formController.text),
      'average_speed_kph': toNullableDouble(speedController.text),
    };
  }

  void dispose() {
    codeController.dispose();
    nameController.dispose();
    teamController.dispose();
    gridController.dispose();
    qualiController.dispose();
    compoundController.dispose();
    formController.dispose();
    speedController.dispose();
  }
}
