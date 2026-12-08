# Kimodo runtime for TTAnim

Portable **Windows x64** builds of [localai-org/kimodo.cpp](https://github.com/localai-org/kimodo.cpp), with **Vulkan GPU acceleration and CPU fallback**.

Download a ZIP from [Releases](https://github.com/sheralam-dev/kimodo-runtime/releases), or use TTAnim's **Download Dependencies** button. No compiler, Git, CMake, or Vulkan SDK is required on the user's computer. For GPU acceleration, install your GPU vendor's Vulkan-capable graphics driver. The package includes the Vulkan loader; no compatible Vulkan device means CPU execution.

The archive includes `kmd-generate.exe`, its libraries, a backend diagnostic tool, and license notices. Motion/text model weights are separate downloads handled by TTAnim.

## Build provenance

- Upstream: `localai-org/kimodo.cpp` at `75ed52d2d3ec767a9bac79d11060b65d99f61a89`.
- ggml: upstream's pinned submodule, `8c63e70982c95ceb862e3a1073a2c1beef75d60a`.
- Toolchain: GitHub Actions Windows 2022 runner, Visual Studio 2022, Vulkan SDK 1.4.321.1.
- CPU build disables host-specific AVX/AVX2/FMA assumptions for portability.
- A narrow compatibility patch catches Vulkan discovery exceptions inside ggml's C API boundary. With MSVC, letting these exceptions escape can terminate the process before Kimodo reaches its CPU fallback. The patch returns zero devices on discovery failure and is recorded in `scripts/patch_upstream.py`.

Run the **Windows x64 runtime** workflow with a new semantic-version release tag. It checks out pinned source, builds, tests the portable DLL set, and publishes the ZIP plus `runtime-manifest.json` containing SHA-256 hashes. Existing releases are never overwritten.

## Command line

```text
kmd-generate.exe MOTION.gguf TEXT.gguf PROMPT.txt FRAMES STEPS SEED OUTPUT_DIR
```

`KIMODO_BACKEND=cpu` forces CPU execution. The default attempts Vulkan and falls back to CPU when no compatible device is available. TTAnim additionally retries in CPU mode if the GPU process fails.

`ttanim-backend-check.exe` reports whether the CPU backend initializes and how many Vulkan devices are present. Release smoke tests verify startup and backend discovery, not full model inference or GPU motion quality.

## Licensing

kimodo.cpp and the Vulkan loader are Apache-2.0; ggml is MIT. Corresponding notices are included in each archive. App-local Microsoft Visual C++ runtime DLLs retain Microsoft's redistribution terms. Models retain their publishers' terms and are not part of this repository or runtime ZIP.
