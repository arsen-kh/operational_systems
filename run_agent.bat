@echo off
rem Запуск агента на целевом ПК.
rem Использование:  run_agent.bat [ip-сервера] [порт]
rem По умолчанию: 127.0.0.1 9009
cd /d "%~dp0"
set HOST=%1
set PORT=%2
if "%HOST%"=="" set HOST=127.0.0.1
if "%PORT%"=="" set PORT=9009
python client\agent.py %HOST% %PORT%
pause
