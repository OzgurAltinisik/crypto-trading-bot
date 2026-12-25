# Kendi kendine öğrenen BTC modeli: sınav planı

2024 ve sonrasındaki sonuçlar görülmeden yazıldı (24 Aralık 2026). Tasarım yalnız 2020-2023 verisiyle yapıldı.

## Fikir

Hazır bir reçete yok. Eski fitiller, trend ve fonlama modele bilgi olarak veriliyor; hangisinin ne zaman işe yaradığını
model kendisi öğreniyor.

2020-2023'te görülenler:

- Fiyat eski bir fitili geçip geri kapattığında ortalamada geri dönmüyor, trend yönünde **devam ediyor**.
- Bu devam, aynı trendde rastgele girişten iyi; en iyisi çift fitillerde (iki günlük hacim noktası arasında, yakınında ikinci bir fitil).
- Fonlama işlem yönünde kalabalıksa sonuç dört yılın dördünde de kötü.

## Model

1. **Durum:** en az 1 günlük bir 4 saatlik fitil ilk kez aşıldığında, o mumun kapanışında iki yön de kâğıt
   üstünde denenir. Stop 2 ATR (4 saatlik, 14); çıkış günlük Heikin-Ashi mumu ters dönünce; en fazla 60 gün.
2. **Kart:** {trend yönünde, trendsiz, trende karşı} x {kırılımı izle, dönüşe oyna} x {çift fitil, 4+ günlük,
   yeni} x {kalabalık var, yok}. Trend: 20, 50, 100 ve 200 günlük ortalamaların en az üçü aynı yönde.
   Kalabalık: 3 günlük ortalama fonlama, işlem yönünde 8 saatte %0,01'in üstünde.
3. **Öğrenme:** biten her kâğıt işlem kartına yazılır. Kart ortalaması 30 işlemlik şüpheyle üst karta, o da sıfıra
   çekilir. Hangi kartın iyi olduğu modele söylenmez; öğrenme sınav sırasında da sürer.
4. **Karar:** en yüksek puanlı kart 0,10 R'yi ve kendi belirsizliğinin 1 katını aşıyorsa kapanışta girilir.
   Aynı anda tek pozisyon.
5. **Maliyet:** gidiş dönüş %0,10 ve gerçek fonlama.

## Sınav

2024-01-01'den bugüne, bir kez. **Geçti** için hepsi gerekli:

1. En az 60 işlem.
2. Net ortalama R > 0 ve %90 güven aralığının altı > 0 (ay bazında örnekleme).
3. Aynı yönde, aynı trend durumunda, aynı çıkışla rastgele anda açılan işlemlerin en az %95'inden iyi.
4. 2024, 2025 ve 2026'nın en az ikisinde artıda.

**Umut verici:** 1 ve 4 sağlanır, ortalama > 0 ve rastgelelerin en az %80'inden iyi. Gerisi: **geçemedi.**
Geçti ya da umut verici çıkarsa yalnız **kâğıt üstünde canlı deneme** yapılır; gerçek para yok.

Karşılaştırma için, karara girmeden: elle yazılmış kural (4+ günlük çizgi, trend yönünde, kalabalık yokken), kalabalık
şartsız hali, çift fitilden dönüş aynı çıkışla.

**Ek sınav, bilgi için:** 18 Ağustos 2017 - 31 Aralık 2019, Binance spot; hiç bakılmadı. O yıllarda fonlama verisi
olmadığından kuralın kalabalık şartsız hali denenir, fonlama 8 saatte %0,01 sayılır.

## Dürüstlük notları

- 2020-2023'te yaklaşık 170 deneme yapıldı (24 çıkış x 4 yön, 54 makine öğrenmesi, 30 kadar karne ayarı, 17 dayanıklılık,
  15 bölme). Oradaki güzel sonuçlar bu yüzden olduğundan iyi görünür; ölçü sınavdır.
- 2024-2026'da BTC'nin genel gidişini ve eski kuralların o dönemdeki sonucunu biliyordum. Bu modelin sonucunu değil.
- Kazanç birkaç büyük işlemden gelir: 2021-2023'te en iyi 3 işlem çıkınca ortalama +0,29'dan +0,07 R'ye iniyor.
