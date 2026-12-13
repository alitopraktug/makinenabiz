const _months = ['Oca', 'Şub', 'Mar', 'Nis', 'May', 'Haz', 'Tem', 'Ağu', 'Eyl', 'Eki', 'Kas', 'Ara'];

String clock(DateTime time) {
  final local = time.toLocal();
  return '${local.hour.toString().padLeft(2, '0')}:${local.minute.toString().padLeft(2, '0')}';
}

String dateTime(DateTime time) {
  final local = time.toLocal();
  return '${local.day} ${_months[local.month - 1]} ${clock(local)}';
}

String ago(DateTime time, DateTime now) {
  final minutes = now.difference(time).inMinutes;
  if (minutes < 1) return 'az önce';
  if (minutes < 60) return '$minutes dakika önce';
  return minutes < 1440 ? '${minutes ~/ 60} saat önce' : '${minutes ~/ 1440} gün önce';
}

const _units = {'rms': ('Titreşim', '', 2), 'temperature': ('Sıcaklık', ' °C', 1), 'motor_current': ('Motor akımı', ' A', 1)};

String number(double value, int digits) => value.toStringAsFixed(digits).replaceAll('.', ',');

String measureName(String measure) => _units[measure]!.$1;

String valueText(double value, String measure) {
  final (_, unit, digits) = _units[measure]!;
  return number(value, digits) + unit;
}
