@echo off
title Build UKMPPD Offline Android (1 File HTML)
cd /d "%~dp0"
echo Memperbarui index paket soal...
python tools\update_packs.py
echo.
echo Membangun file mandiri UKMPPD_Offline_Android.html...
python tools\build_android_offline.py
echo.
echo Selesai! Salin file "UKMPPD_Offline_Android.html" ke HP Android Anda.
pause
