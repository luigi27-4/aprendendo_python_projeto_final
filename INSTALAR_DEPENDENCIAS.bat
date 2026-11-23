@echo off
setlocal
cd /d "%~dp0" || goto falha
set "VENV_PYTHON=.venv-build\Scripts\python.exe"

"%VENV_PYTHON%" -c "import sys; raise SystemExit(sys.version_info < (3, 12))" >nul 2>&1
if not errorlevel 1 goto instalar

echo Preparando o ambiente Python do projeto...
py -3.12 -c "import sys" >nul 2>&1
if not errorlevel 1 (
    py -3.12 -m venv .venv-build
    if errorlevel 1 goto falha
    goto instalar
)
python -c "import sys; raise SystemExit(sys.version_info < (3, 12))" >nul 2>&1
if errorlevel 1 (
    echo Python 3.12 ou superior nao encontrado. Instale pelo site python.org.
    goto falha
)
python -m venv .venv-build
if errorlevel 1 goto falha

:instalar
"%VENV_PYTHON%" -m pip --version >nul 2>&1
if errorlevel 1 (
    "%VENV_PYTHON%" -m ensurepip --upgrade
    if errorlevel 1 goto falha
)
echo Instalando as dependencias do MyOllama Mobile...
"%VENV_PYTHON%" -m pip --disable-pip-version-check install "flet[all]==1.1.2"
if errorlevel 1 goto falha
"%VENV_PYTHON%" -m pip check
if errorlevel 1 goto falha
"%VENV_PYTHON%" -c "import flet, flet_cli, flet_desktop, sqlite3"
if errorlevel 1 goto falha
echo.
echo Dependencias prontas. Abra INICIAR.bat para testar o aplicativo.
if /i not "%~1"=="--sem-pausa" pause
exit /b 0

:falha
echo.
echo A instalacao falhou. Confira a mensagem acima.
if /i not "%~1"=="--sem-pausa" pause
exit /b 1
