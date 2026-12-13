# Kompresör deneyi: sonuçtan önce yazılan kurallar

Bu sayfanın ilk hâli, mart-ağustos ölçümlerine kural uygulanmadan önce git'e kaydedildi.

## Soru
Erken uyarı kuralı, çalışan bir makinenin gerçek arızasını motor akımı, yağ sıcaklığı ve basınçtan fark ediyor mu?

## Veri
[MetroPT-3](https://archive.ics.uci.edu/dataset/791/metropt+3+dataset), UCI, CC BY 4.0. Bir metro treninin hava kompresörü, Şubat-Ağustos 2020, yaklaşık 10 saniyede bir ölçüm. Hazırlayanlar: Narjes Davari, Bruno Veloso, Rita Ribeiro, João Gama.

Şirketin raporunda dört arıza var. Dördü de hava kaçağı:

| Başlangıç | Bitiş |
|---|---|
| 18 Nisan 00:00 | 18 Nisan 23:59 |
| 29 Mayıs 23:30 | 30 Mayıs 06:00 |
| 5 Haziran 10:00 | 7 Haziran 14:30 |
| 15 Temmuz 14:30 | 15 Temmuz 19:00 |

## Sonuçtan önce bilinenler
Arıza tarihleri ve türü, sütunların anlamı ve yalnızca şubat ayının değerleri. Hava kaçağında kompresörün daha çok çalışması beklenir; sinyaller bu bilgiyle seçildi. Dosya bütünüyle saatlik tabloya çevrildi, ama şubat sonrası değerlere bakılmadı.

## Sabitlenen kurallar
1. Kompresör sürekli durup kalktığı için her saatin ortalaması tek ölçüm sayılır. 180'den az örneği olan saat atlanır.
2. Sinyaller: motor akımı (iki yön), yağ sıcaklığı (artış), hava basıncı TP3 (düşüş).
3. Uyarı: herhangi bir sinyal art arda 3 ölçüm en az 5 standart sapma uzaktaysa. Bu değerler canlı sistemle aynıdır.
4. **Ana deney:** bütün şubat normal sayılır; veri setinin kendi önerisi de ilk ayı öğrenmeye ayırmaktır. **Karşılaştırma:** canlı sistemdeki gibi yalnızca ilk 20 saat normal sayılır.
5. Aralarında en çok 24 saat olan uyarılar tek olaydır.
6. Olay, arızanın başlangıcından 48 saat öncesi ile bitişi arasında sürüyorsa arıza yakalanmış sayılır. 7 günden uzun süredir devam eden uyarı yakalama sayılmaz.
7. Arızadan önceki 48 saat ile sonraki 24 saat dışında başlayan ve arıza yakalamayan olaylar yanlış uyarıdır.
8. Uyarı zamanı, o saatin sonudur. Arıza başladıktan sonra gelen uyarı "sonra" diye yazılır.
9. Kompresörün kendi düşük basınç uyarısı (LPS) da karşılaştırma için yazılır.

## Şubat denemesi
Şubatın ilk yarısı normal sayıldığında ikinci yarısında yanlış uyarı çıkmadı (295 saat). İlk 20 saat normal sayıldığında da kalan 570 saatte çıkmadı.

---

# Sonuçlar

Buradan sonrası sonuç görüldükten sonra yazıldı. Yukarıdaki kurallar değiştirilmedi. Test dönemi 1 Mart'tan sonraki 3.624 saattir.

| Arıza (hava kaçağı) | Uyarı | Arıza başlangıcına göre |
|---|---|---|
| 18 Nisan 00:00 | 18 Nisan 03:00 | 3 saat **sonra** |
| 29 Mayıs 23:30 | 30 Mayıs 02:00 | 2,5 saat **sonra** |
| 5 Haziran 10:00 | 5 Haziran 13:00 | 3 saat **sonra** |
| 15 Temmuz 14:30 | 15 Temmuz 00:00 | 14,5 saat önce |

| | Ana deney: şubat normal | Karşılaştırma: ilk 20 saat normal |
|---|---|---|
| Yakalanan arıza | 4/4 | 4/4 (aynı saatlerde) |
| Yanlış uyarı | 21 olay, 229 saat | 23 olay, 293 saat |
| 30 günde yanlış uyarı | 4,2 | 4,6 |

## Ne anlama geliyor?
- **Kural arızaları fark etti ama çoğunu önceden haber veremedi.** İlk üç arızada saatlik akım, arızanın bildirildiği saatte birden yükseliyor (5 Haziran'da 2,4 A'dan 5,5 A'ya). Öncesinde sınırı geçen bir değişim yok. Gecikme, üç ölçüm bekleme şartından geliyor.
- **Temmuzdaki 14,5 saat kanıt sayılmaz.** Akım arızadan önce gerçekten yüksekti. Yine de ayda 4,2 yanlış uyarı veren bir kural, rastgele bir 48 saatin yaklaşık dörtte birinde zaten uyarı başlatır.
- **Yanlış uyarı, günlük kullanım için çok.** Haftada yaklaşık bir gereksiz kontrol demektir.
- Uyarıların bir kısmı kaçağa çok benziyor: 28 Mart, 12 Nisan ve 22-25 Haziran'da akım 5,6-5,8 A'ya çıkmış. Rapora yazılmamış bir olay olabilir, ama bu doğrulanamaz ve yanlış uyarı sayıldı.
- Uyarıların neredeyse hepsini motor akımı verdi. Basınç hiçbir olayda ilk sapan sinyal olmadı.
- Kompresörün kendi düşük basınç uyarısı (LPS) test döneminde 46 ayrı olayda çalışmış; tek başına arıza habercisi değildir.

## Sınırlar
- Tek makine, tek arıza türü, dört olay. Genel başarı oranı çıkarılamaz.
- Arıza saatleri şirketin raporundandır; kaçağın gerçek başlangıcı daha erken olabilir.
- Kural çalışma yükünü bilmez. Trenin daha çok hava kullandığı saatler arıza gibi görünebilir.
- Kuralı bu sonuçlara bakarak iyileştirmek, aynı veride ölçülürse kanıt olmaz. Yeni kural başka bir makinede sınanmalıdır.

Yükü hesaba katan ikinci kural ve sonucu: [yük deneyi](KOMPRESOR-YUK-DENEYI.md).

## Uygulamaya etkisi
Deneyden sonra MakineNabız titreşim sensörü olmayan makineleri de izleyebilir hâle geldi: titreşim isteğe bağlı, basınç eklendi, alarm sınırı akım veya sıcaklığa da koyulabiliyor.

![5 Haziran hava kaçağı panelde](kompresor.png)

Görüntüdeki sınırlar (5 A ve 7 A) ve duruş maliyeti gösterim için seçildi. Veri setinde saat dilimi yazmadığı için simülatör saatleri UTC kabul eder; panel Türkiye saatiyle 3 saat ileri gösterir.

## Yeniden üretme
[Zip dosyasını](https://archive.ics.uci.edu/static/public/791/metropt+3+dataset.zip) (218 MB) aç, sonra ana klasörde:

```powershell
.venv\Scripts\python -m ml.compressor hours "KLASÖR\MetroPT3(AirCompressor).csv" --out data/kompresor-saatlik.csv
.venv\Scripts\python -m ml.compressor failures data/kompresor-saatlik.csv
.venv\Scripts\python -m simulator.publish --sensor SENSÖR-ANAHTARI --compressor data/kompresor-saatlik.csv --start 2020-06-02 --stop-after 73
```

Kaynak: Davari, N., Veloso, B., Ribeiro, R., Gama, J. (2021). MetroPT-3 Dataset. UCI Machine Learning Repository. [10.24432/C5VW3R](https://doi.org/10.24432/C5VW3R)
