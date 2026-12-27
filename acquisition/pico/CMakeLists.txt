cmake_minimum_required(VERSION 3.16)
include($ENV{PICO_SDK_PATH}/external/pico_sdk_import.cmake)
project(radon_acquisition C CXX ASM)
set(CMAKE_C_STANDARD 11)
pico_sdk_init()
add_executable(radon_acquisition main.c)
set_target_properties(radon_acquisition PROPERTIES LINKER_LANGUAGE C)
target_compile_options(radon_acquisition PRIVATE -Wall -Wextra)
target_compile_definitions(radon_acquisition PRIVATE PICO_STDIO_USB_CONNECTION_WITHOUT_DTR=1
    PICO_STDIO_USB_STDOUT_TIMEOUT_US=100000
    PICO_STDIO_ENABLE_CRLF_SUPPORT=0)
target_link_libraries(radon_acquisition pico_stdlib pico_multicore pico_rand
    hardware_adc hardware_dma hardware_spi)
pico_enable_stdio_usb(radon_acquisition 1)
pico_enable_stdio_uart(radon_acquisition 0)
pico_add_extra_outputs(radon_acquisition)
