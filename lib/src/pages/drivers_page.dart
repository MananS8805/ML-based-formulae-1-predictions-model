import 'package:flutter/material.dart';
import '../theme.dart';
import '../services/f1_api_client.dart';

class DriversPage extends StatefulWidget {
  const DriversPage({super.key});

  @override
  State<DriversPage> createState() => _DriversPageState();
}

class _DriversPageState extends State<DriversPage> {
  bool _isLoading = true;
  String _error = '';
  List<dynamic> _drivers = [];

  @override
  void initState() {
    super.initState();
    _fetchGridContenders();
  }

  Future<void> _fetchGridContenders() async {
    try {
      final client = F1ApiClient('http://127.0.0.1:8001');
      final data = await client.postJson('/predict/podium', {
        'season': 2024,
        'round_number': 8,
        'iterations': 100,
      });
      if (mounted) {
        setState(() {
          _drivers = [
            ...data['podium'],
            ...data['challengers']
          ];
          _isLoading = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _error = e.toString();
          _isLoading = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.transparent,
      appBar: AppBar(
        backgroundColor: StitchDesignSystem.background.withOpacity(0.9),
        elevation: 0,
        title: Text(
          'GRID CONTENDERS',
          style: StitchDesignSystem.spaceGroteskStyle(fontSize: 24, fontWeight: FontWeight.w900),
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh, color: Colors.white60), 
            onPressed: () {
              setState(() {
                _isLoading = true;
                _error = '';
              });
              _fetchGridContenders();
            }
          ),
        ],
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator(color: StitchDesignSystem.tertiary))
          : _error.isNotEmpty
              ? Center(child: Text('API ERROR: $_error', style: const TextStyle(color: StitchDesignSystem.primaryContainer)))
              : ListView.separated(
                  padding: const EdgeInsets.all(24),
                  itemCount: _drivers.length,
                  separatorBuilder: (context, index) => const SizedBox(height: 16),
                  itemBuilder: (context, index) {
                    final driver = _drivers[index];
                    return _DriverCard(
                      position: index + 1,
                      name: driver['driver_name'],
                      team: driver['team_name'],
                      code: driver['driver_code'],
                      teamColorHex: driver['team_color_hex'],
                      winProbability: (driver['podium_probability'] as num).toDouble(),
                    );
                  },
                ),
    );
  }
}

class _DriverCard extends StatelessWidget {
  const _DriverCard({
    required this.position,
    required this.name,
    required this.team,
    required this.code,
    required this.teamColorHex,
    required this.winProbability,
  });

  final int position;
  final String name;
  final String team;
  final String code;
  final String teamColorHex;
  final double winProbability;

  @override
  Widget build(BuildContext context) {
    final teamColor = Color(int.parse(teamColorHex.replaceFirst('#', '0xFF')));

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: StitchDesignSystem.surfaceContainer,
        borderRadius: BorderRadius.circular(12),
        border: Border(left: BorderSide(color: teamColor, width: 4)),
      ),
      child: Row(
        children: [
          Text(
            position.toString().padLeft(2, '0'),
            style: StitchDesignSystem.jetBrainsMonoStyle(
              fontSize: 24,
              color: Colors.white24,
              fontWeight: FontWeight.w700,
            ),
          ),
          const SizedBox(width: 24),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  name,
                  style: StitchDesignSystem.spaceGroteskStyle(
                    fontSize: 20,
                    fontWeight: FontWeight.w800,
                    letterSpacing: -0.5,
                  ),
                ),
                Text(
                  team.toUpperCase(),
                  style: StitchDesignSystem.jetBrainsMonoStyle(
                    fontSize: 10,
                    color: Colors.white54,
                    letterSpacing: 1.5,
                  ),
                ),
              ],
            ),
          ),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
            decoration: BoxDecoration(
              color: StitchDesignSystem.surfaceContainerHighest,
              borderRadius: BorderRadius.circular(8),
            ),
            child: Column(
              children: [
                Text('${(winProbability * 100).toStringAsFixed(1)}%', style: StitchDesignSystem.jetBrainsMonoStyle(fontSize: 18, color: StitchDesignSystem.tertiary, fontWeight: FontWeight.bold)),
                Text('PODIUM CHANCE', style: StitchDesignSystem.jetBrainsMonoStyle(fontSize: 8, color: Colors.white54)),
              ],
            ),
          )
        ],
      ),
    );
  }
}
