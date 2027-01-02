#include <ggml-backend.h>
#include <llama.h>

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
#include <map>
#include <mutex>
#include <string>
#include <vector>

#include "../common/sext_wire.hpp"

namespace {

struct LlamaHandle {
  llama_model* model = nullptr;
  llama_context* ctx = nullptr;
  const llama_vocab* vocab = nullptr;
  int32_t n_vocab = 0;
  int32_t n_embd = 0;
  int32_t n_ctx = 0;
  bool embeddings = false;
};

std::mutex g_mu;
bool g_backend_ready = false;
std::map<int64_t, LlamaHandle> g_handles;
int64_t g_next_id = 0;
sext::BufferStore g_bufs;
sext::ErrorStore g_err;

int fail_msg(const std::string& msg, int code = 1) {
  g_err.set(msg);
  return code;
}

void silent_log_cb(ggml_log_level, const char*, void*) {}

void ensure_backend(bool quiet) {
  if (quiet) {
    llama_log_set(silent_log_cb, nullptr);
  }
  if (!g_backend_ready) {
#ifdef SEXT_LLAMA_BACKEND_DIR
    ggml_backend_load_all_from_path(SEXT_LLAMA_BACKEND_DIR);
#endif
    ggml_backend_load_all();
    llama_backend_init();
    g_backend_ready = true;
  }
}

bool tokenize_string(const llama_vocab* vocab, const std::string& text, bool add_special,
                     std::vector<llama_token>& out) {
  out.clear();
  if (text.size() > static_cast<size_t>(std::numeric_limits<int32_t>::max())) return false;
  int32_t n = llama_tokenize(vocab, text.data(), static_cast<int32_t>(text.size()), nullptr, 0,
                             add_special, true);
  if (n == std::numeric_limits<int32_t>::min()) return false;
  int32_t needed = n < 0 ? -n : n;
  if (needed == 0) return true;
  out.resize(static_cast<size_t>(needed));
  int32_t got = llama_tokenize(vocab, text.data(), static_cast<int32_t>(text.size()), out.data(),
                               needed, add_special, true);
  if (got < 0) return false;
  out.resize(static_cast<size_t>(got));
  return true;
}

void append_piece(const llama_vocab* vocab, llama_token tok, std::string& out) {
  char small_buf[256];
  int32_t n = llama_token_to_piece(vocab, tok, small_buf, sizeof(small_buf), 0, false);
  if (n >= 0) {
    out.append(small_buf, static_cast<size_t>(n));
    return;
  }
  int32_t needed = -n;
  if (needed <= 0) return;
  std::string big(static_cast<size_t>(needed), '\0');
  int32_t n2 = llama_token_to_piece(vocab, tok, big.data(), needed, 0, false);
  if (n2 > 0) out.append(big.data(), static_cast<size_t>(n2));
}

}  // namespace

