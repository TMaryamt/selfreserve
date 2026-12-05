@echo off
rem ------------------------------------------------------------
rem run_auto_reserve.bat
rem Task Scheduler runs this file every 30 minutes.
rem
rem Change ARGS below:
rem   --dry-run   only shows what would be reserved (buys nothing)
rem   (empty)     real reservation for every user with auto reservation on
rem   --max 1     real reservation, at most one per user
rem ------------------------------------------------------------
set ARGS=--dry-run

rem Write output in UTF-8 so Persian text can be saved into the log file
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8

cd /d C:\Users\Kavosh\Desktop\selfreserve

echo ===== %date% %time% ===== >> auto_reserve.log
"C:\Users\Kavosh\.virtualenvs\selfreserve-3Q9HFZ2a\Scripts\python.exe" manage.py auto_reserve %ARGS% >> auto_reserve.log 2>&1