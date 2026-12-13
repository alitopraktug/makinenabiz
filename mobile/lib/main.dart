import 'dart:async';

import 'package:material_ui/material_ui.dart';

import 'screens/jobs.dart';
import 'screens/login.dart';
import 'session.dart';
import 'store.dart';
import 'theme.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final session = Session(await Store.open());
  await session.restore();
  runApp(MakineNabiz(session: session));
}

class MakineNabiz extends StatefulWidget {
  const MakineNabiz({super.key, required this.session});
  final Session session;

  @override
  State<MakineNabiz> createState() => _MakineNabizState();
}

class _MakineNabizState extends State<MakineNabiz> {
  final _messenger = GlobalKey<ScaffoldMessengerState>();
  final _navigator = GlobalKey<NavigatorState>();
  late final AppLifecycleListener _lifecycle;
  late final StreamSubscription<String> _messages;
  late bool _signedIn = widget.session.user != null;

  @override
  void initState() {
    super.initState();
    _lifecycle = AppLifecycleListener(onResume: widget.session.resume);
    _messages = widget.session.messages.listen((text) {
      _messenger.currentState
        ?..hideCurrentSnackBar()
        ..showSnackBar(SnackBar(content: Text(text)));
    });
    widget.session.addListener(_onSession);
  }

  void _onSession() {
    final signedIn = widget.session.user != null;
    if (signedIn == _signedIn) return;
    // Oturum düşünce açık iş ekranı da kapanır.
    _navigator.currentState?.popUntil((route) => route.isFirst);
    setState(() => _signedIn = signedIn);
  }

  @override
  void dispose() {
    widget.session.removeListener(_onSession);
    _messages.cancel();
    _lifecycle.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'MakineNabız',
    debugShowCheckedModeBanner: false,
    theme: appTheme(),
    scaffoldMessengerKey: _messenger,
    navigatorKey: _navigator,
    locale: const Locale('tr'),
    supportedLocales: const [Locale('tr')],
    localizationsDelegates: GlobalMaterialLocalizations.delegates,
    home: _signedIn ? JobsScreen(session: widget.session) : LoginScreen(session: widget.session),
  );
}
