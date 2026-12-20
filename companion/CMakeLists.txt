cmake_minimum_required(VERSION 3.20)
project(sentry_companion LANGUAGES CXX)
add_executable(sentry_companion main.cpp)
target_compile_features(sentry_companion PRIVATE cxx_std_17)
if(WIN32)
  target_link_libraries(sentry_companion PRIVATE winhttp)
endif()

option(SENTRY_LOCAL_DESKTOP "Build the synthetic WebView2 desktop" OFF)
if(SENTRY_LOCAL_DESKTOP AND WIN32)
  set(WEBVIEW2_NATIVE "" CACHE PATH "Microsoft.Web.WebView2 build/native directory")
  if(NOT EXISTS "${WEBVIEW2_NATIVE}/include/WebView2.h" OR
     NOT EXISTS "${WEBVIEW2_NATIVE}/x64/WebView2LoaderStatic.lib")
    message(FATAL_ERROR "WebView2 x64 SDK unavailable. Set WEBVIEW2_NATIVE or use the browser.")
  endif()
  add_executable(SentryDesktop WIN32 desktop.cpp)
  add_executable(SentryPilot WIN32 desktop.cpp)
  target_compile_definitions(SentryPilot PRIVATE SENTRY_SHARED_PILOT)
  add_executable(SentryEstudio WIN32 desktop.cpp)
  target_compile_definitions(SentryEstudio PRIVATE SENTRY_STUDIO)
  add_executable(SentryInternet WIN32 desktop.cpp)
  target_compile_definitions(SentryInternet PRIVATE SENTRY_SHARED_PILOT SENTRY_INTERNET)
  target_link_libraries(SentryInternet PRIVATE crypt32)
  set(desktop_clients SentryDesktop SentryPilot SentryEstudio SentryInternet)
  option(SENTRY_MODELER "Build the offline 3D editor" OFF)
  if(SENTRY_MODELER)
    find_package(Python3 REQUIRED COMPONENTS Interpreter)
    set(editor "${CMAKE_CURRENT_SOURCE_DIR}/../pilot/modelado")
    set(web "${CMAKE_CURRENT_SOURCE_DIR}/../previews/sentry-frontend")
    set(out "${CMAKE_CURRENT_BINARY_DIR}/modelado")
    add_custom_command(
      OUTPUT "${out}.rc" "${out}.html"
      COMMAND "${Python3_EXECUTABLE}" -B "${editor}/package.py" "${out}.html" --resource
      DEPENDS "${editor}/index.html" "${editor}/editor.js" "${editor}/renderer.js"
              "${editor}/tower.js" "${editor}/landscape.js" "${editor}/city.js"
              "${editor}/andes.json" "${editor}/santiago.json"
              "${editor}/model.js" "${editor}/editor.css" "${editor}/package.py"
              "${editor}/../costanera.js" "${web}/mark.svg"
              "${web}/predio/vendor/three-0.160.1.min.js" "${web}/predio/vendor/three-LICENSE.txt"
      VERBATIM)
    add_executable(SentryModeler WIN32 desktop.cpp "${out}.rc")
    target_compile_definitions(SentryModeler PRIVATE SENTRY_MODELER)
    list(APPEND desktop_clients SentryModeler)
  endif()
  foreach(client IN LISTS desktop_clients)
  target_compile_features(${client} PRIVATE cxx_std_17)
  target_compile_definitions(${client} PRIVATE UNICODE _UNICODE)
  target_compile_options(${client} PRIVATE /utf-8 /W4)
  target_include_directories(${client} SYSTEM PRIVATE "${WEBVIEW2_NATIVE}/include")
  target_link_libraries(${client} PRIVATE "${WEBVIEW2_NATIVE}/x64/WebView2LoaderStatic.lib"
                        ole32 shlwapi version dwmapi)
  endforeach()
endif()
