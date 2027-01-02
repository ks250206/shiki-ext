#include <rocksdb/c.h>

#include <cstdint>
#include <cstring>
#include <limits>
#include <map>
#include <mutex>
#include <string>
#include <vector>

#include "../common/sext_wire.hpp"

namespace {

struct RocksHandle {
  rocksdb_t* db = nullptr;
  rocksdb_options_t* opts = nullptr;
  bool read_only = false;
};

std::mutex g_mu;
std::map<int64_t, RocksHandle> g_handles;
int64_t g_next_id = 0;
sext::BufferStore g_bufs;
sext::ErrorStore g_err;

int fail_msg(const std::string& msg, int code = 1) {
  g_err.set(msg);
  return code;
}

int fail_rocks(char* errptr) {
  std::string msg = errptr ? std::string(errptr) : "RocksDB error";
  if (errptr) rocksdb_free(errptr);
  g_err.set(msg);
  return 2;
}

}  // namespace

extern "C" int sext_rocksdb_open(const int64_t* path_raw, size_t path_len,
                                 int64_t create_if_missing, int64_t read_only,
                                 int64_t* info, size_t info_len) try {
  if (!info || info_len < 1 || path_len == 0 || path_len > 4096) {
    return fail_msg("invalid open arguments");
  }
  std::string path;
  if (!sext::decode_cstr(path_raw, path_len, path)) {
    return fail_msg("invalid UTF-8/C path");
  }

  rocksdb_options_t* opts = rocksdb_options_create();
  rocksdb_options_set_create_if_missing(opts, create_if_missing != 0 ? 1 : 0);

  char* err = nullptr;
  rocksdb_t* db = nullptr;
  if (read_only != 0) {
    db = rocksdb_open_for_read_only(opts, path.c_str(), 0, &err);
  } else {
    db = rocksdb_open(opts, path.c_str(), &err);
  }
  if (err || !db) {
    rocksdb_options_destroy(opts);
    return fail_rocks(err);
  }

  std::lock_guard<std::mutex> lock(g_mu);
  if (g_next_id == std::numeric_limits<int64_t>::max()) {
    rocksdb_close(db);
    rocksdb_options_destroy(opts);
    return fail_msg("handle overflow", 4);
  }
  const int64_t id = ++g_next_id;
  g_handles.emplace(id, RocksHandle{db, opts, read_only != 0});
  info[0] = id;
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_rocksdb_open", 2);
}

extern "C" int sext_rocksdb_close(int64_t handle) try {
  RocksHandle h{};
  {
    std::lock_guard<std::mutex> lock(g_mu);
    auto it = g_handles.find(handle);
    if (it == g_handles.end()) return fail_msg("invalid RocksDB handle");
    h = it->second;
    g_handles.erase(it);
  }
  if (h.db) rocksdb_close(h.db);
  if (h.opts) rocksdb_options_destroy(h.opts);
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_rocksdb_close", 2);
}

extern "C" int sext_rocksdb_get(int64_t handle, const int64_t* key_raw, size_t key_len,
                                int64_t* out, size_t out_cap, int64_t* meta, size_t meta_cap) try {
  std::string key;
  if (!sext::decode_bytes(key_raw, key_len, key)) return fail_msg("invalid key bytes");

  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid RocksDB handle");

  rocksdb_readoptions_t* ropts = rocksdb_readoptions_create();
  size_t vallen = 0;
  char* err = nullptr;
  char* val = rocksdb_get(it->second.db, ropts, key.data(), key.size(), &vallen, &err);
  rocksdb_readoptions_destroy(ropts);
  if (err) {
    if (val) rocksdb_free(val);
    return fail_rocks(err);
  }
  if (!val) {
    if (meta && meta_cap >= 2) {
      meta[0] = 0;
      meta[1] = 0;
    }
    return 10;
  }
  std::string payload(val, vallen);
  rocksdb_free(val);
  return g_bufs.deliver(std::move(payload), out, out_cap, meta, meta_cap);
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_rocksdb_get", 2);
}

extern "C" int sext_rocksdb_put(int64_t handle, const int64_t* key_raw, size_t key_len,
                                const int64_t* val_raw, size_t val_len, int64_t sync) try {
  std::string key, val;
  if (!sext::decode_bytes(key_raw, key_len, key) || !sext::decode_bytes(val_raw, val_len, val)) {
    return fail_msg("invalid key or value bytes");
  }

  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid RocksDB handle");
  if (it->second.read_only) return fail_msg("RocksDB handle is read-only");

  rocksdb_writeoptions_t* wopts = rocksdb_writeoptions_create();
  rocksdb_writeoptions_set_sync(wopts, sync != 0 ? 1 : 0);
  char* err = nullptr;
  rocksdb_put(it->second.db, wopts, key.data(), key.size(), val.data(), val.size(), &err);
  rocksdb_writeoptions_destroy(wopts);
  if (err) return fail_rocks(err);
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_rocksdb_put", 2);
}

extern "C" int sext_rocksdb_del(int64_t handle, const int64_t* key_raw, size_t key_len,
                                int64_t sync) try {
  std::string key;
  if (!sext::decode_bytes(key_raw, key_len, key)) return fail_msg("invalid key bytes");

  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid RocksDB handle");
  if (it->second.read_only) return fail_msg("RocksDB handle is read-only");

  rocksdb_writeoptions_t* wopts = rocksdb_writeoptions_create();
  rocksdb_writeoptions_set_sync(wopts, sync != 0 ? 1 : 0);
  char* err = nullptr;
  rocksdb_delete(it->second.db, wopts, key.data(), key.size(), &err);
  rocksdb_writeoptions_destroy(wopts);
  if (err) return fail_rocks(err);
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_rocksdb_del", 2);
}