// info = [handle, vocab_size, embedding_dim, n_ctx]
extern "C" int sext_llama_open(const int64_t* path_raw, size_t path_len, int64_t n_ctx,
                               int64_t n_threads, int64_t n_gpu_layers, int64_t flags,
                               int64_t* info, size_t info_len) try {
  if (!info || info_len < 4 || path_len == 0 || path_len > 4096 || n_ctx < 0 || n_threads < 0) {
    return fail_msg("invalid llama open arguments");
  }
  std::string path;
  if (!sext::decode_cstr(path_raw, path_len, path)) {
    return fail_msg("invalid GGUF model path");
  }

  std::lock_guard<std::mutex> lock(g_mu);
  const bool embeddings = (flags & 1) != 0;
  const bool quiet = (flags & 2) != 0;
  ensure_backend(quiet);

  llama_model_params mparams = llama_model_default_params();
  if (n_gpu_layers >= 0) {
    mparams.n_gpu_layers = static_cast<int32_t>(n_gpu_layers);
  }
  llama_model* model = llama_model_load_from_file(path.c_str(), mparams);
  if (!model) {
    return fail_msg("failed to load GGUF model: " + path, 2);
  }

  llama_context_params cparams = llama_context_default_params();
  cparams.n_ctx = n_ctx > 0 ? static_cast<uint32_t>(n_ctx) : 2048u;
  cparams.n_batch = std::min<uint32_t>(cparams.n_ctx, 512u);
  cparams.embeddings = embeddings;
  if (n_threads > 0) {
    cparams.n_threads = static_cast<int32_t>(n_threads);
    cparams.n_threads_batch = static_cast<int32_t>(n_threads);
  }

  llama_context* ctx = llama_init_from_model(model, cparams);
  if (!ctx) {
    llama_model_free(model);
    return fail_msg("llama_init_from_model failed", 2);
  }

  const llama_vocab* vocab = llama_model_get_vocab(model);
  if (!vocab) {
    llama_free(ctx);
    llama_model_free(model);
    return fail_msg("llama_model_get_vocab returned null", 2);
  }

  if (g_next_id == std::numeric_limits<int64_t>::max()) {
    llama_free(ctx);
    llama_model_free(model);
    return fail_msg("handle overflow", 4);
  }
  const int64_t id = ++g_next_id;
  LlamaHandle h{};
  h.model = model;
  h.ctx = ctx;
  h.vocab = vocab;
  h.n_vocab = llama_vocab_n_tokens(vocab);
  h.n_embd = llama_model_n_embd(model);
  h.n_ctx = static_cast<int32_t>(llama_n_ctx(ctx));
  h.embeddings = embeddings;
  g_handles.emplace(id, h);

  info[0] = id;
  info[1] = h.n_vocab;
  info[2] = h.n_embd;
  info[3] = h.n_ctx;
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_llama_open", 2);
}

extern "C" int sext_llama_close(int64_t handle) try {
  LlamaHandle h{};
  {
    std::lock_guard<std::mutex> lock(g_mu);
    auto it = g_handles.find(handle);
    if (it == g_handles.end()) return fail_msg("invalid llama handle");
    h = it->second;
    g_handles.erase(it);
  }
  if (h.ctx) llama_free(h.ctx);
  if (h.model) llama_model_free(h.model);
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_llama_close", 2);
}

extern "C" int sext_llama_tokenize(int64_t handle, const int64_t* text_raw, size_t text_len,
                                   int64_t add_special, int64_t* out, size_t out_cap,
                                   int64_t* meta, size_t meta_cap) try {
  std::string text;
  if (!sext::decode_bytes(text_raw, text_len, text)) {
    return fail_msg("invalid UTF-8 text bytes");
  }

  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid llama handle");

  std::vector<llama_token> toks;
  if (!tokenize_string(it->second.vocab, text, add_special != 0, toks)) {
    return fail_msg("llama_tokenize failed", 2);
  }

  sext::ByteWriter w;
  w.write_u32_le(static_cast<uint32_t>(toks.size()));
  for (llama_token tok : toks) {
    w.write_i64_le(static_cast<int64_t>(tok));
  }
  return g_bufs.deliver(std::move(w.buf), out, out_cap, meta, meta_cap);
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_llama_tokenize", 2);
}

extern "C" int sext_llama_detokenize(int64_t handle, const int64_t* tokens_raw, size_t tokens_len,
                                     int64_t* out, size_t out_cap, int64_t* meta,
                                     size_t meta_cap) try {
  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid llama handle");

  std::string text;
  for (size_t i = 0; i < tokens_len; ++i) {
    append_piece(it->second.vocab, static_cast<llama_token>(tokens_raw[i]), text);
  }
  return g_bufs.deliver(std::move(text), out, out_cap, meta, meta_cap);
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_llama_detokenize", 2);
}

