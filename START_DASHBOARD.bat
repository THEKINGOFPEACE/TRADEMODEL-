@echo off
title QuantCore AI Terminal - Stitch Dual-Tone FinTech Engine
echo ============================================================================
echo   QUANTCORE AI TRADING TERMINAL - LOCAL RUNNING ENGINE (DRIVE D:)
echo ============================================================================
echo.
cd /d "%~dp0"
echo Starting local Flask AI backend on port 5000...
echo Opening QuantCore UI in your default browser...
start "" http://127.0.0.1:5000/
python app.py
pause
