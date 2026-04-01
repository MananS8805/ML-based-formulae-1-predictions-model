import 'package:flutter/material.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../services/f1_api_client.dart';

class SettingsPage extends StatefulWidget {
  const SettingsPage({super.key});

  @override
  State<SettingsPage> createState() => _SettingsPageState();
}

class _SettingsPageState extends State<SettingsPage> {
  final TextEditingController _baseUrlController = TextEditingController(text: 'http://127.0.0.1:8001');
  bool _checkingHealth = false;
  String _healthStatus = 'Not checked';

  @override
  void dispose() {
    _baseUrlController.dispose();
    super.dispose();
  }

  Future<void> _checkHealth() async {
    setState(() {
      _checkingHealth = true;
      _healthStatus = 'Checking...';
    });

    try {
      final payload = await F1ApiClient(_baseUrlController.text.trim()).getJson('/health');
      if (!mounted) return;
      setState(() {
        _healthStatus = 'Online: ${payload['service'] ?? 'API'}';
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _healthStatus = 'Offline: $error';
      });
    } finally {
      if (mounted) {
        setState(() {
          _checkingHealth = false;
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
          'COMMAND CENTER CONFIG',
          style: StitchDesignSystem.spaceGroteskStyle(
            fontSize: 24,
            fontWeight: FontWeight.w900,
          ),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SectionCard(
              title: 'PIT WALL CONNECTION',
              subtitle: 'VERIFY TELEMETRY ENDPOINT BEFORE INITIATING SIMULATION',
              actions: [
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                  decoration: BoxDecoration(
                    borderRadius: BorderRadius.circular(6),
                    color: StitchDesignSystem.surfaceContainerLowest,
                    border: Border.all(color: StitchDesignSystem.outlineVariant.withOpacity(0.4)),
                  ),
                  child: Text(
                    _healthStatus.toUpperCase(),
                    style: StitchDesignSystem.jetBrainsMonoStyle(fontWeight: FontWeight.w700, fontSize: 13),
                  ),
                ),
              ],
              child: Wrap(
                spacing: 16,
                runSpacing: 16,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  SizedBox(
                    width: double.infinity,
                    child: TextField(
                      controller: _baseUrlController,
                      decoration: const InputDecoration(
                        labelText: 'BACKEND BASE URL',
                        hintText: 'http://127.0.0.1:8001',
                      ),
                      style: StitchDesignSystem.jetBrainsMonoStyle(fontSize: 14),
                    ),
                  ),
                  const SizedBox(height: 16),
                  Row(
                    children: [
                      FilledButton.icon(
                        onPressed: _checkingHealth ? null : _checkHealth,
                        icon: const Icon(Icons.monitor_heart_outlined, size: 18),
                        label: Text(_checkingHealth ? 'CHECKING...' : 'TEST DIAGNOSTICS'),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 32),
            SectionCard(
              title: 'UI THEME PREFERENCES',
              subtitle: 'STITCH ACTIVE PREVIEW THEME IS LOCKED',
              child: const Column(
                children: [
                  ListTile(
                    title: Text('DARK MODE ENFORCED'),
                    trailing: Icon(Icons.lock, color: StitchDesignSystem.primaryContainer),
                  ),
                  ListTile(
                    title: Text('AUTO REFRESH INTERVAL'),
                    trailing: Text('3.0s', style: TextStyle(color: StitchDesignSystem.tertiary, fontWeight: FontWeight.bold)),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
