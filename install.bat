@echo off
rem Установка зависимостей (выполнить один раз). Нужен установленный Python с pip.
cd /d "%~dp0"
python -m pip install -r requirements.txt
pause
