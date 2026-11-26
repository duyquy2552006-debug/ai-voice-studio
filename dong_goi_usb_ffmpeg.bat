@echo off
setlocal EnableExtensions
cd /d "%~dp0"

if not exist "bin" mkdir "bin"

echo [AI Voice Studio] Dang tim ffmpeg.exe va ffprobe.exe tren may de dong goi Portable USB...
powershell -NoProfile -Command "$found = $false; $bins = @('ffmpeg.exe','ffprobe.exe'); $searchRoots = @((Get-Command ffmpeg -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -ErrorAction SilentlyContinue), (Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Links\ffmpeg.exe')); $wingetPkgs = Get-ChildItem (Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Packages') -Filter '*FFmpeg*' -Directory -ErrorAction SilentlyContinue; foreach ($p in $wingetPkgs) { $cand = Get-ChildItem $p.FullName -Filter 'ffmpeg.exe' -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1; if ($cand) { $searchRoots += $cand.FullName } }; $ff = $searchRoots | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1; if ($ff) { $dir = Split-Path $ff -Parent; foreach ($b in $bins) { $src = Join-Path $dir $b; if (Test-Path $src) { Copy-Item $src -Destination (Join-Path '%~dp0bin' $b) -Force; Write-Host ('Da chep ' + $b + ' vao .\bin\'); $found = $true } } }; if (-not $found) { Write-Host '[LOI] Khong tim thay ffmpeg.exe tren may. Hay cai: winget install Gyan.FFmpeg'; exit 1 }"

if errorlevel 1 (
    pause
    exit /b 1
)

echo.
echo [HOAN TAT] Thu muc .\bin\ da san sang. Ban co the chep toan bo thu muc ai-voice-studio sang USB/laptop khac de chay ngay!
pause
