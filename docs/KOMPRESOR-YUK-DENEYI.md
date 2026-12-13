# Yükü hesaba katan kural: sonuçtan önce yazılanlar

Bu sayfanın ilk hâli, yeni kural haziran-ağustos döneminde çalıştırılmadan önce git'e kaydedildi.

## Sorun
[İlk kompresör deneyinde](KOMPRESOR-DENEYI.md) kural arızaların hepsini gördü ama ayda yaklaşık 4 yanlış uyarı verdi. Yalnızca motor akımına bakmak, çok çalışan makine ile arızalı makineyi ayıramıyor.

## Fikir
"Çok mu çalışıyor?" yerine **"çalışmasının karşılığını alıyor mu?"** diye sormak. Mart-mayıs döneminde görülen:

| Durum | Yük altında geçen süre | Yük altında basınç artışı |
|---|---|---|
| Şubat, normal | %6 | dakikada 1,26 bar |
| Yoğun çalışma (5, 6 ve 10 Mart, 17 Mayıs) | %20 | 0,9-1,0 bar |
| Hava kaçağı (18 Nisan, 30 Mayıs) | %100 | 0,04 bar |

## Seçilen kural
1. Motor akımı 4,7 A'in üstündeyse kompresör yük altındadır.
2. Her saat için yük altındaki basınç artışının ortancası alınır. En az 6 ölçüm çifti gerekir.
3. Normal, şubat ayının ortalamasıdır.
4. Artış art arda 3 saat normalin %25'inin altında kalırsa uyarı verilir.

Pencere (10, 20, 30, 60 dakika), oran (%25, %50, %70) ve art arda sayısı (2, 3) için 24 seçenek yalnızca 1 Mart-31 Mayıs döneminde denendi. Önce 5 standart sapma sınırı da denendi ve olağan oynamalara takıldığı için bırakıldı. Seçilen ayar 2 kaçağın 2'sini yakaladı (3 ve 2,5 saat sonra) ve 5 yanlış uyarı verdi. Eski kural aynı dönemde 11 yanlış uyarı vermişti.

## Sınav
1 Haziran-1 Eylül dönemi, 2 arıza. Eşleştirme kuralları ilk deneydekiyle aynıdır. Eski kural bu dönemde 2/2 arıza yakaladı ve 10 yanlış uyarı verdi.

**Başarı ölçütü:** 2 arıza da yakalanmalı ve yanlış uyarı en fazla 5 olmalı.

20 dakikalık pencere de daha hızlı haber verip vermediğini görmek için yazılacak, ama başarı ölçütüne girmeyecek.

## Baştan bilinen zayıflık
Haziran-ağustos dönemi yeni kural için tam bağımsız değildir: eski kuralın o dönemdeki uyarı saatleri ve akım, basınç, sıcaklık özetleri önceden görüldü. Yük altındaki basınç artışına ise bakılmadı.

---

# Sonuçlar

Buradan sonrası sonuç görüldükten sonra yazıldı. Yukarıdaki kural değiştirilmedi. **Başarı ölçütü karşılandı.**

| 1 Haziran-1 Eylül | Eski kural | Yeni kural |
|---|---|---|
| Yakalanan arıza | 2/2 | 2/2 |
| Yanlış uyarı | 10 olay | **1 olay** (22-25 Haziran) |
| 5 Haziran kaçağı | 3 saat sonra | 2 saat sonra |
| 15 Temmuz kaçağı | 14,5 saat önce | 2,5 saat **sonra** |

## Canlı sistemin kendi koduyla
Kaydın tamamı (4.214 saat) sunucunun ölçüm kaydetme kodundan geçirildi. Burada normal, bütün şubattan değil ilk 20 saatten öğrenilir.

| Mart-ağustos | Verim gönderilmeden | Verim gönderilerek |
|---|---|---|
| Yakalanan arıza | 4/4 | 4/4 |
| Yanlış uyarı | 23 olay | **6 olay** (30 günde yaklaşık 1) |

## Ne değişti, ne değişmedi?
- Yoğun çalışma artık arıza sanılmıyor.
- **Kural arızayı önceden bildirmiyor.** Dört kaçağın dördünde de uyarı, bildirilen başlangıçtan 2-3 saat sonra geldi. Bu bir arıza tahmini değil, hızlı fark etme kuralıdır. Temmuzdaki eski erken uyarı da kayboldu.
- Kalan altı uyarının hepsi en az 10 saat sürmüş ve şirketin bildirdiği kaçaklara çok benziyor. Bildirilmemiş bir kaçak veya başka bir çalışma biçimi olabilir; doğrulanamadığı için yanlış uyarı sayıldı.
- 20 dakikalık pencere temmuz kaçağını 0,8 saat sonra bildirdi ama 3 yanlış uyarı verdi. 5 Haziran için görünen "47 saat önce" sonucu, iki gün önceki kısa ve ayrı bir düşüşün aynı olaya zincirlenmesinden gelir; erken uyarı sayılmamalıdır.

## Uygulamada
Cihaz, ölçüme isteğe bağlı `efficiency` değerini ekler: makinenin **yük altındayken** yaptığı iş. Kompresörde dakikadaki basınç artışıdır; pompada akım başına debi olabilir. Verim, öğrenilen normalin %25'inin altında art arda 3 ölçüm kalırsa panel "Çalışıyor ama karşılığını vermiyor" der.

Verim biliniyorsa sıcaklık, akım ve basınç **erken uyarıda** kullanılmaz, çünkü bunlar yükle birlikte değişir. Bunun bedeli, böyle bir makinede yalnızca ısınmayla gelişen arızanın erken uyarı vermemesidir. Alarm sınırı bundan etkilenmez.

## Sınırlar
- Tek makine, tek arıza türü, dört olay. %25 oranı ve "pompada debi" örneği başka bir makinede denenmedi.
- Sınav dönemi, baştan yazıldığı gibi tam bağımsız değildir.

## Yeniden üretme

```powershell
.venv\Scripts\python -m ml.compressor_load develop "KLASÖR\MetroPT3(AirCompressor).csv"
.venv\Scripts\python -m ml.compressor_load test "KLASÖR\MetroPT3(AirCompressor).csv" --minutes 60 20
.venv\Scripts\python -m ml.compressor_load table "KLASÖR\MetroPT3(AirCompressor).csv" --hours data/kompresor-saatlik.csv --out data/kompresor-verim.csv
```
