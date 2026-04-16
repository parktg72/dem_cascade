@echo off
chcp 65001 > nul
setlocal

echo =============================================
echo  Cascade of Care 시작
echo =============================================

REM --- Check .venv ---
if not exist .venv\Scripts\python.exe (
    echo.
    echo [ERROR] .venv 폴더가 없습니다.
    echo 먼저 setup.bat을 실행하세요.
    echo.
    pause & exit /b 1
)

REM --- Check .env ---
if not exist .env (
    echo [주의] .env 파일이 없습니다. DB 연결은 앱 내에서 수동으로 입력해야 합니다.
)

REM --- Start backend ---
echo [1/2] 백엔드 서버 시작 중...
start "Cascade Backend" /min .venv\Scripts\python.exe -m uvicorn backend.main:app --port 8765 --workers 1

REM --- Wait for backend health ---
echo [2/2] 백엔드 준비 대기 중...
set RETRIES=0
:healthcheck
if %RETRIES% geq 15 (
    echo.
    echo [ERROR] 백엔드 서버가 시작되지 않았습니다.
    echo 가능한 원인:
    echo   - 포트 8765가 이미 사용 중
    echo   - Python 패키지 누락 (setup.bat 재실행)
    echo   - .venv 손상 (.venv 삭제 후 setup.bat 재실행)
    echo.
    echo 수동 확인: .venv\Scripts\python.exe -m uvicorn backend.main:app --port 8765
    pause & exit /b 1
)
timeout /t 2 /nobreak > nul
powershell -Command "try { $r = Invoke-WebRequest -Uri http://localhost:8765/api/db/test -UseBasicParsing -TimeoutSec 2; exit 0 } catch { exit 1 }" > nul 2>&1
if %errorlevel% neq 0 (
    set /a RETRIES+=1
    goto healthcheck
)

echo [OK] 백엔드 준비 완료
echo.
echo Electron 앱을 시작합니다...
npx electron .
