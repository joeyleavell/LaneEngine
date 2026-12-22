# The collision benchmark's Jolt harness. Not part of LaneEngine's build: it
# needs Jolt's source in ../third_party/JoltPhysics (see ../README.md).
cmake_minimum_required(VERSION 3.20)
project(jolt_bench CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")

# Jolt as recommended for shipping speed: no asserts, no profiler, no debug
# renderer (what its Distribution configuration turns off), AVX2, LTO, and only
# the library.
set(USE_ASSERTS OFF CACHE BOOL "" FORCE)
set(PROFILER_IN_DEBUG_AND_RELEASE OFF CACHE BOOL "" FORCE)
set(DEBUG_RENDERER_IN_DEBUG_AND_RELEASE OFF CACHE BOOL "" FORCE)
set(CROSS_PLATFORM_DETERMINISTIC OFF CACHE BOOL "" FORCE)
set(INTERPROCEDURAL_OPTIMIZATION ON CACHE BOOL "" FORCE)
set(USE_AVX2 ON CACHE BOOL "" FORCE)
set(ENABLE_ALL_WARNINGS OFF CACHE BOOL "" FORCE)
set(ENABLE_INSTALL OFF CACHE BOOL "" FORCE)
set(JPH_USE_DX12 OFF CACHE BOOL "" FORCE)
set(JPH_USE_VK OFF CACHE BOOL "" FORCE)
set(JPH_USE_MTL OFF CACHE BOOL "" FORCE)
set(TARGET_UNIT_TESTS OFF CACHE BOOL "" FORCE)
set(TARGET_HELLO_WORLD OFF CACHE BOOL "" FORCE)
set(TARGET_PERFORMANCE_TEST OFF CACHE BOOL "" FORCE)
set(TARGET_SAMPLES OFF CACHE BOOL "" FORCE)
set(TARGET_VIEWER OFF CACHE BOOL "" FORCE)
add_subdirectory(../third_party/JoltPhysics/Build ${CMAKE_BINARY_DIR}/Jolt)

add_executable(jolt_bench main.cpp)
add_executable(jolt_dynamics dynamics.cpp)
foreach(t jolt_bench jolt_dynamics)
    target_link_libraries(${t} PRIVATE Jolt)
    if (MSVC)
        target_compile_options(${t} PRIVATE /O2 /Oi /arch:AVX2 /GL /EHsc)
        target_link_options(${t} PRIVATE /LTCG)
    endif()
endforeach()
