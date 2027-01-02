#include <whisper.h>

#include <algorithm>
#include <cstdint>
#include <limits>
#include <map>
#include <mutex>
#include <string>
#include <vector>

#include "../common/sext_wire.hpp"

namespace {

std::mutex g_mu;
std::map<int64_t, whisper_context*> g_models;
std::map<int64_t, std::vector<float>> g_audio;
int64_t g_next_id = 0;
int64_t g_next_audio_id = 0;
sext::BufferStore g_bufs;
sext::ErrorStore g_err;

int fail_msg(const std::string& msg, int code = 1) {
  g_err.set(msg);
  return code;
}

void silent_log_cb(ggml_log_level, const char*, void*) {}

int run_transcribe(whisper_context* ctx, const float* pcm, size_t n_samples,
                   const std::string& lang, const std::string& prompt, int64_t n_threads,
                   int64_t flags, double temperature, int64_t* out, size_t out_cap, int64_t* meta,
                   size_t meta_cap) {
  if (n_samples > static_cast<size_t>(std::numeric_limits<int>::max())) {
    return fail_msg("PCM audio exceeds Whisper sample count limit");
  }
  whisper_full_params params = whisper_full_default_params(WHISPER_SAMPLING_GREEDY);
  params.print_realtime = false;
  params.print_progress = false;
  params.print_timestamps = false;
  params.print_special = false;
  params.translate = (flags & 1) != 0;
  params.no_timestamps = (flags & 2) != 0;
  params.no_context = true;
  if (n_threads > 0) params.n_threads = static_cast<int>(n_threads);
  params.temperature = static_cast<float>(temperature);
  if (!lang.empty() && lang != "auto") {
    params.language = lang.c_str();
  } else {
    params.language = "auto";
  }
  if (!prompt.empty()) {
    params.initial_prompt = prompt.c_str();
  }

  int rc = whisper_full(ctx, params, pcm, static_cast<int>(n_samples));
  if (rc != 0) {
    return fail_msg("whisper_full failed with code " + std::to_string(rc), 2);
  }

  const int lang_id = whisper_full_lang_id(ctx);
  const char* detected = lang_id >= 0 ? whisper_lang_str(lang_id) : "";
  const int n_seg = whisper_full_n_segments(ctx);

  sext::ByteWriter w;
  w.write_len_string(detected ? std::string(detected) : std::string());
  w.write_u32_le(static_cast<uint32_t>(n_seg > 0 ? n_seg : 0));
  for (int i = 0; i < n_seg; ++i) {
    const int64_t start_ms = whisper_full_get_segment_t0(ctx, i) * 10;
    const int64_t end_ms = whisper_full_get_segment_t1(ctx, i) * 10;
    const char* text = whisper_full_get_segment_text(ctx, i);
    w.write_i64_le(start_ms);
    w.write_i64_le(end_ms);
    w.write_len_string(text ? std::string(text) : std::string());
  }
  return g_bufs.deliver(std::move(w.buf), out, out_cap, meta, meta_cap);
}

}  // namespace

extern "C" int sext_whisper_open(const int64_t* path_raw, size_t path_len, int64_t use_gpu,
                                 int64_t quiet, int64_t* info, size_t info_len) try {
  if (!info || info_len < 1 || path_len == 0 || path_len > 4096) {
    return fail_msg("invalid whisper open arguments");
  }
  std::string path;
  if (!sext::decode_cstr(path_raw, path_len, path)) {
    return fail_msg("invalid whisper model path");
  }

  std::lock_guard<std::mutex> lock(g_mu);
  if (quiet != 0) {
    whisper_log_set(silent_log_cb, nullptr);
  }
  whisper_context_params cparams = whisper_context_default_params();
  cparams.use_gpu = (use_gpu != 0);

  whisper_context* ctx = whisper_init_from_file_with_params(path.c_str(), cparams);
  if (!ctx) {
    return fail_msg("failed to load whisper model: " + path, 2);
  }
  if (g_next_id == std::numeric_limits<int64_t>::max()) {
    whisper_free(ctx);
    return fail_msg("handle overflow", 4);
  }
  const int64_t id = ++g_next_id;
  g_models.emplace(id, ctx);
  info[0] = id;
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_whisper_open", 2);
}

