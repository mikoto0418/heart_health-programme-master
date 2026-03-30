@echo off
setlocal EnableExtensions EnableDelayedExpansion

set "ROOT_DIR=%~dp0"
set "BACKEND_DIR=%ROOT_DIR%backend"
set "FRONTEND_DIR=%ROOT_DIR%frontend"

if not exist "%BACKEND_DIR%\" (
  echo [ERROR] backend directory not found: "%BACKEND_DIR%"
  pause
  exit /b 1
)

if not exist "%FRONTEND_DIR%\" (
  echo [ERROR] frontend directory not found: "%FRONTEND_DIR%"
  pause
  exit /b 1
)

where npm >nul 2>nul
if errorlevel 1 (
  echo [ERROR] npm not found. Please install Node.js 18+ first.
  pause
  exit /b 1
)

set "BACKEND_RUN_CMD="
if exist "%BACKEND_DIR%\.venv\Scripts\python.exe" (
  set "BACKEND_RUN_CMD=call .venv\Scripts\activate.bat && python bootstrap_database.py && python run.py"
) else (
  where py >nul 2>nul
  if not errorlevel 1 (
    set "BACKEND_RUN_CMD=py -3 bootstrap_database.py && py -3 run.py"
  ) else (
    where python >nul 2>nul
    if not errorlevel 1 (
      set "BACKEND_RUN_CMD=python bootstrap_database.py && python run.py"
    )
  )
)

if not defined BACKEND_RUN_CMD (
  echo [ERROR] Python runtime not found ^(python or py^).
  pause
  exit /b 1
)

if exist "%FRONTEND_DIR%\node_modules\" (
  set "FRONTEND_RUN_CMD=npm run dev:h5"
) else (
  set "FRONTEND_RUN_CMD=npm install && npm run dev:h5"
)

if /i "%~1"=="--dry-run" (
  set "BACKEND_RUN_PRINT=%BACKEND_RUN_CMD:&=^&%"
  set "FRONTEND_RUN_PRINT=%FRONTEND_RUN_CMD:&=^&%"
  echo [DRY-RUN] Backend command:
  echo   cd /d "%BACKEND_DIR%" ^&^& !BACKEND_RUN_PRINT!
  echo [DRY-RUN] Frontend command:
  echo   cd /d "%FRONTEND_DIR%" ^&^& !FRONTEND_RUN_PRINT!
  endlocal
  exit /b 0
)

echo [INFO] Starting backend...
start "HeartHealth Backend" cmd /k "cd /d ""%BACKEND_DIR%"" && %BACKEND_RUN_CMD%"

echo [INFO] Starting frontend...
start "HeartHealth Frontend" cmd /k "cd /d ""%FRONTEND_DIR%"" && %FRONTEND_RUN_CMD%"

echo.
echo [DONE] Started.
echo Backend: http://127.0.0.1:5000
echo Frontend: check URL from frontend terminal output.
echo.
echo Close the two spawned terminal windows to stop services.
endlocal
exit /b 0
