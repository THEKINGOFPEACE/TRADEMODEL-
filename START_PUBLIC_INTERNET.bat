@echo off
title QuantCore AI Terminal - Public Internet Tunnel
echo ============================================================================
echo   QUANTCORE AI TERMINAL - PUBLIC INTERNET ACCESS (CLOUDFLARE TUNNEL)
echo ============================================================================
echo.
cd /d "%~dp0"

if not exist "cloudflared.exe" (
    echo [ERROR] cloudflared.exe not found in D:\AI-Trading-Analyst
    pause
    exit /b
)

echo [1/2] Ensuring local QuantCore AI server is running on port 5000...
start /B "" python app.py >nul 2>&1
timeout /t 3 /nobreak >nul

echo [2/2] Opening secure HTTPS public internet tunnel...
echo.
echo >>> Look for the https://xxxx.trycloudflare.com link below!
echo >>> You can open that link from ANY phone, mobile data, or PC worldwide.
echo.
cloudflared.exe tunnel --url http://127.0.0.1:5000
pause
