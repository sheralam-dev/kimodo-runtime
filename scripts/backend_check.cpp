#include <ggml-backend.h>
#include <ggml-cpu.h>
#include <ggml-vulkan.h>
#include <cstdio>

int main() {
    auto *cpu = ggml_backend_cpu_init();
    if (!cpu) return 1;
    std::printf("CPU backend: ready\n");
    ggml_backend_free(cpu);
    const auto devices = ggml_backend_vk_get_device_count();
    std::printf("Vulkan devices: %zu\n", static_cast<size_t>(devices));
    std::printf("Automatic selection: %s\n", devices ? "Vulkan" : "CPU fallback");
    return 0;
}
