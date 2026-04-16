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
    echo [ERROR] Python 3.12이 설치되어 있지 않습니다.
    echo 다운로드: https://www.python.org/downloads/release/python-3120/
    echo 설치 시 "Add to PATH" 옵션을 반드시 체크하세요.
    pause & exit /b 1
)
echo [OK] Python 3.12 확인

REM --- Check Node ---
node --version > nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js가 설치되어 있지 않습니다.
    echo 다운로드: https://nodejs.org/
    echo 설치 후 터미널을 다시 열어주세요.
    pause & exit /b 1
)
echo [OK] Node.js 확인

echo.
echo [1/5] Python 가상환경 생성 중...
python -m venv .venv
if %errorlevel% neq 0 (
    echo [ERROR] 가상환경 생성 실패. Python 설치 상태를 확인하세요.
    pause & exit /b 1
)

echo [2/5] pip 업그레이드 중...
.venv\Scripts\python.exe -m pip install --upgrade pip

echo [3/5] Python 패키지 설치 중...
.venv\Scripts\pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Python 패키지 설치 실패.
    echo hdbcli 설치 오류 시: SAP HANA Client에서 직접 설치하세요.
    echo   .venv\Scripts\pip install "C:\path\to\hdbcli-X.X.X.whl"
    pause & exit /b 1
)

echo [4/5] Electron 패키지 설치 중...
call npm install
if %errorlevel% neq 0 (
    echo [ERROR] npm install 실패. Node.js 설치를 확인하세요.
    pause & exit /b 1
)

echo [5/5] 프론트엔드 빌드 중...
cd frontend
call npm install
call npm run build
cd ..
if %errorlevel% neq 0 (
    echo [ERROR] 프론트엔드 빌드 실패. 오류 메시지를 확인하세요.
    pause & exit /b 1
)

echo.
echo =============================================
echo  [OK] 설치 완료
echo =============================================
echo.
if not exist .env (
    echo [주의] .env 파일이 없습니다.
    echo .env.example을 .env로 복사한 뒤 HANA DB 접속 정보를 입력하세요.
    echo   copy .env.example .env
    echo.
)
echo 다음 단계: start.bat 실행
echo.
pause
