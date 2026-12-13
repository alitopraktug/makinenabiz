import 'package:material_ui/material_ui.dart';

import '../models.dart';
import '../theme.dart';

/// Durum her zaman renk, şekil ve yazıyla birlikte gösterilir.
class Status extends StatelessWidget {
  const Status({super.key, required this.critical, this.onPaint = false});
  Status.of(WorkOrder order, {Key? key, bool onPaint = false}) : this(key: key, critical: order.critical, onPaint: onPaint);

  final bool critical;
  final bool onPaint;

  @override
  Widget build(BuildContext context) {
    final color = switch ((critical, onPaint)) {
      (true, true) => const Color(0xFFFF8D7D),
      (true, false) => Reseda.red,
      (false, true) => const Color(0xFFFFBE32),
      (false, false) => const Color(0xFFB87700),
    };
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(critical ? Icons.dangerous : Icons.warning, size: 20, color: color),
        const SizedBox(width: 6),
        Flexible(
          child: Text(
            critical ? 'Kritik' : 'Uyarı',
            style: TextStyle(fontSize: 17, fontWeight: FontWeight.w600, color: onPaint ? Colors.white : Reseda.ink),
          ),
        ),
      ],
    );
  }
}

/// Bağlantı yokken ekrandaki bilginin ne zamana ait olduğunu söyler.
class OfflineBar extends StatelessWidget {
  const OfflineBar({super.key, required this.text});
  final String text;

  @override
  Widget build(BuildContext context) => Semantics(
    liveRegion: true,
    child: Container(
      width: double.infinity,
      color: const Color(0xFFFFE3A3),
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 11),
      child: Row(
        children: [
          const Icon(Icons.cloud_off, size: 21, color: Reseda.ink),
          const SizedBox(width: 10),
          Expanded(
            child: Text(text, style: const TextStyle(fontSize: 16, height: 1.3, color: Reseda.ink)),
          ),
        ],
      ),
    ),
  );
}
