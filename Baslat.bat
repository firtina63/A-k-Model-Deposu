@echo off
chcp 65001 >nul
title Acik Yapay Zeka Model Indirici (Qwen4 & GLM-5.4)
cd /d "%~dp0"

echo ============================================================
echo   ACIK YAPAY ZEKA MODEL INDIRICI (Qwen4-35B-A3B / GLM-5.4)
echo ============================================================
echo.

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [HATA] Bilgisayarda Python bulunamadi.
    echo Lutfen https://www.python.org/downloads/ adresinden Python kurun
    echo ve kurulumda "Add Python to PATH" kutusunu isaretleyin.
    echo.
    pause
    exit /b 1
)

echo [1/2] Gerekli kutuphaneler kontrol ediliyor (huggingface_hub)...
python -c "import huggingface_hub" >nul 2>&1
if %errorlevel% neq 0 (
    echo huggingface_hub kuruluyor, lutfen bekleyin...
    python -m pip install --upgrade huggingface_hub hf_transfer
    if %errorlevel% neq 0 (
        echo [HATA] huggingface_hub kurulumu basarisiz oldu.
        pause
        exit /b 1
    )
)

echo [2/2] Indirici baslatiliyor...
echo.
python indirici.py

echo.
pause
