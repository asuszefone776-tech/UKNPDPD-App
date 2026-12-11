@echo off
title Update Index Pack Soal UKMPPD
cd /d "%~dp0\.."
echo ========================================================
echo Memperbarui Index & Bundle Paket Soal UKMPPD...
echo ========================================================
python tools\update_packs.py
echo.
echo Selesai! Tekan tombol apa saja untuk keluar.
pause >nul
