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
