std::expected<motion_data, std::string> model::generate_conditioned(
    std::string_view prompt, std::span<const float> observed, std::span<const float> mask, float heading, unsigned frames, unsigned steps,
    std::uint64_t seed, float text_cfg, float constraint_cfg) const {
    if (frames == 0 || frames > 10000) return std::unexpected("frames must be in 1..10000");
    if (steps == 0 || steps > 1000) return std::unexpected("diffusion_steps must be in 1..1000");
    if (!std::isfinite(text_cfg) || !std::isfinite(constraint_cfg)) return std::unexpected("CFG weights must be finite");

#ifdef KIMODO_HAVE_GGML
    if (!impl_->text) return std::unexpected("text encoder required");
    const size_t dim = impl_->skeleton->motion_dim();
    if (observed.size() != frames * dim || mask.size() != observed.size() || !std::isfinite(heading))
        return std::unexpected("invalid condition shape or heading");
    for (size_t i=0; i<observed.size(); ++i)
        if (!std::isfinite(observed[i]) || (mask[i] != 0.F && mask[i] != 1.F))
            return std::unexpected("invalid condition value or binary mask");
    auto embedding = impl_->text->encode(prompt);
    if (!embedding) return std::unexpected(embedding.error());
    const std::lock_guard inference_lock(impl_->inference_mutex);
    const auto generate_started = std::chrono::steady_clock::now();
    // Weight residency is deferred until inference so model-load stays a
    // bounded metadata operation.  The graph integration consumes this exact
    // session; no separate unchecked tensor loader exists in the runtime.
    if (!impl_->weights) {
        const auto weights_started = std::chrono::steady_clock::now();
        auto loaded = detail::ggml_motion_weights::load(impl_->motion_path);
        if (!loaded) return std::unexpected(loaded.error());
        impl_->weights = std::move(*loaded);
        if (detail::profile_enabled())
            std::fprintf(stderr, "profile motion.weights_ready_ms=%.3f\n", detail::profile_elapsed_ms(weights_started));
    }
    std::mt19937_64 rng(seed);
    std::normal_distribution<float> normal(0.f, 1.f);
    const size_t motion_dim=impl_->skeleton->motion_dim();
    std::vector<float> noise(static_cast<size_t>(frames)*motion_dim);
    for (float &value : noise) value = normal(rng);
    auto global_mean=impl_->weights->f32_values("stats.global_root.mean"), global_std=impl_->weights->f32_values("stats.global_root.std");
    auto body_mean=impl_->weights->f32_values("stats.body.mean"), body_std=impl_->weights->f32_values("stats.body.std");
    if (!global_mean || !global_std || !body_mean || !body_std || global_mean->size()!=5 || global_std->size()!=5 || body_mean->size()!=dim-5 || body_std->size()!=dim-5)
        return std::unexpected("invalid motion normalization statistics");
    std::vector<float> normalized(observed.begin(), observed.end());
    for (size_t i=0; i<normalized.size(); ++i) {
        const size_t d=i%dim;
        const float mean=d<5?(*global_mean)[d]:(*body_mean)[d-5];
        const float sd=d<5?(*global_std)[d]:(*body_std)[d-5];
        normalized[i]=(observed[i]-mean)/std::sqrt(sd*sd+1.e-5F);
    }
    const auto sampling_started = std::chrono::steady_clock::now();
    auto sampled = detail::sample_motion_from_noise_conditioned(*impl_->weights, noise, *embedding, normalized, mask, heading, frames, steps, text_cfg, constraint_cfg);
    if (!sampled) return std::unexpected(sampled.error());
    const double sampling_ms = detail::profile_elapsed_ms(sampling_started);
    const auto decode_started = std::chrono::steady_clock::now();
    auto decoded=detail::decode_motion(*sampled,frames,*impl_->skeleton,*global_mean,*global_std,*body_mean,*body_std);
    if (!decoded) return std::unexpected(decoded.error());
    motion_data result;
    result.frames=frames; result.joints=static_cast<unsigned>(impl_->skeleton->joints());
    result.local_rotations_xyzw=std::move(decoded->local_xyzw);
    result.root_positions=std::move(decoded->root_positions);
    if (detail::profile_enabled())
        std::fprintf(stderr, "profile motion.generate sampling_ms=%.3f decode_ms=%.3f total_ms=%.3f\n",
                     sampling_ms, detail::profile_elapsed_ms(decode_started),
                     detail::profile_elapsed_ms(generate_started));
    return result;
#else
    return std::unexpected("Kimodo was built without GGML support");
#endif
}

