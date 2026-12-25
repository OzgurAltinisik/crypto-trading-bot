# AI long modeli: test protokolü

Bu dosya, modelin hiçbir sonucu görülmeden yazıldı (22 Aralık 2026). Amaç,
kuralları sonradan sonuca uydurmayı engellemek.

## Soru

Basit kurallarla bulunan alım adaylarını bir model puanlarsa, en yüksek puanlı
adaylar 1-2 aylık vadede, maliyetler düşüldükten sonra gerçekten daha iyi mi?

## Veri

- Binance spot günlük mumları. 25 bilinen coin ve o dönemde bilinen, sonradan
  çöken/kaldırılan/küçülen 16 coin (LUNA, FTT, SRM, EOS, WAVES, XMR, MATIC, FTM,
  OMG, NEO, IOTA, DASH, ZEC, XTZ, THETA, MKR).
- Bir coin, o gün en az 200 günlük geçmişi varsa ve son 30 günün medyan hacmi
  10 milyon doların üstündeyse aday olabilir. İkisi de o gün bilinen bilgi.
- Funding oranları, korku/açgözlülük endeksi, BTC MVRV (2 gün gecikmeli).

## Adaylar (gün sonu kapanışında)

- `breakout`: kapanış, önceki 20 günün en yükseğini ilk kez aşar
- `reclaim`: kapanış EMA50'yi yukarı keser
- `pullback`: EMA200 üstünde, RSI(14) 45'i yukarı keser
- `oversold`: RSI(14) 30'u yukarı keser

Aynı coin için aynı günde tek aday vardır.

## İşlem

- Giriş: ertesi günün açılışı. Stop: 2,5 x ATR(14). Hedef: 5 x ATR(14).
  En fazla 60 gün. Aynı mumda ikisi de görülürse stop sayılır.
- Komisyon her yönde %0,10, fiyat kayması her yönde %0,10, stop'ta ek %0,30.
- Portföy: işlem başına %1,5 risk, pozisyon başına en fazla özkaynağın %20'si,
  aynı anda en fazla 5 pozisyon. Kaldıraç yok.
- 2x sürüm: aynı işlemler, iki kat büyüklük, coinin gerçek funding maliyetiyle.

## Model

- Her ay, yalnız o tarihte sonucu belli olmuş adaylarla yeniden eğitilir.
- Seçim: olasılık, son 365 günün adaylarının puanlarında en iyi %20'ye girmeli ve
  eğitim verisinden hesaplanan başabaş olasılığın üstünde olmalı.

## Dönemler

- **Geliştirme:** 2021-01-01 - 2024-12-31. En fazla 6 varyant denenir:
  {lojistik, gradient boosting, ikisinin ortalaması} x {sadece fiyat, tüm veriler}.
  Seçim ölçütü: seçilen adayların ortalama R'si; en az 40 işlem şartıyla.
- **Final:** 2025-01-01 ve sonrası. Seçilen tek varyant, **bir kez** çalıştırılır.

## Geçme şartları (hepsi gerekli, final dönemde)

1. En az 30 seçilmiş aday.
2. Seçilenlerin ortalama R'si > 0 ve tüm adayların ortalamasından yüksek; bu fark
   aylık blok bootstrap'ta en az %90 olasılıkla pozitif.
3. Kaldıraçsız portföy getirisi pozitif.
4. Getiri / en büyük düşüş oranı, hem "tüm adayları al" portföyünden hem de
   projedeki Donchian botlarından (BTC, ETH, SOL ortalaması) daha iyi.

Biri bile sağlanmazsa model canlıya alınmaz. Final dönem görüldükten sonra
yapılan her değişiklik, yeni ve henüz yaşanmamış veriyle sınanmalıdır.

Bilinen sınır: 2025-2026'daki genel piyasa yönü bu protokol yazılırken biliniyordu.
