@echo off
:: ============================================================
::  SysAdmin Panel — единый лаунчер
::  Запускает: сервер (PyQt5 GUI) + Go-агент
::  Автоматически запрашивает права администратора через UAC.
:: ============================================================
setlocal

set HOST=%1
set PORT=%2
if "%HOST%"=="" set HOST=127.0.0.1
if "%PORT%"=="" set PORT=9009

:: --- Проверка прав администратора ---
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo [UAC] Запрос прав администратора...
    powershell -NoProfile -Command ^
        "Start-Process cmd -ArgumentList '/c \"\"%~f0\"\" %HOST% %PORT%' -Verb RunAs -WorkingDirectory '%~dp0'"
    exit /b
)

:: --- Мы уже администратор ---
cd /d "%~dp0"
echo.
echo  ================================================
echo   SysAdmin Panel - запуск...
echo  ================================================
echo.

:: --- Собрать Go-агента (если нужно) ---
echo [1/3] Сборка Go-агента...
cd agent_go
go build -o agent.exe . >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] Ошибка сборки Go-агента. Убедитесь что Go установлен: https://go.dev/dl/
    pause
    exit /b 1
)
cd ..
echo [ok] agent_go\agent.exe готов

:: --- Запустить сервер в отдельном окне ---
echo [2/3] Запуск сервера...
start "SysAdmin Server" cmd /c "python server\main.py"

:: --- Небольшая пауза, чтобы сервер успел открыть порт ---
timeout /t 2 /nobreak >nul

:: --- Запустить Go-агента в отдельном окне ---
echo [3/3] Запуск Go-агента -^> %HOST%:%PORT%
start "SysAdmin Agent (Go)" cmd /c "agent_go\agent.exe %HOST% %PORT% & pause"

echo.
echo [ok] Всё запущено! Можно закрыть это окно.
echo.
timeout /t 3 /nobreak >nul
