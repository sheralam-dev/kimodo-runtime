Windows x64 runtime with start/end-pose conditioning for TTAnim sequences.

- Adds generate_conditioned C++ API and --conditioned CLI backed by upstream conditioned DDIM sampling.
- Validates versioned SOMA feature/mask files, then normalizes constraints using motion-model statistics.
- Preserves Vulkan GPU and CPU fallback, Q4 text encoder compatibility, and existing single-prompt CLI.
- Build checks cover packaged startup, CPU backend, Vulkan discovery, and malformed condition input rejection.

The model and text encoder weights are unchanged. Full model inference and visual transition quality are not covered by release CI.
