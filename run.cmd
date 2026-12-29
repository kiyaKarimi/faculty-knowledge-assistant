@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" scripts\launch.py %*
    goto :finish
)
for %%V in (313 312 311) do (
    if exist "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" (
        "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" -c "import sys; assert sys.version_info >= (3,11)" >nul 2>nul
        if not errorlevel 1 (
            "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" scripts\launch.py %*
            goto :finish
        )
    )
)
py -3 -c "import sys; assert sys.version_info >= (3,11)" >nul 2>nul
if not errorlevel 1 (
    py -3 scripts\launch.py %*
    goto :finish
)
python -c "import sys; assert sys.version_info >= (3,11)" >nul 2>nul
if not errorlevel 1 (
    python scripts\launch.py %*
    goto :finish
)
echo Python 3.11 or newer is required. Install it first.
exit /b 1
:finish
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" (
    echo Launch failed. See the error above.
    pause
)
exit /b %RESULT%
