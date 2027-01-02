#include <mecab.h>

#include <cstdint>
#include <cstring>
#include <limits>
#include <map>
#include <mutex>
#include <string>
#include <vector>

#include "../common/sext_wire.hpp"

namespace {

std::mutex g_mu;
std::map<int64_t, mecab_t*> g_handles;
int64_t g_next_id = 0;
sext::BufferStore g_bufs;
sext::ErrorStore g_err;

int fail_msg(const std::string& msg, int code = 1) {
  g_err.set(msg);
  return code;
}

std::vector<std::string> split_csv_feature(const char* feature) {
  std::vector<std::string> fields;
  if (!feature || *feature == '\0') return fields;
  std::string cur;
  bool in_quotes = false;
  for (const char* p = feature; *p != '\0'; ++p) {
    if (in_quotes) {
      if (*p == '"') {
        if (*(p + 1) == '"') {
          cur.push_back('"');
          ++p;
        } else {
          in_quotes = false;
        }
      } else {
        cur.push_back(*p);
      }
    } else if (*p == '"') {
      in_quotes = true;
    } else if (*p == ',') {
      fields.push_back(std::move(cur));
      cur.clear();
    } else {
      cur.push_back(*p);
    }
  }
  fields.push_back(std::move(cur));
  return fields;
}

}  // namespace

extern "C" int sext_mecab_open(const int64_t* args_raw, size_t args_len, int64_t* info,
                               size_t info_len) try {
  if (!info || info_len < 1 || args_len > 8192) {
    return fail_msg("invalid MeCab open arguments");
  }
  std::string args;
  if (!sext::decode_cstr(args_raw, args_len, args)) {
    return fail_msg("invalid MeCab option string");
  }

  mecab_t* tagger = mecab_new2(args.c_str());
  if (!tagger) {
    const char* err = mecab_strerror(nullptr);
    return fail_msg(err ? std::string(err) : "mecab_new2 failed", 2);
  }

  std::lock_guard<std::mutex> lock(g_mu);
  if (g_next_id == std::numeric_limits<int64_t>::max()) {
    mecab_destroy(tagger);
    return fail_msg("handle overflow", 4);
  }
  const int64_t id = ++g_next_id;
  g_handles.emplace(id, tagger);
  info[0] = id;
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_mecab_open", 2);
}

extern "C" int sext_mecab_close(int64_t handle) try {
  mecab_t* tagger = nullptr;
  {
    std::lock_guard<std::mutex> lock(g_mu);
    auto it = g_handles.find(handle);
    if (it == g_handles.end()) return fail_msg("invalid MeCab handle");
    tagger = it->second;
    g_handles.erase(it);
  }
  if (tagger) mecab_destroy(tagger);
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_mecab_close", 2);
}

extern "C" int sext_mecab_tokenize(int64_t handle, const int64_t* text_raw, size_t text_len,
                                   int64_t* out, size_t out_cap, int64_t* meta,
                                   size_t meta_cap) try {
  std::string text;
  if (!sext::decode_bytes(text_raw, text_len, text)) {
    return fail_msg("invalid UTF-8 bytes");
  }

  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid MeCab handle");

  mecab_t* tagger = it->second;
  const mecab_node_t* node = mecab_sparse_tonode2(tagger, text.data(), text.size());
  if (!node) {
    const char* err = mecab_strerror(tagger);
    return fail_msg(err ? std::string(err) : "mecab_sparse_tonode2 failed", 2);
  }

  struct RawToken {
    std::string surface;
    uint32_t byte_start;
    uint32_t byte_end;
    std::vector<std::string> details;
  };
  std::vector<RawToken> tokens;
  const char* base = text.data();
  const char* end_ptr = base + text.size();

  for (const mecab_node_t* cur = node; cur != nullptr; cur = cur->next) {
    if (cur->stat == MECAB_BOS_NODE || cur->stat == MECAB_EOS_NODE) continue;
    uint32_t start = 0;
    uint32_t end = 0;
    if (cur->surface >= base && cur->surface <= end_ptr) {
      start = static_cast<uint32_t>(cur->surface - base);
      end = start + static_cast<uint32_t>(cur->length);
    }
    tokens.push_back(RawToken{
        std::string(cur->surface, cur->length),
        start,
        end,
        split_csv_feature(cur->feature),
    });
  }

  sext::ByteWriter w;
  w.write_u32_le(static_cast<uint32_t>(tokens.size()));
  for (const auto& t : tokens) {
    w.write_len_string(t.surface);
    w.write_u32_le(t.byte_start);
    w.write_u32_le(t.byte_end);
    w.write_u32_le(static_cast<uint32_t>(t.details.size()));
    for (const auto& d : t.details) {
      w.write_len_string(d);
    }
  }
  return g_bufs.deliver(std::move(w.buf), out, out_cap, meta, meta_cap);
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_mecab_tokenize", 2);
}

extern "C" int sext_mecab_buf_read(int64_t id, int64_t offset, int64_t* out, size_t out_cap) {
  return g_bufs.read(id, offset, out, out_cap);
}

extern "C" int sext_mecab_buf_free(int64_t id) {
  return g_bufs.free(id);
}

extern "C" int sext_mecab_last_error(int64_t* out, size_t out_cap, int64_t* meta,
                                     size_t meta_cap) {
  return g_err.read(out, out_cap, meta, meta_cap);
}
