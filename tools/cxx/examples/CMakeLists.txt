# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
#
# QuantLib's examples whose outputs the docs quote, built against the QuantLib tools/cxx/build.py installs, as the
# harness is, so QuantLib's own build stays as it is. tools/cxx/build.py --examples configures it with the copy of
# QuantLib's sources (QUANTLIB_SOURCES) and the examples' names (QUANTLIB_EXAMPLES), the name table's examples entries
# under Examples/.
cmake_minimum_required(VERSION 3.25)
project(nanoql_quantlib_examples LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
# QuantLib's library is built with the static runtime, as the wheel's is.
set(CMAKE_MSVC_RUNTIME_LIBRARY MultiThreaded)

find_package(QuantLib CONFIG REQUIRED)

foreach(name IN LISTS QUANTLIB_EXAMPLES)
  add_executable(${name} "${QUANTLIB_SOURCES}/Examples/${name}/${name}.cpp")
  target_link_libraries(${name} PRIVATE QuantLib::QuantLib)
  target_compile_definitions(${name} PRIVATE BOOST_ALL_NO_LIB NOMINMAX)
  target_compile_options(${name} PRIVATE /utf-8 /bigobj)
endforeach()
