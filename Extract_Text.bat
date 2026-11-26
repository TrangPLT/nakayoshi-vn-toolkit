@echo off
rem Dump every translatable string of the Japanese ROM to translation\script_vi.xlsx / .csv
rem (existing Vietnamese text in the sheet is kept).
cd /d "%~dp0"
python -X utf8 -m cakeya extract
pause
