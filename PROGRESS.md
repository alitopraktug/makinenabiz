# İlerleme

Plan: [docs/PLAN.md](docs/PLAN.md). Son güncelleme: 13 Aralık 2026.

## Biten
- Gün 1-6: veritabanı, giriş ve roller, makine API'si, simülatör, MQTT veri alma, alarm, iş emri, canlı yayın, web paneli.
- Arayüz makine bakımına göre yeniden tasarlandı: nabız halkası, tek bakım akışı, makine ekleme, sınır değiştirme, veri kesintisi uyarısı. Kararlar: [docs/TASARIM.md](docs/TASARIM.md).
- Erken uyarı skoru, giriş denemesi sınırı ve yük testi eklendi. Veri alma hızı saniyede 184'ten 423 ölçüme çıktı.
- 26 test geçiyor. Ana senaryo tarayıcıda denendi (Docker olmadan, yapay veriyle).
- ML karşılaştırma kodu yazıldı, yalnızca yapay veriyle test edildi.

## Henüz doğrulanmayan
- `docker-compose.yml`, Dockerfile'lar ve GitHub Actions hiç çalıştırılmadı.
- IMS verisi henüz indirilmedi; okuyucu yalnızca küçük örnek dosyayla test edildi.

## Sıradaki
1. Docker kurulumunu çalıştır ve düzelt.
2. IMS 2. deneyiyle ayarla, 1. ve 3. deneyde ölç, sonucu README'ye ekle.
3. Erken uyarı eşiğini (5) IMS verisiyle doğrula.
4. Flutter uygulaması, demo videosu.

## Notlar
- Ölçümler `run_id` ile ayrılır; panel yalnızca son çalıştırmayı gösterir.
- Teknisyen işi kapattıktan sonra titreşim hâlâ yüksekse üç yeni ölçümle yeniden alarm açılır.