extern "C" int sext_rocksdb_write_batch(int64_t handle, const int64_t* ops_raw, size_t ops_len,
                                        int64_t sync) try {
  std::string encoded;
  if (!sext::decode_bytes(ops_raw, ops_len, encoded)) return fail_msg("invalid batch bytes");
  sext::ByteReader reader(encoded);
  uint32_t count = 0;
  if (!reader.read_u32_le(count)) return fail_msg("truncated batch header");

  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid RocksDB handle");
  if (it->second.read_only) return fail_msg("RocksDB handle is read-only");

  rocksdb_writebatch_t* batch = rocksdb_writebatch_create();
  for (uint32_t i = 0; i < count; ++i) {
    uint8_t tag = 0;
    std::string key;
    if (!reader.read_u8(tag) || !reader.read_len_bytes(key)) {
      rocksdb_writebatch_destroy(batch);
      return fail_msg("malformed batch operation");
    }
    if (tag == 1) {
      std::string val;
      if (!reader.read_len_bytes(val)) {
        rocksdb_writebatch_destroy(batch);
        return fail_msg("malformed batch put value");
      }
      rocksdb_writebatch_put(batch, key.data(), key.size(), val.data(), val.size());
    } else if (tag == 2) {
      rocksdb_writebatch_delete(batch, key.data(), key.size());
    } else {
      rocksdb_writebatch_destroy(batch);
      return fail_msg("unknown batch tag");
    }
  }

  rocksdb_writeoptions_t* wopts = rocksdb_writeoptions_create();
  rocksdb_writeoptions_set_sync(wopts, sync != 0 ? 1 : 0);
  char* err = nullptr;
  rocksdb_write(it->second.db, wopts, batch, &err);
  rocksdb_writeoptions_destroy(wopts);
  rocksdb_writebatch_destroy(batch);
  if (err) return fail_rocks(err);
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_rocksdb_write_batch", 2);
}

extern "C" int sext_rocksdb_scan(int64_t handle, const int64_t* prefix_raw, size_t prefix_len,
                                 int64_t limit, int64_t* out, size_t out_cap, int64_t* meta,
                                 size_t meta_cap) try {
  std::string prefix;
  if (!sext::decode_bytes(prefix_raw, prefix_len, prefix)) return fail_msg("invalid prefix bytes");

  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid RocksDB handle");

  rocksdb_readoptions_t* ropts = rocksdb_readoptions_create();
  rocksdb_iterator_t* iter = rocksdb_create_iterator(it->second.db, ropts);
  if (prefix.empty()) {
    rocksdb_iter_seek_to_first(iter);
  } else {
    rocksdb_iter_seek(iter, prefix.data(), prefix.size());
  }

  std::vector<std::pair<std::string, std::string>> rows;
  while (rocksdb_iter_valid(iter)) {
    if (limit > 0 && static_cast<int64_t>(rows.size()) >= limit) break;
    size_t klen = 0;
    const char* kp = rocksdb_iter_key(iter, &klen);
    if (!prefix.empty()) {
      if (klen < prefix.size() || std::memcmp(kp, prefix.data(), prefix.size()) != 0) break;
    }
    size_t vlen = 0;
    const char* vp = rocksdb_iter_value(iter, &vlen);
    rows.emplace_back(std::string(kp, klen), std::string(vp, vlen));
    rocksdb_iter_next(iter);
  }

  char* err = nullptr;
  rocksdb_iter_get_error(iter, &err);
  rocksdb_iter_destroy(iter);
  rocksdb_readoptions_destroy(ropts);
  if (err) return fail_rocks(err);

  sext::ByteWriter w;
  w.write_u32_le(static_cast<uint32_t>(rows.size()));
  for (const auto& row : rows) {
    w.write_len_string(row.first);
    w.write_len_string(row.second);
  }
  return g_bufs.deliver(std::move(w.buf), out, out_cap, meta, meta_cap);
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_rocksdb_scan", 2);
}

extern "C" int sext_rocksdb_flush(int64_t handle) try {
  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid RocksDB handle");
  if (it->second.read_only) return fail_msg("RocksDB handle is read-only");

  rocksdb_flushoptions_t* fopts = rocksdb_flushoptions_create();
  rocksdb_flushoptions_set_wait(fopts, 1);
  char* err = nullptr;
  rocksdb_flush(it->second.db, fopts, &err);
  rocksdb_flushoptions_destroy(fopts);
  if (err) return fail_rocks(err);
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_rocksdb_flush", 2);
}

extern "C" int sext_rocksdb_compact(int64_t handle) try {
  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid RocksDB handle");
  if (it->second.read_only) return fail_msg("RocksDB handle is read-only");

  rocksdb_compact_range(it->second.db, nullptr, 0, nullptr, 0);
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_rocksdb_compact", 2);
}

extern "C" int sext_rocksdb_buf_read(int64_t id, int64_t offset, int64_t* out, size_t out_cap) {
  return g_bufs.read(id, offset, out, out_cap);
}

extern "C" int sext_rocksdb_buf_free(int64_t id) {
  return g_bufs.free(id);
}

extern "C" int sext_rocksdb_last_error(int64_t* out, size_t out_cap, int64_t* meta,
                                       size_t meta_cap) {
  return g_err.read(out, out_cap, meta, meta_cap);
}
