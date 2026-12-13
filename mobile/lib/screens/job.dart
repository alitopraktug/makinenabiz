import 'dart:async';

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../advice.dart';
import '../format.dart';
import '../models.dart';
import '../session.dart';
import '../theme.dart';
import '../widgets/pulse_ring.dart';
import '../widgets/status.dart';

/// Tek işin ekranı: durum, neden, bakılacak yerler, yapılan iş.
class JobScreen extends StatefulWidget {
  const JobScreen({super.key, required this.session, required this.order});
  final Session session;
  final WorkOrder order;

  @override
  State<JobScreen> createState() => _JobScreenState();
}

class _JobScreenState extends State<JobScreen> {
  late final Draft _saved = _session.draft(_order.id);
  late final _note = TextEditingController(text: _saved.note);
  late final Set<int> _checked = {..._saved.checked};
  bool _leaving = false;

  Session get _session => widget.session;
  WorkOrder get _order => _session.order(widget.order.id) ?? widget.order;

  @override
  void initState() {
    super.initState();
    _note.addListener(_changed);
    _session.addListener(_closeIfGone);
  }

  @override
  void dispose() {
    _session.removeListener(_closeIfGone);
    _note.dispose();
    super.dispose();
  }

  void _changed() {
    setState(() {});
    if (!_leaving) unawaited(_session.saveDraft(_order.id, Draft(note: _note.text, checked: _checked)));
  }

  /// İş panelden kapatıldıysa ekranda açık kalmaz.
  void _closeIfGone() {
    if (_leaving || _session.user == null) return;
    if (_session.order(widget.order.id)?.isOpen ?? false) return;
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text('${_order.machineName}: bu iş kapatılmış.')));
    _leave();
  }

  void _leave() {
    _leaving = true;
    Navigator.of(context).popUntil((route) => route.isFirst);
  }

  void _finish() {
    final order = _order;
    final note = _note.text;
    _leave();
    unawaited(HapticFeedback.mediumImpact());
    unawaited(_session.complete(order, note));
  }

  @override
  Widget build(BuildContext context) {
    final ready = _note.text.trim().length >= 3;
    return Scaffold(
      appBar: AppBar(
        backgroundColor: Reseda.paint,
        foregroundColor: Colors.white,
        scrolledUnderElevation: 0,
        toolbarHeight: 52,
        systemOverlayStyle: SystemUiOverlayStyle.light,
        title: const Text('İşlerim', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
        titleSpacing: 0,
      ),
      body: Column(
        children: [
          Expanded(
            child: SingleChildScrollView(
              keyboardDismissBehavior: ScrollViewKeyboardDismissBehavior.onDrag,
              child: ListenableBuilder(
                listenable: _session,
                builder: (context, _) => Column(children: [_machine(), _work()]),
              ),
            ),
          ),
          Container(
            decoration: const BoxDecoration(
              color: Reseda.sheet,
              border: Border(top: BorderSide(color: Reseda.border)),
            ),
            padding: EdgeInsets.fromLTRB(16, 12, 16, 12 + MediaQuery.paddingOf(context).bottom),
            child: FilledButton(
              onPressed: ready ? _finish : null,
              child: Text(ready ? 'Bakımı tamamla' : 'Önce ne yaptığını yaz'),
            ),
          ),
        ],
      ),
    );
  }

  Widget _machine() {
    final theme = Theme.of(context).textTheme;
    final sensor = _session.sensorOf(_order);
    final now = DateTime.now();
    final silent = sensor?.isSilent(now) ?? true;
    final seenAt = sensor?.seenAt;
    final freshness = seenAt == null
        ? 'Henüz ölçüm yok'
        : silent
        ? 'Son ölçüm ${ago(seenAt, now)}'
        : '${measureName(sensor!.measure)} canlı izleniyor';
    const detail = TextStyle(fontSize: 17, color: Reseda.text);
    return Container(
      width: double.infinity,
      color: Reseda.paint,
      padding: const EdgeInsets.fromLTRB(20, 4, 20, 22),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              PulseRing(sensor: sensor, size: 148, onPaint: true, silent: silent),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Status.of(_order, onPaint: true),
                    const SizedBox(height: 4),
                    Text(_order.machineName, style: theme.headlineMedium!.copyWith(color: Colors.white)),
                    const SizedBox(height: 4),
                    Text(_order.location, style: detail),
                    Text(_order.sensorName, style: detail),
                    const SizedBox(height: 8),
                    Text(freshness, style: detail),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          Text(jobTitle(_order), style: theme.titleLarge!.copyWith(color: Colors.white, fontSize: 25)),
        ],
      ),
    );
  }

  Widget _work() {
    final theme = Theme.of(context).textTheme;
    final help = advice[_order.signal];
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.fromLTRB(20, 22, 20, 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(_order.reason, style: theme.bodyLarge),
          if (help != null) ...[
            const SizedBox(height: 8),
            Text(help.causes, style: theme.bodyLarge),
            const SizedBox(height: 26),
            Text('Önce bunlara bak', style: theme.titleLarge),
            const SizedBox(height: 4),
            for (final (index, check) in help.checks.indexed) _check(index, check),
            const SizedBox(height: 8),
            Text('Bunlar ipucudur, kesin teşhis değildir.', style: theme.bodySmall),
          ],
          const SizedBox(height: 26),
          Text('Ne yaptın?', style: theme.titleLarge),
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final text in help?.notes ?? const ['Sorun bulunmadı']) _quickNote(text),
            ],
          ),
          const SizedBox(height: 14),
          TextField(
            controller: _note,
            minLines: 2,
            maxLines: 6,
            maxLength: 2000,
            textCapitalization: TextCapitalization.sentences,
            decoration: const InputDecoration(hintText: 'Yukarıdan seç veya kendin yaz', counterText: ''),
          ),
        ],
      ),
    );
  }

  Widget _quickNote(String text) {
    final chosen = isInNote(_note.text, text);
    return Semantics(
      selected: chosen,
      child: OutlinedButton.icon(
        style: chosen ? OutlinedButton.styleFrom(backgroundColor: Reseda.deep, foregroundColor: Colors.white) : null,
        onPressed: () => _note.text = toggleNote(_note.text, text),
        icon: chosen ? const Icon(Icons.check, size: 20) : null,
        label: Text(text),
      ),
    );
  }

  Widget _check(int index, String text) => CheckboxListTile(
    value: _checked.contains(index),
    onChanged: (value) {
      value! ? _checked.add(index) : _checked.remove(index);
      _changed();
    },
    title: Text(text, style: const TextStyle(fontSize: 18, height: 1.3)),
    controlAffinity: ListTileControlAffinity.leading,
    contentPadding: EdgeInsets.zero,
  );
}

/// Makinede ne olduğu, kısa ve sade.
String jobTitle(WorkOrder order) => advice[order.signal]?.title ?? order.reason;
