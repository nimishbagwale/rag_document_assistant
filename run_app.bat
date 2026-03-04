@echo off
REM Activate Python environment
call "D:\Study\SELF\Projects\RAG project\rag_env\Scripts\Activate.bat"

REM Start backend in a new window
start "" cmd /k "cd /d "D:\Study\SELF\Projects\RAG project\backend" && uvicorn api:app --host 127.0.0.1 --port 8000"

REM Wait for backend to respond before launching Electron
echo Waiting for backend to start...
timeout /t 30 /nobreak

REM Launch Electron from production build
cd /d "D:\Study\SELF\Projects\RAG project\frontend"
call npm run build
start "" node_modules\.bin\electron.cmd .