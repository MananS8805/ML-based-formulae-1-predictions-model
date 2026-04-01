import 'package:flutter/material.dart';
import '../theme.dart';
import '../services/f1_api_client.dart';
import '../widgets/common.dart';

class ProfilePage extends StatefulWidget {
  const ProfilePage({super.key});

  @override
  State<ProfilePage> createState() => _ProfilePageState();
}

class _ProfilePageState extends State<ProfilePage> {
  bool _isLoading = true;
  String _error = '';
  Map<String, dynamic>? _telemetryData;

  @override
  void initState() {
    super.initState();
    _fetchSessionTelemetry();
  }

  Future<void> _fetchSessionTelemetry() async {
    try {
      final client = F1ApiClient('http://127.0.0.1:8001');
      // Using Monaco (Round 8, 2024) to match the other tabs
      final data = await client.getJson('/session/telemetry?season=2024&round_number=8');
      if (mounted) {
        setState(() {
          _telemetryData = data;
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
          'PILOT DOSSIER',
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
              _fetchSessionTelemetry();
            }
          ),
        ],
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator(color: StitchDesignSystem.tertiary))
          : _error.isNotEmpty
              ? Center(child: Text('API ERROR: $_error', style: const TextStyle(color: StitchDesignSystem.primaryContainer)))
              : _buildProfileContent(),
    );
  }

  Widget _buildProfileContent() {
    final weather = _telemetryData!['weather'] as Map<String, dynamic>;
    final eventName = _telemetryData!['event_name'];

    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          Container(
            width: 120,
            height: 120,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              border: Border.all(color: StitchDesignSystem.primaryContainer, width: 2),
              image: const DecorationImage(
                image: NetworkImage('https://lh3.googleusercontent.com/aida-public/AB6AXuCOuMYT_73pQTOtKVzAeWxhUmiLuzo4yUydbOrfWr-PC5nSfB6Md0XPshqAgGnBB2Q_IPG_Yi6xwQ-xbo6iqS7WMIzcfls-9msAb_rnboigMtFvbDOxD-8YS1O7ghuaKrPrQy6GnPURjzM_tQHD2JMzZie9g1eNPRckveeQrKm_j3CpdeT7y9nbnm1K_LVfgDTAES2Zb_8IRe5h4E6idXNE4uSbuLg-iGSVWQCxRijYB4jS9U76uwSKewzvluqku5OCNWGZNqeDAq8'),
                fit: BoxFit.cover,
              ),
            ),
          ),
          const SizedBox(height: 24),
          Text('GUEST ANALYST', style: StitchDesignSystem.jetBrainsMonoStyle(color: StitchDesignSystem.tertiary, fontWeight: FontWeight.bold)),
          Text('AUTHORIZATION: LVL 4', style: StitchDesignSystem.spaceGroteskStyle(fontSize: 28, fontWeight: FontWeight.w900)),
          const SizedBox(height: 48),
          
          SectionCard(
            title: 'LIVE TRACK TELEMETRY',
            subtitle: eventName.toString().toUpperCase(),
            child: Column(
              children: [
                _WeatherRow(
                  icon: Icons.thermostat,
                  label: 'AIR TEMPERATURE',
                  value: '${weather['AirTemp']}°C',
                ),
                const SizedBox(height: 12),
                _WeatherRow(
                  icon: Icons.layers,
                  label: 'TRACK TEMPERATURE',
                  value: '${weather['TrackTemp']}°C',
                ),
                const SizedBox(height: 12),
                _WeatherRow(
                  icon: Icons.water_drop,
                  label: 'HUMIDITY',
                  value: '${weather['Humidity']}%',
                ),
                const SizedBox(height: 12),
                _WeatherRow(
                  icon: Icons.air,
                  label: 'WIND SPEED',
                  value: '${weather['WindSpeed']} m/s',
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _WeatherRow extends StatelessWidget {
  const _WeatherRow({
    required this.icon,
    required this.label,
    required this.value,
  });

  final IconData icon;
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
      decoration: BoxDecoration(
        color: StitchDesignSystem.surfaceContainerLowest,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Row(
            children: [
              Icon(icon, color: Colors.white54, size: 18),
              const SizedBox(width: 12),
              Text(label, style: StitchDesignSystem.jetBrainsMonoStyle(fontSize: 12, color: Colors.white54)),
            ],
          ),
          Text(value, style: StitchDesignSystem.jetBrainsMonoStyle(fontSize: 14, fontWeight: FontWeight.bold)),
        ],
      ),
    );
  }
}
