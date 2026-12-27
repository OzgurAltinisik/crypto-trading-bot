# Botu Oracle'ın ücretsiz sunucusunda çalıştırma

Botlar, Telegram bildirimleri ve siteye giden veriler Oracle'ın ücretsiz makinesinde 7/24 çalışır; site Vercel'de durur. Aylık maliyet: 0.

**Bilmen gerekenler**

- Kayıtta gerçek bir kart gerekir (sanal ve ön ödemeli kart olmaz). Hesap ücretsiz kaldığı sürece para çekilmez; küçük bir doğrulama tutarı görünüp geri döner.
- Kayıt bazen reddedilir, makine oluştururken "Out of capacity" (yer yok) denebilir. İkisi de Oracle'dan kaynaklanır.
- Oracle, 7 gün boyunca boş duran ücretsiz makineyi geri alabilir: işlemci, ağ ve (yalnız Ampere'de) bellek kullanımı %20'nin altında kalırsa. Bot çok az harcadığı için bu olabilir; haber gelirse makineyi yeniden kurmak gerekir. Günlük yedeğin bir kopyasını bilgisayarında tut.
- "Upgrade" düğmesine basma: ücretli hesaba geçirir.

## 1. Hesap aç

1. [signup.oraclecloud.com](https://signup.oraclecloud.com) adresine gir; ülke, ad ve e-posta yaz, **Verify my email** de.
2. 30 dakika içinde gelen maildeki bağlantıya bas, şifre belirle.
3. **Cloud Account Name**: istediğin bir ad (örn. `kriptosinyal`).
4. **Home Region**: `Germany Central (Frankfurt)`. **Sonradan değişmez.** ABD bölgelerini seçme, Binance oradan cevap vermiyor.
5. Adres ve telefonu yaz.
6. **Add payment verification method** → **Credit Card** → kart bilgileri → **Finish**.
7. Şartları onayla → **Start my free trial**. Hesabın hazır olması birkaç dakika sürebilir.

## 2. Anahtar oluştur

Makineye şifreyle değil anahtarla girilir. PowerShell'de:

```powershell
ssh-keygen -t ed25519 -f $HOME\.ssh\oracle_kripto -N '""'
Get-Content $HOME\.ssh\oracle_kripto.pub | Set-Clipboard
```

İkinci satır anahtarın **herkese açık** yarısını kopyalar. Diğer dosyayı (`oracle_kripto`) kimseye verme.

## 3. Makineyi oluştur

Sol üstteki menü → **Compute** → **Instances** → **Create instance**:

| Bölüm | Ne seçilecek |
|---|---|
| Name | `kripto-bot` |
| Image | **Change image** → Ubuntu → `Canonical Ubuntu 24.04` |
| Shape | **Change shape** → Virtual machine → **Ampere** → `VM.Standard.A1.Flex` ("Always Free-eligible" yazmalı) → OCPU **1**, bellek **2 GB** |
| Networking | Yeni VCN ve yeni **public** subnet; **Automatically assign public IPv4 address** açık |
| Add SSH keys | **Paste public keys** → az önce kopyaladığın satırı yapıştır |
| Boot volume | Olduğu gibi bırak |

**Ampere'de yer yoksa** ("Out of capacity" günlerce sürebilir) küçük makineyi seç: Shape → **Specialty and previous generation** →
`VM.Standard.E2.1.Micro` ("Always Free-eligible"). 1 GB belleği bota yeter: hepsi birlikte en çok 200 MB kadar kullanıyor. Diğer
satırlar aynı kalır.

**Create** de. Bir iki dakika sonra durum **Running** olur ve **Public IP address** görünür. "Out of capacity" derse **Availability domain**'i değiştirip tekrar dene, olmazsa birkaç saat sonra.

## 4. Kurulum

```bash
ssh -i ~/.ssh/oracle_kripto ubuntu@MAKINE_IP
curl -fsSLO https://raw.githubusercontent.com/OzgurAltinisik/crypto-trading-bot/main/deploy/setup-server.sh
less setup-server.sh               # ne yaptığına bir göz at
sudo bash setup-server.sh
curl -s -o /dev/null -w "%{http_code}\n" https://fapi.binance.com/fapi/v1/time     # 200 olmalı: Binance bu makineye cevap veriyor
sudo nano /opt/cryptobot/.env
```

`.env` içinde bilgisayarındaki dosyadan şu satırlar olmalı, sonuncusu yeni:

```ini
TELEGRAM_TOKEN=...
TELEGRAM_BOT_USERNAME=...
SITE_URL=https://....vercel.app
SITE_KEY=...
COMPOSE_FILE=docker-compose.vercel.yml
```

## 5. Bilgisayardaki botu taşı

**Aynı bot iki yerde birden çalışmamalı**, Telegram'da çakışırlar. Önce bilgisayardaki pencereyi kapat, otomatik başlamayı da kaldır:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\windows\otomatik-baslat.ps1 -Kaldir
```

Sonra veritabanını ve AI'ın fiyat geçmişini gönder (proje klasöründe):

```powershell
scp -i $HOME\.ssh\oracle_kripto -r data\bot.db data\btc_ai data\vh_lines\btc_1m.npz data\vh_lines\btc_funding.csv ubuntu@MAKINE_IP:/tmp/
```

Sunucuda yerlerine koy ve başlat:

```bash
cd /opt/cryptobot
sudo mkdir -p data/vh_lines
sudo mv /tmp/bot.db data/ && sudo cp -r /tmp/btc_ai data/ && sudo mv /tmp/btc_1m.npz /tmp/btc_funding.csv data/vh_lines/
sudo chown -R 1000:1000 data
sudo docker compose up -d --build
sudo docker compose logs -f
```

**Kontrol:** logda `Running 5 bots` ve bir iki dakika sonra `Website copy updated` yazmalı; Telegram'da `/durum` cevap vermeli.

## Günlük işler

| İş | Komut (`/opt/cryptobot` içinde) |
|---|---|
| Durum | `sudo docker compose ps` · Telegram'da `/durum` |
| Loglar | `sudo docker compose logs -f` |
| Yeni kodu al | `sudo bash deploy/update.sh` |
| Telegram anahtarını yenile (@BotFather `/revoke`) | `sudo anahtar-yenile` |
| Durdur | `sudo docker compose down` (veriler `data/` içinde kalır) |

## Bot durursa haberin olsun

- **Bot donar ya da kapanırsa:** sunucudaki nöbetçi (`deploy/watch.sh`, 5 dakikada bir) 10 dakika ses çıkmazsa Telegram'dan yazar, donan botu
  bir kez yeniden başlatır, düzelince onu da yazar. `.env`'de `ALARM_CHAT_ID` senin sohbet numaran olmalı, boşsa susar.
- **Makine tamamen giderse** oradan kimse yazamaz: `.github/workflows/watch.yml` siteye dışarıdan bakar. Botlar 4 saatlik mumdan sonra
  veri göndermediyse GitHub e-posta atar. GitHub, depoda 60 gün hiçbir şey değişmezse bu kontrolü kapatır ve önceden haber verir.
- **Yedek:** her gece `data/backups` içine. Windows'a günlük kopya: `scripts\windows\yedek-al.ps1 -Kur` (`data\sunucuda.txt` içinde
  sunucunun adresi yazmalı), kopyalar `data\yedek` klasöründe.

Bilgisayara geri dönmek istersen sunucuda durdur, `data/bot.db`'yi geri kopyala, `baslat.bat`'ı aç.
