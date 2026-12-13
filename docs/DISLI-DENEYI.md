# Dişli deneyi: veriyi görmeden yazılan kurallar

Durum: **henüz çalıştırılmadı.** Bu sayfa 13 Aralık 2026'da, kayıtlar indirilmeden yazıldı. Amaç, sonucu gördükten sonra kuralı sonuca uydurmamak.

## Soru
Rulmanlar için kullanılan erken uyarı kuralı, ayarları değişmeden dişli aşınmasını da fark ediyor mu?

## Veri
[UNSW Gear wear run-to-failure dataset](https://data.mendeley.com/datasets/p2yryg9k6z/2), sürüm 2, CC BY 4.0. Hazırlayanlar: Ke Feng, Pietro Borghesani, Haichuan Chang, Zhan Yie Chin, Zhongxiao Peng, Wade Smith (University of New South Wales).

| Deney | Kayıt | Çalışma süresi |
|---|---|---|
| Yağsız | 10 | 0 sa 06 dk - 2 sa 22 dk |
| Yağlı | 10 | 0 sa 00 dk - 67 sa 14 dk |

Her kayıt 11 saniye, saniyede 100.000 örnek.

## Sabitlenen kurallar
1. Her kayıt üst üste binmeyen 1 saniyelik parçalara bölünür. Titreşim kanalı açıklama PDF'ine göre seçilir. Birden fazla titreşim kanalı varsa hepsi raporlanır.
2. İlk 20 ölçüm normal sayılır; bu, yaklaşık ilk iki kayıttır.
3. Uyarı: RMS veya kurtosis, art arda 3 ölçüm en az 5 standart sapma yukarıdaysa.
4. Yazılacaklar: ilk uyarının zamanı, kayıt sonuna kalan süre, hangi kayıtlarda uyarı olduğu. Uyarı çıkmazsa o da yazılır.
5. Kural sonuçtan sonra değiştirilirse eski sonuç silinmez; yenisi "sonradan ayarlandı" diye ayrı yazılır.

## Önceden bilinen zayıflıklar
- Bir kayıttaki 11 parça birbirinden bağımsız değildir. Deney başına 110 ölçüm değil, gerçekte 10 an vardır.
- Aynı kayıt içindeki oynama küçük olduğu için sistem fazla hassas davranabilir. Art arda 3 ölçüm şartı da burada 3 saniye demektir, tek kayıtta sağlanabilir.
- Sağlam kalan bir karşılaştırma dişlisi yoktur. Uyarı çıkması, yanlış uyarı oranını göstermez.
- İlk kayıtlardaki alışma aşınması da uyarı sayılabilir.

## Çalıştırma
Dosyaları indirip `Dry Test` ve `Lubricated Test` klasörlerine koy, sonra ana klasörde:

```powershell
.venv\Scripts\python -m ml.extract_gear "KLASÖR\Dry Test" --list
.venv\Scripts\python -m ml.extract_gear "KLASÖR\Dry Test" --variable DEĞİŞKEN --out data/disli-yagsiz.csv
.venv\Scripts\python -m ml.extract_gear "KLASÖR\Lubricated Test" --variable DEĞİŞKEN --out data/disli-yagli.csv
.venv\Scripts\python -m ml.early_warning data/disli-yagsiz.csv data/disli-yagli.csv
```

Değişken adı `--list` çıktısından alınır.