// cfg_i = [max_tokens, top_k, seed], cfg_f = [temperature, top_p]
extern "C" int sext_llama_generate(int64_t handle, const int64_t* prompt_raw, size_t prompt_len,
                                   const int64_t* cfg_i, size_t cfg_i_len, const double* cfg_f,
                                   size_t cfg_f_len, int64_t* out, size_t out_cap, int64_t* meta,
                                   size_t meta_cap) try {
  if (!cfg_i || cfg_i_len < 3 || !cfg_f || cfg_f_len < 2) {
    return fail_msg("invalid generation config arrays");
  }
  const int64_t max_tokens = cfg_i[0];
  const int64_t top_k = cfg_i[1];
  const int64_t seed = cfg_i[2];
  const double temperature = cfg_f[0];
  const double top_p = cfg_f[1];
  if (max_tokens < 0 || !std::isfinite(temperature) || !std::isfinite(top_p)) {
    return fail_msg("invalid generation parameters");
  }
  std::string prompt;
  if (!sext::decode_bytes(prompt_raw, prompt_len, prompt)) {
    return fail_msg("invalid UTF-8 prompt bytes");
  }

  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid llama handle");
  LlamaHandle& h = it->second;

  std::vector<llama_token> tokens;
  if (!tokenize_string(h.vocab, prompt, true, tokens)) {
    return fail_msg("failed to tokenize prompt", 2);
  }
  if (tokens.empty()) {
    return g_bufs.deliver(std::string(), out, out_cap, meta, meta_cap);
  }

  llama_memory_t mem = llama_get_memory(h.ctx);
  if (mem) llama_memory_clear(mem, true);

  llama_batch_ext* batch = llama_batch_ext_init(h.ctx);
  if (!batch) return fail_msg("llama_batch_ext_init failed", 2);

  const uint32_t n_batch = std::max<uint32_t>(1u, llama_n_batch(h.ctx));
  llama_pos pos = 0;
  for (size_t start = 0; start < tokens.size(); start += n_batch) {
    llama_batch_ext_clear(batch);
    const size_t end = std::min(tokens.size(), start + n_batch);
    for (size_t i = start; i < end; ++i) {
      int32_t idx = llama_batch_ext_add_token(batch, 0, tokens[i]);
      if (idx < 0) {
        llama_batch_ext_free(batch);
        return fail_msg("llama_batch_ext_add_token failed on prompt", 2);
      }
      llama_batch_ext_set_pos(batch, idx, &pos);
      llama_batch_ext_set_output_logits(batch, idx, (i + 1 == tokens.size()));
      ++pos;
    }
    if (llama_process(h.ctx, LLAMA_PROCESS_TYPE_DECODE, batch) != 0) {
      llama_batch_ext_free(batch);
      return fail_msg("llama_process failed on prompt", 2);
    }
  }

  auto sparams = llama_sampler_chain_default_params();
  llama_sampler* sampler = llama_sampler_chain_init(sparams);
  if (temperature <= 0.0) {
    llama_sampler_chain_add(sampler, llama_sampler_init_greedy());
  } else {
    if (top_k > 0) llama_sampler_chain_add(sampler, llama_sampler_init_top_k(static_cast<int32_t>(top_k)));
    if (top_p > 0.0 && top_p < 1.0) {
      llama_sampler_chain_add(sampler, llama_sampler_init_top_p(static_cast<float>(top_p), 1));
    }
    llama_sampler_chain_add(sampler, llama_sampler_init_temp(static_cast<float>(temperature)));
    uint32_t u_seed = seed < 0 ? LLAMA_DEFAULT_SEED : static_cast<uint32_t>(seed);
    llama_sampler_chain_add(sampler, llama_sampler_init_dist(u_seed));
  }

  std::string generated;
  for (int64_t step = 0; step < max_tokens; ++step) {
    if (pos >= h.n_ctx) break;
    llama_token next_tok = llama_sampler_sample(sampler, h.ctx, -1);
    if (llama_vocab_is_eog(h.vocab, next_tok)) break;
    append_piece(h.vocab, next_tok, generated);

    llama_batch_ext_clear(batch);
    int32_t idx = llama_batch_ext_add_token(batch, 0, next_tok);
    if (idx < 0) {
      llama_sampler_free(sampler);
      llama_batch_ext_free(batch);
      return fail_msg("llama_batch_ext_add_token failed during generation", 2);
    }
    llama_batch_ext_set_pos(batch, idx, &pos);
    llama_batch_ext_set_output_logits(batch, idx, true);
    ++pos;
    if (llama_process(h.ctx, LLAMA_PROCESS_TYPE_DECODE, batch) != 0) {
      llama_sampler_free(sampler);
      llama_batch_ext_free(batch);
      return fail_msg("llama_process failed during generation", 2);
    }
  }

  llama_sampler_free(sampler);
  llama_batch_ext_free(batch);
  return g_bufs.deliver(std::move(generated), out, out_cap, meta, meta_cap);
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_llama_generate", 2);
}

