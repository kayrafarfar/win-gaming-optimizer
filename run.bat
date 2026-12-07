@echo off
cd /d "%~dp0"
if /i "%~1"=="cli" (
    python "%~dp0win_optimizer.py"
) else (
    python "%~dp0win_optimizer_gui.py"
)
pause
