@echo off
title Push QuantCore AI Terminal to GitHub
echo ============================================================================
echo   UPLOAD QUANTCORE AI TERMINAL TO GITHUB
echo ============================================================================
echo.
cd /d "%~dp0"
echo Current Git Branch and Status:
git status -s
echo.
echo If you have not created a GitHub repository yet:
echo 1. Go to https://github.com/new
echo 2. Name your repository (e.g., QuantCore-AI-Terminal)
echo 3. Leave it empty (do NOT check Initialize with README)
echo 4. Copy the repository URL (e.g., https://github.com/your-username/QuantCore-AI-Terminal.git)
echo.
set /p REPO_URL="Paste your GitHub repository URL: "
if "%REPO_URL%"=="" (
    echo [ERROR] No repository URL entered. Exiting.
    pause
    exit /b
)

echo.
echo Setting remote origin to: %REPO_URL%
git remote remove origin >nul 2>&1
git remote add origin %REPO_URL%
git branch -M main
echo.
echo Pushing all commits to GitHub main branch...
git push -u origin main
echo.
echo ============================================================================
echo   Code successfully uploaded to GitHub!
echo ============================================================================
pause
