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


## Pose conditioning (v0.2.0)

`kmd-generate --capabilities` reports `ttanim.pose-conditioning.v1`.

```
kmd-generate MOTION.gguf TEXT_BUNDLE --conditioned PROMPT.txt FRAMES STEPS SEED CONDITIONS.bin OUTPUT_DIR
kmd-generate --check-conditions CONDITIONS.bin
```

The public C++ `model::generate_conditioned` API accepts a prompt, raw SOMA features, a binary observation mask, initial heading and generation settings. It normalizes raw observations using the model statistics and calls upstream's conditioned DDIM sampler. Existing single-prompt and sequence APIs remain available.

`CONDITIONS.bin` is little-endian: magic `KMDPOSE1` (8 bytes), uint32 frame count (2–600), uint32 feature width (369), float32 initial heading in radians, float32 observations `[frames,369]`, then float32 mask of the same shape. Length, dimensions, finite values, binary masks and nonempty constraints are validated before loading models. SOMA layout is 5 root features, 90 joint-position features, 180 global rotation-6D features, then velocity/contact features. Sparse full-body constraints mask the root/position features and may include end-effector rotations; unconstrained frames have zero masks.

The patch sources are in `scripts/conditioned_method.cpp`, `scripts/condition_cli.hpp`, and `scripts/patch_conditioning.py`. The Windows build applies them to the pinned upstream revision. CI checks the command-line capability and rejects malformed condition files. Full trained-model inference is not part of CI.
