# Sunucudaki veritabanının bir kopyasını bu bilgisayara alır: data\yedek\bot-TARIH.db, son 14 gün kalır.
#   Elle:      powershell -ExecutionPolicy Bypass -File scripts\windows\yedek-al.ps1
#   Her gün:   ... yedek-al.ps1 -Kur        Kaldırmak: ... yedek-al.ps1 -Kaldir
# Sunucunun adresini data\sunucuda.txt'den okur. Bilgisayar o saatte kapalıysa açılınca alınır.
param([switch]$Kur, [switch]$Kaldir, [string]$Anahtar = "$HOME\.ssh\oracle_kripto")
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$Ad = "Kripto Sinyal yedek"

if ($Kaldir) {
    Unregister-ScheduledTask -TaskName $Ad -Confirm:$false -ErrorAction SilentlyContinue
    Write-Host "Günlük yedek kapalı."
    exit
}
if ($Kur) {
    $is = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    $saat = New-ScheduledTaskTrigger -Daily -At "13:00"
    $ayar = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 10) -RunOnlyIfNetworkAvailable
    Register-ScheduledTask -TaskName $Ad -Action $is -Trigger $saat -Settings $ayar -Force | Out-Null
    Write-Host "Günlük yedek açık: her gün 13:00."
    exit
}

$Hedef = Join-Path $Root "data\yedek"
New-Item -ItemType Directory -Force -Path $Hedef, (Join-Path $Root "data\logs") | Out-Null
$Log = Join-Path $Root "data\logs\yedek.log"
function Write-Not([string]$m) { Write-Host $m; Add-Content -Path $Log -Encoding utf8 -Value ("{0:yyyy-MM-dd HH:mm} {1}" -f (Get-Date), $m) }

try {
    $ip = Select-String -Path (Join-Path $Root "data\sunucuda.txt") -Pattern '\d+\.\d+\.\d+\.\d+' | Select-Object -First 1 | ForEach-Object { $_.Matches[0].Value }
    if (-not $ip) { throw "data\sunucuda.txt içinde sunucu adresi yok" }
    $ssh = @("-i", $Anahtar, "-o", "BatchMode=yes", "-o", "ConnectTimeout=20")
    $dosya = & ssh @ssh "ubuntu@$ip" "sudo /opt/cryptobot/deploy/backup.sh >/dev/null && cd /opt/cryptobot/data/backups && ls -t bot-*.db | head -1"
    if ($LASTEXITCODE -ne 0 -or $dosya -notmatch '^bot-\d{4}-\d\d-\d\d\.db$') { throw "sunucuda yedek alınamadı" }
    $yeni = Join-Path $Hedef "$dosya.yeni"
    & scp -q @ssh "ubuntu@${ip}:/opt/cryptobot/data/backups/$dosya" $yeni
    if ($LASTEXITCODE -ne 0) { throw "dosya indirilemedi" }
    $bas = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes($yeni), 0, 15)
    if ($bas -ne "SQLite format 3") { Remove-Item $yeni; throw "inen dosya veritabanı değil" }
    Move-Item -Force $yeni (Join-Path $Hedef $dosya)
    # aydınlatma metni silinen kayıtların yedekte yaklaşık 14 gün kalacağını söylüyor
    $sinir = "bot-{0:yyyy-MM-dd}.db" -f (Get-Date).AddDays(-14)
    Get-ChildItem $Hedef -Filter "bot-*.db" | Where-Object { $_.Name -lt $sinir } | Remove-Item
    Write-Not "yedek alındı: $dosya"
} catch {
    Write-Not "YEDEK ALINAMADI: $($_.Exception.Message)"
    exit 1
}
