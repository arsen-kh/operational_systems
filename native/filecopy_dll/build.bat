@echo off
rem Сборка filecopy.dll. MSVC (из "x64 Native Tools Command Prompt"):
cl /LD /EHsc filecopy.cpp /Fe:filecopy.dll user32.lib shell32.lib gdi32.lib
rem MinGW:
rem g++ -shared -o filecopy.dll filecopy.cpp -luser32 -lshell32 -lgdi32
