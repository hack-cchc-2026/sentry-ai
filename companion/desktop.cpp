#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <dwmapi.h>
#include <wrl.h>
#include <WebView2.h>
#ifdef SENTRY_MODELER
#include <shlwapi.h>
#endif
#ifdef SENTRY_INTERNET
#include <wincrypt.h>
#include <fstream>
#endif
#include <filesystem>
#include <ctime>
#include <string>
#include <string_view>

using Microsoft::WRL::Callback;
using Microsoft::WRL::ComPtr;
namespace fs = std::filesystem;
#include "desktop_size.hpp"

namespace {
#if defined(SENTRY_MODELER)
constexpr wchar_t title[] = L"SENTRY | Modelado 3D";

constexpr wchar_t startUrl[] = L"https://modelado.sentry.test/";

// Serve the single embedded resource at a fixed in-process origin. The same
// origin check also applies to frame navigation, reloads and redirects.
HRESULT mapModeler(ICoreWebView2* view) {
    HMODULE self=GetModuleHandleW(nullptr);
    HRSRC resource=FindResourceW(self,MAKEINTRESOURCEW(101),RT_RCDATA);
    if (!resource) return E_FAIL;
    DWORD length=SizeofResource(self,resource);
    if (!length || length>1024*1024) return E_FAIL;
    auto block=LoadResource(self,resource);
    if (!block) return E_FAIL;
    auto bytes=static_cast<const BYTE*>(LockResource(block));
    if (!bytes) return E_FAIL;
    ComPtr<ICoreWebView2_2> modern;
    ComPtr<ICoreWebView2Environment> env;
    if (FAILED(view->QueryInterface(IID_PPV_ARGS(&modern))) ||
        FAILED(modern->get_Environment(&env)) ||
        FAILED(view->AddWebResourceRequestedFilter(L"https://modelado.sentry.test/*",
               COREWEBVIEW2_WEB_RESOURCE_CONTEXT_ALL))) return E_FAIL;
    auto serve=Callback<ICoreWebView2WebResourceRequestedEventHandler>(
        [bytes,length,env](ICoreWebView2*, ICoreWebView2WebResourceRequestedEventArgs* args) -> HRESULT {
            ComPtr<ICoreWebView2WebResourceRequest> request;
            ComPtr<ICoreWebView2WebResourceResponse> response;
            ComPtr<IStream> body;
            LPWSTR uri=nullptr;
            bool page=SUCCEEDED(args->get_Request(&request)) &&
                      SUCCEEDED(request->get_Uri(&uri)) && uri && std::wstring_view(uri)==startUrl;
            CoTaskMemFree(uri);
            if(page) {
                body.Attach(SHCreateMemStream(bytes,length));
                if(!body) return E_FAIL;
            }
            const auto headers=L"Content-Type: text/html; charset=UTF-8\r\nCache-Control: no-store\r\nX-Content-Type-Options: nosniff";
            HRESULT result=env->CreateWebResourceResponse(body.Get(),page?200:404,
                page?L"OK":L"Not Found",headers,&response);
            return FAILED(result)?result:args->put_Response(response.Get());
        });
    EventRegistrationToken token{};
    return view->add_WebResourceRequested(serve.Get(),&token);
}
#elif defined(SENTRY_INTERNET)
constexpr wchar_t startUrl[] = L"https://sentry-estudio-obra.vercel.app/obra#win32";
constexpr wchar_t origin[] = L"https://sentry-estudio-obra.vercel.app/";
constexpr wchar_t title[] = L"SENTRY | Estudio en línea";
#elif defined(SENTRY_SHARED_PILOT)
constexpr wchar_t startUrl[] = L"https://sentry-obra-movil.vercel.app/obra#win32";
constexpr wchar_t origin[] = L"https://sentry-obra-movil.vercel.app/";
constexpr wchar_t title[] = L"SENTRY | Obra";
#elif defined(SENTRY_STUDIO)
std::wstring origin, studioUrl;
const wchar_t* startUrl = nullptr;
constexpr wchar_t title[] = L"SENTRY | Estudio de obra";
#else
constexpr wchar_t origin[] = L"http://127.0.0.1:8197/";
constexpr wchar_t startUrl[] = L"http://127.0.0.1:8197/desktop#win32";
constexpr wchar_t title[] = L"SENTRY  ·  Norte  |  Prueba local";
#endif
ComPtr<ICoreWebView2Controller> controller;
HWND window;

#if !defined(SENTRY_SHARED_PILOT) && !defined(SENTRY_MODELER)
struct Handle {
    HANDLE value = nullptr;
    ~Handle() { if (value) CloseHandle(value); }
};

// The readiness pipe belongs exclusively to the child we start. Never attach
// the browser window to another service already listening on the test port.
struct Backend {
    Handle process, input;
    bool start(const fs::path& folder) {
        SECURITY_ATTRIBUTES security{sizeof(SECURITY_ATTRIBUTES), nullptr, TRUE};
        Handle childIn, childOut, output;
        if (!CreatePipe(&childIn.value, &input.value, &security, 0) ||
            !CreatePipe(&output.value, &childOut.value, &security, 0) ||
            !SetHandleInformation(input.value, HANDLE_FLAG_INHERIT, 0) ||
            !SetHandleInformation(output.value, HANDLE_FLAG_INHERIT, 0)) return false;
        STARTUPINFOW info{};
        info.cb = sizeof(info);
        info.dwFlags = STARTF_USESTDHANDLES;
        info.hStdInput = childIn.value;
        info.hStdError = info.hStdOutput = childOut.value;
        PROCESS_INFORMATION child{};
        const std::wstring python = (folder.parent_path() / L"runtime" / L"python.exe").wstring();
        std::wstring command = L"\"" + python + L"\" -I -B -u desktop.py";
        if (!CreateProcessW(python.c_str(), command.data(), nullptr, nullptr, TRUE,
                            CREATE_NO_WINDOW, nullptr, folder.c_str(), &info, &child)) return false;
        process.value = child.hProcess;
        CloseHandle(child.hThread);
        std::string line;
        for (int tick = 0; tick < 200; ++tick) {
            DWORD available = 0;
            if (!PeekNamedPipe(output.value, nullptr, 0, nullptr, &available, nullptr)) return false;
            if (available) {
                char buf[128];
                DWORD count = 0;
                if (!ReadFile(output.value, buf, sizeof(buf), &count, nullptr)) return false;
                line.append(buf, count);
                if (line.find('\n') != std::string::npos) {
#ifdef SENTRY_STUDIO
                    // Only accept the port emitted on the child's private readiness pipe.
                    const auto end = line.find_first_not_of("0123456789");
                    if (end > 5 || end < 4 || (line.substr(end) != "\n" && line.substr(end) != "\r\n"))
                        return false;
                    const int port = std::stoi(line.substr(0, end));
                    if (port < 1024 || port > 65535) return false;
                    origin = L"http://127.0.0.1:" + std::to_wstring(port) + L"/";
                    studioUrl = origin + L"obra#win32";
                    startUrl = studioUrl.c_str();
                    return true;
#else
                    return line == "http://127.0.0.1:8197/desktop\r\n" ||
                           line == "http://127.0.0.1:8197/desktop\n";
#endif
                }
                if (line.size() > sizeof(buf)) return false;
            }
            if (WaitForSingleObject(process.value, 50) != WAIT_TIMEOUT) return false;
        }
        return false;
    }
    ~Backend() {
        if (input.value) {
            CloseHandle(input.value);
            input.value = nullptr;
        }
        if (process.value) WaitForSingleObject(process.value, 3000);
    }
} backend;
#endif

void resize() {
    RECT bounds{};
    if (controller && !IsIconic(window) && GetClientRect(window, &bounds) &&
        bounds.right>0 && bounds.bottom>0) controller->put_Bounds(bounds);
}

HRESULT unavailable() {
    MessageBoxW(window, L"WebView2 no está disponible. Usa la vista local del navegador.", title, MB_ICONERROR);
    PostMessageW(window, WM_CLOSE, 0, 0);
    return E_FAIL;
}

#ifdef SENTRY_SHARED_PILOT
// Optional provisioning by the local synthetic test launcher. Never pass a key in a URL.
wchar_t pilotSecret[44]{};
DWORD sessionLength = 0;
#ifdef SENTRY_INTERNET
// Read only the per-user activation supplied on the operator PC. A portable
// copy carries no account. All other devices must be linked by a manager.
void readDevice(const fs::path& path) {
    std::ifstream file(path, std::ios::binary);
    unsigned char data[2048]{};
    if (!file) return;
    file.read(reinterpret_cast<char*>(data), sizeof data);
    if (!file.eof() || file.gcount() <= 0) return;
    DATA_BLOB in{static_cast<DWORD>(file.gcount()),data}, out{};
    if (!CryptUnprotectData(&in,nullptr,nullptr,nullptr,nullptr,CRYPTPROTECT_UI_FORBIDDEN,&out)) return;
    if (out.cbData==43) {
        for(DWORD i=0;i<43;++i) pilotSecret[i]=out.pbData[i];
        sessionLength=43;
    }
    SecureZeroMemory(out.pbData,out.cbData);
    LocalFree(out.pbData);
}
#endif
HRESULT provision(ICoreWebView2* view) {
    const DWORD length = sessionLength;
    if (!length) return S_OK;

    if (length != 43 || std::wstring_view(pilotSecret).find_first_not_of(
        L"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-") != std::wstring_view::npos)
        return E_INVALIDARG;
    ComPtr<ICoreWebView2_2> modern;
    ComPtr<ICoreWebView2CookieManager> manager;
    ComPtr<ICoreWebView2Cookie> cookie;
    if (FAILED(view->QueryInterface(IID_PPV_ARGS(&modern))) ||
        FAILED(modern->get_CookieManager(&manager)) ||
#ifdef SENTRY_INTERNET
        FAILED(manager->CreateCookie(L"__Host-sentry-device", pilotSecret,
            L"sentry-estudio-obra.vercel.app", L"/", &cookie))) return E_FAIL;
#else
        FAILED(manager->CreateCookie(L"__Host-sentry-pilot", pilotSecret,
            L"sentry-obra-movil.vercel.app", L"/", &cookie))) return E_FAIL;
#endif
    SecureZeroMemory(pilotSecret, sizeof(pilotSecret));
    if (FAILED(cookie->put_IsSecure(TRUE)) || FAILED(cookie->put_IsHttpOnly(TRUE)) ||
        FAILED(cookie->put_SameSite(COREWEBVIEW2_COOKIE_SAME_SITE_KIND_STRICT)) ||
#ifdef SENTRY_INTERNET
        FAILED(cookie->put_Expires(static_cast<double>(time(nullptr)) + 300))) return E_FAIL;
#else
        FAILED(cookie->put_Expires(static_cast<double>(time(nullptr)) + 604800))) return E_FAIL;
