$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$csc = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
& $csc /nologo /optimize+ /out:native\FolderSizes.exe native\FolderSizes.cs
if ($LASTEXITCODE -ne 0) { throw "FolderSizes.cs did not compile." }

if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -r requirements.txt pyinstaller

.\.venv\Scripts\pyinstaller --noconfirm --clean --onefile --windowed `
  --name FrFrUninstall `
  --icon assets\icon.ico `
  --add-data "web;web" `
  --add-data "assets;assets" `
  --add-data "native\FolderSizes.exe;native" `
  main.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed. Close FrFrUninstall.exe if it is open and run build.ps1 again." }

$hash = (Get-FileHash dist\FrFrUninstall.exe -Algorithm SHA256).Hash
"$hash  FrFrUninstall.exe" | Set-Content dist\SHA256.txt -Encoding ascii
Write-Host ""
Write-Host "dist\FrFrUninstall.exe"
Write-Host "SHA-256: $hash"
