#include <ggml-backend.h>
#include <ggml-cpu.h>
#include <ggml-vulkan.h>
#include <cstdio>
#include <cstring>
#include <exception>

int main(int argc, char **argv) {
    auto *cpu = ggml_backend_cpu_init();
    if (!cpu) return 1;
    std::printf("CPU backend: ready\n");
    std::fflush(stdout);
    ggml_backend_free(cpu);
    if (argc > 1 && std::strcmp(argv[1], "--cpu") == 0) return 0;
    try {
        const auto devices = ggml_backend_vk_get_device_count();
        std::printf("Vulkan devices: %zu\n", static_cast<size_t>(devices));
        std::printf("Automatic selection: %s\n", devices ? "Vulkan" : "CPU fallback");
    } catch (const std::exception &error) {
        std::printf("Vulkan unavailable: %s\nCPU fallback: ready\n", error.what());
    }
    return 0;
}
