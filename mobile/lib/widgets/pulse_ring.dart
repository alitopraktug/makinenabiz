import 'dart:math';

import 'package:material_ui/material_ui.dart';

import '../format.dart';
import '../models.dart';
import '../theme.dart';

/// Son 72 ölçümü rulman kesiti gibi bir halkaya sarar. En yeni ölçüm en üsttedir.
/// Sağlıklı makinede iz düzgün bir dairedir; ölçüm arttıkça dışarı taşar.
class PulseRing extends StatelessWidget {
  const PulseRing({super.key, required this.sensor, required this.size, this.onPaint = false, this.silent = false});

  final Sensor? sensor;
  final double size;

  /// Yeşil gövde üzerinde açık renkle çizilir.
  final bool onPaint;
  final bool silent;

  @override
  Widget build(BuildContext context) {
    final sensor = this.sensor;
    final latest = sensor?.trend.lastOrNull;
    return Semantics(
      image: true,
      label: latest == null
          ? 'Henüz ölçüm yok'
          : '${measureName(sensor!.measure)}, son ölçüm ${valueText(latest, sensor.measure)}. '
                'Uyarı sınırı ${valueText(sensor.warningLimit, sensor.measure)}, '
                'kritik sınır ${valueText(sensor.criticalLimit, sensor.measure)}.',
      child: SizedBox.square(
        dimension: size,
        child: CustomPaint(painter: _RingPainter(sensor, onPaint, silent)),
      ),
    );
  }
}

class _RingPainter extends CustomPainter {
  _RingPainter(this.sensor, this.onPaint, this.silent);
  final Sensor? sensor;
  final bool onPaint;
  final bool silent;

  static const _inner = 37.0, _critical = 76.0, _outer = 92.0;
  static const _step = 2 * pi * .955 / (trendLength - 1);
  static const _center = Offset(100, 100);

  double _radius(double value) => min(_inner + value / sensor!.criticalLimit * (_critical - _inner), _outer);

  Color get _trace {
    final latest = sensor?.trend.lastOrNull;
    if (latest == null || silent) return onPaint ? const Color(0xFFA5B8AC) : const Color(0xFF6F7D74);
    if (latest >= sensor!.criticalLimit) return onPaint ? const Color(0xFFFF8D7D) : Reseda.red;
    if (latest >= sensor!.warningLimit) return onPaint ? const Color(0xFFFFBE32) : const Color(0xFF9A6300);
    return onPaint ? const Color(0xFFE7EFE9) : Reseda.paint;
  }

  Paint _line(Color color, double width) => Paint()
    ..style = PaintingStyle.stroke
    ..strokeWidth = width
    ..strokeJoin = StrokeJoin.round
    ..strokeCap = StrokeCap.round
    ..color = color;

  @override
  void paint(Canvas canvas, Size size) {
    canvas.scale(size.width / 200);
    final values = sensor?.trend ?? const <double>[];
    final trace = _trace;
    final points = [
      for (final (index, value) in values.indexed)
        _center + Offset.fromDirection(-pi / 2 - (values.length - 1 - index) * _step, _radius(value)),
    ];
    if (points.length > 1) {
      canvas.drawPath(Path()..addPolygon([_center, ...points], true), Paint()..color = trace.withValues(alpha: .2));
    }
    if (sensor != null) {
      final warning = _line(onPaint ? const Color(0xFFFFCB57) : const Color(0xFFC08A13), 1.3);
      final rect = Rect.fromCircle(center: _center, radius: _radius(sensor!.warningLimit));
      for (var dash = 0; dash < 48; dash++) {
        canvas.drawArc(rect, dash * pi / 24, pi / 60, false, warning);
      }
    }
    canvas.drawCircle(_center, _critical, _line(onPaint ? const Color(0xFFFF9D8F) : Reseda.red, 1.3));
    if (points.length > 1) canvas.drawPath(Path()..addPolygon(points, false), _line(trace, 3));
    canvas.drawCircle(_center, _inner, Paint()..color = trace);
    if (points.isNotEmpty) {
      canvas.drawCircle(points.last, 6, Paint()..color = onPaint ? Reseda.paint : Reseda.sheet);
      canvas.drawCircle(points.last, 4.5, Paint()..color = trace);
    }
    final latest = values.lastOrNull;
    final text = TextPainter(
      text: TextSpan(
        text: latest == null ? '–' : number(latest, latest >= 10 ? 1 : 2),
        style: TextStyle(
          fontFamily: 'Sofia Sans',
          fontSize: 23,
          fontWeight: FontWeight.w800,
          color: onPaint ? Reseda.ink : Colors.white,
        ),
      ),
      textDirection: TextDirection.ltr,
    )..layout();
    text.paint(canvas, _center - Offset(text.width / 2, text.height / 2));
    text.dispose();
  }

  @override
  bool shouldRepaint(_RingPainter old) => old.sensor != sensor || old.onPaint != onPaint || old.silent != silent;
}
