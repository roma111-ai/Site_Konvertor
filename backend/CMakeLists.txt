cmake_minimum_required(VERSION 3.18)
project(Site_Konvertor LANGUAGES CXX)
find_package(Threads REQUIRED)
set(header "${CMAKE_BINARY_DIR}/httplib.h")
file(DOWNLOAD https://raw.githubusercontent.com/yhirose/cpp-httplib/v0.18.7/httplib.h
    "${header}" TLS_VERIFY ON
    EXPECTED_HASH SHA256=4770f8ea3d3fcd27b0b713c783d9b53bce3baddbd5adad13714011df96142526)
add_executable(server src/main.cpp)
target_compile_features(server PRIVATE cxx_std_17)
target_include_directories(server PRIVATE "${CMAKE_BINARY_DIR}")
target_link_libraries(server PRIVATE Threads::Threads)
if(MSVC)
    target_compile_options(server PRIVATE /utf-8 /bigobj)
endif()
