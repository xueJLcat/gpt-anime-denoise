@echo off
setlocal
if defined DENOISE_PYTHON (
    "%DENOISE_PYTHON%" "%~dp0manage_env.py" %*
    goto done
)
where py >nul 2>nul
if errorlevel 1 goto python
py -3 "%~dp0manage_env.py" %*
goto done
:python
python "%~dp0manage_env.py" %*
:done
set "RESULT=%errorlevel%"
if not "%RESULT%"=="0" if "%~1"=="" pause
exit /b %RESULT%
