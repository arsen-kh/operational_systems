@echo off
echo [build] Сборка Go-агента...
cd /d "%~dp0agent_go"
go build -o agent.exe . 2>&1
if %ERRORLEVEL% neq 0 (
    echo [!] Ошибка сборки. Убедитесь что Go установлен: https://go.dev/dl/
    pause
    exit /b 1
)
cd ..
echo [ok] Собран: agent_go\agent.exe
echo.
echo [run] Запуск агента -> %1 %2
agent_go\agent.exe %1 %2
