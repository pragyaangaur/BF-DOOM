/* The Windows player: one window, with the Brainfuck program on its own thread. */
#define UNICODE
#include <windows.h>
#include <commdlg.h>
#include <stdlib.h>
#include <stdio.h>
#include "host.h"
static HWND win; static CRITICAL_SECTION mu; static uint32_t rgb[64000]; static uint8_t evq[512]; static int evn; static FILE *dump;
static int held, turn;
static void text(int c) { if (dump) fputc(c, dump); }
static double now(void) { LARGE_INTEGER f, c; QueryPerformanceFrequency(&f); QueryPerformanceCounter(&c); return 1000.0 * c.QuadPart / f.QuadPart; }
static void next_frame(void) {
    static double due, last, start; static int frames; static double busy;
    double t = now(); if (!due) due = last = start = t; busy += t - start;
    EnterCriticalSection(&mu); for (int i = 0; i < 64000; i++) { uint8_t *p = pal + 3 * px[i]; rgb[i] = p[0] << 16 | p[1] << 8 | p[2]; } LeaveCriticalSection(&mu);
    InvalidateRect(win, 0, FALSE);
    if (++frames % 35 == 0) { wchar_t b[120]; swprintf(b, 120, L"BF DOOM, %.1f ms of Brainfuck per frame (%ls)", busy / 35, held ? L"Escape frees the mouse" : L"click to use the mouse"); busy = 0; PostMessage(win, WM_APP, 0, (LPARAM)_wcsdup(b)); }
    due += 1000.0 / 35; if (due > t) Sleep((DWORD)(due - t)); else due = t;
    t = now(); int dt = (int)(t - last); last += dt; if (dt > 1000) dt = 1000;
    EnterCriticalSection(&mu); while (turn && evn < 250) { int s = turn > 127 ? 127 : turn < -127 ? -127 : turn; evq[2 * evn] = 2; evq[2 * evn + 1] = s; evn++; turn -= s; } reply[0] = dt; reply[1] = dt >> 8; reply[2] = evn; memcpy(reply + 3, evq, 2 * evn); reply_n = 3 + 2 * evn; evn = 0; LeaveCriticalSection(&mu);
    start = now();
}
static DWORD WINAPI go(void *a) { bf_main(); PostMessage(win, WM_CLOSE, 0, 0); return 0; }
static void key(int down, int k) { if (!k && down != 3) return; EnterCriticalSection(&mu); if (evn < 200) { evq[2 * evn] = down; evq[2 * evn + 1] = k; evn++; } LeaveCriticalSection(&mu); }
static int map(WPARAM k) {
    switch (k) { case VK_LEFT: return 0xac; case VK_RIGHT: return 0xae; case VK_UP: case 'W': return 0xad; case VK_DOWN: case 'S': return 0xaf; case 'A': return 0xa0; case 'D': return 0xa1;
        case VK_SPACE: case 'E': return 0xa2; case VK_CONTROL: case 'F': return 0xa3; case VK_SHIFT: return 0xb6; case VK_ESCAPE: return 27; case VK_RETURN: return 13; case VK_TAB: return 9; case VK_BACK: return 127; }
    return k >= '0' && k <= '9' ? k : k >= 'A' && k <= 'Z' ? k + 32 : 0; }
/* The mouse turns only while the window holds the pointer. Escape gives it back. */
static void hold(int on) {
    if (on == held) return; held = on; ShowCursor(!on);
    if (on) { RECT r; GetClientRect(win, &r); MapWindowPoints(win, 0, (POINT *)&r, 2); ClipCursor(&r); } else { ClipCursor(0); key(3, 0); key(0, 0xa2); } }
