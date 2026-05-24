@echo off
rem Сборка hook.dll. MSVC (из "x64 Native Tools Command Prompt"):
cl /LD /EHsc hook.cpp /Fe:hook.dll user32.lib /link /DEF:hook.def
rem MinGW:
rem g++ -shared -o hook.dll hook.cpp -luser32 -Wl,--kill-at
