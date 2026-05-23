// compute.dll — вычислительный плагин.
// Экспортирует несколько функций, которые агент вызывает через LoadLibrary/GetProcAddress.
//
// Сборка: см. build.bat (MSVC cl или MinGW gcc).

#include <windows.h>

extern "C" {

// сложение двух целых
__declspec(dllexport) int add(int a, int b) {
    return a + b;
}

// умножение двух целых
__declspec(dllexport) int mul(int a, int b) {
    return a * b;
}

// факториал n (как 64-битное число)
__declspec(dllexport) long long factorial(int n) {
    long long r = 1;
    for (int i = 2; i <= n; ++i) r *= i;
    return r;
}

// площадь круга по радиусу
__declspec(dllexport) double circle_area(double radius) {
    return 3.14159265358979323846 * radius * radius;
}

} // extern "C"

BOOL APIENTRY DllMain(HMODULE, DWORD, LPVOID) {
    return TRUE;
}
