# Fikir defteri

Videolardan çıkan fikirler. Video bir fikrin kaynağıdır, kanıtı değildir; kararı veri verir. Fikirler, ölçümler ve
kabul şartı sonuçlar görülmeden yazıldı (24 Aralık 2026).

## Sonuç

**11 fikrin hiçbiri şartı geçemedi. Modele yeni bilgi eklenmedi.** R = stopta kaybedilen para; "şimdiki" = günlük
Heikin-Ashi dönünce çıkan, kırılımda hemen giren model (2020-2023'te 129 işlem, +76 R).

| | 2020-2023'te ne oldu | Karar |
|---|---|---|
| X1 iz süren stop (ATR) | Videodaki 2,5 ATR: şimdikinden 9 R kötü. 3 - 6 ATR: 4 - 20 R iyi ama t en çok 1,1; en iyi 2 ay çıkınca fark kalmıyor | elendi |
| X2 iz süren stop (%) | %10: 6 R kötü. %3 - %8: 23 - 32 R kötü. %12 - %20: 8 - 16 R iyi, t en çok 0,5 | elendi |
| X3 yarısını 2R'de al | 33 R kötü, t -2,0 | elendi, zararlı |
| E1 geri dönüşü bekle | +6 R. 421 kırılımın 350'si zaten önce içeri kapanıyor, büyük işlemler kaçıyor. Daha uzun beklemek de içeri kapanınca vazgeçmemek de şimdikinden kötü | elendi |
| O1 stop avı | Dönüş +0,28 / +0,06 R (t 1,2); devam işleminde fark yok | elendi |
| O2 açık pozisyon birikmiş | +0,80 / +0,11 R (t 2,0) ve denenen 15 ayarın 15'inde iyi. **2024-2026'da +0,15 / +0,19 R: tutmadı** | elendi |
| O3 tuzak | +0,22 / +0,33 R (t -0,4) | elendi |
| C1 alım önceden birikmiş | +0,54 / +0,17 R (t 0,8) | elendi |
| C2 alım kırılımda sıçramış | iddianın tersi (+0,56 / +0,33 R) | elendi |
| C3 yeni tepe, net satış | fark yok | elendi |
| C4 açık pozisyon + alım | +0,37 / +0,19 R (t 0,6); kapatma hâli fark yok | elendi |
| Hepsi birden öğrenene verildi | +31 R; aynı yöntem bu bilgiler olmadan +30 R, şimdiki rapor kartları +41 R (2021-2023) | eklenmedi |

"a / b R" = şart varken / yokken işlem başına ortalama. İşlemler üst üste bindiği için t, işlem işlem değil ay ay
hesaplandı (bu düzeltme, komşu ayarlar ve "hepsi birden" denemesi ilk sonuçlardan sonra eklendi). Yalnız O2 tasarım
yıllarını geçti, bu yüzden yalnız ona sonraki yıllarda bakıldı.

### Telegram mesajı için: sabit hedef ve başa baş

Daha önce yalnız 2020-2023'e bakıp "5R hedef + 2R'de başa baş" sürümünü önermiştim. Daha geniş bakınca bu yanlış
çıktı. Toplam R:

| | Şimdiki çıkış | + 1R'de başa baş | + 2R'de başa baş | 5R hedef + 2R'de başa baş |
|---|---|---|---|---|
| Öğrenen model 2021-2023 | **+41** | +30 | +26 | +25 |
| Öğrenen model 2024-2026 | **+26** | +25 | +22 | +21 |
| Kural 2017-2019 | +87 | **+89** | +85 | +51 |
| Kural 2020-2023 | **+76** | +63 | +70 | +61 |
| Kural 2024-2026 | +33 | **+34** | +33 | +13 |

Öğrenen model satırlarında model öğrenmesini de o çıkışla yapıyor. En büyük düşüş hiçbirinde belirgin iyileşmiyor.
Sabit hedef kârın yaklaşık üçte birini götürüyor. Başa baş çoğu işlemi değiştirmiyor, ama arada bir büyük kazancı
girişte kapatıyor (ör. 16 Ekim 2023 long: +13,9 R yerine 0).

**Karar: çıkış sınavdaki gibi kalsın.** Başa baş istenirse eklenebilir; kazandırmaz, bedeli yukarıdaki kadardır.

### Bu sonucun sınırı

- V5 ve V6 sayı vermiyor ("sert düşüş", "yavaş birikme"). Eşikleri (son 180 günün en üst/alt %20'si) ben seçtim;
  elenen, videonun fikrinin bu tanımıdır.
- V6'nın emir defteri duvarları denenmedi: geçmiş verisi elimizde yok. Açık pozisyon yalnız Binance'in, V5 bütün
  borsaların toplamını kullanıyor.
- V4 günlük mumla anlatıyor, burada modelin 4 saatlik mumuna uyarlandı.

İkinci video grubu (Chandelier Exit, EMA + ALMA + ADX, 13 videoluk open interest listesi, FOMC/CPI yayını) ve projenin genel
değerlendirmesi: `../roadmap/SONUC.md`.

### Eksik kalan konular

1. **Haber ve seans saatleri** (CPI, FOMC, Londra/New York): hiç video yok, model bunları hiç bilmiyor.
2. **Trend ne zaman biter:** hiç video yok.
3. **Açık pozisyon ve CVD:** kavram tamam, sayı ve test sonucu veren kaynak yok.

Tekrar: `python -m research.btc_ai.flow` (veri), sonra `python -m research.btc_ai.ideas filters`, `neighbours`,
`taught`, `exits`, `retest`, `messages`, `relearn`.

## Kaynaklar

| | Video | Ne veriyor |
|---|---|---|
| V1 | [Elden çıkarma etkisi nedir?](https://www.youtube.com/shorts/1Wr2hzyoMko) (DMR Kripto, 2:04) | Kâr alma planı; test sonucu yok, sonunda eğitim tanıtımı |
| V2 | [2R vs. 3R vs. a Trailing Stop](https://www.youtube.com/watch?v=MtHysVYKS9A) (Candle Replay Lab, 4:30) | 9 kural, 10 coin, 3 yıl, 4 saatlik; fonlama hariç |
| V3 | [38 Trailing Stops on Real Bitcoin Trades](https://www.youtube.com/watch?v=hyZiqlgxVNQ) (Algo Trader Zero, 5:18) | BTC günlük, 2018-2026, komisyon dahil |
| V4 | [Do Breakouts Work? 57% Were Fakeouts](https://www.youtube.com/watch?v=J3vnXXbfcQU) (Bullion & Bits, 7:56) | 5 piyasa, 545 kırılım; kuralları toplam -21R |
| V5 | [Open Interest Trading Strategy](https://www.youtube.com/watch?v=-LKjHx0bh70) (BikoTrading, 15:34) | Seçilmiş örnekler; test sonucu yok, Telegram ve rehber tanıtımı |
| V6 | [CVD Is Lying to You](https://www.youtube.com/watch?v=zyESydYaySE) (Skydweller.trades, 9:28) | Kavramlar net; grafiklerin çoğu temsili, test sonucu yok |

## Fikirler ve ölçümleri

Ölçüm yeri: modelin ana işlemi, yani 4+ günlük eski bir fitil aşılınca **trend yönünde devam** (O1'de ayrıca trend
yönünde dönüş). Aksi yazmıyorsa stop 2 ATR, çıkış günlük Heikin-Ashi dönünce. "Yüksek/düşük" = son 180 günün en üst/en
alt %20'si; yalnız geçmişe bakılır.

| | Kaynak | Fikir | Ölçüm |
|---|---|---|---|
| X1 | V2 0:44 | Sabit hedef yerine stop, her kapanışın 2,5 ATR gerisinden gelsin | 1,5 - 6 ATR arası bütün komşularla |
| X2 | V3 3:21 | Stop, görülen en iyi fiyatın %10 gerisinden gelsin | %3 - %20 arası bütün komşularla |
| X3 | V1 1:08 | 2R'de yarısını al, kalanın stopunu girişe çek, taşı | kalan, günlük Heikin-Ashi dönene kadar |
| E1 | V4 1:55 | Kırılımda değil, çizgiye geri dönüp ötesinde kapanınca gir; önce içeri kapanırsa girme | 10 mum içinde, çizgiye 0,25 ATR yakınlık |
| O1 | V5 0:25 | Çizgi aşılırken açık pozisyon sert düşerse stop avıdır, fiyat döner | o 4 saatte açık pozisyon değişimi düşük; dönüş iyi, devam kötü olmalı |
| O2 | V5 3:46 | Kırılımdan önce açık pozisyon yavaşça birikmişse kırılım gerçektir | önceki 3 günde değişim yüksek |
| O3 | V5 9:55 | Açık pozisyon hızla artıyor ama fiyat ilerlemiyorsa tuzaktır | o 4 saatte değişim yüksek ve mum çizginin gerisinde kapandı |
| C1 | V6 6:42 | Gerçek talepte alıcı baskısı kırılımdan **önce** birikir | önceki 1 günün net alımı işlem yönünde |
| C2 | V6 6:30 | Baskı yalnız kırılım anında sıçrıyorsa stop patlamasıdır | kırılım mumunun net alımı, işlem yönünde yüksek |
| C3 | V6 4:10 | Fiyat yeni tepede ama net alım eski tepeden beri eksideyse yorgunluktur | eski fitilden bugüne toplam net alım işlem yönüne ters |
| C4 | V6 7:21 | Açık pozisyon ve net alım birlikte artıyorsa gerçek; açık pozisyon düşerken artıyorsa pozisyon kapatmadır | son 24 saat |

**Kabul şartı:** 2020-2023'te beklenen yönde ve t en az 1,5; sonra 2024-2026'da (varsa 2017-2019'da da) aynı yönde.
11 fikirden birinin şansla geçmesi beklenir. Kabul edilen, kâğıt üstünde canlı denemeye girecek sürüme eklenir.

## Üçüncü video grubu (24 Aralık 2026)

Fikirler, ölçümler ve şart sonuçlar görülmeden yazıldı.

| | Video | Ne veriyor |
|---|---|---|
| V7 | [Kırılımda Alınca Neden Önce Zarar Edersin?](https://www.youtube.com/watch?v=PyRqpO2xws4) (Candle Flix, 1:36, 14 Ekim 2026) | Elle çizilmiş örnek; test yok |
| V8 | [Kârını Kaybetmekten Korkup Erken mi Çıkıyorsun?](https://www.youtube.com/watch?v=_RzKGxLSWV0) (Candle Flix, 1:31, 16 Ekim 2026) | Geçmişten iki seçilmiş işlem; test yok |
| V9 | [I Tested the 'Implied Volatility Suite'](https://www.youtube.com/watch?v=T4iO51AKyfg) (EdgeAndNoise, 7:58, 21 Ekim 2026) | Tam kural, masraflar dahil, görülmemiş 40 coinde 486 işlem; "kanıtlanmadı" diyor. Adına rağmen opsiyon verisi kullanmıyor |
| V10 | [Bitcoin: Stablecoin Supply Ratio Oscillator](https://www.youtube.com/watch?v=Sk_EG_15uns) (Benjamin Cowen, 4:46, 4 Ocak 2025) | Göstergenin tanımı ekranda; test yok, üyelik tanıtımı |

| | Kaynak | Fikir | Ölçüm |
|---|---|---|---|
| K1 | V7 0:00 | Kırılımda alan hep önce zarar görür | +1R'den önce en az 0,25R zarara düşen işlem oranı; aynı trendde rastgele girişlerle kıyas |
| E2 | V7 0:42 | Kırılımda girme, son bacağın yarısına (0,5; gri bölge ~0,7) dönüşü bekle | bacak = son 12 mumun en uç noktasından kırılımdan sonraki yeni uca; 30 mum bekle. Komşular: 6 ve 24 mum, 10 ve 60 mum bekleme |
| X4 | V8 0:22 | Hedef koyma, piyasa yapısı değişince çık | 4 saatlik kapanış son onaylı tepenin/dibin ötesinde; tepe/dip = iki yanında 3, 5 ya da 10 mum daha içeride |
| F1 | V9 1:25 | Fiyat yıllık zirveye yakınken gelen kırılım iyidir | Kuralın kendisi 41 coinde ve BTC'de yıl yıl; modelin işlemlerinde "yıllık uca yakın" (sıra ≤ 20) var / yok |
| D1 | V9'un adı | Aynı fikir gerçek opsiyon verisiyle: beklenen oynaklık (Deribit DVOL) düşükken gelen kırılım iyidir | son 180 günün en alt %20'si, var / yok |
| S1 | V10 2:20 | Gösterge -2'nin altındayken alım iyidir, yüksekken yükseliş zordur | -2 altından sonraki 30, 60, 90 gün; modelin long işlemlerinde +2 üstü kötü mü |
| S2 | V10'un mantığı | Kriptoya yeni para giriyorsa long iyidir | stablecoin arzının 30 günlük büyümesi son 180 günün üst yarısında, işlem yönünde |

Kabul şartı ilk gruptaki gibi: 2020-2023'te beklenen yönde ve t en az 1,5; sonra 2024-2026'da da aynı yönde.

### Sonuç: 7 fikrin hiçbiri şartı geçemedi, modele bir şey eklenmedi

| | 2020-2023 | 2024-2026 | Karar |
|---|---|---|---|
| K1 önce zarar | işlemlerin %74'ü +1R'den önce 0,25R zarara düştü; rastgele girişte %78 | %78 / %78 | doğru ama kırılıma özgü değil |
| E2 yarıya dönüşü bekle | +76 R yerine **+18 R** | +33 R yerine **-21 R** | elendi; 18 komşu ayarın 18'i iki dönemde de daha kötü |
| X4 yapı bozulunca çık (3 / 5 / 10) | +1 / +22 / +24 R fark, t 0,1 / 1,1 / 0,8 | -7 / +8 / +28 R, t en çok 1,1 | elendi, en umut vereni |
| F1 yıllık uca yakın | +0,49 / +0,33 R (t 0,4) | -0,07 / +0,38 R (ters) | elendi |
| D1 opsiyon oynaklığı düşük | -0,24 / +0,37 R (t -1,8, ters) | +0,19 / +0,17 R | elendi |
| S1 gösterge +2 üstünde, long kötü | -0,06 / +1,03 R (t -2,0) | +0,04 / +0,13 R (t -0,1) | elendi: etkisi kaldı denemez, 2018-2019'da ters (+1,70 / +0,62 R) |
| S2 yeni stablecoin | ters (t -1,4) | fark yok (t 0,5) | elendi |

- **E2 neden kötü:** kırılımların %28-30'u yarıya hiç dönmüyor ve kazancı onlar getiriyor (hemen girilse ortalama +2,4 / +2,2 R). Dönenler
  hemen girilse de ortalama zararda (-0,2 / -0,6 R).
- **X4:** 2017-2019'da fark yok (-2 / -3 / -5 R). Bütün yıllar birlikte +28 R (5) ve +46 R (10), t 1,0 - 1,1; en iyi 2-4 ay çıkınca fark
  kalmıyor, kötü geçen ay iyi geçenden çok. Önceki X1 ve X2 gibi: yavaş çıkış birkaç büyük harekette daha çok bırakıyor, kanıt yok.
- **F1, kuralın kendisi:** videonun sonucu bizim 41 coinde de çıktı: 749 işlem, işlem başına +%5,9 (%95 aralık 1,7 - 10,3; videoda +%4,5),
  "yıllık zirveye yakın" şartı olmadan +%1,9. En iyi 5 ay çıkınca +%1,2. **BTC'de yok:** 48 işlem, +%2,6 (-1,1 - 6,5); 2021'den beri 32 işlemin
  toplamı -%10. Yayından sonra 41 coinde yalnız 4 işlem kapandı. Canlı Donchian botlarının önüne filtre olarak zararlı: 2023 sonuna kadar
  +387 yerine +204 R, sonrasında +90 yerine +25 R; en iyi 10 işlemin 6 ve 10'unu atıyor.
- **S1, göstergenin kendisi:** videodaki değerlerle örtüşüyor (ör. 15 Kasım 2024 3,32 / 3,34). Aynı hesap yalnız fiyatla yapılınca %84 aynı
  çizgi çıkıyor, yani çoğu fiyatın kendisi. -2 altı videodan önce 9 kez: 90 gün sonra ortalama +%30 (herhangi bir gün +%17), 9'un 6'sı yukarı.
  Videodan sonra 3 kez; 30 günü dolan ikisinde de fiyat düştü (ortalama -%10).

Sonuçlar görüldükten sonra eklenenler: 2017-2019 ve 2018-2019 satırları, 2 ve 20 mumluk komşular, Donchian denemesi. Stablecoin verisi bir kez
düzeltildi: ilk kaynak 2020'ye kadar Tether'in çoğunu içermiyordu ve videodaki değerlerle tutmuyordu; düzeltmeden önce 2018-2019 S1'i
yanlışlıkla doğruluyordu.

Tekrar: `python -m research.btc_ai.ideas3 data`, sonra `underwater`, `halfway`, `structure`, `vixfix`, `bots`, `outside`.
