**C++ / CMake**
- Modern C++: RAII and smart pointers, no owning raw pointers. Warnings are treated as errors to fix.
- Build: `cmake -B build` and `cmake --build build`.
- Tests: `ctest --test-dir build --output-on-failure`.
- Format: `clang-format -i <files>`.
