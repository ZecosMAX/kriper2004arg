@echo off
setlocal DisableDelayedExpansion
set "PYTHONIOENCODING=utf-8"
set "readerPython=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%readerPython%" set "readerPython=python.exe"
if "%~1"=="" (
  "%readerPython%" -B "%~dp0frame_reader.py" --size 32
) else (
  "%readerPython%" -B "%~dp0frame_reader.py" --size 32 "%~f1"
)
set "result=%ERRORLEVEL%"
echo.
pause
exit /b %result%
