#include <lindera.h>

#include <cstdint>
#include <limits>
#include <map>
#include <mutex>
#include <string>

#include "../common/sext_wire.hpp"

namespace {

std::mutex g_mu;
std::map<int64_t, LinderaTokenizer*> g_handles;
int64_t g_next_id = 0;
sext::BufferStore g_bufs;
sext::ErrorStore g_err;

int fail_msg(const std::string& msg, int code = 1) {
  g_err.set(msg);
  return code;
}

int fail_lindera(const char* op, LinderaError* err) {
  std::string msg(op);
  if (err) {
    LinderaStr s = lindera_error_message(err);
    if (s.ptr && s.len > 0) {
      msg += ": ";
      msg.append(reinterpret_cast<const char*>(s.ptr), s.len);
    }
    lindera_error_free(err);
  }
  g_err.set(msg);
  return 2;
}

int register_tokenizer(LinderaTokenizer* tok, int64_t* info) {
  std::lock_guard<std::mutex> lock(g_mu);
  if (g_next_id == std::numeric_limits<int64_t>::max()) {
    lindera_tokenizer_free(tok);
    return fail_msg("handle overflow", 4);
  }
  const int64_t id = ++g_next_id;
  g_handles.emplace(id, tok);
  info[0] = id;
  return 0;
}

}  // namespace

extern "C" int sext_lindera_open(const int64_t* dict_raw, size_t dict_len,
                                 const int64_t* user_dict_raw, size_t user_dict_len,
                                 int64_t mode_code, int64_t keep_ws, int64_t* info,
                                 size_t info_len) try {
  if (!info || info_len < 1 || dict_len == 0 || dict_len > 4096 || user_dict_len > 4096) {
    return fail_msg("invalid Lindera open arguments");
  }
  std::string dict_uri, user_dict;
  if (!sext::decode_cstr(dict_raw, dict_len, dict_uri) ||
      !sext::decode_cstr(user_dict_raw, user_dict_len, user_dict)) {
    return fail_msg("invalid UTF-8 dictionary URI");
  }

  LinderaTokenizerBuilder* builder = nullptr;
  LinderaError* err = nullptr;
  if (lindera_tokenizer_builder_new(&builder, &err) != LINDERA_STATUS_OK) {
    return fail_lindera("lindera_tokenizer_builder_new", err);
  }

  auto fail_with_builder = [&](const char* op, LinderaError* e) {
    lindera_tokenizer_builder_free(builder);
    return fail_lindera(op, e);
  };

  if (lindera_tokenizer_builder_set_dictionary(
          builder, reinterpret_cast<const uint8_t*>(dict_uri.data()), dict_uri.size(), &err) !=
      LINDERA_STATUS_OK) {
    return fail_with_builder("lindera_tokenizer_builder_set_dictionary", err);
  }

  if (!user_dict.empty()) {
    if (lindera_tokenizer_builder_set_user_dictionary(
            builder, reinterpret_cast<const uint8_t*>(user_dict.data()), user_dict.size(),
            &err) != LINDERA_STATUS_OK) {
      return fail_with_builder("lindera_tokenizer_builder_set_user_dictionary", err);
    }
  }

  LinderaMode* mode = (mode_code == 1) ? lindera_mode_decompose(nullptr) : lindera_mode_normal();
  if (!mode) {
    lindera_tokenizer_builder_free(builder);
    return fail_msg("failed to construct Lindera mode", 2);
  }
  LinderaStatus st = lindera_tokenizer_builder_set_mode(builder, mode, &err);
  lindera_mode_free(mode);
  if (st != LINDERA_STATUS_OK) {
    return fail_with_builder("lindera_tokenizer_builder_set_mode", err);
  }

  if (lindera_tokenizer_builder_set_keep_whitespace(builder, keep_ws != 0, &err) !=
      LINDERA_STATUS_OK) {
    return fail_with_builder("lindera_tokenizer_builder_set_keep_whitespace", err);
  }

  LinderaTokenizer* tok = nullptr;
  if (lindera_tokenizer_builder_build(builder, &tok, &err) != LINDERA_STATUS_OK) {
    return fail_with_builder("lindera_tokenizer_builder_build", err);
  }
  lindera_tokenizer_builder_free(builder);
  return register_tokenizer(tok, info);
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_lindera_open", 2);
}

