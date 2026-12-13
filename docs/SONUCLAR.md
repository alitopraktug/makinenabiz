# Gerçek arıza verisiyle sonuçlar

Veri: NASA'nın yayımladığı [IMS rulman deneyleri](https://data.nasa.gov/dataset/ims-bearings). Dört rulman, biri bozulana kadar aynı mil üzerinde çalıştırılmış. Üç deneyde toplam 9.464 ölçüm var.

Erken uyarı kuralı yapay veriyle seçildi ve bu deneylerde **ayarları değiştirilmeden** ölçüldü: ilk 20 ölçüm normal sayılır, art arda 3 ölçüm en az 5 standart sapma uzaktaysa uyarı verilir.

## Bozulduğu bilinen rulmanlar

| Deney ve rulman | İlk uyarı | Kayıt sonuna kalan | Kaydın ilk yarısında uyarı süresi |
|---|---|---|---|
| 2. deney, rulman 1 (dış bilezik) | ömrün %56'sı | 72 saat | %0 |
| 3. deney, rulman 3 (dış bilezik) | ömrün %94'ü | 59 saat | %0 |
| 1. deney, rulman 3 (iç bilezik) | %7 | 657 saat, **yanlış uyarı** | %85 |
| 1. deney, rulman 4 (bilya) | %7-11 | 623-657 saat, **yanlış uyarı** | %12-82 |

2. deneyde uyarı, RMS başlangıç seviyesinin iki katına kalıcı olarak çıkmadan 25 saat önce geldi.

## Yanlış uyarının nedeni

1. deney 6 gün durdurulmuş. Yeniden başladığında dört rulmanın da titreşimi aynı anda yaklaşık %15-20 yükselmiş. Arıza yok, çalışma koşulu değişmiş.

Her duruştan sonra normali otomatik sıfırlamak, bozulmaya başlamış bir makineyi de normal sayabilir. Bu yüzden karar yöneticiye bırakıldı: makineyi kontrol eder, sağlamsa **Yeni normali öğren** düğmesine basar. Alarm sınırları bundan etkilenmez.

Düğmeye bu duruştan sonra basıldığı varsayılırsa:

| 1. deney | İlk uyarı | Kayıt sonuna kalan | İlk yarıda uyarı süresi |
|---|---|---|---|
| Rulman 3, kanal 5 ve 6 | %45 ve %86 | 264 ve 77 saat | %1 ve %0 |
| Rulman 4, kanal 7 ve 8 | %15 ve %75 | 607 ve 120 saat | %2 ve %0 |
| Sağlam rulmanlar, kanal 1-4 | %99'dan sonra veya hiç | en fazla 12 saat | %0 |

Kanal 5 ve 7'deki ilk uyarılar kısa süreli; arızanın o anda başladığı söylenemez.

## Isolation Forest karşılaştırması

Alarm payı 2. deneyde seçildi, diğerlerinde değiştirilmedi. Bu tabloda ilk %20 sağlıklı sayılır.

| Kayıt | Eşik: yanlış alarm, kalan saat | Isolation Forest: yanlış alarm, kalan saat |
|---|---|---|
| 3. deney, kanal 3 | 11, 515 | 4, 57 |
| 1. deney, kanal 5 | 24, 244 | 19, 243 |
| 1. deney, kanal 7 | 0, 156 | 6, 158 |

Isolation Forest açık bir üstünlük sağlamadı. Panelde, nedeni kolay açıklanan sapma skoru kullanılıyor.

## Bu sonuçların sınırları

- Yalnızca üç deney var; genel bir başarı oranı çıkarılamaz.
- Hasarın gerçek başlangıcı bilinmiyor. "İlk yarıdaki uyarı yanlıştır" bir varsayımdır.
- "Yeni normali öğren" çözümü 1. deney incelendikten sonra tasarlandı. 1. deney bu çözüm için bağımsız bir sınav değildir.
- Aynı mildeki sağlam rulmanlar da bozulan rulmanın titreşimini aldığı için geç dönemde uyarı verebilir. 3. deneyde kanal 4 ilk uyarıyı %37'de vermiştir.
- NASA belgesi 3. deney için 4 Nisan'da biten 4.448 dosya yazar, arşivde ise 18 Nisan'a kadar 6.324 dosya vardır. Tablo arşivin tamamını kullanır; 4 Nisan'a kadar olan bölümde uyarı yoktur.

## Yeniden üretme

[IMS.zip](https://data.nasa.gov/docs/legacy/IMS.zip) (1,06 GB) içindeki `.rar` dosyalarını aç, sonra ana klasörde:

```powershell
.venv\Scripts\python -m ml.extract KLASÖR\1st_test --out data/deney1
.venv\Scripts\python -m ml.extract KLASÖR\2nd_test --out data/deney2
.venv\Scripts\python -m ml.extract KLASÖR\4th_test\txt --out data/deney3
.venv\Scripts\python -m ml.early_warning data/deney2-kanal1.csv data/deney3-kanal3.csv
.venv\Scripts\python -m ml.early_warning data/deney1-kanal5.csv --restart 156
.venv\Scripts\python -m ml.evaluate --tune data/deney2-kanal1.csv --test data/deney3-kanal3.csv data/deney1-kanal5.csv data/deney1-kanal7.csv
```

3. deneyin klasörü arşivde `4th_test` adıyla gelir.
