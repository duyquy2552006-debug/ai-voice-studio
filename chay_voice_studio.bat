@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"

rem Bat git hook chan commit lo API key (idempotent; may khong co git thi bo qua)
git config core.hooksPath .githooks >nul 2>&1

if exist "%~dp0bin" (
    set "PATH=%~dp0bin;%PATH%"
)

set "VENV_PY=.venv\Scripts\python.exe"
rem Ten bai hat/video tieng Viet: Python doc ffmpeg bang UTF-8 thay vi bang ma cua Windows
set "PYTHONUTF8=1"

if exist "%VENV_PY%" (
    "%VENV_PY%" -c "import sys" >nul 2>&1
    if errorlevel 1 (
        echo [AI Voice Studio] .venv khong tuong thich voi may nay, dang tao lai...
        rmdir /s /q ".venv"
    )
)

if not exist "%VENV_PY%" (
    echo [AI Voice Studio] Dang tim Python 3 hop le tren may...
    set "BASE_PY="
    set "BASE_ARGS="

    py -3 -c "import venv" >nul 2>&1
    if not errorlevel 1 (
        set "BASE_PY=py"
        set "BASE_ARGS=-3"
    )

    if not defined BASE_PY (
        python -c "import sys, venv; sys.exit(0 if sys.version_info[0] >= 3 else 1)" >nul 2>&1
        if not errorlevel 1 (
            set "BASE_PY=python"
        )
    )

    if not defined BASE_PY (
        for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*" "%LOCALAPPDATA%\Python\pythoncore-*") do (
            if not defined BASE_PY (
                if exist "%%~fD\python.exe" (
                    "%%~fD\python.exe" -c "import venv" >nul 2>&1
                    if not errorlevel 1 set "BASE_PY=%%~fD\python.exe"
                )
            )
        )
    )

    if not defined BASE_PY (
        echo.
        echo [LOI] Khong tim thay Python 3 hop le tren may nay!
        echo Hay cai Python 3.10+ tu https://www.python.org/downloads/
        echo hoac chay: winget install Python.Python.3.12
        echo.
        pause
        exit /b 1
    )

    echo [AI Voice Studio] Dang tao moi truong .venv bang !BASE_PY! !BASE_ARGS!...
    if defined BASE_ARGS (
        "!BASE_PY!" !BASE_ARGS! -m venv .venv
    ) else (
        "!BASE_PY!" -m venv .venv
    )
    if errorlevel 1 (
        echo [LOI] Khong tao duoc .venv.
        pause
        exit /b 1
    )
)

"%VENV_PY%" -c "import fastapi, uvicorn, httpx" >nul 2>&1
if errorlevel 1 (
    echo [AI Voice Studio] Dang cai dat cac thu vien can thiet...
    "%VENV_PY%" -m pip install --upgrade pip >nul 2>&1
    "%VENV_PY%" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [LOI] Cai thu vien that bai. Kiem tra ket noi mang hoac Python version.
        pause
        exit /b 1
    )
)

where ffmpeg >nul 2>&1
if errorlevel 1 (
    echo [CANH BAO] May chua co ffmpeg trong PATH hoac thu muc .\bin\
    echo Ban co the cai nhanh bang lenh: winget install Gyan.FFmpeg
    echo Hoac chep ffmpeg.exe va ffprobe.exe vao thu muc "%~dp0bin\"
)

rem May chu cu dang doc giong tra phi hoac xuat video thi khong tat, chi mo trang
powershell -NoProfile -Command "try { if ((Invoke-RestMethod -Uri 'http://127.0.0.1:8765/api/health' -TimeoutSec 15).busy) { exit 3 } } catch { if ($_.Exception.Status -eq 'Timeout') { exit 4 } }; exit 0" >nul 2>&1
if errorlevel 4 goto hoi_tat
if errorlevel 3 (
    echo [AI Voice Studio] App dang doc giong hoac xuat video nen khong khoi dong lai, chi mo trang.
    echo Xong viec do, chay lai file nay de app nhan ban moi.
    start "" http://127.0.0.1:8765/video.html
    pause
    exit /b 0
)
goto tat_cu

:hoi_tat
echo [AI Voice Studio] May chu cu khong tra loi, khong biet co dang doc giong hoac xuat video khong.
echo Khoi dong lai luc do la mat phan dang lam.
choice /c CK /m "Van khoi dong lai? C = Co, K = Khong"
if errorlevel 2 exit /b 0

:tat_cu
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*server:app*8765*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" >nul 2>&1

echo [AI Voice Studio] Dang khoi dong tai http://127.0.0.1:8765 ...
start "" cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:8765/video.html"
"%VENV_PY%" -m uvicorn server:app --host 127.0.0.1 --port 8765
pause
