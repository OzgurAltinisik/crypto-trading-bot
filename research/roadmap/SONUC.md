# Videolar ve yol haritası: sonuç (24 Aralık 2026)

Plan sonuçlardan önce `PLAN.md`'ye yazıldı.

## A. Videolardaki iddialar

| | Video | Yayınlandığı güne kadar | Yayınlandıktan sonra |
|---|---|---|---|
| A1 | Chandelier Exit, BTC 4 saatlik | x25,3 (videoda da ~24-25 kat; kural birebir üretildi) | **x0,88**. Komşu 20 ayar x0,51 - x1,04; 31 coinin %19'u kârda |
| A2 | EMA + ALMA + ADX, "%60 tek işlemde" | Listede ortalama +%196. Gösterge kapalı kaynak; altı yorumumun hiçbiri buna yaklaşmadı (+%10 - +%55) | Yoruma göre -%51 ile +%24 arası: doğrulanamadı |
| A3 | Open interest listesi, 13 video | Hepsi seçilmiş örnek, toplu test sonucu yok | aşağıda |
| A4 | FOMC ve CPI yayını, 2 saat | Kural ve test yok; elle, 5x kaldıraçlı işlemler | Yayında bahsedilen üç long bugün: ALGO +%10,7, ENA +%33,4, BTC +%0,8 (yolda en kötü -%8,9 / -%2,1 / -%10,2). Üç işlem bir şey kanıtlamaz |

A2'nin tablosu yüzlerce coin ve zaman dilimini kâra göre sıralıyor, video en üsttekini anlatıyor. Çok denemenin en iyisi her zaman güzel görünür.

**A3, BTC, Eylül 2020 - bugün** (4 saatlik mum, Binance açık pozisyonu; eşikler benim, videolar sayı vermiyor):

| Kalıp | Kaç kez | 3 gün sonra ortalama (normalde) | Haklı çıkma |
|---|---|---|---|
| Stop avı: dip kırılırken açık pozisyon çöküyor, long | 41 | -%1,1 (+%0,3) | %39 |
| Aynısı, yükselen trendde | 19 | +%0,3 (+%0,3) | %47 |
| Tersi: tepe kırılırken, short | 33 | -%1,2 (-%0,3) | %36 |
| Tepede tuzak, short | 32 | -%0,8 (-%0,3) | %44 |
| Dipte tuzak, long | 17 | -%1,8 (+%0,3) | %35 |
| Dar aralık, birikmiş açık pozisyon, kırılım | 89 | +%0,7 (+%0,3) | %49 |

Hiçbiri şanstan ayrılmıyor (t en çok 1,3). "Açık pozisyon sıçradı, büyük hareket geliyor" da tutmadı: sonraki 4 günün genişliği %8,4, diğer sakin
zamanlarda %8,1.

## B. Daha çok piyasa

Toplam risk aynı (hesabın %1,5'i), yıllık getiri / en büyük düşüş:

| | 2019-2023 | 2024-2026 |
|---|---|---|
| BTC + ETH + SOL (canlı) | +%52 / -%15 | +%10 / -%17 |
| O günkü hacme göre ilk 3 coin | +%33 / -%15 | +%12 / -%17 |
| İlk 5 | +%25 / -%19 | +%9 / -%19 |
| İlk 10 | +%23 / -%18 | +%13 / -%14 |
| İlk 20 | +%16 / -%17 | +%7 / -%17 |
| Kripto dışı 16 piyasa (ETF, 55/20 kuralı, %0,25 risk) | +%3 / -%17 | -%1 / -%18 |
| Yarı kripto, yarı diğerleri | +%26 / -%8 | +%5 / -%11 |

- Daha çok coin işe yaramıyor: aynı anda düşüp çıkıyorlar.
- Kripto dışı piyasalar bağımsız (ilişki 0,12), ama bu kural orada kazandırmamış; eklemek getiri/düşüş oranını iki dönemde de düşürüyor.
- BTC + ETH + SOL sonradan seçildi. O gün bilinen hacimle seçilseydi 2019-2023 getirisi %52 değil %33 olurdu.

## Projenin gerçek durumu

- Canlıdaki beş bot birlikte, geçmiş testte: 2024 +%41, 2025 +%4, 2026 +%1; en büyük düşüş -%12. Kazancın neredeyse hepsi tek yıldan.
- Bugüne kadar 40'tan fazla fikir, yüzlerce ayarla denendi. Görülmemiş yıllarda da tutan üç şey var: trende karşı oynamamak, 30 günden eski çizgiler,
  EMA botunda stoptan sonra beklemek (etkisi çok küçük).
- Fiyat, hacim ve açık pozisyondan bir AI'ın iyi işlemi kötüden ayırma isabeti %48-53.

## Yol haritası

1. Yeni indikatör ve filtre aramayı bırak; canlı denemenin koduna dokunma (`../btc_ai/DENEME.md`).
2. Botu 7/24 açık bir yerde çalıştır; haftalık karne: beklenen ile gerçekleşen yan yana.
3. Projenin güçlü yanını ürüne çevir: iddiaları sınayan düzenek. "Bu strateji yayınlandıktan sonra ne yaptı?" sayfası.
4. Gerçek para, `DENEME.md`'deki 60 işlemlik şarttan önce konu değil.

Tekrar: `python -m research.roadmap.videos chandelier | oi | live`, `python -m research.roadmap.best_of_list`, `python -m research.roadmap.breadth`.

## C. Yalnız son 3 yıla bakmak (24 Aralık 2026)

**Öne alınmıyor: üç testin üçünde de işe yaramadı.** Şart ve ölçüler sonuçtan önce `PLAN.md`'ye yazıldı.

| | Yalnız son 3 yıl | Bütün geçmiş |
|---|---|---|
| C1, 41 coinde seçilen Donchian ayarının sonraki yılı (2021 - 2026) | işlem başına +0,26 R | +0,25 R (fark t 0,0; 186 seçimin %72'si zaten aynı ayar) |
| C2, AI'ın 2021 - 2026 sonucu | +53 R, 203 işlem | **+66 R**, 317 işlem (t -0,7). 2 yıllık hafıza +23 R (t -1,8), 5 yıllık +58 R |
| C3, bugüne kadarki 67 deneme yalnız 2024 - 2026'da | hiçbiri t 1,5'i geçmiyor, en iyisi 1,1 | yalnız 2020 - 2023'te geçen ikisi de sonradan tutmadı |

- **Neden:** AI'ın ana işleminden 3 yılda 115 tane var. Bu kadar az işlemde, işlem başına 0,4 R'den küçük bir fark şanstan ayrılmıyor.
- **Sorunun haklı yanı:** kazanç yıllar içinde küçülüyor. Aynı işlemin ortalaması 2017 - 2019'da +1,19 R, 2020 - 2023'te +0,59 R, 2024 - 2026'da
  +0,29 R. Bu yüzden **beklenti yalnız son 3 yıldan** söylenir; eski yıllar fikrin şans olup olmadığını gösterir. 2024 - 2026 zaten her fikrin son
  sınavı: orada tutmayan eklenmiyor.

Tekrar: `python -m research.roadmap.recent settings | memory | ideas`.
