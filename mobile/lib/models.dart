typedef Json = Map<String, dynamic>;

const trendLength = 72;
const _silentAfter = Duration(seconds: 60);

class User {
  const User({required this.id, required this.name, required this.role});
  User.fromJson(Json json) : this(id: json['id'], name: json['name'], role: json['role']);

  final int id;
  final String name;
  final String role;

  Json toJson() => {'id': id, 'name': name, 'role': role};
}

class Sensor {
  const Sensor({
    required this.id,
    required this.measure,
    required this.warningLimit,
    required this.criticalLimit,
    required this.runId,
    required this.trend,
    required this.seenAt,
  });

  /// Sunucu verinin yaşını gönderir; telefon ve sunucu saatlerinin farklı olması sonucu bozmaz.
  factory Sensor.fromJson(Json json, DateTime receivedAt) {
    final age = json['data_age_seconds'] as num?;
    return Sensor(
      id: json['id'],
      measure: json['measure'],
      warningLimit: (json['warning_limit'] as num).toDouble(),
      criticalLimit: (json['critical_limit'] as num).toDouble(),
      runId: json['run_id'],
      trend: [for (final value in json['trend']) (value as num).toDouble()],
      seenAt: age == null ? null : receivedAt.subtract(Duration(milliseconds: (age * 1000).round())),
    );
  }

  final int id;
  final String measure;
  final double warningLimit;
  final double criticalLimit;
  final String? runId;
  final List<double> trend;
  final DateTime? seenAt;

  bool isSilent(DateTime now) => seenAt == null || now.difference(seenAt!) > _silentAfter;

  Sensor withReading(Json reading, DateTime now) {
    final sameRun = reading['run_id'] == runId;
    final value = (reading[measure] as num?)?.toDouble();
    return Sensor(
      id: id,
      measure: measure,
      warningLimit: warningLimit,
      criticalLimit: criticalLimit,
      runId: reading['run_id'],
      trend: _last([if (sameRun) ...trend, ?value]),
      seenAt: now,
    );
  }

  static List<double> _last(List<double> list) => list.length > trendLength ? list.sublist(list.length - trendLength) : list;
}

class Machine {
  const Machine({required this.id, required this.sensors});
  factory Machine.fromJson(Json json, DateTime receivedAt) =>
      Machine(id: json['id'], sensors: [for (final sensor in json['sensors']) Sensor.fromJson(sensor, receivedAt)]);

  final int id;
  final List<Sensor> sensors;

  Machine withReading(Json reading, DateTime now) => Machine(
    id: id,
    sensors: [for (final sensor in sensors) sensor.id == reading['sensor_id'] ? sensor.withReading(reading, now) : sensor],
  );
}

class WorkOrder {
  const WorkOrder({
    required this.id,
    required this.machineId,
    required this.machineName,
    required this.location,
    required this.sensorId,
    required this.sensorName,
    required this.reason,
    required this.signal,
    required this.critical,
    required this.createdAt,
    this.note,
    this.completedAt,
  });

  WorkOrder.fromJson(Json json)
    : this(
        id: json['id'],
        machineId: json['machine_id'],
        machineName: json['machine_name'],
        location: json['location'],
        sensorId: json['sensor_id'],
        sensorName: json['sensor_name'],
        reason: json['reason'],
        signal: json['signal'],
        critical: json['severity'] == 'critical',
        createdAt: DateTime.parse(json['created_at']),
        note: json['note'],
        completedAt: json['completed_at'] == null ? null : DateTime.parse(json['completed_at']),
      );

  final int id;
  final int machineId;
  final String machineName;
  final String location;
  final int sensorId;
  final String sensorName;
  final String reason;
  final String signal;
  final bool critical;
  final DateTime createdAt;
  final String? note;
  final DateTime? completedAt;

  bool get isOpen => completedAt == null;
}

/// Telefona yazılmış, sunucunun kaydettiği henüz bilinmeyen bakım notu.
class PendingNote {
  const PendingNote({required this.orderId, required this.note, required this.writtenAt, this.problem});
  PendingNote.fromJson(Json json)
    : this(
        orderId: json['order_id'],
        note: json['note'],
        writtenAt: DateTime.parse(json['written_at']),
        problem: json['problem'],
      );

  final int orderId;
  final String note;
  final DateTime writtenAt;

  /// Sunucu notu geri çevirdiyse nedeni. Doluysa yeniden denenmez, teknisyene gösterilir.
  final String? problem;

  PendingNote rejected(String reason) => PendingNote(orderId: orderId, note: note, writtenAt: writtenAt, problem: reason);

  Json toJson() => {'order_id': orderId, 'note': note, 'written_at': writtenAt.toIso8601String(), 'problem': problem};
}

/// Yarım kalan iş: yazılan not ve işaretlenen kontroller.
class Draft {
  const Draft({this.note = '', this.checked = const {}});
  Draft.fromJson(Json json) : this(note: json['note'], checked: {...(json['checked'] as List).cast<int>()});

  final String note;
  final Set<int> checked;

  Json toJson() => {'note': note, 'checked': checked.toList()};
}
