@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul

cd /d "%~dp0"
set "ROOT=%cd%"
set "LOG=%ROOT%\build_pip.log"

echo ==========================================
echo  Build dos executaveis: struct.exe / struct_gui.exe
echo  Diretorio: %ROOT%
echo ==========================================

where py >nul 2>&1 && (set "PY=py -3") || (where python >nul 2>&1 && (set "PY=python"))
if not defined PY (
  echo [ERRO] Python nao encontrado no PATH. Instale Python 3.9+.
  goto :PAUSE
)

if not exist "%ROOT%\.venv\Scripts\python.exe" (
  echo [INFO] Criando venv em .venv ...
  %PY% -m venv ".venv" || (echo [ERRO] Falha ao criar venv. & goto :PAUSE)
)

set "VENV_PY=%ROOT%\.venv\Scripts\python.exe"

echo [INFO] Atualizando pip e instalando deps de runtime...
"%VENV_PY%" -m pip install --upgrade pip                      1>>"%LOG%" 2>&1
if exist "%ROOT%\requirements.txt" (
  "%VENV_PY%" -m pip install -r "%ROOT%\requirements.txt"     1>>"%LOG%" 2>&1
)
"%VENV_PY%" -m pip install --upgrade pyinstaller               1>>"%LOG%" 2>&1

echo [INFO] Limpando build/dist...
if exist "%ROOT%\build" rmdir /s /q "%ROOT%\build"
if exist "%ROOT%\dist"  rmdir /s /q "%ROOT%\dist"

echo [INFO] Gerando struct.exe (CLI+GUI)...
"%VENV_PY%" -m PyInstaller --onefile --clean ^
  --name struct ^
  --paths "%ROOT%" ^
  --distpath "%ROOT%\dist" ^
  --workpath "%ROOT%\build" ^
  --hidden-import yaml ^
  --collect-submodules yaml ^
  --add-data "struct_cli\assets;struct_cli\assets" ^
  "%ROOT%\struct_launcher.py" 1>>"%LOG%" 2>&1 || (echo [ERRO] PyInstaller falhou (struct). Veja %LOG%. & goto :PAUSE)

if exist "%ROOT%\struct_gui_launcher.py" (
  echo [INFO] Gerando struct_gui.exe ...
  "%VENV_PY%" -m PyInstaller --onefile --clean ^
    --name struct_gui ^
    --noconsole ^
    --paths "%ROOT%" ^
    --distpath "%ROOT%\dist" ^
    --workpath "%ROOT%\build" ^
    --hidden-import yaml ^
    --collect-submodules yaml ^
    --add-data "struct_cli\assets;struct_cli\assets" ^
    "%ROOT%\struct_gui_launcher.py" 1>>"%LOG%" 2>&1 || (echo [ERRO] PyInstaller falhou (gui). Veja %LOG%. & goto :PAUSE)
)

echo [OK] Binarios em: %ROOT%\dist
dir /b "%ROOT%\dist"
echo Log: %LOG%

:PAUSE
echo.
echo Pressione uma tecla para fechar...
pause >nul
endlocal