#endif
    return manager->AddOrUpdateCookie(cookie.Get());
}
#endif

HRESULT configure(ICoreWebView2* view) {
#ifdef SENTRY_SHARED_PILOT
    if (FAILED(provision(view))) return unavailable();
#endif
    ComPtr<ICoreWebView2Settings> settings;
    if (FAILED(view->get_Settings(&settings)) ||
        FAILED(settings->put_IsWebMessageEnabled(FALSE)) ||
        FAILED(settings->put_AreHostObjectsAllowed(FALSE)) ||
        FAILED(settings->put_AreDevToolsEnabled(FALSE)) ||
        FAILED(settings->put_AreDefaultContextMenusEnabled(FALSE))) return unavailable();

    auto restrictNavigation = Callback<ICoreWebView2NavigationStartingEventHandler>(
        [](ICoreWebView2*, ICoreWebView2NavigationStartingEventArgs* args) -> HRESULT {
            LPWSTR uri = nullptr;
            bool allowed = SUCCEEDED(args->get_Uri(&uri)) && uri &&
#ifdef SENTRY_MODELER
                std::wstring_view(uri) == startUrl;
#else
                std::wstring_view(uri).find(origin) == 0;
#endif
            CoTaskMemFree(uri);
            return args->put_Cancel(!allowed);
        });
    auto denyPopup = Callback<ICoreWebView2NewWindowRequestedEventHandler>(
        [](ICoreWebView2*, ICoreWebView2NewWindowRequestedEventArgs* args) {
            return args->put_Handled(TRUE);
        });
    auto denyPermission = Callback<ICoreWebView2PermissionRequestedEventHandler>(
        [](ICoreWebView2*, ICoreWebView2PermissionRequestedEventArgs* args) {
            return args->put_State(COREWEBVIEW2_PERMISSION_STATE_DENY);
        });
    EventRegistrationToken token{};
    if (FAILED(view->add_NavigationStarting(restrictNavigation.Get(), &token)) ||
        FAILED(view->add_FrameNavigationStarting(restrictNavigation.Get(), &token)) ||
        FAILED(view->add_NewWindowRequested(denyPopup.Get(), &token)) ||
        FAILED(view->add_PermissionRequested(denyPermission.Get(), &token)) ||
#ifdef SENTRY_MODELER
        FAILED(mapModeler(view)) ||
#endif
        FAILED(view->Navigate(startUrl))) return unavailable();
    return S_OK;
}

