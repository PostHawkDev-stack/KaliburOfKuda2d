@echo off
rem KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
rem Sets up KaliburForge's own Python (python\maker) with PyTorch and the model libraries, and
rem fetches the models' small settings files. It asks before it downloads anything (several GB).
rem What it runs is written to logs\setup_maker.log.
setlocal
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY goto nopython
%PY% start_kalibur.py --maker-setup %*
set "RESULT=%errorlevel%"
echo.
pause
exit /b %RESULT%

:nopython
echo Python was not found on this computer.
echo Install Python 3.12 from https://www.python.org/downloads/ and tick "Add python.exe to PATH",
echo then run this again.
pause
exit /b 1
