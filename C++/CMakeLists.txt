cmake_minimum_required(VERSION 3.24)
project(TwitchFarmingCpp LANGUAGES CXX)

enable_language(RC)

set(APP_VERSION "0.1.0" CACHE STRING "Application version")
set(APP_RELEASE_TAG "unknown" CACHE STRING "Application release tag")
set(APP_COMMIT_SHA "unknown" CACHE STRING "Application commit SHA")
set(WEBVIEW2_SDK_DIR "" CACHE PATH "Microsoft WebView2 SDK directory")

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

find_package(Qt6 6.8 REQUIRED COMPONENTS Core Network WebSockets)

if(NOT WIN32)
    message(FATAL_ERROR "The WebView2 application is supported on Windows only.")
endif()

if(NOT EXISTS "${WEBVIEW2_SDK_DIR}/build/native/include/WebView2.h")
    message(FATAL_ERROR "WebView2 SDK not found. Set WEBVIEW2_SDK_DIR to the extracted Microsoft.Web.WebView2 NuGet package.")
endif()

set(WEBVIEW2_INCLUDE_DIR "${WEBVIEW2_SDK_DIR}/build/native/include")
set(WEBVIEW2_LIBRARY "${WEBVIEW2_SDK_DIR}/build/native/x64/WebView2LoaderStatic.lib")

if(NOT EXISTS "${WEBVIEW2_LIBRARY}")
    message(FATAL_ERROR "WebView2LoaderStatic.lib was not found in the WebView2 SDK.")
endif()

configure_file(app.rc app_generated.rc @ONLY)

add_executable(TwitchFarmingCpp WIN32
    "${CMAKE_CURRENT_BINARY_DIR}/app_generated.rc"
    src/main.cpp
    src/appcontroller.cpp
    src/appcontroller.h
    src/appconfig.cpp
    src/appconfig.h
    src/applogger.cpp
    src/applogger.h
    src/credentialstore.cpp
    src/credentialstore.h
    src/twitchfarmengine.cpp
    src/twitchfarmengine.h
    src/predictionbet.cpp
    src/predictionbet.h
    src/twitchapiclient.cpp
    src/twitchapiclient.h
    src/twitchauth.cpp
    src/twitchauth.h
)

target_include_directories(TwitchFarmingCpp PRIVATE "${WEBVIEW2_INCLUDE_DIR}")

target_compile_definitions(TwitchFarmingCpp PRIVATE
    APP_VERSION="${APP_VERSION}"
    APP_RELEASE_TAG="${APP_RELEASE_TAG}"
    APP_COMMIT_SHA="${APP_COMMIT_SHA}"
    UNICODE
    _UNICODE
)

target_link_libraries(TwitchFarmingCpp PRIVATE
    Qt6::Core
    Qt6::Network
    Qt6::WebSockets
    "${WEBVIEW2_LIBRARY}"
    Crypt32
    Dwmapi
    Shell32
    Ole32
    User32
    Winhttp
)

if(MSVC)
    target_compile_options(TwitchFarmingCpp PRIVATE /W4 /permissive- /utf-8)
endif()