extern "C" int sext_lindera_open_config(const int64_t* json_raw, size_t json_len, int64_t* info,
                                        size_t info_len) try {
  if (!info || info_len < 1 || json_len == 0) {
    return fail_msg("invalid Lindera config JSON");
  }
  std::string cfg;
  if (!sext::decode_bytes(json_raw, json_len, cfg)) {
    return fail_msg("invalid UTF-8 bytes in config JSON");
  }

  LinderaTokenizerBuilder* builder = nullptr;
  LinderaError* err = nullptr;
  if (lindera_tokenizer_builder_from_config(reinterpret_cast<const uint8_t*>(cfg.data()),
                                            cfg.size(), &builder, &err) != LINDERA_STATUS_OK) {
    return fail_lindera("lindera_tokenizer_builder_from_config", err);
  }
  LinderaTokenizer* tok = nullptr;
  if (lindera_tokenizer_builder_build(builder, &tok, &err) != LINDERA_STATUS_OK) {
    lindera_tokenizer_builder_free(builder);
    return fail_lindera("lindera_tokenizer_builder_build", err);
  }
  lindera_tokenizer_builder_free(builder);
  return register_tokenizer(tok, info);
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_lindera_open_config", 2);
}

extern "C" int sext_lindera_close(int64_t handle) try {
  LinderaTokenizer* tok = nullptr;
  {
    std::lock_guard<std::mutex> lock(g_mu);
    auto it = g_handles.find(handle);
    if (it == g_handles.end()) return fail_msg("invalid Lindera handle");
    tok = it->second;
    g_handles.erase(it);
  }
  if (tok) lindera_tokenizer_free(tok);
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_lindera_close", 2);
}

extern "C" int sext_lindera_tokenize(int64_t handle, const int64_t* text_raw, size_t text_len,
                                     int64_t* out, size_t out_cap, int64_t* meta,
                                     size_t meta_cap) try {
  std::string text;
  if (!sext::decode_bytes(text_raw, text_len, text)) {
    return fail_msg("invalid UTF-8 text bytes");
  }

  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid Lindera handle");

  LinderaResult* result = nullptr;
  LinderaTokens tokens{};
  LinderaError* err = nullptr;
  const uint8_t* ptr = text.empty() ? nullptr : reinterpret_cast<const uint8_t*>(text.data());
  if (lindera_tokenizer_tokenize(it->second, ptr, text.size(), &result, &tokens, &err) !=
      LINDERA_STATUS_OK) {
    return fail_lindera("lindera_tokenizer_tokenize", err);
  }

  sext::ByteWriter w;
  w.write_u32_le(static_cast<uint32_t>(tokens.len));
  for (size_t i = 0; i < tokens.len; ++i) {
    const LinderaToken& tok = tokens.tokens[i];
    w.write_len_bytes(reinterpret_cast<const char*>(tok.surface.ptr), tok.surface.len);
    w.write_u32_le(static_cast<uint32_t>(tok.byte_start));
    w.write_u32_le(static_cast<uint32_t>(tok.byte_end));
    w.write_u32_le(static_cast<uint32_t>(tok.details_len));
    for (size_t j = 0; j < tok.details_len; ++j) {
      w.write_len_bytes(reinterpret_cast<const char*>(tok.details[j].ptr), tok.details[j].len);
    }
  }
  lindera_result_free(result);
  return g_bufs.deliver(std::move(w.buf), out, out_cap, meta, meta_cap);
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_lindera_tokenize", 2);
}

extern "C" int sext_lindera_buf_read(int64_t id, int64_t offset, int64_t* out, size_t out_cap) {
  return g_bufs.read(id, offset, out, out_cap);
}

extern "C" int sext_lindera_buf_free(int64_t id) {
  return g_bufs.free(id);
}

extern "C" int sext_lindera_last_error(int64_t* out, size_t out_cap, int64_t* meta,
                                       size_t meta_cap) {
  return g_err.read(out, out_cap, meta, meta_cap);
}
