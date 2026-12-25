# Sonuç: model geçemedi, canlıya alınmadı

Final test 22 Aralık 2026'da `PROTOKOL.md` kurallarıyla bir kez çalıştırıldı
(`results/final.json`). Kilitlenen model: `boost_all`.

## Final dönem (2025-01-01 - 2026-12-21, modelin görmediği veri)

| Şart | Sonuç | |
|---|---|---|
| En az 30 seçilmiş aday | 222 | geçti |
| Ortalama R > 0 ve tüm adaylardan güvenilir biçimde iyi | -0,16 R (tüm adaylar -0,21 R), %63 olasılık | kaldı |
| Kaldıraçsız getiri pozitif | %-22,6 | kaldı |
| Getiri/düşüş oranı iki kıyastan da iyi | -0,46 (tüm adaylar -0,41, Donchian 0,24) | kaldı |

| Portföy | Getiri | En büyük düşüş |
|---|---|---|
| AI, kaldıraçsız | %-22,6 | %-26,3 |
| AI, 2x | %-43,8 | %-47,4 |
| Model olmadan tüm adaylar | %-28,0 | %-37,3 |
| Projedeki Donchian botları (BTC, ETH, SOL) | %+6,5 | %-13,6 |
| BTC al-tut | %-51,9 | %-65,4 |

AUC (iyi ve kötü adayı ayırma gücü; 0,50 = yazı tura): geliştirmede 0,51, finalde 0,47.

## Geliştirme dönemi (2021-2024)

Altı varyantın AUC değeri 0,48-0,51 (`results/dev.csv`). Seçilenlerin ortalaması
iyi görünüyordu (0,31 R), ama kazanç birkaç haftaya yığılmıştı: en fazla 5
pozisyonlu portföy %-5,7 getirdi, rastgele aday seçmek (60 denemenin medyanı) %+64.

## Kontroller

- Özellikler geçmiş kesilerek yeniden hesaplandı: gelecekten bilgi sızmıyor.
- Sonuçlar rastgele karıştırıldığında AUC 0,49: test düzeneği sahte başarı üretmiyor.
- Geliştirmedeki 176 portföy işlemi ham mumlarla uyuşuyor.

## Okurken dikkat

- Donchian kıyası avantajlı: parametreleri 2019-2026 verisinin tamamına bakılarak
  seçilmişti. +%6,5 gerçek bir "görülmemiş veri" sonucu değildir.
- Bu sonuç "AI kriptoda işe yaramaz" demek değil; bu verilerle, bu aday ve
  çıkış kurallarıyla işe yaramadı demek.
- 2025-2026 dönemi artık kullanıldı. Yeni bir model, bundan sonra oluşacak veriyle
  sınanmalıdır.

## Yeniden çalıştırma

    pip install -r requirements-dev.txt -r research/ai_long/requirements.txt
    python -m research.ai_long.data
    python -m research.ai_long.run dev