HRESULT ready(HRESULT hr, ICoreWebView2Controller* instance) {
    if (FAILED(hr) || !instance) return unavailable();
    controller = instance;
    resize();
    ComPtr<ICoreWebView2> view;
    if (FAILED(instance->get_CoreWebView2(&view))) return unavailable();
    return configure(view.Get());
}

HRESULT createView(HRESULT hr, ICoreWebView2Environment* env) {
    if (FAILED(hr) || !env || FAILED(env->CreateCoreWebView2Controller(window,
        Callback<ICoreWebView2CreateCoreWebView2ControllerCompletedHandler>(ready).Get())))
        return unavailable();
    return S_OK;
}

LRESULT CALLBACK events(HWND hwnd, UINT message, WPARAM w, LPARAM l) {
    switch (message) {
    case WM_ACTIVATEAPP: {
        ComPtr<ICoreWebView2> view;
        if (controller && SUCCEEDED(controller->get_CoreWebView2(&view))) {
            view->ExecuteScript(w ? L"dispatchEvent(new CustomEvent('desktop-active',{detail:true}))"
                                  : L"dispatchEvent(new CustomEvent('desktop-active',{detail:false}))", nullptr);
        }
        break;
    }
    case WM_GETMINMAXINFO:
        DesktopSize::minimum(hwnd,*reinterpret_cast<MINMAXINFO*>(l));
        return 0;
    case WM_SYSCOMMAND: {
        const auto command=static_cast<UINT>(w & 0xfff0);
        if (DesktopSize::preset(hwnd,command)) return 0;
        if (command==DesktopSize::sizing) {
            if (IsZoomed(hwnd)) ShowWindow(hwnd,SW_RESTORE);
            return DefWindowProcW(hwnd,WM_SYSCOMMAND,SC_SIZE+WMSZ_BOTTOMRIGHT,0);
        }
        if (command==DesktopSize::reload && controller) {
            ComPtr<ICoreWebView2> view;
            if (SUCCEEDED(controller->get_CoreWebView2(&view))) view->Reload();
            return 0;
        }
        break;
    }
    case WM_DPICHANGED: {
        const auto& r=*reinterpret_cast<const RECT*>(l);
        SetWindowPos(hwnd,nullptr,r.left,r.top,r.right-r.left,r.bottom-r.top,SWP_NOZORDER|SWP_NOACTIVATE);
        resize();
        return 0;
    }
    case WM_EXITSIZEMOVE:
        DesktopSize::remember(hwnd);
        resize();
        return 0;
    case WM_MOVE:
        if (controller) controller->NotifyParentWindowPositionChanged();
        break;
    case WM_SIZE:
        if (controller) {
            controller->put_IsVisible(w!=SIZE_MINIMIZED);
            if (w!=SIZE_MINIMIZED) resize();
        }
        return 0;
#if !defined(SENTRY_SHARED_PILOT) && !defined(SENTRY_MODELER)
    case WM_TIMER:
        if (WaitForSingleObject(backend.process.value, 0) != WAIT_TIMEOUT) DestroyWindow(hwnd);
        return 0;
#endif
    case WM_DESTROY:
        if (controller) controller->Close();
        controller.Reset();
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(hwnd, message, w, l);
}
}

