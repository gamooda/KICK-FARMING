cmake_minimum_required(VERSION 3.24)
project(TwitchFarmingCpp LANGUAGES CXX)
set(APP_VERSION "0.1.0" CACHE STRING "Application version")
set(APP_RELEASE_TAG "unknown" CACHE STRING "Application release tag")
set(APP_COMMIT_SHA "unknown" CACHE STRING "Application commit SHA")

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)
set(CMAKE_AUTORCC ON)
set(CMAKE_AUTOUIC ON)

find_package(Qt6 6.8 REQUIRED COMPONENTS Core Gui Widgets Network Svg)

qt_add_executable(TwitchFarmingCpp WIN32
    src/main.cpp
    src/iconfactory.cpp
    src/iconfactory.h
    src/appconfig.cpp
    src/applogger.cpp
    src/applogger.h
    src/credentialstore.cpp
    src/credentialstore.h
    src/appconfig.h
    src/mainwindow.cpp
    src/mainwindow.h
    src/twitchfarmengine.cpp
    src/twitchfarmengine.h
    src/twitchapiclient.cpp
    src/twitchapiclient.h
    src/twitchauth.cpp
    src/twitchauth.h
)

target_compile_definitions(TwitchFarmingCpp PRIVATE APP_VERSION=\"${APP_VERSION}\" APP_RELEASE_TAG=\"${APP_RELEASE_TAG}\" APP_COMMIT_SHA=\"${APP_COMMIT_SHA}\")

target_link_libraries(TwitchFarmingCpp PRIVATE
    Qt6::Core
    Qt6::Gui
    Qt6::Widgets
    Qt6::Network
    Qt6::Svg
)

if(WIN32)
    target_link_libraries(TwitchFarmingCpp PRIVATE Crypt32)
endif()

if(MSVC)
    target_compile_options(TwitchFarmingCpp PRIVATE /W4 /permissive- /utf-8)
endif()
