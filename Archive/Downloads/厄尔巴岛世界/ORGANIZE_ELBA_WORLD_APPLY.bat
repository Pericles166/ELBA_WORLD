@echo off
setlocal
cd /d "%~dp0"
echo.
echo ELBA WORLD ORGANIZER - APPLY
echo Files may be MOVED, but nothing will be deleted or overwritten.
echo.
set /p CONFIRM=Type YES to continue: 
if /I not "%CONFIRM%"=="YES" goto cancel
echo.
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "%~dp0ORGANIZE_ELBA_WORLD.ps1" -Execute
echo.
pause
endlocal
exit /b 0
:cancel
echo Cancelled.
pause
endlocal
