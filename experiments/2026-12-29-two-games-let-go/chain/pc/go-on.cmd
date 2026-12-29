@echo off
rem Lets both runs go on after pause.cmd. They are back on the graphics card in about a minute.
rem It finds the run by its own place in the checkout. Another file may `call` it. An argument, any, leaves out the last "press a key".
setlocal
set "RUNS=%~dp0..\..\..\..\runs\2026-12-28-two-games-pull-stays"
"%RUNS%\.venv\Scripts\python.exe" -I -B "%~dp0..\..\src\boss\control.py" go-on "%RUNS%\state"
set CODE=%ERRORLEVEL%
if "%~1"=="" pause
exit /b %CODE%
