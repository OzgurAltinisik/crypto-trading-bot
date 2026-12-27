# Botu ve siteyi bu bilgisayarda başlatır.
#   Çift tıkla: scripts\windows\baslat.bat      Durdurmak: bu pencerede Ctrl+C
#
# - .env'de SITE_URL varsa sitenin Vercel'de sabit adresli bir kopyası vardır: bot sonuçları oraya gönderir, tünel açılmaz.
# - Yoksa site Cloudflare Tunnel ile açılır; ücretsiz "quick tunnel" her başlatmada YENİ bir https://xxxx.trycloudflare.com adresi verir.
# - Pencere açık kaldığı sürece bilgisayar uykuya geçmez (ayarlarına dokunulmaz).
param([int]$Port = 8000)
$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $Root

# bot bir sunucuya taşındıysa burada açılmaz: aynı bot iki yerde çalışırsa Telegram'da çakışırlar, işlemler iki kez kaydedilir
if (Test-Path "data\sunucuda.txt") {
    Write-Host "Bot artık sunucuda çalışıyor, burada başlatılmadı." -ForegroundColor Yellow
    Write-Host "Buraya geri dönmek istersen önce sunucudakini durdur, sonra data\sunucuda.txt dosyasını sil."
    exit
}

$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) { Write-Host "Önce kurulumu çalıştır: scripts\windows\kurulum.bat" -ForegroundColor Red; exit 1 }
if (-not (Test-Path "cryptobot\web\dist\index.html")) { Write-Host "Arayüz derlenmemiş: scripts\windows\kurulum.bat" -ForegroundColor Red; exit 1 }
if (-not (Test-Path ".env")) { Write-Host ".env yok: scripts\windows\kurulum.bat" -ForegroundColor Red; exit 1 }
$Site = Select-String -Path ".env" -Pattern '^\s*SITE_URL\s*=\s*(https://\S+)' | Select-Object -First 1 | ForEach-Object { $_.Matches[0].Groups[1].Value }
if (-not $Site -and -not (Get-Command cloudflared -ErrorAction SilentlyContinue)) {
    Write-Host "cloudflared yok. Kur: winget install --id Cloudflare.cloudflared" -ForegroundColor Red; exit 1
}

# bilgisayar bu pencere açıkken uyumasın (ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
Add-Type -Namespace Win32 -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
[void][Win32.Power]::SetThreadExecutionState([uint32]"0x80000001")

# önceki çalıştırmadan kalanları kapat (pencere X ile kapatıldıysa tünel ve bot arka planda kalabiliyor).
# Sadece BU klasörün tüneli ve botu kapatılır; iki bot aynı anda çalışırsa Telegram'da çakışırlar.
$LogDir = Join-Path $Root "data\logs"
$PyDir = Join-Path $Root ".venv"
$old = Get-CimInstance Win32_Process -Filter "Name='cloudflared.exe' OR Name='python.exe'" | Where-Object {
    $_.CommandLine -and (
        ($_.Name -eq "cloudflared.exe" -and $_.CommandLine.Contains($LogDir)) -or
        ($_.Name -eq "python.exe" -and $_.CommandLine -match "cryptobot" -and $_.ExecutablePath -and $_.ExecutablePath.StartsWith($PyDir))
    )
}
foreach ($p in $old) {
    Write-Host "Önceki çalıştırmadan kalan $($p.Name) (PID $($p.ProcessId)) kapatılıyor." -ForegroundColor Yellow
    Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
}
if ($old) { Start-Sleep -Seconds 2 }

# port doluysa (başka bir program kullanıyorsa) sıradaki boş portu seç
function Test-PortFree([int]$p) {
    try {
        $l = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $p)
        $l.Start(); $l.Stop(); return $true
    } catch { return $false }
}
$wanted = $Port
while (-not (Test-PortFree $Port)) {
    $Port++
    if ($Port -gt $wanted + 20) { Write-Host "$wanted-$Port arasında boş port yok." -ForegroundColor Red; exit 1 }
}
if ($Port -ne $wanted) { Write-Host "Port $wanted dolu, $Port kullanılıyor." -ForegroundColor Yellow }

New-Item -ItemType Directory -Force -Path data\logs | Out-Null
$TunnelLog = Join-Path $Root "data\logs\tunnel.log"
if (Test-Path $TunnelLog) { Remove-Item $TunnelLog -Force -ErrorAction SilentlyContinue }

# Windows yeni açıldıysa internet birkaç saniye sonra gelir (en çok 5 dakika beklenir)
function Test-Internet {
    $c = [System.Net.Sockets.TcpClient]::new()
    try { return $c.ConnectAsync("api.binance.com", 443).Wait(3000) } catch { return $false } finally { $c.Close() }
}
for ($i = 0; $i -lt 60 -and -not (Test-Internet); $i++) {
    if ($i -eq 0) { Write-Host "İnternet bekleniyor..." -ForegroundColor Yellow }
    Start-Sleep -Seconds 5
}

$tunnel = $null
if ($Site) {
    $url = $Site
    Write-Host ""
    Write-Host "  Site: $Site" -ForegroundColor Green
    Write-Host "  Bilgisayar kapalıyken de açık kalır; bot her 4 saatlik mumdan sonra günceller." -ForegroundColor Green
    Write-Host "  Bu bilgisayarda: http://localhost:$Port"
} else {
    Write-Host "==> Cloudflare tüneli açılıyor..." -ForegroundColor Cyan
    $tunnel = Start-Process cloudflared -ArgumentList @("tunnel", "--no-autoupdate", "--url", "http://127.0.0.1:$Port", "--logfile", $TunnelLog) `
        -WindowStyle Hidden -PassThru

    $url = $null
    for ($i = 0; $i -lt 60 -and -not $url; $i++) {
        Start-Sleep -Seconds 1
        if (Test-Path $TunnelLog) {
            $m = Select-String -Path $TunnelLog -Pattern "https://[a-z0-9-]+\.trycloudflare\.com" | Select-Object -First 1
            if ($m) { $url = $m.Matches[0].Value }
        }
    }
    Write-Host ""
    if ($url) {
        try { Set-Clipboard -Value $url } catch {}
        Write-Host "  Site adresi (panoya kopyalandı):" -ForegroundColor Green
        Write-Host "  $url" -ForegroundColor Green
    } else {
        # site internete açılamadı diye bot durmasın
        $url = "http://localhost:$Port"
        Write-Host "  Tünel adresi alınamadı (ayrıntı: $TunnelLog)." -ForegroundColor Yellow
        Write-Host "  Bot yine de çalışıyor; site yalnız bu bilgisayarda: $url" -ForegroundColor Yellow
    }
}
$env:PUBLIC_URL = $url          # Telegram mesajlarındaki linkler bu adresi kullanır
Write-Host ""
Write-Host "  Bu pencereyi KAPATMA. Durdurmak için Ctrl+C." -ForegroundColor Yellow
if (-not $Site) { Write-Host "  Not: adres her başlatmada değişir; arkadaşlarına yenisini gönder." -ForegroundColor Yellow }
Write-Host ""

try {
    & $Python -m cryptobot all --port $Port
} finally {
    Write-Host "==> Kapatılıyor..." -ForegroundColor Cyan
    if ($tunnel) { Stop-Process -Id $tunnel.Id -ErrorAction SilentlyContinue }
    [void][Win32.Power]::SetThreadExecutionState([uint32]"0x80000000")
}
