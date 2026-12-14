@echo off
setlocal
cd /d "%~dp0"

rem Use the project's Python when present; otherwise use py -3 or python.
rem Override with:  set MOM2D_PYTHON=C:\path\to\python.exe
set "PYTHON_EXE=%MOM2D_PYTHON%"
if not defined PYTHON_EXE (
  if exist "C:\Python\WPy64-31150\python-3.11.5.amd64\python.exe" (
    set "PYTHON_EXE=C:\Python\WPy64-31150\python-3.11.5.amd64\python.exe"
  )
)
if not defined PYTHON_EXE (
  for /f "delims=" %%P in ('where py.exe 2^>nul') do (
    if not defined PYTHON_EXE set "PYTHON_EXE=%%P"
  )
)
if not defined PYTHON_EXE (
  for /f "delims=" %%P in ('where python.exe 2^>nul') do (
    if not defined PYTHON_EXE set "PYTHON_EXE=%%P"
  )
)
if not defined PYTHON_EXE (
  echo.
  echo Could not find Python. Install Python 3.10+ and Matplotlib.
  echo Or set MOM2D_PYTHON to a python.exe path before running this file.

  echo.
  pause
  exit /b 1
)

set "PYTHONPATH=%~dp0src;%PYTHONPATH%"
echo Starting mom2d GUI with "%PYTHON_EXE%"
"%PYTHON_EXE%" -m mom2d.gui %*
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" (
  echo.
  echo mom2d GUI exited with code %RC%.
  pause
)
exit /b %RC%
