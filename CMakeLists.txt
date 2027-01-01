cmake_minimum_required(VERSION 3.21)
project(RadonMCA LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
find_package(Qt6 REQUIRED COMPONENTS Widgets Charts SerialPort SerialBus)
set(CMAKE_AUTOMOC ON)
set(CMAKE_AUTOUIC ON)
set(CMAKE_AUTORCC ON)
set(CMAKE_AUTOUIC_SEARCH_PATHS forms)
add_executable(RadonMCA WIN32
    src/main.cpp resources/MainWindow.qrc
    src/Dashboard.cpp include/Dashboard.h src/Spectrum.cpp include/Spectrum.h include/SpectrumPlot.h
    src/MainWindow.cpp include/MainWindow.h
    src/AnalysisWindow.cpp include/AnalysisWindow.h
    src/acquisitionsettingswindow.cpp include/acquisitionsettingswindow.h
    src/Device.cpp include/Device.h
    src/devicesettings.cpp include/devicesettings.h
    src/IntegerAxis.cpp include/IntegerAxis.h
    src/Metrics.cpp include/Metrics.h
    src/Model.cpp include/Model.h
    src/PausableTimer.cpp include/PausableTimer.h
)
target_include_directories(RadonMCA PRIVATE include)
target_link_libraries(RadonMCA PRIVATE Qt6::Widgets Qt6::Charts Qt6::SerialPort Qt6::SerialBus)

if(MSVC)
    target_compile_options(RadonMCA PRIVATE /utf-8)
endif()
include(CTest)
if(BUILD_TESTING)
    find_package(Qt6 REQUIRED COMPONENTS Test)
    add_executable(SpectrumTest tests/SpectrumTest.cpp src/Spectrum.cpp)
    target_include_directories(SpectrumTest PRIVATE include)
    target_link_libraries(SpectrumTest PRIVATE Qt6::Test)
    add_test(NAME SpectrumTest COMMAND SpectrumTest)
    add_executable(McaStabilityTest hardware/mca-01c/stability.cpp)
    add_test(NAME McaStabilityTest COMMAND McaStabilityTest)
    add_executable(McaRevisionDTest hardware/mca-01d/stability.cpp)
    add_test(NAME McaRevisionDTest COMMAND McaRevisionDTest)
    add_executable(McaRevisionD1Test hardware/mca-01d1/stability.cpp)
    add_test(NAME McaRevisionD1Test COMMAND McaRevisionD1Test)
    add_executable(AnalysisTest tests/AnalysisTest.cpp src/AnalysisWindow.cpp include/AnalysisWindow.h
        src/Metrics.cpp include/Metrics.h src/Spectrum.cpp)
    target_include_directories(AnalysisTest PRIVATE include)
    target_link_libraries(AnalysisTest PRIVATE Qt6::Test Qt6::Widgets)
    add_test(NAME AnalysisTest COMMAND AnalysisTest -platform offscreen)
endif()
