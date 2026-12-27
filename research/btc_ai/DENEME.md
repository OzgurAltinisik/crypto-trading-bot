# Sahte parayla canlı deneme

24 Aralık 2026'da başladı. Model sınavını geçemedi (`SONUC.md`), bu yüzden burada kanıt arıyoruz: geçmişin hepsine
bakıldı, geriye yalnız bundan sonraki işlemler kaldı. Karar noktaları ilk işlemden önce yazıldı.

## Ne çalışıyor?

- Sınava giren kodun aynısı (`core.py`, `learner.py`); `cryptobot/ai_bot.py` onu her 4 saatlik kapanışta yeniden çalıştırır.
  Sınavdaki 111 işlem canlı bottan geçirildi, 111'i de aynı çıktı.
- 10.000 $ sanal bakiye, işlem başına %1 risk, kaldıraç yok. Gidiş dönüş %0,10 komisyon ve gerçek fonlama düşülür.
- Giriş fiyatı 4 saatlik kapanıştır, mesaj 1-2 dakika sonra gelir. Geçmişte bu gecikme işlem başına 0,02 R ederdi.
- Sabit hedef ve başa baş yok (`FIKIRLER.md`); çıkış, stop ya da günlük Heikin-Ashi mumunun dönmesi.
- Bilgisayar kapalıyken kaçan mumlar açılışta sırayla, o an bilinenlerle işlenir. Mesajda "Geç haber" yazar; sonuç
  7/24 açık olsaydı çıkacak sonuçla aynıdır.
- Model bu sürede yeni işlemlerden öğrenmeye devam eder. Kod ya da ayar değişirse yeni sürüm olur, sayaç sıfırlanır.
  25 Aralık 2026'da `core.py`'de yalnız adlar ve açıklamalar değişti: 2020'den beri 6.678 durum ve 285 karar önceki kodla birebir
  aynı, sayaç sürüyor.
  27 Aralık 2026'da `core.py` ve `ai_bot.py` dakikaları belleğe kopyalamadan, diskten okur oldu (küçük sunucu için). Aynı 6.678
  durum ve 285 karar bit bit karşılaştırıldı, fark yok; sayaç sürüyor.

## Ne beklemeli?

Ayda yaklaşık 3 işlem. Her 3 işlemin 2'si zararla kapanır; sınavda üst üste 9 kayıp oldu. Model sınavdaki kadar iyi olsa
bile 10 işlem sonra zararda olma ihtimali %39, 30 işlem sonra %28.

## Karar noktaları

| Ne zaman | Bakılacak | Karar |
|---|---|---|
| Her an | Toplam -15 R'nin altına inerse (yaklaşık -1.400 $) | Durdur. Sınavdaki gibi bir modelde 60 işlemde bunun olasılığı %6, kazandırmayan bir modelde %29 |
| 10 işlem (~3 ay) | Mesajlar zamanında mı, işlemler hesapla aynı mı? | Yalnız teknik kontrol; kâr ya da zarar henüz bir şey söylemez |
| 30 işlem (~10 ay) | Toplam R | -9,6 R'nin altı (sınavdaki gibi bir modelin en kötü %5'i) ise durdur, değilse devam |
| 60 işlem (~20 ay) | Sınavla birlikte %90 aralık ve aynı trendde rastgele girişler | Alt sınır 0'ın üstünde ve rastgelelerin %95'inden iyiyse kanıt; değilse kazandırdığı gösterilememiştir |

Gerçek para, 60 işlemlik şart sağlanmadan konu bile değil.
