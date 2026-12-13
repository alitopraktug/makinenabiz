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
