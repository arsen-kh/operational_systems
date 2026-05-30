@echo off
rem Запуск агента на целевом ПК.
rem Использование:  run_agent.bat [ip-сервера] [порт]
rem По умолчанию: 127.0.0.1 9009

cd /d "%~dp0"
set HOST=%1
set PORT=%2
if "%HOST%"=="" set HOST=127.0.0.1
if "%PORT%"=="" set PORT=9009

rem --- Проверка прав администратора ---
net session >nul 2>&1
if %errorlevel% == 0 goto :run

rem Нет прав — перезапустить с UAC-повышением
echo [UAC] Запрос прав администратора для завершения процессов...
powershell -Command "Start-Process cmd -ArgumentList '/c cd /d \"%~dp0\" && python client\agent.py %HOST% %PORT% && pause' -Verb RunAs -WorkingDirectory '%~dp0'"
exit /b

:run
python client\agent.py %HOST% %PORT%
pause
