@echo off
chcp 65001 > nul
setlocal

echo =============================================
echo  Cascade of Care -- Windows Setup
echo  Python 3.12  Node 18+
echo =============================================
echo.

REM --- Check Python 3.12 ---
python --version 2>&1 | findstr /R "3\.12" > nul
if %errorlevel% neq 0 (
    echo [ERROR] Python 3.12 not found.
    echo Download: https://www.python.org/downloads/release/python-3120/
    echo Install with "Add to PATH" checked.
    pause & exit /b 1
)

REM --- Check Node ---
node --version > /dev/null 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js not found.
    echo Download: https://nodejs.org/
    pause & exit /b 1
)

echo [1/5] Creating Python virtual environment...
python -m venv .venv
if %errorlevel% neq 0 ( echo [ERROR] venv failed & pause & exit /b 1 )

echo [2/5] Upgrading pip...
.venv\Scripts\python.exe -m pip install --upgrade pip

echo [3/5] Installing Python packages...
.venv\Scripts\pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] pip install failed.
    echo If hdbcli fails, see NOTE in requirements.txt
    pause & exit /b 1
)

echo [4/5] Installing root Node packages (Electron)...
npm install
if %errorlevel% neq 0 ( echo [ERROR] npm install failed & pause & exit /b 1 )

echo [5/5] Installing frontend packages and building...
cd frontend
npm install
npm run build
cd ..
if %errorlevel% neq 0 ( echo [ERROR] frontend build failed & pause & exit /b 1 )

echo.
echo [OK] Setup complete.
echo.
echo Next: copy .env.example to .env and fill in your HANA DB credentials.
echo Then run:  start.bat
echo.
pause
