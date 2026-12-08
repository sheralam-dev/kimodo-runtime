Windows x64 runtime for TTAnim, built from pinned kimodo.cpp source.

- Vulkan GPU backend and CPU fallback.
- Portable executable and dependent libraries; no user-side compilation.
- SHA-256 archive/file manifest for verified installation.
- Startup and backend discovery smoke tests on the Windows build runner.

Model weights are downloaded separately by TTAnim. GPU drivers are required for Vulkan acceleration. Full text-to-motion inference is not part of the release smoke test.
