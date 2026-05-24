// hook.dll — глобальная ловушка клавиатуры (WH_KEYBOARD_LL).
//
// Экспортирует:
//   InstallHook()    — поставить хук (в отдельном потоке с циклом сообщений);
//   UninstallHook()  — снять хук;
//   GetKeyCount()    — сколько нажатий перехвачено;
//   GetLastKey()     — код последней нажатой клавиши (VK).
//
// Агент загружает DLL через ctypes, ставит хук, периодически читает статистику
// и отправляет её на сервер. Сборка: см. build.bat.

#include <windows.h>

static HHOOK g_hook = NULL;
static volatile long g_count = 0;
static volatile int  g_lastKey = 0;
static DWORD g_threadId = 0;

// процедура ловушки: считает нажатия клавиш
static LRESULT CALLBACK KeyboardProc(int code, WPARAM wParam, LPARAM lParam) {
    if (code == HC_ACTION && (wParam == WM_KEYDOWN || wParam == WM_SYSKEYDOWN)) {
        KBDLLHOOKSTRUCT* kb = (KBDLLHOOKSTRUCT*)lParam;
        InterlockedIncrement(&g_count);
        g_lastKey = (int)kb->vkCode;
    }
    return CallNextHookEx(g_hook, code, wParam, lParam);
}

// поток с циклом сообщений (нужен низкоуровневой ловушке)
static DWORD WINAPI HookThread(LPVOID) {
    g_hook = SetWindowsHookExW(WH_KEYBOARD_LL, KeyboardProc, GetModuleHandleW(NULL), 0);
    MSG msg;
    while (GetMessageW(&msg, NULL, 0, 0)) {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
    return 0;
}

extern "C" {

__declspec(dllexport) void InstallHook() {
    if (g_hook) return;
    g_count = 0;
    g_lastKey = 0;
    CreateThread(NULL, 0, HookThread, NULL, 0, &g_threadId);
}

__declspec(dllexport) void UninstallHook() {
    if (g_hook) {
        UnhookWindowsHookEx(g_hook);
        g_hook = NULL;
    }
    if (g_threadId) {
        PostThreadMessageW(g_threadId, WM_QUIT, 0, 0);
        g_threadId = 0;
    }
}

__declspec(dllexport) long GetKeyCount() {
    return g_count;
}

__declspec(dllexport) int GetLastKey() {
    return g_lastKey;
}

} // extern "C"

BOOL APIENTRY DllMain(HMODULE, DWORD, LPVOID) {
    return TRUE;
}
