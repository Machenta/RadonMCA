cmake_minimum_required(VERSION 3.16)
include($ENV{PICO_SDK_PATH}/external/pico_sdk_import.cmake)
project(radon_acquisition C CXX ASM)
set(CMAKE_C_STANDARD 11)
pico_sdk_init()
foreach(name radon_acquisition radon_selftest)
    add_executable(${name} main.c)
    set_target_properties(${name} PROPERTIES LINKER_LANGUAGE C)
    target_compile_options(${name} PRIVATE -Wall -Wextra)
    target_compile_definitions(${name} PRIVATE PICO_STDIO_USB_CONNECTION_WITHOUT_DTR=1
        PICO_STDIO_USB_STDOUT_TIMEOUT_US=100000
        PICO_STDIO_ENABLE_CRLF_SUPPORT=0)
    target_link_libraries(${name} pico_stdlib pico_multicore pico_rand
        hardware_adc hardware_dma hardware_spi)
    pico_enable_stdio_usb(${name} 1)
    pico_enable_stdio_uart(${name} 0)
    pico_add_extra_outputs(${name})
endforeach()
# The same firmware with a pulse generator on GP27 and GP28
target_compile_definitions(radon_selftest PRIVATE SELF_TEST)
target_link_libraries(radon_selftest hardware_pio hardware_clocks)
