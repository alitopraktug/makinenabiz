import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../format.dart';
import '../models.dart';
import '../session.dart';
import '../theme.dart';
import '../widgets/pulse_ring.dart';
import '../widgets/status.dart';
import 'job.dart';

class JobsScreen extends StatelessWidget {
  const JobsScreen({super.key, required this.session});
  final Session session;

  @override
  Widget build(BuildContext context) => ListenableBuilder(listenable: session, builder: (context, _) => _page(context));

  Widget _page(BuildContext context) {
    final user = session.user;
    if (user == null) return const SizedBox.shrink();
    final open = session.openOrders;
    final rejected = session.pending.values.where((note) => note.problem != null).toList();
    final waiting = session.pending.values.where((note) => note.problem == null).toList();
    final finished = session.finishedOrders.where((order) => !session.pending.containsKey(order.id)).take(20).toList();
    final updatedAt = session.updatedAt;
    final title = updatedAt == null
        ? 'İşlerin alınıyor'
        : open.isEmpty
        ? 'Bekleyen işin yok'
        : '${open.length} iş seni bekliyor';

    return Scaffold(
      body: AnnotatedRegion(
        value: SystemUiOverlayStyle.light,
        child: Column(
          children: [
            _Header(title: title, name: user.name, onLogout: () => _confirmLogout(context, waiting.length)),
            if (!session.online && updatedAt != null)
              OfflineBar(text: 'Bağlantı yok. Son bilgi: ${dateTime(updatedAt)}. Notların telefonda saklanır.'),
            Expanded(
              child: RefreshIndicator(
                onRefresh: session.sync,
                child: ListView(
                  physics: const AlwaysScrollableScrollPhysics(),
                  padding: EdgeInsets.fromLTRB(16, 16, 16, 24 + MediaQuery.paddingOf(context).bottom),
                  children: [
                    for (final note in rejected) _Rejected(session: session, note: note),
                    if (open.isNotEmpty) _FirstJob(session: session, order: open.first),
                    if (open.length > 1) ...[
                      const _SectionTitle('Sonra bunlar'),
                      for (final order in open.skip(1)) _JobRow(session: session, order: order),
                    ],
                    if (open.isEmpty)
                      Padding(
                        padding: const EdgeInsets.symmetric(vertical: 20, horizontal: 4),
                        child: Text(
                          updatedAt == null
                              ? 'İlk açılışta sunucu bağlantısı gerekir. Sonra bağlantı olmadan da çalışabilirsin.'
                              : 'Yöneticin sana iş verince burada göreceksin.',
                          style: Theme.of(context).textTheme.bodyLarge,
                        ),
                      ),
                    if (waiting.isNotEmpty) ...[
                      const _SectionTitle('Gönderilmeyi bekliyor'),
                      for (final note in waiting)
                        _Line(
                          icon: Icons.schedule_send,
                          title: _machineName(session, note),
                          text: note.note,
                          detail: '${dateTime(note.writtenAt)}, telefonda saklanıyor',
                        ),
                    ],
                    if (finished.isNotEmpty) ...[
                      const _SectionTitle('Tamamladıkların'),
                      for (final order in finished)
                        _Line(
                          icon: Icons.check,
                          title: order.machineName,
                          text: order.note ?? '',
                          detail: dateTime(order.completedAt!),
                        ),
                    ],
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _confirmLogout(BuildContext context, int waiting) async {
    final leave = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Çıkış yapılsın mı?'),
        content: Text(
          waiting == 0
              ? 'Yeni işleri görmek için tekrar giriş yapman gerekir.'
              : '$waiting not henüz gönderilmedi. Bu telefonda kalır ve sen yeniden girince gönderilir.',
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Vazgeç')),
          TextButton(onPressed: () => Navigator.pop(context, true), child: const Text('Çıkış yap')),
        ],
      ),
    );
    if (leave == true) await session.logout();
  }
}

String _machineName(Session session, PendingNote note) => session.order(note.orderId)?.machineName ?? 'İş ${note.orderId}';

void _open(BuildContext context, Session session, WorkOrder order) => Navigator.push(
  context,
  MaterialPageRoute<void>(
    builder: (_) => JobScreen(session: session, order: order),
  ),
);

class _Header extends StatelessWidget {
  const _Header({required this.title, required this.name, required this.onLogout});
  final String title;
  final String name;
  final VoidCallback onLogout;

  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    color: Reseda.deep,
    padding: EdgeInsets.fromLTRB(20, MediaQuery.paddingOf(context).top + 14, 8, 18),
    child: Row(
      children: [
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(name, style: const TextStyle(fontSize: 16, color: Reseda.text)),
              Semantics(
                header: true,
                child: Text(title, style: Theme.of(context).textTheme.headlineMedium!.copyWith(color: Colors.white)),
              ),
            ],
          ),
        ),
        IconButton(
          onPressed: onLogout,
          tooltip: 'Çıkış yap',
          icon: const Icon(Icons.logout, color: Reseda.text),
          constraints: const BoxConstraints.tightFor(width: 52, height: 52),
        ),
      ],
    ),
  );
}

class _SectionTitle extends StatelessWidget {
  const _SectionTitle(this.text);
  final String text;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.fromLTRB(4, 26, 4, 10),
    child: Semantics(header: true, child: Text(text, style: Theme.of(context).textTheme.titleLarge)),
  );
}

/// Önce gidilecek makine, listenin geri kalanından ayrı durur.
class _FirstJob extends StatelessWidget {
  const _FirstJob({required this.session, required this.order});
  final Session session;
  final WorkOrder order;

  @override
  Widget build(BuildContext context) {
    final sensor = session.sensorOf(order);
    final theme = Theme.of(context).textTheme;
    final now = DateTime.now();
    const detail = TextStyle(fontSize: 17, color: Reseda.text);
    return Material(
      color: Reseda.paint,
      borderRadius: BorderRadius.circular(8),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () => _open(context, session, order),
        child: Padding(
          padding: const EdgeInsets.all(18),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: [
                  PulseRing(sensor: sensor, size: 128, onPaint: true, silent: sensor?.isSilent(now) ?? true),
                  const SizedBox(width: 16),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Status.of(order, onPaint: true),
                        const SizedBox(height: 4),
                        Text(order.machineName, style: theme.headlineMedium!.copyWith(color: Colors.white)),
                        const SizedBox(height: 4),
                        Text(order.location, style: detail),
                        Text('${ago(order.createdAt, now)} verildi', style: detail),
                      ],
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              Text(jobTitle(order), style: theme.titleLarge!.copyWith(color: Colors.white)),
              const SizedBox(height: 16),
              FilledButton(
                style: FilledButton.styleFrom(backgroundColor: Reseda.sheet, foregroundColor: Reseda.ink),
                onPressed: () => _open(context, session, order),
                child: const Text('İşe bak'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _JobRow extends StatelessWidget {
  const _JobRow({required this.session, required this.order});
  final Session session;
  final WorkOrder order;

  @override
  Widget build(BuildContext context) {
    final sensor = session.sensorOf(order);
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Material(
        color: Reseda.sheet,
        borderRadius: BorderRadius.circular(8),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: () => _open(context, session, order),
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Row(
              children: [
                PulseRing(sensor: sensor, size: 76, silent: sensor?.isSilent(DateTime.now()) ?? true),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(order.machineName, style: Theme.of(context).textTheme.titleLarge),
                      Text(jobTitle(order)),
                      const SizedBox(height: 2),
                      Status.of(order),
                    ],
                  ),
                ),
                const Icon(Icons.chevron_right, color: Reseda.muted),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _Line extends StatelessWidget {
  const _Line({required this.icon, required this.title, required this.text, required this.detail});
  final IconData icon;
  final String title;
  final String text;
  final String detail;

  @override
  Widget build(BuildContext context) => Container(
    decoration: const BoxDecoration(
      border: Border(top: BorderSide(color: Reseda.border)),
    ),
    padding: const EdgeInsets.symmetric(vertical: 12, horizontal: 4),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.only(top: 2),
          child: Icon(icon, size: 21, color: Reseda.paint),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(title, style: Theme.of(context).textTheme.titleMedium),
              Text(text),
              Text(detail, style: Theme.of(context).textTheme.bodySmall),
            ],
          ),
        ),
      ],
    ),
  );
}

/// Sunucunun geri çevirdiği not. Teknisyen görmeden silinmez.
class _Rejected extends StatelessWidget {
  const _Rejected({required this.session, required this.note});
  final Session session;
  final PendingNote note;

  @override
  Widget build(BuildContext context) => Container(
    margin: const EdgeInsets.only(bottom: 14),
    padding: const EdgeInsets.fromLTRB(16, 14, 16, 12),
    decoration: const BoxDecoration(
      color: Color(0xFFFBE6E2),
      border: Border(left: BorderSide(color: Reseda.red, width: 5)),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('${_machineName(session, note)}: notun kaydedilmedi', style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: 4),
        Text(note.problem!),
        const SizedBox(height: 8),
        Text('Yazdığın: ${note.note}'),
        const SizedBox(height: 10),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            OutlinedButton(
              onPressed: () async {
                await Clipboard.setData(ClipboardData(text: note.note));
                if (!context.mounted) return;
                ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Not kopyalandı.')));
              },
              child: const Text('Notu kopyala'),
            ),
            TextButton(onPressed: () => session.discard(note.orderId), child: const Text('Notu sil')),
          ],
        ),
      ],
    ),
  );
}
