import 'package:flutter/material.dart';
import '../theme.dart';
import '../services/f1_api_client.dart';

class PredictionsPage extends StatefulWidget {
  const PredictionsPage({super.key});

  @override
  State<PredictionsPage> createState() => _PredictionsPageState();
}

class _PredictionsPageState extends State<PredictionsPage> {
  bool _isLoading = true;
  String _error = '';
  Map<String, dynamic>? _predictionData;

  @override
  void initState() {
    super.initState();
    _fetchPredictions();
  }

  Future<void> _fetchPredictions() async {
    try {
      final client = F1ApiClient('http://127.0.0.1:8001');
      // Monaco is Round 8 in standard recent calendars
      final data = await client.postJson('/predict/winner', {
        'season': 2024,
        'round_number': 8,
        'iterations': 100,
      });
      if (mounted) {
        setState(() {
          _predictionData = data;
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
        leading: IconButton(
          icon: const Icon(Icons.arrow_back, color: Colors.white),
          onPressed: () {},
        ),
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              _predictionData != null 
                  ? '⚡ ${_predictionData!['event_name'].toString().toUpperCase()} — 🏁 QUALI: 2H 34M'
                  : '⚡ MONACO GP — 🏁 QUALI: 2H 34M',
              style: StitchDesignSystem.spaceGroteskStyle(
                color: StitchDesignSystem.primaryContainer,
                fontSize: 10,
                fontWeight: FontWeight.bold,
                letterSpacing: 1.2,
              ),
            ),
            Text(
              'RACE WINNER',
              style: StitchDesignSystem.spaceGroteskStyle(
                fontSize: 18,
                fontWeight: FontWeight.w900,
              ),
            ),
          ],
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh, color: Colors.white60), 
            onPressed: () {
              setState(() {
                _isLoading = true;
                _error = '';
              });
              _fetchPredictions();
            }
          ),
          IconButton(icon: const Icon(Icons.settings_input_component, color: Colors.white60), onPressed: () {}),
        ],
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator(color: StitchDesignSystem.primaryContainer))
          : _error.isNotEmpty
              ? Center(child: Text('API ERROR: $_error', style: const TextStyle(color: StitchDesignSystem.primaryContainer)))
              : _buildDashboard(),
    );
  }

  Widget _buildDashboard() {
    final winner = _predictionData!['winner'];
    final winProb = (winner['win_probability'] as num).toDouble();
    final podiumProb = (winner['podium_probability'] as num).toDouble();

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          DriverHeroCard(
            driverName: winner['driver_name'],
            teamName: winner['team_name'],
            teamColorHex: winner['team_color_hex'],
          ),
          const SizedBox(height: 24),
          WinProbabilityCard(probability: winProb),
          const SizedBox(height: 32),
          const SectionHeader(title: 'Key Factors', color: StitchDesignSystem.primaryContainer),
          const SizedBox(height: 16),
          const FactorItem(icon: Icons.bolt, label: 'Grid Position', value: 'P1', color: StitchDesignSystem.primaryContainer),
          const FactorItem(icon: Icons.bar_chart, label: 'Recent Form', value: '4.2/5', color: StitchDesignSystem.tertiary),
          const FactorItem(icon: Icons.speed, label: 'Quali Pace', value: '+0.234s', color: StitchDesignSystem.secondary),
          const SizedBox(height: 32),
          const SectionHeader(title: 'Monte Carlo Probability Distribution', color: StitchDesignSystem.secondary),
          const SizedBox(height: 16),
          MonteCarloDistribution(
            winProb: winProb,
            podiumProb: podiumProb,
          ),
          const SizedBox(height: 80),
        ],
      ),
    );
  }
}

class DriverHeroCard extends StatelessWidget {
  const DriverHeroCard({
    super.key,
    required this.driverName,
    required this.teamName,
    required this.teamColorHex,
  });

  final String driverName;
  final String teamName;
  final String teamColorHex;

