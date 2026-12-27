@echo off
rem Pauses both runs: they save and leave the graphics card within about ten seconds, and stay paused, also after a restart, until go-on.cmd.
rem It stands in a folder of its own beside the run's checkout, whose name is in checkout.txt here: a new file inside the checkout would keep a job from starting again.
rem Another file may `call` it. An argument, any, leaves out the last "press a key".
setlocal
set "NAME="
set /p NAME=<"%~dp0checkout.txt"
set "TREE=%~dp0..\%NAME%"
set "RUNS=%TREE%\runs\2026-12-27-gunhed-longer"
"%RUNS%\.venv\Scripts\python.exe" -I -B "%TREE%\experiments\2026-12-27-gunhed-longer\src\boss\control.py" pause "%RUNS%\state"
set CODE=%ERRORLEVEL%
if "%~1"=="" pause
exit /b %CODE%
