# Starts the local development stack on Windows: Docker Desktop, the backend
# (infra/docker-compose.yml), an Android emulator and the Flutter app.
# Run it with start_dev.bat in the repo root (double-click).
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Test-Docker { docker info *> $null; return ($LASTEXITCODE -eq 0) }

Write-Host "== 1/4 Docker ==" -ForegroundColor Cyan
if (-not (Test-Docker)) {
    $exe = Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
    if (Test-Path $exe) { Start-Process $exe } else { Write-Host "Docker Desktop bulunamadi, elle acin." -ForegroundColor Yellow }
    Write-Host "Docker Desktop aciliyor, bekleniyor..."
    $i = 0
    while (-not (Test-Docker)) { Start-Sleep 5; $i++; if ($i -gt 60) { Write-Host "Docker 5 dakikada acilmadi." -ForegroundColor Red; Read-Host "Kapatmak icin Enter"; exit 1 } }
}
Write-Host "Docker hazir."

Write-Host "== 2/4 Backend ==" -ForegroundColor Cyan
docker compose -f infra/docker-compose.yml up -d
$ok = $false
for ($i = 0; $i -lt 40; $i++) {
    try { $r = Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 http://127.0.0.1:8000/api/v1/health; if ($r.StatusCode -eq 200) { $ok = $true; break } } catch {}
    Start-Sleep 3
}
if ($ok) { Write-Host "Backend hazir: http://127.0.0.1:8000" } else { Write-Host "Backend cevap vermedi; loglar: docker compose -f infra/docker-compose.yml logs backend" -ForegroundColor Yellow }

Write-Host "== 3/4 Emulator ==" -ForegroundColor Cyan
function Get-EmulatorDevice {
    $out = flutter devices 2>$null | Out-String
    $m = [regex]::Match($out, '(emulator-\d+)\s+\S+\s+android')
    if ($m.Success) { return $m.Groups[1].Value } else { return $null }
}
$device = Get-EmulatorDevice
if (-not $device) {
    $list = flutter emulators 2>$null | Out-String
    $line = ($list -split "`r?`n") | Where-Object { $_ -match 'android\s*$' } | Select-Object -First 1
    if (-not $line) { Write-Host "Emulator bulunamadi. flutter emulators ciktisi:" -ForegroundColor Red; Write-Host $list; Read-Host "Kapatmak icin Enter"; exit 1 }
    $emuId = ($line.Trim() -split '\s+')[0]
    Write-Host "Emulator baslatiliyor: $emuId"
    # Software rendering: the host GPU driver crashed the emulator on this PC (2026-12-01).
    $emuExe = Join-Path $env:LOCALAPPDATA 'Android\Sdk\emulator\emulator.exe'
    if (Test-Path $emuExe) { Start-Process $emuExe -ArgumentList @('-avd', $emuId, '-gpu', 'swiftshader_indirect') }
    else { flutter emulators --launch $emuId }
    for ($i = 0; $i -lt 60 -and -not $device; $i++) { Start-Sleep 5; $device = Get-EmulatorDevice }
    if (-not $device) { Write-Host "Emulator acilmadi." -ForegroundColor Red; Read-Host "Kapatmak icin Enter"; exit 1 }
    Start-Sleep 20  # let Android finish booting
}
Write-Host "Emulator hazir: $device"

Write-Host "== 4/4 Uygulama ==" -ForegroundColor Cyan
Set-Location (Join-Path $root 'mobile')
flutter pub get
dart run build_runner build --delete-conflicting-outputs
Write-Host "Uygulama derleniyor (ilk seferde birkac dakika surebilir). Durdurmak icin bu pencerede q tusuna basin." -ForegroundColor Green
flutter run -d $device --dart-define=API_BASE_URL=http://10.0.2.2:8000
Read-Host "Kapatmak icin Enter"
