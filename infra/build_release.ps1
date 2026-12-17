# Builds the signed release APK (P16).
#
#   powershell -ExecutionPolicy Bypass -File infra/build_release.ps1
#
# The first run asks for a new password and makes the signing key in %USERPROFILE%\receiptbox-keys.
# Key and password stay on this PC: never in git, never in a chat. Android accepts an update only
# when it is signed with the same key, so back up that folder and the password.
#
# The server address is built into the app. Default: the PC over a USB cable (adb reverse).
#   -Server http://192.168.137.1:8000   the PC's own Wi-Fi hotspot (docs/DEMO.md)
#   -Server https://...                 a real server
# Plain http to any other address is refused: the password and the token would be readable on
# the network.
param(
    [string]$Server = 'http://localhost:8000',
    [string]$KeyFolder = (Join-Path $env:USERPROFILE 'receiptbox-keys'),
    [securestring]$Password
)
# Not 'Stop': Windows PowerShell would then stop at a mere warning of flutter or keytool. Their exit
# codes are checked instead.
$ErrorActionPreference = 'Continue'
$root = Split-Path $PSScriptRoot -Parent
$mobile = Join-Path $root 'mobile'
$properties = Join-Path $mobile 'android\key.properties'
$keystore = Join-Path $KeyFolder 'receiptbox-release.jks'
$alias = 'receiptbox'

if ($Server -notmatch '^(https://[^/]+|http://(localhost|192\.168\.137\.1)(:\d+)?)$') {
    throw "Sunucu adresi kabul edilmedi: $Server (https, localhost ya da 192.168.137.1 olmali)."
}

function ConvertTo-Plain([securestring]$Secure) {
    return (New-Object System.Net.NetworkCredential('', $Secure)).Password
}

$keytool = Join-Path $env:ProgramFiles 'Android\Android Studio\jbr\bin\keytool.exe'
if (-not (Test-Path $keytool)) { throw "keytool bulunamadi: $keytool" }

if (-not (Test-Path $properties)) {
    $new = -not (Test-Path $keystore)
    if ($new) { Write-Host 'Imza anahtari icin yeni bir sifre belirle (en az 8 karakter, Turkce harf yok).' }
    else { Write-Host 'Imza anahtari var; sifresini yaz.' }
    if (-not $Password) {
        $Password = Read-Host 'Sifre (yazarken gorunmez)' -AsSecureString
        if ($new) {
            $again = Read-Host 'Sifre tekrar' -AsSecureString
            if ((ConvertTo-Plain $Password) -cne (ConvertTo-Plain $again)) { throw 'Sifreler ayni degil.' }
        }
    }
    $plain = ConvertTo-Plain $Password
    if ($plain -notmatch '^[\x21-\x7E]{8,}$') {
        throw 'Sifre en az 8 karakter olmali; bosluk ve Turkce harf kullanma.'
    }
    # The password goes to keytool through the environment, not the command line.
    $env:RECEIPTBOX_STOREPASS = $plain
    try {
        if ($new) {
            New-Item -ItemType Directory -Force $KeyFolder -ErrorAction Stop | Out-Null
            & $keytool -genkeypair -keystore $keystore -storetype PKCS12 -alias $alias -keyalg RSA `
                -keysize 4096 -validity 10000 -dname 'CN=ReceiptBox' -storepass:env RECEIPTBOX_STOREPASS
        } else {
            & $keytool -list -keystore $keystore -alias $alias -storepass:env RECEIPTBOX_STOREPASS | Out-Null
        }
        if ($LASTEXITCODE -ne 0) { throw 'Anahtar acilamadi: sifre yanlis olabilir.' }
    } finally { Remove-Item Env:\RECEIPTBOX_STOREPASS }
    $escaped = $plain.Replace('\', '\\')
    [IO.File]::WriteAllLines($properties, @(
        "storeFile=$($keystore.Replace('\', '/'))",
        "storePassword=$escaped",
        "keyAlias=$alias",
        "keyPassword=$escaped"
    ))
    Write-Host "Anahtar hazir: $keystore"
}

Push-Location $mobile
try {
    flutter pub get
    if ($LASTEXITCODE -ne 0) { throw 'flutter pub get basarisiz.' }
    dart run build_runner build --delete-conflicting-outputs
    if ($LASTEXITCODE -ne 0) { throw 'build_runner basarisiz.' }
    flutter build apk --release "--dart-define=API_BASE_URL=$Server"
    if ($LASTEXITCODE -ne 0) { throw 'Derleme basarisiz.' }
} finally { Pop-Location }

$version = (Select-String -Path (Join-Path $mobile 'pubspec.yaml') -Pattern '^version:\s*([\d.]+)').Matches[0].Groups[1].Value
$apk = Join-Path $mobile "build\ReceiptBox-$version.apk"
Copy-Item (Join-Path $mobile 'build\app\outputs\flutter-apk\app-release.apk') $apk -Force -ErrorAction Stop

# The certificate inside the APK must be ours, not the debug one.
$tools = Get-ChildItem (Join-Path $env:LOCALAPPDATA 'Android\Sdk\build-tools') | Sort-Object { [version]($_.Name -replace '[^\d.].*$') } | Select-Object -Last 1
$env:JAVA_HOME = Join-Path $env:ProgramFiles 'Android\Android Studio\jbr'
$signer = & (Join-Path $tools.FullName 'apksigner.bat') verify --print-certs $apk | Out-String
if ($signer -notmatch 'CN=ReceiptBox') { throw 'APK ReceiptBox anahtariyla imzalanmadi.' }
Write-Host "Hazir: $apk (sunucu: $Server)" -ForegroundColor Green
