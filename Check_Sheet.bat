@echo off
rem Validate the sheet (too-long rows, unsupported characters) without writing a ROM.
cd /d "%~dp0"
if exist "translation\script_vi.xlsx" (
  python -X utf8 -m cakeya check --sheet translation\script_vi.xlsx
) else (
  python -X utf8 -m cakeya check --sheet translation\script_vi.csv
)
pause
