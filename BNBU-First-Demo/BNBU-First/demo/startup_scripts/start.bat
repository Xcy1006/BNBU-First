@echo off
setlocal
cd /d "%~dp0.." || exit /b 1
chcp 65001 >nul
if exist ".local-env.bat" call ".local-env.bat"

set "CHECK_PYTHON=import sys; sys.exit(not ((3, 11) <= sys.version_info[:2] <= (3, 14) and sys.maxsize > 2**32))"
set "BNBU_STARTED="
if defined BNBU_PYTHON (
    call :try_python "%BNBU_PYTHON%"
    if defined BNBU_STARTED goto finished
)
if defined VIRTUAL_ENV (
    call :try_python "%VIRTUAL_ENV%\Scripts\python.exe"
    if defined BNBU_STARTED goto finished
)
if defined CONDA_PREFIX (
    call :try_python "%CONDA_PREFIX%\python.exe"
    if defined BNBU_STARTED goto finished
)
call :try_python "%CD%\.venv-bnbu\Scripts\python.exe"
if defined BNBU_STARTED goto finished

for %%V in (3.11 3.12 3.13 3.14) do (
    py -%%V -B -c "%CHECK_PYTHON%" >nul 2>&1
    if not errorlevel 1 (
        py -%%V -B -u -m startup_scripts.bootstrap
        goto finished
    )
)
if exist "%USERPROFILE%\.conda\environments.txt" (
    for /f "usebackq delims=" %%E in ("%USERPROFILE%\.conda\environments.txt") do (
        call :try_python "%%E\python.exe"
        if defined BNBU_STARTED goto finished
    )
)
for %%P in (python python3) do (
    call :try_python "%%P"
    if defined BNBU_STARTED goto finished
)
echo Install 64-bit Python 3.11 from python.org and enable Add Python to PATH.
goto failed

:finished
if errorlevel 1 goto failed
exit /b 0

:failed
echo BNBU-First could not start. See the error above and the README.
pause
exit /b 1

:try_python
"%~1" -B -c "%CHECK_PYTHON%" >nul 2>&1
if errorlevel 1 exit /b 1
set "BNBU_STARTED=1"
"%~1" -B -u -m startup_scripts.bootstrap
exit /b %errorlevel%
