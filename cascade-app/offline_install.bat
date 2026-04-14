@echo off
chcp 65001 > nul
setlocal

echo =============================================
echo  Cascade -- Offline Install (폐쇄망)
echo =============================================
echo.
echo  Steps:
echo  1. On an INTERNET-connected PC, run download_wheels.bat
echo  2. Copy the generated wheels\ folder here
echo  3. Run this script
echo.

if not exist "wheels" (
    echo [ERROR] wheels\ folder not found.
    echo Run download_wheels.bat on an internet PC first.
    pause & exit /b 1
)

python --version 2>&1 | findstr /R "3\.12" > nul
if %errorlevel% neq 0 (
    echo [ERROR] Python 3.12 not found on this machine.
    pause & exit /b 1
)

echo [1/4] Creating virtual environment...
python -m venv .venv
if %errorlevel% neq 0 ( echo [ERROR] venv failed & pause & exit /b 1 )

echo [2/4] Upgrading pip from local wheel...
.venv\Scripts\python.exe -m pip install --no-index --find-links=wheels pip

echo [3/4] Installing all packages from wheels\ (no internet)...
.venv\Scripts\pip install --no-index --find-links=wheels -r requirements.txt
if %errorlevel% neq 0 (
    echo.
    echo [WARN] Some packages failed. Check if hdbcli wheel is in wheels\r
    echo        Obtain hdbcli from your SAP HANA Client installer.
    echo        Path: ^<HANA Client install dir^>\hdbcli-*.whl
    echo        Copy it to wheels\ and re-run this script.
    pause
)

echo [4/4] Verifying hdbcli...
.venv\Scripts\python.exe -c "import hdbcli; print('[OK] hdbcli', hdbcli.__version__)" 2>nul
if %errorlevel% neq 0 (
    echo [WARN] hdbcli not installed. DB connection will not work.
)

echo.
echo [OK] Offline Python install complete.
echo      Now run: npm install (from wheels or pre-installed)
echo      Then:    start.bat
echo.
pause
