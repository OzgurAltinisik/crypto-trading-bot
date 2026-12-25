# Windows açılınca botu kendiliğinden başlatır: Başlangıç klasörüne baslat.bat'ın kısayolunu koyar.
#   Kaldırmak: -Kaldir ile çalıştır ya da Ayarlar > Uygulamalar > Başlangıç bölümünden kapat.
param([switch]$Kaldir)
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$Link = Join-Path ([Environment]::GetFolderPath("Startup")) "Kripto Sinyal.lnk"
if ($Kaldir) {
    if (Test-Path $Link) { Remove-Item $Link }
    Write-Host "Otomatik başlatma kapalı."
    exit
}
$s = (New-Object -ComObject WScript.Shell).CreateShortcut($Link)
$s.TargetPath = Join-Path $Root "scripts\windows\baslat.bat"
$s.WorkingDirectory = $Root
$s.WindowStyle = 7              # simge durumunda açılır, öne çıkmaz
$s.Save()
Write-Host "Otomatik başlatma açık: $Link"
