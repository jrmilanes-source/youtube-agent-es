@echo off
chcp 65001 >nul
title Estudio Infantil
cd /d "%~dp0"
set "CASA=%LOCALAPPDATA%\EstudioInfantil"
set "ESTUDIO_DATOS=%CASA%\datos"
set "UV_CACHE_DIR=%CASA%\cache"
set "UV_PYTHON_INSTALL_DIR=%CASA%\python"
set "PY=%CASA%\entorno\Scripts\python.exe"
set PYTHONUTF8=1

if not exist "estudio\__main__.py" (
  echo.
  echo  Primero hay que descomprimir la carpeta:
  echo  boton derecho sobre el ZIP, "Extraer todo", y abre este archivo desde la carpeta nueva.
  echo.
  pause
  exit /b 1
)

if exist "%PY%" (
  fc /b requirements.txt "%CASA%\instalado.txt" >nul 2>&1 && goto abrir
)

echo.
echo  Preparando el estudio. Solo se hace la primera vez y tarda unos minutos.
echo  No cierres esta ventana.
echo.
if not exist "%CASA%" mkdir "%CASA%"
if not exist "%CASA%\uv\uv.exe" (
  mkdir "%CASA%\uv" 2>nul
  "%SystemRoot%\System32\curl.exe" -fL --retry 5 --ssl-revoke-best-effort -o "%CASA%\uv\uv.zip" "https://github.com/astral-sh/uv/releases/download/0.11.32/uv-x86_64-pc-windows-msvc.zip" || goto fallo
  "%SystemRoot%\System32\tar.exe" -xf "%CASA%\uv\uv.zip" -C "%CASA%\uv" || goto fallo
  del "%CASA%\uv\uv.zip"
)
if not exist "%CASA%\uv\uv.exe" goto fallo
if not exist "%PY%" "%CASA%\uv\uv.exe" venv --clear --managed-python --python 3.12 "%CASA%\entorno" || goto fallo
"%CASA%\uv\uv.exe" pip install --python "%PY%" -r requirements.txt || goto fallo
copy /y requirements.txt "%CASA%\instalado.txt" >nul
rmdir /s /q "%CASA%\cache" >nul 2>&1

:abrir
"%PY%" -m estudio %*
if errorlevel 1 goto fallo
exit /b 0

:fallo
echo.
echo  No se ha podido abrir. Comprueba que hay internet y espacio en el disco (15 GB)
echo  y vuelve a hacer doble clic: seguira por donde iba.
echo.
pause
exit /b 1