  @override
  Widget build(BuildContext context) {
    final color = Color(int.parse(teamColorHex.replaceFirst('#', '0xFF')));

    return Container(
      padding: const EdgeInsets.all(24),
      decoration: BoxDecoration(
        color: StitchDesignSystem.surfaceContainer,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.white.withOpacity(0.05)),
      ),
      child: Row(
        children: [
          Stack(
            alignment: Alignment.center,
            children: [
              Container(
                width: 120,
                height: 120,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  border: Border.all(color: color, width: 3),
                  boxShadow: [
                    BoxShadow(
                      color: color.withOpacity(0.3),
                      blurRadius: 20,
                      spreadRadius: 5,
                    ),
                  ],
                ),
              ),
              ClipRRect(
                borderRadius: BorderRadius.circular(60),
                child: Image.network(
                  'https://lh3.googleusercontent.com/aida-public/AB6AXuCOuMYT_73pQTOtKVzAeWxhUmiLuzo4yUydbOrfWr-PC5nSfB6Md0XPshqAgGnBB2Q_IPG_Yi6xwQ-xbo6iqS7WMIzcfls-9msAb_rnboigMtFvbDOxD-8YS1O7ghuaKrPrQy6GnPURjzM_tQHD2JMzZie9g1eNPRckveeQrKm_j3CpdeT7y9nbnm1K_LVfgDTAES2Zb_8IRe5h4E6idXNE4uSbuLg-iGSVWQCxRijYB4jS9U76uwSKewzvluqku5OCNWGZNqeDAq8',
                  width: 110,
                  height: 110,
                  fit: BoxFit.cover,
                  errorBuilder: (context, error, stackTrace) => Container(
                    width: 110, height: 110, color: StitchDesignSystem.surfaceContainerHighest,
                    child: const Center(child: Icon(Icons.person, size: 50, color: Colors.white24)),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(width: 24),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'P1 PROJECTED',
                  style: StitchDesignSystem.jetBrainsMonoStyle(
                    color: StitchDesignSystem.tertiary,
                    fontSize: 12,
                    fontWeight: FontWeight.w700,
                  ),
                ),
                Text(
                  driverName.toUpperCase().replaceFirst(' ', '\n'), // Splits Max Verstappen
                  style: StitchDesignSystem.spaceGroteskStyle(
                    fontSize: 30,
                    fontWeight: FontWeight.w900,
                  ).copyWith(height: 0.95),
                ),
                const SizedBox(height: 8),
                Text(
                  teamName.toUpperCase(),
                  style: StitchDesignSystem.interStyle(
                    color: Colors.white.withOpacity(0.5),
                    fontSize: 10,
                    letterSpacing: 2,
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

class WinProbabilityCard extends StatelessWidget {
  const WinProbabilityCard({super.key, required this.probability});

  final double probability;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(24),
      decoration: BoxDecoration(
        color: StitchDesignSystem.surfaceContainerHighest,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'WIN PROBABILITY',
            style: StitchDesignSystem.interStyle(color: Colors.white54, fontSize: 10, fontWeight: FontWeight.bold, letterSpacing: 1.5),
          ),
          const SizedBox(height: 8),
          Row(
            crossAxisAlignment: CrossAxisAlignment.baseline,
            textBaseline: TextBaseline.alphabetic,
            children: [
              Text(
                '${(probability * 100).toStringAsFixed(1)}%',
                style: StitchDesignSystem.jetBrainsMonoStyle(fontSize: 48, fontWeight: FontWeight.w700),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Row(
            children: [
              const Icon(Icons.trending_up, color: StitchDesignSystem.tertiary, size: 16),
              const SizedBox(width: 4),
              Text(
                '▲ MODEL CONFIDENCE',
                style: StitchDesignSystem.jetBrainsMonoStyle(color: StitchDesignSystem.tertiary, fontSize: 12),
              ),
            ],
          ),
          const SizedBox(height: 24),
          Stack(
            children: [
              Container(height: 8, decoration: BoxDecoration(color: Colors.black26, borderRadius: BorderRadius.circular(4))),
              FractionallySizedBox(
                widthFactor: probability,
                child: Container(
                  height: 8,
                  decoration: BoxDecoration(
                    gradient: StitchDesignSystem.primaryGradient,
                    borderRadius: BorderRadius.circular(4),
                    boxShadow: [BoxShadow(color: StitchDesignSystem.primaryContainer.withOpacity(0.4), blurRadius: 10)],
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class SectionHeader extends StatelessWidget {
  final String title;
  final Color color;
  const SectionHeader({super.key, required this.title, required this.color});

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Container(width: 4, height: 24, color: color),
        const SizedBox(width: 8),
        Text(title, style: StitchDesignSystem.spaceGroteskStyle(fontSize: 18, fontWeight: FontWeight.bold)),
      ],
    );
  }
}

class FactorItem extends StatelessWidget {
  final IconData icon;
  final String label;
  final String value;
  final Color color;
  const FactorItem({super.key, required this.icon, required this.label, required this.value, required this.color});

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(color: StitchDesignSystem.surfaceContainerLow, borderRadius: BorderRadius.circular(8)),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(color: color.withOpacity(0.1), borderRadius: BorderRadius.circular(4)),
                child: Icon(icon, color: color, size: 18),
              ),
              const SizedBox(width: 12),
              Text(label, style: StitchDesignSystem.interStyle(fontWeight: FontWeight.w500)),
            ],
          ),
          Text(value, style: StitchDesignSystem.jetBrainsMonoStyle(fontWeight: FontWeight.bold)),
        ],
      ),
    );
  }
}

class MonteCarloDistribution extends StatelessWidget {
  const MonteCarloDistribution({
    super.key,
    required this.winProb,
    required this.podiumProb,
  });

  final double winProb;
  final double podiumProb;

  @override
  Widget build(BuildContext context) {
    // Math checks for the visualization
    final p2p3 = (podiumProb - winProb).clamp(0.0, 1.0);
    final points = (1.0 - podiumProb).clamp(0.0, 1.0) * 0.8;
    final dnf = (1.0 - podiumProb).clamp(0.0, 1.0) * 0.2;

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: StitchDesignSystem.surfaceContainerLow,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: Colors.white.withOpacity(0.05)),
      ),
      child: Column(
        children: [
          DistributionBar(label: 'P1 WINNER', value: winProb, color: Colors.amber),
          DistributionBar(label: 'PODIUM (P2-P3)', value: p2p3, color: Colors.grey),
          DistributionBar(label: 'POINTS (P4-P10)', value: points, color: StitchDesignSystem.tertiary),
          DistributionBar(label: 'NO SCORE / DNF', value: dnf, color: Colors.red.withOpacity(0.5)),
        ],
      ),
    );
  }
}

class DistributionBar extends StatelessWidget {
  final String label;
  final double value;
  final Color color;
  const DistributionBar({super.key, required this.label, required this.value, required this.color});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Column(
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(label, style: StitchDesignSystem.jetBrainsMonoStyle(fontSize: 10, color: Colors.white54)),
              Text('${(value * 100).toStringAsFixed(1)}%', style: StitchDesignSystem.jetBrainsMonoStyle(fontSize: 10)),
            ],
          ),
          const SizedBox(height: 4),
          Stack(
            children: [
              Container(height: 12, decoration: BoxDecoration(color: Colors.black26, borderRadius: BorderRadius.circular(2))),
              FractionallySizedBox(
                widthFactor: value,
                child: Container(height: 12, decoration: BoxDecoration(color: color, borderRadius: BorderRadius.circular(2))),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
