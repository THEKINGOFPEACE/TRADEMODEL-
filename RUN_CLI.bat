@echo off
title AI Trading Analyst - Instant Terminal Analysis
echo ============================================================
echo   AI Trading Analyst - Local Terminal Intelligence (Drive D)
echo ============================================================
cd /d "%~dp0"
set /p ASSET="Enter ticker, name, or URL (e.g. BTC-USD, NVDA, Gold, Groww link): "
echo Analyzing "%ASSET%" locally...
python analyze.py "%ASSET%"
echo.
pause
