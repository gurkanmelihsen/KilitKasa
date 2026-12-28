# EXE paketini üretir: dist\KilitAraci\KilitAraci.exe, dist\KilitAraci.zip ve tek dosyalık dist\KilitAraci-Kur.exe
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
Write-Host "KilitAraci $(python -c 'import kilitaraci; print(kilitaraci.SURUM)') derleniyor"
python -m PyInstaller kilit.pyw --name KilitAraci --windowed --onedir --noconfirm --clean --log-level WARN `
    --icon varlik\kilit.ico --add-data 'varlik\kilit.ico;varlik' --collect-data customtkinter --exclude-module numpy
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller başarısız oldu.' }
Copy-Item LICENSE, README.md, README.en.md dist\KilitAraci
Compress-Archive -Path dist\KilitAraci -DestinationPath dist\KilitAraci.zip -Force
$paket = (Resolve-Path dist\KilitAraci).Path
python -m PyInstaller kilit.pyw --name KilitAraci-Kur --windowed --onefile --noconfirm --clean --log-level WARN `
    --icon varlik\kilit.ico --add-data 'varlik\kilit.ico;varlik' --collect-data customtkinter --exclude-module numpy `
    --add-data "$paket\KilitAraci.exe;kurulum" --add-data "$paket\LICENSE;kurulum" `
    --add-data "$paket\README.md;kurulum" --add-data "$paket\README.en.md;kurulum"
if ($LASTEXITCODE -ne 0) { throw 'Kurulum programı derlenemedi.' }
