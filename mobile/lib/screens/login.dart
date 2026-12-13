import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../api.dart';
import '../models.dart';
import '../session.dart';
import '../theme.dart';
import '../widgets/pulse_ring.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key, required this.session});
  final Session session;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  late final _server = TextEditingController(text: widget.session.server);
  final _email = TextEditingController();
  final _password = TextEditingController();
  late String? _error = widget.session.loginMessage;
  bool _showServer = false;
  bool _busy = false;

  // Halkanın ne anlattığını gösteren sabit örnek; gerçek bir makineye ait değildir.
  static final _healthy = Sensor(
    id: 0,
    measure: 'rms',
    warningLimit: .15,
    criticalLimit: .25,
    runId: null,
    trend: [for (var i = 0; i < trendLength; i++) .08 + .003 * ((i * 7) % 5 - 2)],
    seenAt: null,
  );

  @override
  void dispose() {
    _server.dispose();
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (_busy) return;
    final address = cleanServer(_server.text);
    if (address == null) {
      setState(() {
        _showServer = true;
        _error = 'Sunucu adresi anlaşılamadı. Örnek: 192.168.1.20:8000';
      });
      return;
    }
    if (_email.text.trim().isEmpty || _password.text.isEmpty) {
      setState(() => _error = 'E-posta ve şifreni yaz.');
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await widget.session.login(address, _email.text, _password.text);
      TextInput.finishAutofillContext();
    } on ApiError catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.status == 0 ? 'Sunucuya ulaşılamadı. Wi-Fi bağlantını ve sunucu adresini kontrol et.' : error.message;
        _showServer |= error.status == 0;
      });
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final form = Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (_error case final error?) ...[
          Semantics(
            liveRegion: true,
            child: Container(
              padding: const EdgeInsets.all(12),
              decoration: const BoxDecoration(
                color: Color(0xFFFBE6E2),
                border: Border(left: BorderSide(color: Reseda.red, width: 5)),
              ),
              child: Text(error, style: const TextStyle(fontSize: 17, color: Color(0xFF74170F))),
            ),
          ),
          const SizedBox(height: 16),
        ],
        TextField(
          controller: _email,
          decoration: const InputDecoration(labelText: 'E-posta'),
          keyboardType: TextInputType.emailAddress,
          textInputAction: TextInputAction.next,
          autofillHints: const [AutofillHints.username],
          autocorrect: false,
        ),
        const SizedBox(height: 14),
        TextField(
          controller: _password,
          decoration: const InputDecoration(labelText: 'Şifre'),
          obscureText: true,
          autofillHints: const [AutofillHints.password],
          onSubmitted: (_) => _submit(),
        ),
        if (_showServer) ...[
          const SizedBox(height: 14),
          TextField(
            controller: _server,
            decoration: const InputDecoration(
              labelText: 'Sunucu adresi',
              helperText: 'Yöneticinden alabilirsin. Örnek: 192.168.1.20:8000',
              helperMaxLines: 2,
            ),
            keyboardType: TextInputType.url,
            autocorrect: false,
          ),
        ],
        const SizedBox(height: 18),
        FilledButton(onPressed: _busy ? null : _submit, child: Text(_busy ? 'Giriliyor…' : 'Giriş yap')),
        if (!_showServer) ...[
          const SizedBox(height: 6),
          TextButton(onPressed: () => setState(() => _showServer = true), child: const Text('Sunucu adresini değiştir')),
        ],
      ],
    );
    return Scaffold(
      backgroundColor: Reseda.deep,
      body: AnnotatedRegion(
        value: SystemUiOverlayStyle.light,
        child: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(20),
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 440),
                child: Column(
                  children: [
                    ExcludeSemantics(child: PulseRing(sensor: _healthy, size: 132, onPaint: true)),
                    const SizedBox(height: 10),
                    Text('MakineNabız', style: Theme.of(context).textTheme.headlineMedium!.copyWith(color: Colors.white)),
                    const SizedBox(height: 4),
                    const Text('Teknisyen girişi', style: TextStyle(fontSize: 18, color: Reseda.text)),
                    const SizedBox(height: 24),
                    Container(
                      padding: const EdgeInsets.all(20),
                      decoration: BoxDecoration(color: Reseda.sheet, borderRadius: BorderRadius.circular(8)),
                      child: AutofillGroup(child: form),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
