# Kendi kendine öğrenen BTC modeli: sonuç (24 Aralık 2026)

Plan ve şartlar sonuçtan önce `PROTOKOL.md`'ye yazıldı, sınavlar birer kez çalıştırıldı.

## Sınav: 2024 - 23 Aralık 2026, modelin görmediği yıllar

| | İşlem | Net ortalama (%90 aralık) | İşlem başına %1 riskle | En büyük düşüş | 2024 / 2025 / 2026 (R) |
|---|---|---|---|---|---|
| **Öğrenen model** | 111 | +0,23 R (-0,05 / +0,54) | +%27 | -%9 | +11 / +4 / +11 |
| Elle yazılmış kural | 109 | +0,22 R (-0,07 / +0,54) | +%24 | -%9 | +7 / +6 / +11 |
| Kural, kalabalık şartsız | 115 | +0,29 R (-0,06 / +0,74) | +%35 | -%9 | +16 / +6 / +11 |
| Çift fitilden dönüş, aynı çıkışla | 171 | -0,15 R (-0,28 / 0,00) | -%23 | -%25 | -18 / +10 / -16 |
| BTC al-tut | | | +%11 | -%67 | |

| Şart | Sonuç |
|---|---|
| 1. En az 60 işlem | tamam |
| 2. Ortalama ve alt sınır > 0 | **hayır**, kıl payı (alt sınır -0,05) |
| 3. Aynı trendde rastgele girişlerin %95'inden iyi | **hayır** (%72; "umut verici" sınırı %80'di) |
| 4. En az 2 yıl artıda | tamam (3/3) |

**Karar: geçemedi.** Üç yılın üçünde de artıda, ama kazancın çizgilerden geldiği gösterilemedi: aynı trendde
rastgele girip aynı çıkışı kullanmak da ortalama +0,13 R kazandırıyor. İşi yapan çoğunlukla trend ve çıkış.

### Projedeki mevcut BTC botuyla kıyas (bilgi)

Aynı fiyatlar, aynı dönem, işlem başına %1 risk, gün sonu değeriyle:

| | Getiri | En büyük düşüş | 2024 / 2025 / 2026 |
|---|---|---|---|
| Öğrenen model | +%27 | -%11 | +%11 / +%3 / +%10 |
| Mevcut bot (Donchian, yalnız long) | +%35 | -%11 | +%38 / -%2 / %0 |
| İkisi birlikte, risk yarı yarıya | +%31 | -%8 | |

Yeni model tek başına daha iyi değil. Short da açabildiği için mevcut botun kazanmadığı 2025-2026'da artıda; ikisi
birlikte düşüşü azaltıyor. Donchian'ın ayarları bu yılları da görerek seçilmişti, yani kıyas onun lehine.

## Ek sınav: Ağustos 2017 - 2019, hiç bakılmamış yıllar

Kural (kalabalık şartsız): 73 işlem, +1,19 R (+0,44 / +2,15), en büyük düşüş -%10, üç yılın üçü artıda;
rastgele girişlerin %75'inden iyi. Çift fitilden dönüş: -0,09 R.

İki görülmemiş dönem birlikte 188 işlem, ortalama +0,64 R (+0,26 / +1,08). Yıl yıl toplam R:
2017 +10, 2018 +28, 2019 +48, *2020 +47, 2021 -1, 2022 +5, 2023 +24*, 2024 +16, 2025 +6, 2026 +11
(eğik yıllar tasarımda kullanıldı). Kazanç yıllar içinde küçülüyor.

## 2020-2023'te bulunanlardan hangisi yeni yıllarda da tuttu?

Ortalama R, şart var / yok. Sınavdan sonra bakıldı, bilgi amaçlı.

| Bulgu | 2020-23 (tasarım) | 2017-19 | 2024-26 | |
|---|---|---|---|---|
| Kırılımı trend yönünde izle / trende karşı izle | +0,45 / -0,29 | +0,73 / -0,09 | +0,17 / -0,44 | **tuttu** |
| 30+ günlük çizgi / 4-30 günlük | +0,70 / +0,30 | +0,79 / +0,69 | +0,58 / -0,14 | **tuttu** |
| 4+ günlük çizgi / daha yeni | +0,45 / +0,08 | +0,73 / +0,55 | +0,17 / +0,05 | aynı yönde, zayıf |
| Trendde kırılımı izle / dönüşe oyna | +0,45 / +0,09 | +0,73 / -0,03 | +0,17 / +0,12 | 2024-26'da zayıfladı |
| Hacim yüksek / değil | +0,56 / +0,17 | +0,64 / +0,92 | +0,32 / -0,28 | karışık |
| Çift fitil / diğer eski çizgiler | +0,62 / +0,37 | +0,21 / +0,92 | +0,17 / +0,18 | tutmadı |
| Fonlama kalabalık / değil | -0,17 / +0,58 | veri yok | +0,62 / +0,14 (27 işlem) | tutmadı |
| Long / short | +0,79 / +0,09 | +1,03 / +0,48 | +0,12 / +0,23 | tutmadı |

## Sınavdaki işlemler nasıl görünüyor?

Ayda yaklaşık 3 işlem, ortanca süre 3,3 gün. %35'i kazanıyor (ortalama +2,2 R), %65'i kaybediyor (ortalama
-0,8 R); en uzun kayıp serisi 9. En iyi 3 işlem çıkınca ortalama +0,04 R'ye iniyor. Stop yaklaşık %2,6 uzakta,
yani %1 riskle pozisyon hesabın %38'i: kaldıraç gerekmiyor.

## Bundan sonrası

2017-2026'nın tamamı artık görülmüş veri. Yeni bir sürüm (ör. 30+ günlük çizgi ve hacim kartları) aynı yıllarda
daha iyi görünse bile kanıt sayılmaz; ölçü, bundan sonra yaşanacak işlemlerdir.

Altı videodan çıkan 11 fikir, sabit hedef ve başa baş da denendi; hiçbiri modeli iyileştirmedi (`FIKIRLER.md`).

Sahte parayla canlı deneme 24 Aralık 2026'da başladı; kuralları ve karar noktaları `DENEME.md`'de.

## Kontroller

- Gelecek gizlenince geçmiş kararlar değişmiyor (4 kesim noktası).
- Yazı tura ile üretilmiş fiyatlarda model -0,09 R, kural +0,01 R: kendiliğinden kazanç yok.
- Modelin 2020-2023 işlemlerinin hepsi ham mumlardan ve fonlama kayıtlarından yeniden hesaplandı.
- 2017-2019'da Binance'in kapalı olduğu 27.838 dakika düz mumla dolduruldu.

Tekrar: `python -m research.btc_ai.run dev`, `check`. `exam` ve `old` birer kez çalışır.
