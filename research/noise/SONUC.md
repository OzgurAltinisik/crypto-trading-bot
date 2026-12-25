# Gürültü filtresi: sonuç (24 Aralık 2026)

**Filtre koymuyoruz.** Donchian botlarında denenen hiçbir kural ve AI, önceden yazılan şartı (`PROTOKOL.md`) geçemedi. EMA botunda
bir kural geçti ama etkisi yok denecek kadar az. R = stopta kaybedilen para.

## Neden zor?

BTC + ETH + SOL Donchian botları, 2018'den bugüne (SOL 2020'den) 256 işlem, toplam +554 R:

| | İşlem | Toplam |
|---|---|---|
| Gürültü: 3 gün içinde zararla kapananlar | %39 | -104 R |
| En iyi %10 | 25 | **+592 R** |
| Geri kalan herkes | 231 | -38 R |

Kârın tamamı en iyi %10'dan geliyor ve onlar giriş anında gürültüyle aynı görünüyor. Bir filtre birkaçını kaçırırsa, bütün gürültüyü
temizlemekle kazandığından fazlasını kaybeder.

## Donchian: denenenler

Tasarım 2023 sonuna kadar (BTC + ETH + SOL: +487 R, en büyük düşüş -22 R), t 41 coindeki işlemlerden. 2024 sonrası **karardan sonra,
bilgi için** bakıldı (şimdiki: +90 R, düşüş -26 R).

| Fikir | 41 coinde fark (t) | Tasarım: toplam / düşüş | En iyi 10'dan kaçan | 2024 sonrası: toplam / düşüş |
|---|---|---|---|---|
| Günlük trend de yukarı (EMA50) | -0,1 | +468 / -21 | 4 | +82 / -19 |
| Günlük trend de yukarı (EMA200) | -0,4 | +289 / -14 | 6 | +74 / -11 |
| ADX > 20 | 1,1 | +482 / -18 | 1 | +64 / -24 |
| ADX > 25 | 1,4 | +386 / -20 | 3 | +50 / -23 |
| ATR sıkışmasında girme (en alt %30) | 0,0 | +307 / -19 | 7 | +71 / -11 |
| Stoptan sonra 24 mum bekle | -1,2 | +386 / -29 | 3 | +86 / -30 |
| Çizgiyi 0,5 ATR geçsin | -0,7 | +490 / -12 | | +86 / -18 |
| Hacim ortalamanın 1,5 katı | 1,9 | +481 / -17 | 1 | +77 / -25 |
| 1R'de başa baş | -2,5 | +439 / -15 | | +99 / -16 |

Son sütunlarda "0,5 ATR" ve "başa baş" kendi 3 coinimizde düşüşü küçültüyor gibi; 41 coinde bir üstünlükleri yok (başa baş belirgin
kötü), "0,5 ATR"nin komşusu 1,0 ise kârın yarısını götürüyor. Şans olması daha olası.

## Yardımcı AI (kural bulur, model "gir / geç" der)

41 coinin 6.521 sinyaliyle eğitildi; kazananı kaybedenden ayırma isabeti (0,50 = yazı tura):

| | 2020-2023 | 2024-2026 | En kötü %33 elenince, 2020-2023 (şimdiki +432 R) |
|---|---|---|---|
| Lojistik regresyon | 0,49 | 0,50 | +299 R |
| Karar ağaçları, kazanma olasılığı | 0,53 | 0,48 | +341 R |
| Karar ağaçları, sonucun büyüklüğü | 0,53 | 0,48 | +356 R |

- Hiçbir şey öğrenmemiş (karışık sonuçlarla eğitilmiş) model de 0,46 - 0,53 arasında geziyor.
- Düzenek kör değil: girdilere bilerek zayıf bir ipucu konunca isabet 0,75 - 0,79'a çıkıyor ve filtre şartı geçiyor (t 6,3).
- EMA 50/200 için 41 coinde bile yalnız 694 sinyal var, bir AI eğitmeye yetmiyor (0,41 - 0,57; şans da yaklaşık bu kadar oynatıyor).

