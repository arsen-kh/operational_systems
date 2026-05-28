@echo off
rem Запуск Панели администратора (сервер). Слушает порт 9009.
cd /d "%~dp0"
python server\main.py
pause
