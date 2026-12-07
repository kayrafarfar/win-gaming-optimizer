@echo off
cd /d "%~dp0"
python -m PyInstaller --version >nul 2>&1
if errorlevel 1 (
    echo PyInstaller is not installed.
    echo Install the optional build dependency with:
    echo   python -m pip install -r requirements-build.txt
    exit /b 1
)
python -m PyInstaller --noconfirm --clean --onefile --windowed --name WinGamingOptimizer --version-file=version_info.txt win_optimizer_gui.py
if errorlevel 1 (
    echo EXE build failed.
    exit /b 1
)
echo Built dist\WinGamingOptimizer.exe
