@echo off
setlocal
pushd "%~dp0"
where py.exe >nul 2>nul
if errorlevel 1 (
  python build.py
) else (
  py -3 build.py
)
set "result=%errorlevel%"
if not "%result%"=="0" (
  echo Build failed. Check Python and the source files.
) else (
  echo Offline HTML is ready in dist.
)
popd
exit /b %result%
