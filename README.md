# MakineNabız

[![CI](https://github.com/alitopraktug/makinenabiz/actions/workflows/ci.yml/badge.svg)](https://github.com/alitopraktug/makinenabiz/actions/workflows/ci.yml)

> **In English:** Machine monitoring from sensor to work order. Readings arrive over MQTT, are stored in PostgreSQL with idempotent, batched writes, and reach a live Next.js dashboard and a Flutter app for technicians. Load test: 400 readings/s at p95 72 ms with no message lost. The early-warning rule was checked on real NASA bearing data and a metro compressor log, including where it fell short.

Motor, pompa, fan ve kompresör gibi makinelerde arıza belirtisini erken fark eden, nereye bakılacağını söyleyen ve bakımı takip eden bir izleme uygulaması.

| Bakım ekibinin sorusu | MakineNabız'ın cevabı |
|---|---|
| Hangi makine bozulmaya başlıyor? | Titreşim, sıcaklık, motor akımı ve basıncı makinenin kendi normaliyle karşılaştırır |
| Nereye bakmalıyım? | Sapan ölçüme göre olası nedenleri ve kontrol listesini gösterir |
| Önce hangisine gitmeliyim? | Aynı durumdaki makineleri saatlik duruş maliyetine göre sıralar |
| İş yapıldı mı? | Erken uyarıdan veya alarmdan iş verilir, teknisyen notuyla kapanır |

Sensör verisi MQTT ile gelir ve PostgreSQL'e kaydedilir. Seçilen ölçüm art arda üç ölçümde sınırı aşarsa alarm açılır. Yönetici iş emrini bir teknisyene atar, teknisyen yaptığı işlemi yazıp kapatır. Web paneli bütün bu akışı canlı gösterir.

> Gerçek bir fabrikaya bağlı değildir. Veriler yapay sinyalden, NASA rulman deneylerinden veya MetroPT-3 kompresör kaydından gelir.

![Makineler ekranı](docs/makineler.png)

Her makine, son 72 ölçümünü gösteren bir nabız halkasıyla izlenir. Düzgün daire sağlıklı makineyi, dışarı taşan iz artan titreşimi gösterir. Ayrıntılar: [tasarım kararları](docs/TASARIM.md).

## Mimari

```text
Simülatör → MQTT (QoS 1) → Veri alma servisi → PostgreSQL → FastAPI → Next.js paneli
                                 └ alarm kuralı      └ LISTEN/NOTIFY → WebSocket
```

| Karar | Neden |
|---|---|
| MQTT mesajı veritabanına yazıldıktan sonra onaylanır | Servis kapanırsa mesaj broker'da bekler |
| `(sensor_id, run_id, seq)` benzersizdir | QoS 1 aynı mesajı iki kez getirebilir |
| Aktif alarm için kısmi benzersiz indeks vardır | Eşzamanlı ölçümler ikinci alarm açamaz |
| Bekleyen ölçümler en fazla 100'lük gruplar hâlinde kaydedilir | Yoğunlukta veritabanı işlemleri azalır; onay yine kayıttan sonra verilir |
| Canlı olaylar PostgreSQL `NOTIFY` ile taşınır | Yalnızca kaydedilen değişiklik yayınlanır, ek servis gerekmez |

## Erken uyarı

Her çalıştırmanın ilk 20 ölçümü makinenin sağlıklı hâli kabul edilir. Sonraki ölçümlerin bu dönemden kaç standart sapma uzakta olduğu hesaplanır. Art arda üç ölçüm 5 veya üzerindeyse panel "Normalinden sapıyor" der. Bu durum kendiliğinden iş açmaz; yönetici isterse alarmı beklemeden kontrol işi verir.

| Ölçüm | Hangi yön | Olası nedenlerden bazıları |
|---|---|---|
| Titreşim (RMS, isteğe bağlı) | Artış | Dengesizlik, mil ayarsızlığı, gevşek bağlantı |
| Darbe (kurtosis, isteğe bağlı) | Artış | Rulman veya dişli hasarı, yetersiz yağ |
| Sıcaklık (isteğe bağlı) | Artış | Yağlama, soğutma, aşırı yük |
| Motor akımı (isteğe bağlı) | Artış ve düşüş | Sıkışma, hava kaçağı; kayış kopması, boşa dönme |
| Çalışma verimi (isteğe bağlı) | Normalin %25'inin altı | Kaçak, yıpranmış valf, kayan kayış |
| Basınç (isteğe bağlı) | Düşüş | Kaçak, tıkalı filtre, yıpranmış valf |

Nedenler genel bakım bilgisine dayanan ipuçlarıdır, kesin teşhis değildir.

![Sıcaklık uyarısı ve kontrol listesi](docs/sicaklik-uyarisi.png)

### Gerçek veride

Titreşim kuralı yapay veriyle seçildi ve NASA'nın gerçek rulman deneylerinde değiştirilmeden denendi:

- 2. deneyde bozulan rulman, kayıt bitmeden **72 saat** önce fark edildi. 3. deneyde bu süre 59 saat.
- 1. deneyde makine uzun bir duruştan sonra farklı titreşti ve kural yanlış uyarı verdi. Bunun için yöneticiye, sağlam bulduğu makinede kullanacağı **Yeni normali öğren** düğmesi eklendi.

**Çalışan bir makinede sonuç daha zayıf.** Aynı kural, bir metro treninin kompresöründe motor akımı, sıcaklık ve basınçla sınandı. Deney kuralları sonuçtan önce yazıldı. Dört hava kaçağının dördü de fark edildi, ama üçünde uyarı arıza başladıktan 2,5-3 saat sonra geldi ve ayda 4,2 yanlış uyarı çıktı: [kompresör deneyi](docs/KOMPRESOR-DENEYI.md).

**Yükü hesaba katınca yanlış uyarılar azaldı.** "Çok mu çalışıyor?" yerine "çalışmasının karşılığını alıyor mu?" diye soran ikinci kural mart-mayısta kuruldu, haziran-ağustosta sınandı: yine 2/2 arıza, yanlış uyarı 10'dan 1'e. Kural arızayı önceden bildirmez, başladıktan 2-3 saat sonra fark eder: [yük deneyi](docs/KOMPRESOR-YUK-DENEYI.md).

![Gerçek hava kaçağı panelde](docs/kompresor.png)

Dişliler için gerçek veri deneyi [hazırlandı](docs/DISLI-DENEYI.md), henüz çalıştırılmadı.

Bütün tablolar ve sınırlar: [gerçek veri sonuçları](docs/SONUCLAR.md).

![NASA verisiyle erken uyarı](docs/nasa-erken-uyari.png)

## Teknisyenin telefonu

Flutter uygulaması teknisyene önce hangi makineye gideceğini, nereye bakacağını gösterir. Web paneliyle aynı sunucuyu kullanır; iş telefonda bitince panelde de kapanır.

![Teknisyen uygulaması: iş listesi, kontrol listesi ve bağlantı yokken bekleyen not](docs/mobil.png)

Fabrikada bağlantı her yerde çekmez. Bu yüzden bitirilen işin notu önce telefona yazılır, sonra gönderilir:

| Durum | Ne olur? |
|---|---|
| Bağlantı yok veya uygulama kapandı | Not telefonda kalır, bağlantı gelince gönderilir |
| Sunucu kaydetti ama yanıt telefona ulaşmadı | Aynı not yeniden gönderilir; sunucu ikinci kez kaydetmez, hata da vermez |
| İş bu arada başka bir notla kapatıldı | Kaydın üstüne yazılmaz; teknisyen kendi notunu ve nedeni görür |
| Oturum süresi doldu | Not durur ve yalnızca yazan kişi yeniden girince gönderilir |

APK her değişiklikte GitHub Actions'ta derlenir: son çalıştırmanın sayfasındaki `makinenabiz-apk` dosyası. Telefonun bilgisayara ulaşması için ikisi aynı ağda olmalı, API `--host 0.0.0.0` ile açılmalı ve girişte bilgisayarın adresi yazılmalıdır (örnek: `192.168.1.20:8000`).

```powershell
cd mobile
flutter test
flutter run --dart-define=API_URL=http://BİLGİSAYAR-ADRESİ:8000
```

## Docker ile çalıştırma

`.env.example` dosyasını `.env` adıyla kopyala, `JWT_SECRET` ve `DEMO_PASSWORD` değerlerini doldur.

```sh
docker compose up --build
```

Panel `http://localhost:3000`, API belgesi `http://localhost:8000/docs` adresindedir. Demo hesapları `admin@makinenabiz.test` ve `teknisyen@makinenabiz.test`; şifreleri `DEMO_PASSWORD` değeridir.

Bu kurulum her değişiklikte GitHub Actions'ta baştan derlenir. `dev/smoke.py` 60 ölçüm gönderir, kritik alarmın açıldığını ve teknisyen işi bitirince kapandığını doğrular.

## Docker olmadan çalıştırma (Windows)

Python 3.12+ ve Node.js gerekir. Projeyi kısa bir yola koy; çok uzun klasör yollarında Windows bazı paketleri yükleyemez. Önce `.env` dosyasını yukarıdaki gibi hazırla.

```powershell
py -m venv .venv
.venv\Scripts\pip install -r backend/requirements-dev.txt -r simulator/requirements.txt -r ml/requirements.txt
npm --prefix dev ci
npm --prefix web ci
```

Aşağıdakilerin her biri ayrı terminalde çalışır:

```powershell
npm --prefix dev start
cd backend; ..\.venv\Scripts\python -m uvicorn app.main:app
cd backend; ..\.venv\Scripts\python -m app.ingest
npm --prefix web run dev
```

Veritabanı açıldıktan sonra bir kez:

```powershell
cd backend
..\.venv\Scripts\python -m alembic upgrade head
$env:DEMO_PASSWORD = "env dosyasındaki değer"
..\.venv\Scripts\python -m app.seed
```

## Veri gönderme

Ana klasörde, bozulan bir rulmanı taklit etmek için:

```powershell
.venv\Scripts\python -m simulator.publish --sensor motor-1-rulman --interval 0.5
```

Erken uyarıyı görmek için `--count 100 --stop-after 79`, sağlıklı veri için `--healthy`, diğer arızalar için `--fault asiri-isinma`, `zorlanma` veya `bosa-donme`, IMS verisi için `--ims-dir KLASÖR --channel 1` ekle.

Kendi sensörünü bağlamak için `makinenabiz/sensors/SENSÖR-ANAHTARI/readings` konusuna bu JSON gönderilir. Titreşimin beş değeri birlikte gönderilir veya hiç gönderilmez. `temperature` (°C), `motor_current` (A), `pressure` (bar) ve `efficiency` (yük altında yapılan iş) isteğe bağlıdır; en az bir ölçüm olmalıdır:

```json
{"sensor_key": "pompa-3-titresim", "run_id": "2026-12-13", "seq": 0, "measured_at": "2026-12-13T09:00:00+03:00",
 "rms": 0.08, "kurtosis": 3.0, "skewness": 0.0, "peak": 0.3, "crest_factor": 3.7,
 "temperature": 48.2, "motor_current": 12.1, "pressure": 6.4}
```

## Model karşılaştırması

`ml.extract` IMS klasörünü özellik tablosuna çevirir. `ml.evaluate` sabit eşik ile Isolation Forest'ı karşılaştırır; ayar bir deneyde seçilir, diğer deneylerde değiştirilmeden ölçülür. Gerçek veride Isolation Forest açık bir üstünlük sağlamadı; [sonuçlar](docs/SONUCLAR.md).

## Testler

Yerel servisler açıkken:

```powershell
cd backend
..\.venv\Scripts\python -m pytest
```

Testler gerçek PostgreSQL ve MQTT kullanır; yetkiler, tekrar eden ve bozuk mesajlar, eşzamanlı alarm, servis kapalıyken gelen veriler ve canlı yayın kontrol edilir.

## Yük testi

50 sensör, 15 saniye, tek veri alma süreci. Geliştirme bilgisayarında (Windows, PostgreSQL 17, yerel test broker'ı), alarm açmayan ölçümlerle:

| Gönderilen | İlk sürüm | Şimdi |
|---|---|---|
| 200/sn | 195/sn, p95 320 ms | 200/sn, p95 6 ms |
| 400/sn | ölçülmedi | 400/sn, p95 72 ms |
| 1000/sn | 184/sn | 423/sn |

Sıcaklık ve akım eklendikten sonra 1000/sn denemesi tekrarlandı ve 725/sn ölçüldü. Fark kod değişikliğinden değil, bilgisayarın o anki yükünden kaynaklanıyor olabilir; bu yüzden tabloda düşük değer bırakıldı.

Hiçbir denemede mesaj kaybolmadı. 1000/sn'de mesajlar sırada bekler ve gecikme saniyelere çıkar; tek sürecin sınırı saniyede yaklaşık 420 ölçümdür. Kazanç, mesaj başına veritabanı gidiş gelişini 7'den 3'e indirmekten ve toplu kayıttan geldi.

Diğer veri alma servisini kapatıp `backend` klasöründe çalıştır:

```powershell
$env:PYTHONPATH = ".;.."
..\.venv\Scripts\python -m loadtest.run --sensors 50 --rate 200 --seconds 15
```

## Sınırlar

- Erken uyarı her arızayı önceden bildirmez. Birden başlayan arızalar ancak başladıktan sonra görülür.
- Alarm sınırı titreşim, sıcaklık veya akımın artışına koyulabilir; basınç yalnızca erken uyarıda kullanılır.
- Yükü veya hızı sık değişen makinede akım ve sıcaklık arıza olmadan da değişir. `efficiency` gönderilmezse kural yükü bilmez ve yanlış uyarı verebilir. Gönderilirse sıcaklık, akım ve basınç erken uyarıda kullanılmaz.
- Duruş maliyeti yöneticinin girdiği tahmindir; uygulama tasarruf hesabı yapmaz.
- Telefon uygulaması kapalıyken bildirim gelmez; yeni iş uygulama açıkken görünür.
- Bağlantı yokken bitirilen işin bitiş saati, notun sunucuya ulaştığı saattir.
- APK deneme anahtarıyla imzalıdır, mağazaya uygun değildir. Yerel ağda HTTP kullanılır; gerçek kullanımda HTTPS gerekir.
- MQTT broker'ı yerel kullanım içindir; kimlik doğrulama ve TLS yoktur.
- Beş hatalı girişten sonra aynı adres ve e-posta 15 dakika bekletilir. Sayaç bellektedir; birden fazla API süreci veya ters vekil sunucu varsa ortak bir çözüm gerekir.
- Isolation Forest canlı sisteme bağlı değildir; panel daha basit olan sapma skorunu kullanır.
