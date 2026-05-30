@echo off
:: Скрытый запуск агента
:: Этот скрипт сам подставит нужный IP адрес сервера
set SERVER_IP=192.168.0.53
set PORT=9009

echo [Client] Connecting to %SERVER_IP%:%PORT%...
start /b agent.exe %SERVER_IP% %PORT%
