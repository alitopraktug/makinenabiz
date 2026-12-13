typedef Advice = ({String title, String causes, List<String> checks, List<String> notes});

const _done = 'Sorun bulunmadı';

/// Sapan ölçüme göre bakılacak yerler ve sık yazılan notlar. Web panelindeki metinlerle aynıdır.
/// Kesin teşhis değildir; kararı makineyi kontrol eden kişi verir.
const advice = <String, Advice>{
  'rms': (
    title: 'Genel titreşim arttı',
    causes: 'Dengesizlik, mil ayarsızlığı, gevşek bağlantı veya ilerleyen aşınma olabilir.',
    checks: ['Gövde ve ayak cıvataları sıkı mı?', 'Kaplin ve mil aynı hizada mı?', 'Fan veya rotorda kir birikmiş mi?'],
    notes: ['Bağlantılar sıkıldı', 'Mil ayarı yapıldı', 'Rulman değiştirildi', 'Fan temizlendi', _done],
  ),
  'kurtosis': (
    title: 'Titreşimde darbeler başladı',
    causes: 'Rulman veya dişli yüzeyinde hasar başlangıcı ya da yetersiz yağlama olabilir.',
    checks: [
      'Rulmandan vuruntu veya sürtme sesi geliyor mu?',
      'Yağ yeterli mi, içinde metal parçacık var mı?',
      'Dişli yüzeylerinde çukur veya kırık var mı?',
    ],
    notes: ['Rulman değiştirildi', 'Yağlama yapıldı', 'Dişli değiştirildi', _done],
  ),
  'temperature': (
    title: 'Makine normalinden sıcak',
    causes: 'Yetersiz yağlama, tıkalı soğutma veya aşırı yük olabilir.',
    checks: ['Fan dönüyor mu, hava kanalları açık mı?', 'Yağ seviyesi ve cinsi doğru mu?', 'Ortam sıcaklığı veya yük arttı mı?'],
    notes: ['Soğutma temizlendi', 'Yağlama yapıldı', 'Fan değiştirildi', 'Yük azaltıldı', _done],
  ),
  'efficiency': (
    title: 'Çalışıyor ama karşılığını vermiyor',
    causes: 'Hava veya sıvı kaçağı, yıpranmış valf ya da kayan kayış olabilir.',
    checks: ['Hortum ve bağlantılarda kaçak var mı?', 'Valfler tam kapanıyor mu?', 'Kayış kayıyor mu, filtre tıkalı mı?'],
    notes: ['Kaçak giderildi', 'Valf değiştirildi', 'Kayış gerildi', 'Filtre değiştirildi', _done],
  ),
  'pressure': (
    title: 'Basınç düştü',
    causes: 'Hava veya sıvı kaçağı, tıkalı filtre ya da yıpranmış valf olabilir.',
    checks: ['Hortum ve bağlantılarda kaçak var mı?', 'Filtre tıkalı mı?', 'Valfler tam kapanıyor mu?'],
    notes: ['Kaçak giderildi', 'Filtre değiştirildi', 'Valf değiştirildi', _done],
  ),
  'motor_current': (
    title: 'Motor akımı değişti',
    causes: 'Akım arttıysa makine zorlanıyor, azaldıysa yükünü kaybetmiş olabilir.',
    checks: [
      'Artış varsa sıkışma, tıkanma veya kompresörde hava kaçağı var mı?',
      'Azalma varsa kayış kopmuş veya pompa boşa dönüyor mu?',
      'Besleme gerilimi ve bağlantılar normal mi?',
    ],
    notes: ['Sıkışma giderildi', 'Kayış değiştirildi', 'Elektrik bağlantısı onarıldı', 'Kaçak giderildi', _done],
  ),
};

List<String> _parts(String note) => note.split(',').map((part) => part.trim()).where((part) => part.isNotEmpty).toList();

/// Hazır seçenek notta geçiyor mu?
bool isInNote(String note, String text) => _parts(note).any((part) => _lower(part) == _lower(text));

/// Hazır seçeneği nota ekler; zaten varsa çıkarır. Elle yazılan bölümlere dokunmaz.
String toggleNote(String note, String text) {
  if (!isInNote(note, text)) {
    final current = note.trim().replaceAll(RegExp(r',$'), '');
    return current.isEmpty ? text : '$current, ${_lower(text)}';
  }
  final rest = _parts(note).where((part) => _lower(part) != _lower(text)).join(', ');
  return rest.isEmpty ? '' : _upper(rest[0]) + rest.substring(1);
}

String _lower(String text) => text.replaceAll('I', 'ı').replaceAll('İ', 'i').toLowerCase();
String _upper(String text) => text.replaceAll('i', 'İ').replaceAll('ı', 'I').toUpperCase();
