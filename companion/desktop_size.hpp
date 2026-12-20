#pragma once
#include <algorithm>

// All stored sizes are logical outer window dimensions at 96 dpi.
namespace DesktopSize {
constexpr UINT smallWindow = 0x1000;
constexpr UINT regular = 0x1010;
constexpr UINT large = 0x1020;
constexpr UINT sizing = 0x1030;
constexpr UINT reload = 0x1040;
constexpr int minimumWidth = 360, minimumHeight = 360;
inline std::wstring settings;
inline RECT area(HWND hwnd) {
    MONITORINFO mi{};
    mi.cbSize = sizeof(mi);
    if (GetMonitorInfoW(MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST), &mi))
        return mi.rcWork;
    RECT fallback{};
    SystemParametersInfoW(SPI_GETWORKAREA, 0, &fallback, 0);
    return fallback;
}
inline int scaled(HWND hwnd, int logical) {
    return MulDiv(logical, GetDpiForWindow(hwnd), 96);
}
inline void minimum(HWND hwnd, MINMAXINFO& limits) {
    auto work = area(hwnd);
    limits.ptMinTrackSize.x = (std::min)(scaled(hwnd,minimumWidth), int(work.right-work.left));
    limits.ptMinTrackSize.y = (std::min)(scaled(hwnd,minimumHeight), int(work.bottom-work.top));
}
inline void remember(HWND hwnd) {
    if (settings.empty() || IsZoomed(hwnd) || IsIconic(hwnd)) return;
    RECT r{};
    if (!GetWindowRect(hwnd,&r)) return;
    const auto dpi = GetDpiForWindow(hwnd);
    const auto w = std::to_wstring(MulDiv(r.right-r.left,96,dpi));
    const auto h = std::to_wstring(MulDiv(r.bottom-r.top,96,dpi));
    WritePrivateProfileStringW(L"Window",L"Width",w.c_str(),settings.c_str());
    WritePrivateProfileStringW(L"Window",L"Height",h.c_str(),settings.c_str());
}
inline void fit(HWND hwnd, int width, int height, bool center) {
    const auto work = area(hwnd);
    const int w = (std::min)(scaled(hwnd,std::clamp(width,minimumWidth,16384)),int(work.right-work.left));
    const int h = (std::min)(scaled(hwnd,std::clamp(height,minimumHeight,16384)),int(work.bottom-work.top));
    RECT r{};
    GetWindowRect(hwnd,&r);
    const auto x = center ? work.left+(work.right-work.left-w)/2 : std::clamp(r.left,work.left,work.right-w);
    const auto y = center ? work.top+(work.bottom-work.top-h)/2 : std::clamp(r.top,work.top,work.bottom-h);
    SetWindowPos(hwnd,nullptr,x,y,w,h,SWP_NOZORDER|SWP_NOACTIVATE);
}
inline void initialize(HWND hwnd) {
    if (auto menu = GetSystemMenu(hwnd,FALSE)) {
        AppendMenuW(menu,MF_SEPARATOR,0,nullptr);
        AppendMenuW(menu,MF_STRING,smallWindow,L"Pequeña   720 × 500");
        AppendMenuW(menu,MF_STRING,regular,L"Compacta   920 × 620");
        AppendMenuW(menu,MF_STRING,large,L"Amplia   1380 × 900");
        AppendMenuW(menu,MF_STRING,sizing,L"Ajustar desde la esquina");
        AppendMenuW(menu,MF_STRING,reload,L"Recargar SENTRY");
    }
    int width=1380,height=900;
#if !defined(SENTRY_WINDOW_CHECK)
    wchar_t local[MAX_PATH]{};
    DWORD n = GetEnvironmentVariableW(L"LOCALAPPDATA", local, MAX_PATH);
    if (n && n<MAX_PATH) {
        const auto dir = fs::path(local)/L"SentryPilot";
        std::error_code ec;
        fs::create_directories(dir,ec);
        if (!ec) {
#if defined(SENTRY_MODELER)
            settings=(dir/L"window-modelado.ini").wstring();
#elif defined(SENTRY_STUDIO)
            settings=(dir/L"window-estudio.ini").wstring();
#elif defined(SENTRY_INTERNET)
            settings=(dir/L"window-internet.ini").wstring();
#elif defined(SENTRY_SHARED_PILOT)
            settings=(dir/L"window-obra.ini").wstring();
#else
            settings=(dir/L"window-local-v2.ini").wstring();
#endif
            width=GetPrivateProfileIntW(L"Window",L"Width",width,settings.c_str());
            height=GetPrivateProfileIntW(L"Window",L"Height",height,settings.c_str());
        }
    }
#endif
    fit(hwnd,width,height,true);
}
inline bool preset(HWND hwnd, UINT command) {
    if (command!=smallWindow && command!=regular && command!=large) return false;
    if (IsZoomed(hwnd) || IsIconic(hwnd)) ShowWindow(hwnd,SW_RESTORE);
    if (command==smallWindow) fit(hwnd,720,500,false);
    if (command==regular) fit(hwnd,920,620,false);
    if (command==large) fit(hwnd,1380,900,false);
    remember(hwnd);
    return true;
}
}
