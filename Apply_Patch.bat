@echo off
rem For players: drag the Japanese ROM onto this file to create the Vietnamese version
rem (needs Python; or just use any BPS/IPS patcher such as Floating IPS with the files in build\).
cd /d "%~dp0"
if "%~1"=="" (echo Drag your Japanese .gbc ROM onto this file. & pause & exit /b 1)
python -X utf8 -m cakeya apply "%~1" build\Oishii_Cake-ya-san_VI.ips
pause