int WINAPI wWinMain(HINSTANCE app, HINSTANCE, LPWSTR, int show) {
#if !defined(SENTRY_SHARED_PILOT) && !defined(SENTRY_MODELER)
    wchar_t file[MAX_PATH]{};
    auto size = GetModuleFileNameW(nullptr, file, MAX_PATH);
    if (!size || size >= MAX_PATH || !backend.start(fs::path(file).parent_path())) {
#ifdef SENTRY_STUDIO
        MessageBoxW(nullptr, L"No se inició el estudio. Extrae el paquete completo con las carpetas runtime y companion.", title, MB_ICONERROR);
#else
        MessageBoxW(nullptr, L"No se inició la prueba local. Comprueba Python, la carpeta del paquete y el puerto 8197.", title, MB_ICONERROR);
#endif
        return 1;
    }
#endif
    if (FAILED(CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED))) return 2;
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    WNDCLASSW wc{};
    wc.hInstance = app;
#ifdef SENTRY_MODELER
    wc.lpszClassName = L"SentryModeler";
#elif defined(SENTRY_STUDIO)
    wc.lpszClassName = L"SentryEstudio";
#elif defined(SENTRY_INTERNET)
    wc.lpszClassName = L"SentryInternet";
#else
    wc.lpszClassName = L"SentryLocal";
