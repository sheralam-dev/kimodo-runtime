"""Extend pinned upstream with validated SOMA pose conditioning; fail on source drift."""
from pathlib import Path
root = Path(__file__).resolve().parents[1] / 'source'
scripts = Path(__file__).resolve().parent
p=root/'include/kimodo/kimodo.hpp'
s=p.read_text()
needle='    ~model();'
assert s.count(needle)==1
s=s.replace(needle, """    std::expected<motion_data, std::string> generate_conditioned(
        std::string_view prompt, std::span<const float> observed, std::span<const float> mask,
        float heading, unsigned frames, unsigned steps, std::uint64_t seed,
        float text_cfg, float constraint_cfg) const;
"""+needle)
p.write_text(s)
p=root/'src/model.cpp';s=p.read_text();needle='} // namespace kimodo';assert s.count(needle)==1
p.write_text(s.replace(needle,(scripts/'conditioned_method.cpp').read_text()+'\n'+needle))
p=root/'src/generate.cpp';s=p.read_text();needle='int main(int argc, char **argv) try {';assert s.count(needle)==1
s=s.replace(needle, (scripts/'condition_cli.hpp').read_text()+'\n'+needle+"""
    if (argc==2 && std::string_view(argv[1])=="--capabilities") {
        std::cout << "ttanim.pose-conditioning.v1\\n"; return 0;
    }
    if (argc==3 && std::string_view(argv[1])=="--check-conditions") {
        read_conditions(argv[2]); std::cout << "conditions valid\\n"; return 0;
    }
    if (argc==10 && std::string_view(argv[3])=="--conditioned") {
        auto c=read_conditions(argv[8]);
        std::ifstream pf(argv[4]);
        const std::string prompt{std::istreambuf_iterator<char>(pf), {}};
        if(prompt.empty() || prompt.size()>40000) throw std::runtime_error("invalid prompt");
        const auto frames=static_cast<unsigned>(std::stoul(argv[5]));
        if(frames!=c.frames) throw std::runtime_error("condition frame count mismatch");
        auto model=kimodo::model::load(argv[1],argv[2]);
        if(!model) throw std::runtime_error(model.error());
        auto result=(*model)->generate_conditioned(prompt,c.raw,c.mask,c.heading,frames,
            static_cast<unsigned>(std::stoul(argv[6])),std::stoull(argv[7]),2.F,2.F);
        if(!result) throw std::runtime_error(result.error());
        write_motion(argv[9],*result); return 0;
    }
""")
p.write_text(s)
print('Applied TTAnim pose conditioning API and CLI extension.')
