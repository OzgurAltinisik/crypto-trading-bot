# Gürültü filtresi: plan (24 Aralık 2026, sonuçlar görülmeden yazıldı)

**Soru:** Donchian 55/50 ve EMA 50/200 botlarının önüne, kötü sinyalleri eleyen bir yardımcı (kural ya da AI) koymak
sonucu iyileştirir mi?

## Veri

41 coin, 4 saatlik mum, 2017'den bugüne; batan ve listeden çıkanlar dahil. Kurallar canlı botların aynısı (kapanışta
giriş, 2 ATR ya da %8 stop, taraf başına %0,10 komisyon). Çok coin gerekiyor çünkü BTC, ETH ve SOL'de toplam ancak
200-300 işlem var; bununla bir filtrenin işe yarayıp yaramadığı şanstan ayrılamaz.

- **Tasarım:** 2023 sonuna kadar. Bütün ayarlar burada denenir.
- **Kontrol:** 2024 - bugün. Yalnız tasarımı geçene, bir kez bakılır.

## Denenecekler

| | Fikir | Ayarlar (komşularıyla) |
|---|---|---|
| F1 | Üst zaman dilimi: günlük trend de yukarı olsun | günlük kapanış EMA50 / EMA100 / EMA200 üstünde; günlük EMA50 yükseliyor |
| F2 | Rejim: yatay piyasada girme | ADX > 15 / 20 / 25 / 30; choppiness < 61,8 / 50 / 38,2; ATR son 180 günün en alt %20 / %30 / %50'sinde değil |
| F3 | Stoptan sonra bekle | 6 / 12 / 24 / 42 mum |
| F4 | Histerezis: çizgiyi az geçince girme | 0,25 / 0,5 / 1,0 ATR; 2 kapanış üst üste |
| F5 | Hacim onayı | kırılım mumunun hacmi ortalamanın 1 / 1,5 / 2 katı |
| F6 | Başa baş | 1R / 2R / 3R'de stop girişe |
| AI | İki aşamalı model (meta-labeling): kural sinyali bulur, model "gir / geç" der | lojistik regresyon ve karar ağaçları; en kötü %20 / %33 / %50 elenir |

AI her yılın başında, yalnız o güne kadar kapanmış işlemlerle eğitilir ve sonraki yılı görmeden puanlar.

## Ne zaman "işe yaradı" denir?

1. Tasarımda, 41 coinde: tuttuğu işlemler attıklarından iyi olmalı ve fark aylık hesapla t >= 2 olmalı (yaklaşık 30 deneme var,
   daha gevşek bir sınırı birkaçı şansla geçer).
2. Tasarımda, BTC + ETH + SOL'de: toplam R en çok %10 azalmalı ve en büyük düşüş küçülmeli; ya da toplam R artmalı.
3. Komşu ayarlar aynı yönü göstermeli.
4. Kontrol yıllarında 1 ve 2 aynı yönde çıkmalı.

Ayrıca her filtre için, en iyi 10 işlemden kaçını attığı ve aynı sayıda işlemi rastgele atan 1.000 filtrenin yüzde kaçından iyi
olduğu yazılır.

## Ek fikir (filtre sonuçlarından sonra, bunun sonucu görülmeden yazıldı): elemek yerine yaymak

Gürültünün bir kısmı kanal uzunluğunun (55) tam o değerde olmasından gelir: fiyat 55 mumluk tepeyi kıl payı geçer, 40 ya da 70
mumluk tepeyi geçmez. Tek ayar yerine beş ayar (20, 35, 55, 80, 120 mum; çıkış her birinin 50/55'i) yan yana çalışır, her biri
riskin beşte birini alır. Hiçbir sinyal atılmaz, risk toplamı değişmez.

Şart: hem tasarımda hem kontrolde, hem BTC+ETH+SOL'de hem 41 coinde, toplam R bugünkünün en az %90'ı ve en büyük düşüş en az
%20 daha küçük olmalı.

## Haber günleri (24 Aralık 2026, takvim indirilmeden ve sonuç görülmeden yazıldı)

**Soru:** ABD enflasyonu (CPI) ve Fed faiz kararı (FOMC) çevresinde açılan işlemler daha mı kötü; o saatlerde işlem açmamak kazandırır mı?

- **Takvim:** 2018'den bugüne gerçekleşen açıklamalar, resmi kaynaklardan. CPI 08:30, FOMC kararı 14:00 New York saatiyle (yaz saati
  dahil UTC'ye çevrilir). Yalnız önceden ilan edilenler; Fed'in Mart 2020'deki ani toplantıları hariç, çünkü bot onları bilemezdi.
- **Pencereler** (işlem 4 saatlik kapanışta açılır), CPI ve FOMC için ayrı ayrı ve birlikte:
  1. açıklama günü (New York günü),
  2. açıklamadan önceki 24 saat,
  3. açıklamadan sonraki ilk 4 saatlik kapanış,
  4. sonraki 4 - 24 saat (bilgi için).
- **Ölçüler:** pencerede ve dışında açılan işlemlerin ortalama R'si; pencerede işlem açılmazsa toplam R ve en büyük düşüş; en iyi 25
  işlemden kaçının kesildiği. Donchian (BTC + ETH + SOL ve 41 coin), EMA 50/200 ve öğrenen BTC modeli.
- **Şans kontrolü:** aynı hafta günü ve saatinde, ama başka haftalara kaydırılmış 1.000 sahte takvim. Gerçek takvim bunların en kötü
  %5'inden kötü değilse etki yok sayılır.
- **Kural eklenir, eğer:** 2023 sonuna kadar 41 coinde pencere içi daha kötüyse (t en az 2 ve sahte takvimlerin en kötü %5'inde),
  BTC + ETH + SOL'de toplam R düşmüyorsa ve 2024 sonrasında da aynı yöndeyse.
