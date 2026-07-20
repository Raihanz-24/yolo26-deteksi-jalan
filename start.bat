@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python tidak ditemukan. Install Python dari https://www.python.org/downloads/ lalu centang Add Python to PATH.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Membuat virtual environment...
  python -m venv .venv
  if errorlevel 1 goto :error
)
echo Memastikan dependency terpasang...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :error
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :error
if not exist ".env" copy /Y ".env.example" ".env" >nul
echo Menjalankan aplikasi pada http://127.0.0.1:5000
".venv\Scripts\python.exe" run.py
exit /b 0
:error
echo.
echo Gagal menyiapkan aplikasi. Periksa koneksi internet dan instalasi Python.
pause
exit /b 1
