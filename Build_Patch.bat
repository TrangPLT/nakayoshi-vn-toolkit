@echo off
rem ONE CLICK: translation\script_vi.xlsx  ->  build\Oishii_Cake-ya-san_VI.gbc  +  .ips  +  .bps
rem Needs: Python 3.8+, and the original Japanese ROM in the rom\ folder.
cd /d "%~dp0"
if exist "translation\script_vi.xlsx" (
  python -X utf8 -m cakeya build --sheet translation\script_vi.xlsx
) else (
  python -X utf8 -m cakeya build --sheet translation\script_vi.csv
)
if errorlevel 1 (echo. & echo Build finished with problems - see the lines marked with "!" above.)
pause
