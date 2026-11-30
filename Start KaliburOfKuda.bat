@echo off
rem KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
rem Starts KaliburOfKuda 2D: the control window, and the output window OBS captures.
rem start_kalibur.py finds a Python that has what the program needs.
setlocal
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY goto nopython
%PY% start_kalibur.py %*
if errorlevel 1 pause
exit /b %errorlevel%

:nopython
echo Python was not found on this computer.
echo Install Python 3.12 from https://www.python.org/downloads/ and tick "Add python.exe to PATH",
echo then run this again.
pause
exit /b 1
