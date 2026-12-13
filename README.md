# MakineNabız

Titreşim verisinden makine arızasını erken fark eden, alarm açan ve bakımı takip eden bir izleme uygulaması.

Sensör verisi MQTT ile gelir ve PostgreSQL'e kaydedilir. Titreşim art arda üç ölçümde sınırı aşarsa alarm açılır. Yönetici iş emrini bir teknisyene atar, teknisyen yaptığı işlemi yazıp kapatır. Web paneli bütün bu akışı canlı gösterir.

> Gerçek bir fabrikaya bağlı değildir. Veriler yapay sinyalden veya IMS/NASA rulman veri setinden gelir.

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
| Canlı olaylar PostgreSQL `NOTIFY` ile taşınır | Yalnızca kaydedilen değişiklik yayınlanır, ek servis gerekmez |

## Docker ile çalıştırma

`.env.example` dosyasını `.env` adıyla kopyala, `JWT_SECRET` ve `DEMO_PASSWORD` değerlerini doldur.

```sh
docker compose up --build
```

Panel `http://localhost:3000`, API belgesi `http://localhost:8000/docs` adresindedir. Demo hesapları `admin@makinenabiz.test` ve `teknisyen@makinenabiz.test`; şifreleri `DEMO_PASSWORD` değeridir.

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

Sağlıklı veri için `--healthy`, IMS verisi için `--ims-dir KLASÖR --channel 1` ekle.

## Model karşılaştırması

`ml.extract` IMS klasörünü özellik tablosuna çevirir. `ml.evaluate` sabit eşik ile Isolation Forest'ı karşılaştırır; ayar bir deneyde seçilir, diğer deneylerde değiştirilmeden ölçülür. **IMS sonuçları henüz üretilmedi.**

## Testler

Yerel servisler açıkken:

```powershell
cd backend
..\.venv\Scripts\python -m pytest
```

Testler gerçek PostgreSQL ve MQTT kullanır; yetkiler, tekrar eden ve bozuk mesajlar, eşzamanlı alarm, servis kapalıyken gelen veriler ve canlı yayın kontrol edilir.

## Sınırlar

- MQTT broker'ı yerel kullanım içindir; kimlik doğrulama ve TLS yoktur.
- Giriş denemelerine sınır yoktur. İnternete açmadan önce eklenmelidir.
- Anomali modeli canlı sisteme bağlı değildir; alarmları sabit eşikler açar.
