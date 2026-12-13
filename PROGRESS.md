# İlerleme

Plan: [docs/PLAN.md](docs/PLAN.md). Son güncelleme: 13 Aralık 2026.

## Biten
- Gün 1-6: veritabanı, giriş ve roller, makine API'si, simülatör, MQTT veri alma, alarm, iş emri, canlı yayın, web paneli.
- Arayüz makine bakımına göre yeniden tasarlandı: nabız halkası, tek bakım akışı, makine ekleme, sınır değiştirme, veri kesintisi uyarısı. Kararlar: [docs/TASARIM.md](docs/TASARIM.md).
- Erken uyarı skoru, giriş denemesi sınırı ve yük testi eklendi. Veri alma hızı saniyede 184'ten 423 ölçüme çıktı.
- NASA/IMS verisinin üç deneyi ölçüldü: [docs/SONUCLAR.md](docs/SONUCLAR.md). Görülen yanlış uyarı için "Yeni normali öğren" eklendi.
- 28 test geçiyor. Ana senaryo tarayıcıda denendi (Docker olmadan, yapay veriyle).

## Henüz doğrulanmayan
- `docker-compose.yml`, Dockerfile'lar ve GitHub Actions hiç çalıştırılmadı.

## Sıradaki
1. Docker kurulumunu çalıştır ve düzelt.
2. Erken uyarıyı dişli verisinde dene: UNSW Gear wear run-to-failure (Mendeley p2yryg9k6z, CC BY 4.0, 323 MB).
3. Flutter uygulaması, demo videosu.

## Notlar
- Ölçümler `run_id` ile ayrılır; panel yalnızca son çalıştırmayı gösterir.
- Teknisyen işi kapattıktan sonra titreşim hâlâ yüksekse üç yeni ölçümle yeniden alarm açılır.
