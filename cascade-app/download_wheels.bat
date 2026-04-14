@echo off
chcp 65001 > nul
setlocal

echo =============================================
echo  Download wheels for OFFLINE install
echo  Run this on an INTERNET-connected PC
echo  (same OS: Windows, Python 3.12)
echo =============================================
echo.

if not exist "wheels" mkdir wheels

echo Downloading binary wheels (Windows x64, Python 3.12)...
pip download -r requirements.txt -d wheels^
    --python-version 3.12^
    --platform win_amd64^
    --only-binary=:all:

if %errorlevel% neq 0 (
    echo.
    echo [WARN] Some packages unavailable as binary wheels.
    echo Retrying without platform constraint (may include source dists)...
    pip download -r requirements.txt -d wheels
)

echo.
echo [OK] Done. Contents of wheels\:
dir /b wheels\r
echo.
echo NOTE: hdbcli may NOT be downloadable here if SAP blocks it.
echo       Locate hdbcli-*.whl inside your SAP HANA Client install dir
echo       and copy it into wheels\ manually.
echo.
echo Copy the entire wheels\ folder to the closed-network machine.
pause
