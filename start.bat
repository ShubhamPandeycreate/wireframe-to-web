@echo off
setlocal
cd /d "%~dp0"
title wireframe-to-web launcher

echo.
echo  Wireframe to Web - starting up
echo  ------------------------------

REM ---------------------------------------------------------------- Python
where python >nul 2>nul
if errorlevel 1 (
    echo  [X] Python was not found on PATH.
    echo      Install Python 3.11+ and tick "Add python.exe to PATH".
    goto :fail
)

REM ---------------------------------------------------------------- Node
where npm >nul 2>nul
if errorlevel 1 (
    if exist "%ProgramFiles%\nodejs\npm.cmd" set "PATH=%ProgramFiles%\nodejs;%PATH%"
)
where npm >nul 2>nul
if errorlevel 1 (
    echo  [X] Node.js / npm was not found on PATH.
    echo      Install it with:  winget install OpenJS.NodeJS.LTS
    echo      then open a NEW terminal so PATH is refreshed.
    goto :fail
)

REM ------------------------------------------------- backend virtualenv
if not exist "backend\.venv\Scripts\python.exe" (
    echo  ==^> Creating backend virtualenv ^(first run only^)...
    python -m venv backend\.venv
    if errorlevel 1 goto :fail
    echo  ==^> Installing backend dependencies...
    backend\.venv\Scripts\python.exe -m pip install -q -r backend\requirements.txt
    if errorlevel 1 goto :fail
)

REM ------------------------------------------------------------ .env file
if not exist "backend\.env" (
    copy "backend\.env.example" "backend\.env" >nul
    echo.
    echo  [!] Created backend\.env from the example.
    echo      Without a GEMINI_API_KEY the app runs in DEMO MODE and returns
    echo      the same canned component for every sketch. Get a free key at
    echo      https://aistudio.google.com/apikey
    echo.
)

REM ------------------------------------------------- frontend dependencies
if not exist "frontend\node_modules" (
    echo  ==^> Installing frontend dependencies ^(first run only^)...
    REM Called as a subroutine, not inlined: %errorlevel% inside a
    REM parenthesised block expands when the block is parsed, which is
    REM before npm has had a chance to run.
    call :npm_install
    if errorlevel 1 goto :fail
)

REM ------------------------------------------------------------- servers
echo  ==^> Backend   http://127.0.0.1:8000
start "wireframe-to-web backend" /d "%~dp0backend" cmd /k .venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

echo  ==^> Frontend  http://localhost:5173
start "wireframe-to-web frontend" /d "%~dp0frontend" cmd /k npm run dev

echo.
echo  Waiting for the dev server to come up...
REM ping, not timeout: timeout aborts when stdin is redirected (CI, task runners)
ping -n 7 127.0.0.1 >nul
start "" http://localhost:5173

echo.
echo  Both servers are running in their own windows.
echo  Close those windows (or press Ctrl+C in them) to stop.
echo.
exit /b 0

:npm_install
pushd frontend
call npm install --no-audit --no-fund
set "RC=%errorlevel%"
popd
exit /b %RC%

:fail
echo.
echo  Startup failed - see the message above.
echo.
pause
exit /b 1
