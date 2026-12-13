# İlerleme

Plan: [docs/PLAN.md](docs/PLAN.md). Son güncelleme: 13 Aralık 2026.

## Biten
- Gün 1-6: veritabanı, giriş ve roller, makine API'si, simülatör, MQTT veri alma, alarm, iş emri, canlı yayın, web paneli.
- Arayüz makine bakımına göre yeniden tasarlandı: nabız halkası, tek bakım akışı, makine ekleme, sınır değiştirme, veri kesintisi uyarısı. Kararlar: [docs/TASARIM.md](docs/TASARIM.md).
- Erken uyarı skoru, giriş denemesi sınırı ve yük testi eklendi. Veri alma hızı saniyede 184'ten 423 ölçüme çıktı.
- NASA/IMS verisinin üç deneyi ölçüldü: [docs/SONUCLAR.md](docs/SONUCLAR.md). Görülen yanlış uyarı için "Yeni normali öğren" eklendi.
- Genel makine arızasına genişletildi: sıcaklık ve motor akımı, olası neden ve kontrol listesi, erken uyarıdan iş verme, duruş maliyetine göre sıralama.
- MetroPT-3 kompresör verisinde sınandı: 4 arızanın 4'ü fark edildi, 3'ü geç; ayda 4,2 yanlış uyarı. [docs/KOMPRESOR-DENEYI.md](docs/KOMPRESOR-DENEYI.md). Titreşim isteğe bağlı oldu, basınç eklendi.
- Yükü hesaba katan "çalışma verimi" kuralı eklendi: sınav döneminde yanlış uyarı 10'dan 1'e indi, 2/2 arıza yakalandı. [docs/KOMPRESOR-YUK-DENEYI.md](docs/KOMPRESOR-YUK-DENEYI.md).
- Docker kurulumu ve ana akış GitHub Actions'ta (Linux) geçiyor: [dev/smoke.py](dev/smoke.py).
- Flutter teknisyen uygulaması eklendi: iş listesi, kontrol listesi, hazır notlar, bağlantısız çalışma. Gerçek sunucuyla tarayıcıda denendi; sunucu kapatılıp açılarak notun kaybolmadığı doğrulandı.
- 43 backend ve 12 uygulama testi geçiyor. Ana senaryo tarayıcıda denendi (Docker olmadan, yapay veriyle).

## Henüz doğrulanmayan
- Teknisyen uygulaması gerçek bir telefonda denenmedi; bu bilgisayarda Android SDK yok.
- Docker kurulumundaki panel tarayıcıda açılıp kullanılmadı; yalnızca sayfanın yanıt verdiği ve API akışı denendi. Windows'ta Docker denenmedi.

## Sıradaki
1. Docker kurulumunu panelden, tarayıcıyla dene.
2. Dişli deneyini çalıştır: araç ve kurallar hazır, [docs/DISLI-DENEYI.md](docs/DISLI-DENEYI.md). Mendeley indirmede insan doğrulaması istiyor; dosyalar tarayıcıdan elle indirilmeli.
3. APK'yı telefona kurup dene, sonra demo videosunu çek.

## Notlar
- Ölçümler `run_id` ile ayrılır; panel yalnızca son çalıştırmayı gösterir.
- Teknisyen işi kapattıktan sonra titreşim hâlâ yüksekse üç yeni ölçümle yeniden alarm açılır.
