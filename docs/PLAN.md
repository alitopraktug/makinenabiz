# MakineNabız: 10 günlük plan

**Tarih:** 14-23 Aralık 2026

**Amaç:** Titreşim verisinden makine arızasını erken fark eden, alarm açan ve bakımı takip eden bir uygulama.

**Bitti sayılması için:** `docker compose up` ile açılır, rulman verisi akar, alarm oluşur, teknisyen iş emrini kapatır. Testler geçer, README'de ölçülmüş sonuçlar ve demo videosu bulunur.

## 1. Kapsam

| Öncelik | İçerik |
|---|---|
| **Zorunlu** | Simülatör, MQTT, FastAPI, PostgreSQL, giriş ve 2 rol, canlı web paneli, eşik alarmı, iş emri, anomali modeli, testler, CI, README |
| **Token varsa** | Flutter uygulaması, canlı sunucu, yük testi |
| **En son** | Anlık bildirim, Grafana, PDF rapor |
| **Yapılmayacak** | Kubernetes, mikroservis, chatbot, çoklu şirket desteği, ödeme |

Zorunlu bölüm bitmeden diğerlerine geçilmez.

## 2. Mimari

```text
IMS/NASA verisi
   ↓
Simülatör (özellikleri hesaplar)
   ↓ MQTT, QoS 1
Veri alma servisi → PostgreSQL → Alarm kuralı + anomali modeli
                        ↓
                     FastAPI → REST + WebSocket → Next.js paneli
                                              → Flutter (token varsa)
```

Alınan kararlar:

- **Özellikler simülatörde hesaplanır.** Ham sinyal yerine RMS, kurtosis, skewness, tepe değeri ve crest factor gönderilir. Veritabanı küçük kalır.
- **Düz PostgreSQL kullanılır.** Bu veri miktarında TimescaleDB gerekmez.
- **Tekrarlanan mesaj bir kez kaydedilir.** `(sensor_id, run_id, seq)` benzersizdir.
- **MQTT onayı veritabanı kaydından sonra verilir.** Kalıcı oturumla birlikte, servis kapanıp açıldığında mesaj kaybını önlemek içindir. 3. gün testle doğrulanır.
- **Önce eşik, sonra ML.** Model çalışmasa da ürün çalışır; model basit yöntemle karşılaştırılır.

## 3. Klasörler

```text
makinenabiz/
  backend/      FastAPI, veri alma servisi, testler
  simulator/    veri okuma ve MQTT yayını
  ml/           eğitim ve değerlendirme
  web/          Next.js paneli
  mobile/       Flutter (token varsa)
  docs/         kararlar, ekran görüntüleri, sonuçlar
  docker-compose.yml
  PROGRESS.md   her oturumun sonunda güncellenir
```

## 4. Veritabanı

| Tablo | Ana alanlar |
|---|---|
| `users` | email, password_hash, role (`admin`, `technician`) |
| `machines` | name, location, status |
| `sensors` | machine_id, name, warning_limit, critical_limit |
| `readings` | sensor_id, run_id, seq, measured_at, rms, kurtosis, skewness, peak, crest_factor, anomaly_score |
| `alarms` | sensor_id, severity, reason, status, opened_at, acknowledged_by, resolved_at |
| `work_orders` | alarm_id, assigned_to, status, note, completed_at |

Aynı sensörde aynı anda tek açık alarm olabilir. Bu kural veritabanında kısmi benzersiz indeksle korunur.

## 5. API

```text
POST  /auth/login
GET   /machines
POST  /machines                     admin
GET   /machines/{id}
GET   /sensors/{id}/readings        zaman aralığı ve sayfalama
PATCH /sensors/{id}/limits          admin
GET   /alarms
POST  /alarms/{id}/acknowledge
POST  /alarms/{id}/work-orders      admin
GET   /work-orders
POST  /work-orders/{id}/complete    atanan teknisyen
WS    /live
GET   /health
```

## 6. Günlük plan