static LRESULT CALLBACK proc(HWND w, UINT m, WPARAM a, LPARAM l) {
    switch (m) {
    case WM_INPUT: { RAWINPUT i; UINT n = sizeof i; if (held && GetRawInputData((HRAWINPUT)l, RID_INPUT, &i, &n, sizeof(RAWINPUTHEADER)) != (UINT)-1 && i.header.dwType == RIM_TYPEMOUSE && !(i.data.mouse.usFlags & MOUSE_MOVE_ABSOLUTE)) { EnterCriticalSection(&mu); turn += i.data.mouse.lLastX * 3; LeaveCriticalSection(&mu); } break; }
    case WM_LBUTTONDOWN: if (held) key(3, 1); else hold(1); return 0;
    case WM_LBUTTONUP: if (held) key(3, 0); return 0;
    case WM_RBUTTONDOWN: if (held) key(1, 0xa2); return 0;
    case WM_RBUTTONUP: if (held) key(0, 0xa2); return 0;
    case WM_KILLFOCUS: hold(0); return 0;
    case WM_KEYDOWN: if (a == VK_ESCAPE) hold(0); if (!(l & 1 << 30)) key(1, map(a)); return 0;
    case WM_KEYUP: key(0, map(a)); return 0;
    case WM_APP: SetWindowText(w, (wchar_t *)l); free((void *)l); return 0;
    case WM_ERASEBKGND: return 1;
    case WM_DESTROY: ExitProcess(0);
    case WM_PAINT: { PAINTSTRUCT p; HDC d = BeginPaint(w, &p); RECT r; GetClientRect(w, &r); int W = r.right, H = r.bottom, x = 0, y = 0;
        if (W * 3 > H * 4) { x = (W - H * 4 / 3) / 2; W = H * 4 / 3; } else { y = (H - W * 3 / 4) / 2; H = W * 3 / 4; }
        BITMAPINFO b = {{sizeof(BITMAPINFOHEADER), 320, -200, 1, 32, BI_RGB}}; SetStretchBltMode(d, COLORONCOLOR);
        PatBlt(d, 0, 0, x, r.bottom, BLACKNESS); PatBlt(d, x + W, 0, r.right, r.bottom, BLACKNESS); PatBlt(d, 0, 0, r.right, y, BLACKNESS); PatBlt(d, 0, y + H, r.right, r.bottom, BLACKNESS);
        EnterCriticalSection(&mu); StretchDIBits(d, x, y, W, H, 0, 0, 320, 200, rgb, &b, DIB_RGB_COLORS, SRCCOPY); LeaveCriticalSection(&mu); EndPaint(w, &p); return 0; }
    }
    return DefWindowProc(w, m, a, l); }
static int take(const wchar_t *path) {
    FILE *f = _wfopen(path, L"rb"); if (!f) return 0; fseek(f, 0, SEEK_END); long n = ftell(f); rewind(f);
    uint8_t *b = n >= 12 && n <= 8 << 20 ? malloc(n) : 0; int ok = b && fread(b, 1, n, f) == (size_t)n && !memcmp(b, "IWAD", 4); fclose(f);
    if (ok) { wad = b; wad_size = n; } return ok; }
int WINAPI wWinMain(HINSTANCE h, HINSTANCE p, LPWSTR cmd, int show) {
    wchar_t path[MAX_PATH] = L""; int argc; wchar_t **argv = CommandLineToArgvW(GetCommandLine(), &argc); InitializeCriticalSection(&mu);
    if (getenv("BF_LOG")) dump = fopen(getenv("BF_LOG"), "w");
    int ok = argc > 1 && take(argv[1]);
    if (!ok) { HRSRC r = FindResource(0, L"GAMEDATA", RT_RCDATA); if (r) { wad = LockResource(LoadResource(0, r)); wad_size = SizeofResource(0, r); ok = 1; } }
    if (!ok) MessageBox(0, L"This build has no game data inside. Choose doom1.wad, the data file from the shareware version of Doom, in the next window.", L"BF DOOM needs doom1.wad", MB_OK);
    while (!ok) { path[0] = 0; OPENFILENAME o = {sizeof o}; o.lpstrFilter = L"Doom data (*.wad)\0*.wad\0All files\0*.*\0"; o.lpstrFile = path; o.nMaxFile = MAX_PATH; o.Flags = OFN_FILEMUSTEXIST | OFN_NOCHANGEDIR;
        if (!GetOpenFileName(&o)) return 0; ok = take(path); if (!ok) MessageBox(0, L"Choose a Doom IWAD of at most 8 MB. The shareware doom1.wad is about 4 MB.", L"That file does not work", MB_OK); }
    WNDCLASS c = {0}; c.lpfnWndProc = proc; c.hInstance = h; c.lpszClassName = L"bfdoom"; c.hCursor = LoadCursor(0, IDC_ARROW); RegisterClass(&c);
    RECT r = {0, 0, 960, 720}; AdjustWindowRect(&r, WS_OVERLAPPEDWINDOW, 0);
    win = CreateWindow(L"bfdoom", L"BF DOOM", WS_OVERLAPPEDWINDOW | WS_VISIBLE, CW_USEDEFAULT, CW_USEDEFAULT, r.right - r.left, r.bottom - r.top, 0, 0, h, 0);
    RAWINPUTDEVICE dev = {1, 2, 0, win}; RegisterRawInputDevices(&dev, 1, sizeof dev);
    timeBeginPeriod(1); CreateThread(0, 1 << 20, go, 0, 0, 0);
    MSG m; while (GetMessage(&m, 0, 0, 0) > 0) { TranslateMessage(&m); DispatchMessage(&m); } return 0; }
