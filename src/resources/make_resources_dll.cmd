@echo off
cd /d %~dp0

python -m winapp.tools.rc_compile resources.rc ..\resources.dll
if "%ERRORLEVEL%" NEQ "0" (
	pause
	exit /b
)

python -m winapp.tools.make_resources_h . ..
if "%ERRORLEVEL%" NEQ "0" pause
