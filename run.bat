@echo off
chcp 65001 > nul
SET PATH=C:\Program Files\nodejs\;%PATH%

:: Kill previous server processes to avoid port conflicts
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000 " ^| findstr "LISTENING"') do (
    powershell -Command "Stop-Process -Id %%a -Force -ErrorAction SilentlyContinue" > nul 2>&1
)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":3001 " ^| findstr "LISTENING"') do (
    powershell -Command "Stop-Process -Id %%a -Force -ErrorAction SilentlyContinue" > nul 2>&1
)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":9000 " ^| findstr "LISTENING"') do (
    powershell -Command "Stop-Process -Id %%a -Force -ErrorAction SilentlyContinue" > nul 2>&1
)

curl -s http://localhost:11434/api/tags > nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [!] Ollama not running. Install from https://ollama.com then run: ollama serve
    echo [!] Continue without LLM? Press any key...
    pause > nul
)

echo [1/4] Starting STT Server (port 9000)...
start "STT Server (9000)" cmd /k "cd /d %~dp0STT && ..\venv\Scripts\python main.py"

echo [2/4] Starting Backend Server (port 3001)...
start "Backend Server (3001)" cmd /k "cd /d %~dp0server && ..\venv\Scripts\python main.py"

echo [3/4] Starting Frontend (port 5173)...
start "Frontend (5173)" cmd /k "cd /d %~dp0 && "C:\Program Files\nodejs\npm.cmd" run dev"

echo [4/4] Starting ML Server (port 8000)...
echo.
echo   ML     : http://localhost:8000
echo   Backend: http://localhost:3001
echo   STT    : http://localhost:9000
echo   Front  : http://localhost:5173
echo.
venv\Scripts\python.exe app.py
