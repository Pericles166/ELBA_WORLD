@echo off
setlocal
cd /d "%~dp0"
echo.
echo ELBA WORLD ORGANIZER - DRY RUN
echo No files will be moved or deleted.
echo.
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "%~dp0ORGANIZE_ELBA_WORLD.ps1"
echo.
pause
endlocal
