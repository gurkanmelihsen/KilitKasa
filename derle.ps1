# EXE paketini üretir: dist\KilitKasa\KilitKasa.exe, dist\KilitKasa.zip ve tek dosyalık dist\KilitKasa-Kur.exe
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
Write-Host "KilitKasa $(python -c 'import kilitkasa; print(kilitkasa.SURUM)') derleniyor"
python varlik\lisans_uret.py
if ($LASTEXITCODE -ne 0) { throw 'Lisans metinleri toplanamadı.' }
python -m PyInstaller kilit.pyw --name KilitKasa --windowed --onedir --noconfirm --clean --log-level WARN `
    --icon varlik\kilit.ico --add-data 'varlik\kilit.ico;varlik' --add-data 'varlik\*.md;varlik' --add-data 'varlik\LISANSLAR.txt;varlik' --collect-data customtkinter --exclude-module numpy
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller başarısız oldu.' }
Copy-Item LICENSE, README.md, README.en.md dist\KilitKasa
Compress-Archive -Path dist\KilitKasa -DestinationPath dist\KilitKasa.zip -Force
$paket = (Resolve-Path dist\KilitKasa).Path
python -m PyInstaller kilit.pyw --name KilitKasa-Kur --windowed --onefile --noconfirm --clean --log-level WARN `
    --icon varlik\kilit.ico --add-data 'varlik\kilit.ico;varlik' --add-data 'varlik\*.md;varlik' --add-data 'varlik\LISANSLAR.txt;varlik' --collect-data customtkinter --exclude-module numpy `
    --add-data "$paket\KilitKasa.exe;kurulum" --add-data "$paket\LICENSE;kurulum" `
    --add-data "$paket\README.md;kurulum" --add-data "$paket\README.en.md;kurulum"
if ($LASTEXITCODE -ne 0) { throw 'Kurulum programı derlenemedi.' }
