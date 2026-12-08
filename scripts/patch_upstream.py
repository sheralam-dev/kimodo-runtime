"""Small audited Windows compatibility patch on the pinned ggml revision."""
from pathlib import Path

source = Path(__file__).resolve().parents[1] / 'source/ggml/src/ggml-vulkan/ggml-vulkan.cpp'
text = source.read_text(encoding='utf-8')
before = '''int ggml_backend_vk_get_device_count() {
    return ggml_vk_get_device_count();
}'''
after = '''int ggml_backend_vk_get_device_count() {
    // TTAnim: never let a Vulkan-Hpp exception cross this C API boundary.
    // MSVC /EHsc assumes C functions do not throw; an absent Vulkan ICD must
    // report zero devices so Kimodo can initialize its CPU backend instead.
    try {
        return ggml_vk_get_device_count();
    } catch (const std::exception & error) {
        std::cerr << "ggml_vulkan: unavailable; using CPU fallback: " << error.what() << std::endl;
        return 0;
    } catch (...) {
        std::cerr << "ggml_vulkan: device discovery failed; using CPU fallback" << std::endl;
        return 0;
    }
}'''
if text.count(before) != 1:
    raise RuntimeError('Pinned Vulkan discovery function changed; review the patch before building.')
source.write_text(text.replace(before, after), encoding='utf-8')
print('Applied Windows Vulkan discovery exception-boundary fix.')