**Ne kadar iyi olması gerekirdi?** En kötü üçte biri eleyen hayali yardımcılar, BTC + ETH + SOL, bütün yıllar (şimdiki +554 R):

| İsabet | %50 | %53 | %60 | %70 | %80 | %90 |
|---|---|---|---|---|---|---|
| Ortalama toplam | +493 | +504 | +529 | +557 | +581 | +597 |

Yani %70'in altında zarar, %80'de ancak %5 kazanç.

## EMA 50/200: geçen tek kural

Stoptan sonra 24 mum (4 gün) beklemek: 41 coinde t 2,0, 2024 sonrasında 3,0. Ama canlı BTC botunda 8 yılda tek bir işlemi (28 Temmuz
2022, -1 R) atlatırdı.

## Kendi fikrim: elemek yerine yaymak

Beş kanal uzunluğu yan yana, riskin beşte biriyle. 41 coinde düşüşü %15 - %20 azalttı, BTC + ETH + SOL'de azaltmadı (-22 / -22 R) ve
2024 sonrasında kâr %13 düştü. O da kendi şartını geçemedi.

## Haber günleri: CPI ve FOMC

**Kural eklenmedi.** 2018'den bugüne 107 CPI ve 71 planlı FOMC açıklaması (resmi takvimler; açıklama dakikasında BTC hacmi normalin 15 ve
8 katı, yani tarihler doğru). Donchian, bütün yıllar, ortalama R:

| Ne zaman açılmış? | BTC + ETH + SOL (hepsinin ortalaması +2,16) | 41 coin: pencerede / dışında | Sahte takvimlerin kaçından kötü |
|---|---|---|---|
| CPI'dan önceki 24 saat | 8 işlem, -0,01 | -0,01 / +0,35 (98 işlem) | %69 |
| CPI'dan sonraki ilk 4 saatlik kapanış | 5 işlem, -1,03 | **-0,73 / +0,35** (42 işlem, 17 ayrı gün) | **%98** |
| FOMC'den önceki 24 saat | 5 işlem, +2,16 | +1,11 / +0,32 (71 işlem) | %10 |
| FOMC'den sonraki ilk 4 saatlik kapanış | hiç | +2,61 / +0,34 (7 işlem) | %21 |

O saatlerde işlem açmazsak BTC + ETH + SOL'de (şimdiki +554 R, en büyük düşüş -26 R, hiçbirinde değişmiyor):

| Kapatılan pencere | Toplam | 25 büyük işlemden kesilen |
|---|---|---|
| CPI ve FOMC günü | +555 | 1 (ETH, 5 Kasım 2020, +8 R) |
| İkisinden önceki 24 saat | +545 | 1 (aynı işlem) |
| İkisinden sonraki ilk 4 saat | +557 | 0 |

- Tek tutarlı bulgu CPI'dan hemen sonraki kapanış: hem 2023 sonuna kadar (-0,66 R) hem sonrasında (-1,02 R) kötü. Tasarımda t -1,9 ile
  sınırı (2) kıl payı geçemedi; geçseydi de kazancı 8 yılda +3 R.
- Öğrenen BTC modelinde haberden önceki 24 saat kötü değil, iyi (CPI +1,51 R, FOMC +1,53 R; dışında +0,22 R; toplam 15 işlem).

## İşe yarayan: botları birlikte çalıştırmak

2024'ten beri, canlı risk ayarlarıyla: tek tek botların en büyük düşüşü -%11 ile -%30 arasında, beşi eşit parayla birlikte **+%48 getiri,
-%12 düşüş**. Getiri/düşüş oranı 4,0; en iyi tek botta 3,7. Canlıdaki düzen zaten bu.

Tekrar: `python -m research.noise.data`, sonra `python -m research.noise.run size | rules | ai | check | info | worth | spread` ve
`python -m research.noise.news calendar | windows | big | later`.