extern "C" int sext_llama_embed(int64_t handle, const int64_t* text_raw, size_t text_len,
                                int64_t normalize, double* out, size_t out_cap) try {
  std::string text;
  if (!sext::decode_bytes(text_raw, text_len, text)) {
    return fail_msg("invalid UTF-8 text bytes");
  }

  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid llama handle");
  LlamaHandle& h = it->second;
  if (!h.embeddings) return fail_msg("model was not opened with embeddings=true");
  if (!out || out_cap != static_cast<size_t>(h.n_embd)) {
    return fail_msg("embedding output buffer length does not match model embedding_dim");
  }

  std::vector<llama_token> tokens;
  if (!tokenize_string(h.vocab, text, true, tokens) || tokens.empty()) {
    return fail_msg("failed to tokenize text for embedding", 2);
  }

  llama_memory_t mem = llama_get_memory(h.ctx);
  if (mem) llama_memory_clear(mem, true);

  llama_batch_ext* batch = llama_batch_ext_init(h.ctx);
  if (!batch) return fail_msg("llama_batch_ext_init failed", 2);

  for (size_t i = 0; i < tokens.size(); ++i) {
    int32_t idx = llama_batch_ext_add_token(batch, 0, tokens[i]);
    if (idx < 0) {
      llama_batch_ext_free(batch);
      return fail_msg("llama_batch_ext_add_token failed in embed", 2);
    }
    llama_pos p = static_cast<llama_pos>(i);
    llama_batch_ext_set_pos(batch, idx, &p);
    llama_batch_ext_set_output_embd(batch, idx, true);
  }

  enum llama_process_type ptype =
      (llama_model_has_encoder(h.model) && !llama_model_has_decoder(h.model))
          ? LLAMA_PROCESS_TYPE_ENCODE
          : LLAMA_PROCESS_TYPE_DECODE;
  int32_t rc = llama_process(h.ctx, ptype, batch);
  llama_batch_ext_free(batch);
  if (rc != 0) return fail_msg("llama_process failed in embed", 2);

  const float* emb = llama_get_embeddings_seq(h.ctx, 0);
  if (!emb) emb = llama_get_embeddings_ith(h.ctx, -1);
  if (!emb) return fail_msg("llama returned null embeddings", 2);

  double norm_sq = 0.0;
  for (int32_t i = 0; i < h.n_embd; ++i) {
    const double v = static_cast<double>(emb[i]);
    out[i] = v;
    norm_sq += v * v;
  }
  if (normalize != 0 && norm_sq > 0.0) {
    const double inv = 1.0 / std::sqrt(norm_sq);
    for (int32_t i = 0; i < h.n_embd; ++i) out[i] *= inv;
  }
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_llama_embed", 2);
}

extern "C" int sext_llama_buf_read(int64_t id, int64_t offset, int64_t* out, size_t out_cap) {
  return g_bufs.read(id, offset, out, out_cap);
}

extern "C" int sext_llama_buf_free(int64_t id) {
  return g_bufs.free(id);
}

extern "C" int sext_llama_last_error(int64_t* out, size_t out_cap, int64_t* meta,
                                     size_t meta_cap) {
  return g_err.read(out, out_cap, meta, meta_cap);
}