extern "C" int sext_whisper_close(int64_t handle) try {
  whisper_context* ctx = nullptr;
  {
    std::lock_guard<std::mutex> lock(g_mu);
    auto it = g_models.find(handle);
    if (it == g_models.end()) return fail_msg("invalid whisper handle");
    ctx = it->second;
    g_models.erase(it);
  }
  if (ctx) whisper_free(ctx);
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_whisper_close", 2);
}

extern "C" int sext_whisper_audio_new(int64_t reserve_samples, int64_t* info, size_t info_len) try {
  if (!info || info_len < 1 || reserve_samples < 0) {
    return fail_msg("invalid audio buffer arguments");
  }
  std::lock_guard<std::mutex> lock(g_mu);
  if (g_next_audio_id == std::numeric_limits<int64_t>::max()) {
    return fail_msg("audio handle overflow", 4);
  }
  const int64_t id = ++g_next_audio_id;
  std::vector<float> pcm;
  if (reserve_samples > 0 && reserve_samples <= 16000 * 3600) {
    pcm.reserve(static_cast<size_t>(reserve_samples));
  }
  g_audio.emplace(id, std::move(pcm));
  info[0] = id;
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_whisper_audio_new", 2);
}

extern "C" int sext_whisper_audio_push(int64_t audio_id, const float* samples, size_t n) try {
  if (n > 0 && !samples) return fail_msg("null PCM samples");
  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_audio.find(audio_id);
  if (it == g_audio.end()) return fail_msg("invalid audio handle");
  it->second.insert(it->second.end(), samples, samples + n);
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_whisper_audio_push", 2);
}

extern "C" int sext_whisper_audio_free(int64_t audio_id) try {
  std::lock_guard<std::mutex> lock(g_mu);
  return g_audio.erase(audio_id) > 0 ? 0 : fail_msg("invalid audio handle");
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_whisper_audio_free", 2);
}

extern "C" int sext_whisper_transcribe(int64_t handle, int64_t audio_id,
                                       const int64_t* opts_raw, size_t opts_len,
                                       int64_t n_threads, double temperature, int64_t* out,
                                       size_t out_cap, int64_t* meta, size_t meta_cap) try {
  std::string opts_buf;
  if (!sext::decode_bytes(opts_raw, opts_len, opts_buf)) {
    return fail_msg("invalid transcribe options bytes");
  }
  sext::ByteReader reader(opts_buf);
  uint32_t flags = 0;
  std::string lang, prompt;
  if (!reader.read_u32_le(flags) || !reader.read_len_bytes(lang) ||
      !reader.read_len_bytes(prompt)) {
    return fail_msg("malformed transcribe options payload");
  }

  std::lock_guard<std::mutex> lock(g_mu);
  auto mit = g_models.find(handle);
  if (mit == g_models.end()) return fail_msg("invalid whisper handle");
  auto ait = g_audio.find(audio_id);
  if (ait == g_audio.end()) return fail_msg("invalid audio handle");

  return run_transcribe(mit->second, ait->second.data(), ait->second.size(), lang, prompt,
                        n_threads, static_cast<int64_t>(flags), temperature, out, out_cap, meta,
                        meta_cap);
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_whisper_transcribe", 2);
}

extern "C" int sext_whisper_buf_read(int64_t id, int64_t offset, int64_t* out, size_t out_cap) {
  return g_bufs.read(id, offset, out, out_cap);
}

extern "C" int sext_whisper_buf_free(int64_t id) {
  return g_bufs.free(id);
}

extern "C" int sext_whisper_last_error(int64_t* out, size_t out_cap, int64_t* meta,
                                       size_t meta_cap) {
  return g_err.read(out, out_cap, meta, meta_cap);
}
