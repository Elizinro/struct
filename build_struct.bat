@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul

cd /d "%~dp0"
set "ROOT=%cd%"
set "LOG_PIP=%ROOT%\build_pip.log"
set "LOG_PYI=%ROOT%\build_pyi.log"

echo ==========================================
echo  Build dos executaveis: struct.exe / struct_gui.exe
echo  Diretorio: %ROOT%
echo ==========================================

rem --- Detecta Python ---
where py >nul 2>&1 && (set "PY=py -3") || (where python >nul 2>&1 && (set "PY=python"))
if not defined PY (
  echo [ERRO] Python nao encontrado no PATH. Instale Python 3.9+.
  goto :PAUSE
)

rem --- Venv ---
if not exist "%ROOT%\.venv\Scripts\python.exe" (
  echo [INFO] Criando venv em .venv ...
  %PY% -m venv ".venv" || (echo [ERRO] Falha ao criar venv. & goto :PAUSE)
)
set "VENV_PY=%ROOT%\.venv\Scripts\python.exe"

rem --- Garantir assets do pacote ---
if not exist "%ROOT%\struct_cli\assets" mkdir "%ROOT%\struct_cli\assets" >nul 2>&1
if not exist "%ROOT%\struct_cli\assets\__init__.py" (echo.>"%ROOT%\struct_cli\assets\__init__.py")
if not exist "%ROOT%\struct_cli\assets\default_struct.yml" (
  >"%ROOT%\struct_cli\assets\default_struct.yml" (
    echo includes: []
    echo excludes: ['.git/','node_modules/','target/','.venv/']
    echo selected_exts: ['.rs','.ts','.tsx','.py','.json','.toml','.yml','.yaml','.sh','.tf','.js','.jsx','.css','.php']
    echo max_bytes_per_file: 250000
    echo chunk:
    echo   max_chars: 2000
    echo   overlap: 200
    echo redact_secrets: true
  )
)

echo [INFO] Atualizando pip e instalando deps...
"%VENV_PY%" -m pip install --upgrade pip                          1>"%LOG_PIP%" 2>&1
"%VENV_PY%" -m pip install -U pyinstaller pyyaml                  1>>"%LOG_PIP%" 2>&1 || goto :ERR_PIP
if exist "%ROOT%\requirements.txt" (
  "%VENV_PY%" -m pip install -r "%ROOT%\requirements.txt"         1>>"%LOG_PIP%" 2>&1
)

echo [INFO] Limpando build/dist...
if exist "%ROOT%\build" rmdir /s /q "%ROOT%\build"
if exist "%ROOT%\dist"  rmdir /s /q "%ROOT%\dist"

echo [INFO] Gerando struct.exe ...
"%VENV_PY%" -m PyInstaller -y --onefile --clean ^
  --name struct ^
  --paths "%ROOT%" ^
  --distpath "%ROOT%\dist" ^
  --workpath "%ROOT%\build" ^
  --hidden-import yaml ^
  --hidden-import tkinter ^
  --hidden-import _tkinter ^
  --collect-all struct_cli ^
  --collect-submodules yaml ^
  --collect-data struct_cli ^
  --add-data "%ROOT%\struct_cli\assets;struct_cli\assets" ^
  "%ROOT%\struct_launcher.py" 1>"%LOG_PYI%" 2>&1 || goto :ERR_PYI

:: (Opcional) só se quiser um .exe separado da GUI:
if exist "%ROOT%\struct_gui_launcher.py" (
  echo [INFO] Gerando struct_gui.exe ...
  "%VENV_PY%" -m PyInstaller -y --onefile --clean ^
    --name struct_gui ^
    --noconsole ^
    --paths "%ROOT%" ^
    --distpath "%ROOT%\dist" ^
    --workpath "%ROOT%\build" ^
    --hidden-import yaml ^
    --hidden-import tkinter ^
    --collect-submodules yaml ^
    --collect-submodules struct_cli ^
    --collect-data struct_cli ^
    --add-data "%ROOT%\struct_cli\assets;struct_cli\assets" ^
    "%ROOT%\struct_gui_launcher.py" 1>>"%LOG_PYI%" 2>&1 || goto :ERR_PYI
)

if not exist "%ROOT%\dist\struct.exe" goto :ERR_NOEXE

echo [OK] Binarios em: %ROOT%\dist
dir /b "%ROOT%\dist"
echo Logs:
echo   %LOG_PIP%
echo   %LOG_PYI%
goto :PAUSE

:ERR_PIP
echo [ERRO] Falha ao instalar dependencias. Ultimas linhas:
powershell -NoProfile -Command "Get-Content -Path '%LOG_PIP%' -Tail 60"
goto :PAUSE

:ERR_PYI
echo [ERRO] PyInstaller falhou. Ultimas linhas:
powershell -NoProfile -Command "Get-Content -Path '%LOG_PYI%' -Tail 120"
goto :PAUSE

:ERR_NOEXE
echo [ERRO] Build terminou sem gerar o executavel. Log do PyInstaller:
powershell -NoProfile -Command "Get-Content -Path '%LOG_PYI%' -Tail 200"

:PAUSE
echo.
echo Pressione uma tecla para fechar...
pause >nul
endlocal