#endif
    wc.lpfnWndProc = events;
    wc.hCursor = LoadCursor(nullptr, IDC_ARROW);
    wc.hbrBackground = static_cast<HBRUSH>(GetStockObject(BLACK_BRUSH));
    if (!RegisterClassW(&wc)) return 3;
    window = CreateWindowW(wc.lpszClassName, title, WS_OVERLAPPEDWINDOW, CW_USEDEFAULT,
        CW_USEDEFAULT, CW_USEDEFAULT, CW_USEDEFAULT, nullptr, nullptr, app, nullptr);
    if (!window) return 4;
    DesktopSize::initialize(window);
    BOOL dark = TRUE;
    DwmSetWindowAttribute(window, DWMWA_USE_IMMERSIVE_DARK_MODE, &dark, sizeof(dark));
    ShowWindow(window, show);
#if defined(SENTRY_MODELER)
    wchar_t local[MAX_PATH]{};
    DWORD count = GetEnvironmentVariableW(L"LOCALAPPDATA", local, MAX_PATH);
    if (!count || count >= MAX_PATH) return 3;
    const auto profile = fs::path(local) / L"SentryModeler" / L"WebView2";
#elif defined(SENTRY_INTERNET)
    wchar_t local[MAX_PATH]{};
    DWORD count = GetEnvironmentVariableW(L"LOCALAPPDATA", local, MAX_PATH);
    if (!count || count >= MAX_PATH) return 3;
    const auto folder = fs::path(local) / L"SentryEstudioInternet";
    readDevice(folder / L"device.bin");
    const auto profile = folder / L"WebView2";
#elif defined(SENTRY_SHARED_PILOT)
    sessionLength = GetEnvironmentVariableW(L"SENTRY_PILOT_SESSION", pilotSecret, 44);
    SetEnvironmentVariableW(L"SENTRY_PILOT_SESSION", nullptr);
    wchar_t local[MAX_PATH]{};
    DWORD count = GetEnvironmentVariableW(L"LOCALAPPDATA", local, MAX_PATH);
    if (!count || count >= MAX_PATH) return 3;
    const auto profile = fs::path(local) / L"SentryPilot" / L"WebView2";
#else
    SetTimer(window, 1, 500, nullptr);
#ifdef SENTRY_STUDIO
    const auto profile = fs::temp_directory_path() / L"SentryEstudio" / L"WebView2";
#else
    const auto profile = fs::temp_directory_path() / L"SentrySyntheticWebView";
#endif
#endif
    if (FAILED(CreateCoreWebView2EnvironmentWithOptions(nullptr, profile.c_str(), nullptr,
        Callback<ICoreWebView2CreateCoreWebView2EnvironmentCompletedHandler>(createView).Get())))
        unavailable();
    MSG msg{};
    while (GetMessageW(&msg, nullptr, 0, 0) > 0) {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
    CoUninitialize();
    return 0;
}
