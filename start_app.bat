@echo off
title UKMPPD CBT Simulator
cd /d "%~dp0"
echo ========================================================
echo   Memulai Aplikasi Latihan CBT UKMPPD...
echo ========================================================
echo Memeriksa file paket soal...
python tools\update_packs.py
echo.
echo Menjalankan server aplikasi...
python start_app.py
pause
