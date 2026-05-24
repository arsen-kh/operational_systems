// filecopy.dll — DLL с собственной графической формой.
// Экспортирует ShowCopyForm(): открывает окно с полями «Источник» и «Приёмник»
// и кнопкой «Копировать», которая копирует файл/папку средствами WinAPI.
//
// Сборка: см. build.bat.

#include <windows.h>
#include <shellapi.h>

static HWND hSrc, hDst;

// Копирование через SHFileOperation (умеет и файлы, и папки).
static void DoCopy(HWND hwnd) {
    wchar_t src[MAX_PATH] = {0};
    wchar_t dst[MAX_PATH] = {0};
    GetWindowTextW(hSrc, src, MAX_PATH);
    GetWindowTextW(hDst, dst, MAX_PATH);

    // строки SHFileOperation должны заканчиваться двойным нулём
    wchar_t from[MAX_PATH + 1] = {0};
    wchar_t to[MAX_PATH + 1] = {0};
    lstrcpynW(from, src, MAX_PATH);
    lstrcpynW(to, dst, MAX_PATH);

    SHFILEOPSTRUCTW op = {0};
    op.hwnd = hwnd;
    op.wFunc = FO_COPY;
    op.pFrom = from;
    op.pTo = to;
    op.fFlags = FOF_NOCONFIRMMKDIR;

    int res = SHFileOperationW(&op);
    MessageBoxW(hwnd, res == 0 ? L"Копирование завершено" : L"Ошибка копирования",
                L"filecopy.dll", res == 0 ? MB_ICONINFORMATION : MB_ICONERROR);
}

static LRESULT CALLBACK WndProc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
    switch (msg) {
    case WM_CREATE:
        CreateWindowW(L"static", L"Источник:", WS_CHILD | WS_VISIBLE,
                      10, 12, 70, 20, hwnd, NULL, NULL, NULL);
        hSrc = CreateWindowW(L"edit", L"", WS_CHILD | WS_VISIBLE | WS_BORDER,
                             90, 10, 280, 22, hwnd, NULL, NULL, NULL);
        CreateWindowW(L"static", L"Приёмник:", WS_CHILD | WS_VISIBLE,
                      10, 42, 70, 20, hwnd, NULL, NULL, NULL);
        hDst = CreateWindowW(L"edit", L"", WS_CHILD | WS_VISIBLE | WS_BORDER,
                             90, 40, 280, 22, hwnd, NULL, NULL, NULL);
        CreateWindowW(L"button", L"Копировать", WS_CHILD | WS_VISIBLE,
                      150, 75, 100, 28, hwnd, (HMENU)1, NULL, NULL);
        break;
    case WM_COMMAND:
        if (LOWORD(wp) == 1) DoCopy(hwnd);
        break;
    case WM_DESTROY:
        PostQuitMessage(0);
        break;
    default:
        return DefWindowProcW(hwnd, msg, wp, lp);
    }
    return 0;
}

extern "C" __declspec(dllexport) void ShowCopyForm() {
    const wchar_t* cls = L"FileCopyFormClass";
    WNDCLASSW wc = {0};
    wc.lpfnWndProc = WndProc;
    wc.hInstance = GetModuleHandleW(NULL);
    wc.lpszClassName = cls;
    wc.hCursor = LoadCursor(NULL, IDC_ARROW);
    RegisterClassW(&wc);

    HWND hwnd = CreateWindowW(cls, L"Копирование файлов (DLL)",
                              WS_OVERLAPPEDWINDOW & ~WS_THICKFRAME,
                              CW_USEDEFAULT, CW_USEDEFAULT, 400, 160,
                              NULL, NULL, wc.hInstance, NULL);
    ShowWindow(hwnd, SW_SHOW);
    UpdateWindow(hwnd);

    MSG msg;
    while (GetMessageW(&msg, NULL, 0, 0)) {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
}

BOOL APIENTRY DllMain(HMODULE, DWORD, LPVOID) {
    return TRUE;
}
