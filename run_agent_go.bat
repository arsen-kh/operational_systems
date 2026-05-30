@echo off
rem Запуск Go-агента на целевом ПК.
rem Использование:  run_agent_go.bat [ip-сервера] [порт]
rem По умолчанию: 127.0.0.1 9009
cd /d "%~dp0"

set HOST=%1
set PORT=%2
if "%HOST%"=="" set HOST=127.0.0.1
if "%PORT%"=="" set PORT=9009

echo [build] Сборка Go-агента...
cd agent_go
go build -o agent.exe . 2>&1
if %ERRORLEVEL% neq 0 (
    echo [!] Ошибка сборки. Убедитесь что Go установлен: https://go.dev/dl/
    pause
    exit /b 1
)
cd ..
echo [ok] Собран: agent_go\agent.exe
echo.
echo [run] Запуск агента -^> %HOST%:%PORT%
agent_go\agent.exe %HOST% %PORT%
pause
