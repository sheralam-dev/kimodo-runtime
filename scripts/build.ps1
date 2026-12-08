$ErrorActionPreference = 'Stop'
$source = Join-Path $PSScriptRoot '../source'
$build = Join-Path $PSScriptRoot '../build'
& python (Join-Path $PSScriptRoot 'patch_upstream.py')
if ($LASTEXITCODE) { throw 'Upstream compatibility patch failed' }

& python (Join-Path $PSScriptRoot 'patch_conditioning.py')
if ($LASTEXITCODE) { throw 'Pose conditioning patch failed' }

# Include a small backend test in the same build, so the shipped DLL set can be
# tested on GitHub's runner without downloading several GB of model weights.
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'backend_check.cpp') -Destination (Join-Path $source 'ttanim_backend_check.cpp')
Add-Content -LiteralPath (Join-Path $source 'CMakeLists.txt') -Value @'

add_executable(ttanim-backend-check ttanim_backend_check.cpp)
target_link_libraries(ttanim-backend-check PRIVATE ggml ggml-cpu ggml-vulkan)
'@

$args = @('-S', $source, '-B', $build, '-G', 'Visual Studio 17 2022', '-A', 'x64',
  '-DCMAKE_BUILD_TYPE=Release', '-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded',
  '-DBUILD_SHARED_LIBS=ON', '-DBUILD_TESTING=OFF', '-DKIMODO_BUILD_TESTS=OFF',
  '-DKIMODO_ENABLE_VULKAN=ON', '-DGGML_NATIVE=OFF', '-DGGML_OPENMP=OFF',
  '-DGGML_AVX=OFF', '-DGGML_AVX2=OFF', '-DGGML_FMA=OFF', '-DGGML_F16C=OFF',
  '-DGGML_AVX512=OFF', '-DGGML_BMI2=OFF')
& cmake @args
if ($LASTEXITCODE) { throw 'CMake configuration failed' }
& cmake --build $build --config Release --target kmd-generate ttanim-backend-check --parallel 2
if ($LASTEXITCODE) { throw 'Compilation failed' }