| Gün | Yapılacak | Gün sonunda çalışan şey |
|---|---|---|
| **1** - 14 Ara | Repo, Docker, PostgreSQL, tablolar, migration, CI | Boş sistem tek komutla açılır, CI geçer |
| **2** - 15 Ara | Giriş, roller, makine ve sensör API'si, testler | Yetkisiz kullanıcı makine ekleyemez |
| **3** - 16 Ara | Simülatör, MQTT, veri alma servisi | Veri akar; tekrar ve yeniden başlatma testleri geçer |
| **4** - 17 Ara | Eşik alarmı, iş emri, WebSocket | Yüksek titreşim tek alarm açar, iş emri kapanır |
| **5** - 18 Ara | Web: giriş, makine listesi, canlı grafik | Veri tarayıcıda canlı görünür |
| **6** - 19 Ara | Web: alarm ve iş emri ekranları | **İlk sürüm: ana senaryo baştan sona çalışır** |
| **7** - 20 Ara | Anomali modeli, eşikle karşılaştırma | Sonuç tablosu üretilir, skor panelde görünür |
| **8** - 21 Ara | Flutter: giriş, alarmlar, iş emri kapatma | Token yoksa bu gün hata düzeltmeye ayrılır |
| **9** - 22 Ara | Yük testi, güvenlik kontrolü, canlı sunucu | Ölçümler kaydedilir |
| **10** - 23 Ara | README, ekran görüntüleri, 2 dakikalık video, CV | Proje başvurularda kullanılabilir |

**Gecikirse kesme sırası:** canlı sunucu, Flutter, yük testi. İlk sürüm, ML karşılaştırması ve README kesilmez.

## 7. Token durumuna göre çalışma

| Durum | O gün ne yapılır? |
|---|---|
| **Az** | Günün tek bir parçası ve testi. Token gerektirmeyen işleri sen yaparsın: veri indirme, deneme, ekran görüntüsü, kod okuma |
| **Normal** | Günün tamamı |
| **Çok** | Günün tamamı ve sonraki günün ilk parçası. Öne geçilirse "token varsa" işleri eklenir |

Token tasarrufu için:

1. Her gün yeni oturum aç ve şunu yaz: `PROGRESS.md ve planı oku, kaldığımız yerden devam et.`
2. Tek oturumda tek parça bitir: kod, test, commit.
3. Hata olduğunda yalnızca ilgili hata çıktısını gönder.
4. Oturum sonunda `PROGRESS.md` dosyasına biteni, kalanı ve bilinen hataları yazdır.

## 8. ML planı

- **Veri:** IMS/NASA rulman verisi. Üç ayrı arızaya kadar çalıştırma deneyi içerir. Önce 2. deneyle başlanır.
- **Karşılaştırma tabanı:** Sağlıklı başlangıç dönemine göre RMS ve kurtosis eşiği.
- **Model:** Yalnızca sağlıklı başlangıç verisiyle eğitilen Isolation Forest.
- **Ayar ve test:** Ayarlar 2. deneyde seçilir, sonra sabitlenip 1. ve 3. deneyde test edilir. Kayıtlar rastgele karıştırılıp bölünmez.
- **Ölçümler:** Alarmdan deney sonuna kalan süre, sağlıklı dönemdeki yanlış alarm sayısı, kaçırılan arıza sayısı.
- **Sınır:** Az sayıda arıza örneği var. Sonuçlar genel başarı gibi sunulmaz.

Model basit eşikten kötü çıkarsa sonuç olduğu gibi yazılır ve uygulamada eşik kullanılır.

## 9. Mutlaka test edilecekler

- Aynı mesaj iki kez gelirse tek kayıt oluşur.
- Veri alma servisi kapanıp açılınca eksik `seq` kalmaz.
- Yüksek değerler sürerken ikinci açık alarm oluşmaz.
- Teknisyen başkasına atanmış iş emrini kapatamaz.
- Süresi dolmuş token reddedilir.
- Bozuk mesaj servisi durdurmaz.

## 10. Senin yapman gerekenler

- Docker Desktop'ı kur ve çalıştığını kontrol et.
- 2. güne kadar IMS/NASA veri setini indir.
- GitHub'da `makinenabiz` reposunu aç.
- Her gün 20 dakika yazılan kodu oku ve üç kararı kendi cümlelerinle not et.
- Günlük 2-3 iş başvurusuna devam et.

## 11. Mülakatta cevaplayabilmen gerekenler

1. Neden MQTT kullandın?
2. Servis çökerse veri neden kaybolmuyor?
3. Aynı mesaj iki kez gelirse ne oluyor?
4. Modeli neden yalnızca sağlıklı veriyle eğittin?
5. Neden kayıtları rastgele bölmedin?
6. Bu sistemi 1.000 makineye çıkarsan ilk neyi değiştirirsin?
