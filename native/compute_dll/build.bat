@echo off
rem Сборка compute.dll. Вариант 1 — MSVC (из "x64 Native Tools Command Prompt"):
cl /LD /EHsc compute.cpp /Fe:compute.dll
rem Вариант 2 — MinGW:
rem g++ -shared -o compute.dll compute.cpp
