// TTAnim condition interchange: little-endian KMDPOSE1, T, D, heading, raw[T,D], mask[T,D].
#include <cmath>
#include <cstring>
struct pose_conditions {
    uint32_t frames, dimensions;
    float heading;
    std::vector<float> raw, mask;
};
static pose_conditions read_conditions(const std::filesystem::path &path) {
    std::ifstream in(path, std::ios::binary);
    char magic[8]{}; pose_conditions c{};
    in.read(magic,8);
    in.read(reinterpret_cast<char*>(&c.frames),4);
    in.read(reinterpret_cast<char*>(&c.dimensions),4);
    in.read(reinterpret_cast<char*>(&c.heading),4);
    if (!in || std::memcmp(magic,"KMDPOSE1",8) || c.frames<2 || c.frames>600 || c.dimensions!=369 || !std::isfinite(c.heading))
        throw std::runtime_error("invalid SOMA condition header");
    c.raw.resize(size_t(c.frames)*c.dimensions); c.mask.resize(c.raw.size());
    in.read(reinterpret_cast<char*>(c.raw.data()),c.raw.size()*4);
    in.read(reinterpret_cast<char*>(c.mask.data()),c.mask.size()*4);
    if (!in || in.peek()!=std::char_traits<char>::eof()) throw std::runtime_error("condition file length mismatch");
    bool constrained=false;
    for(size_t i=0;i<c.raw.size();++i) {
        if (!std::isfinite(c.raw[i]) || (c.mask[i]!=0.F && c.mask[i]!=1.F)) throw std::runtime_error("nonfinite condition or nonbinary mask");
        constrained |= c.mask[i]==1.F;
    }
    if (!constrained) throw std::runtime_error("empty constraints");
    return c;
}
