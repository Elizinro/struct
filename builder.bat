rem
pushd "%ROOT%"
"%VENV_PY%" -m PyInstaller ^
  --onefile ^
  --clean ^
  --name struct ^
  --distpath "%ROOT%dist" ^
  --workpath "%ROOT%build" ^
  "%ROOT%struct_launcher.py" || (popd & echo [ERRO] PyInstaller falhou (struct). & exit /b 1)
popd

rem
if exist "%ROOT%struct_gui_launcher.py" (
  pushd "%ROOT%"
  "%VENV_PY%" -m PyInstaller ^
    --onefile ^
    --clean ^
    --name struct_gui ^
    --noconsole ^
    --distpath "%ROOT%dist" ^
    --workpath "%ROOT%build" ^
    "%ROOT%struct_gui_launcher.py" || (popd & echo [ERRO] PyInstaller falhou (gui). & exit /b 1)
  popd
)