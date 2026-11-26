@echo off
setlocal
cd /d "%~dp0"

echo [AI Voice Studio] Dang dong goi Extension Khung Chat cho VS Code...
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" scripts\build_vsix.py
) else (
    python scripts\build_vsix.py
)

if errorlevel 1 (
    echo [LOI] Khong dong goi duoc .vsix.
    pause
    exit /b 1
)

echo [AI Voice Studio] Dang cai dat vao VS Code...
call code --install-extension ai-voice-studio-vscode.vsix --force
if errorlevel 1 (
    echo [CANH BAO] Khong tim thay lenh 'code'. Trong VS Code hay bam Ctrl+Shift+P -> Extensions: Install from VSIX -> chon file ai-voice-studio-vscode.vsix
    pause
    exit /b 1
)

echo.
echo [HOAN TAT] Hay nhin thanh icon ben trai VS Code (Activity Bar) de mo "AI Voice Studio"!
pause
