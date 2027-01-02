#include <lmdb.h>

#include <cstdint>
#include <cstring>
#include <limits>
#include <map>
#include <mutex>
#include <string>

#include "../common/sext_wire.hpp"

namespace {

struct LmdbHandle {
  MDB_env* env = nullptr;
  MDB_dbi dbi = 0;
  bool read_only = false;
};

std::mutex g_mu;
std::map<int64_t, LmdbHandle> g_handles;
int64_t g_next_id = 0;
sext::BufferStore g_bufs;
sext::ErrorStore g_err;

int fail_mdb(const char* op, int rc) {
  g_err.set(std::string(op) + ": " + mdb_strerror(rc));
  return 2;
}

int fail_msg(const std::string& msg, int code = 1) {
  g_err.set(msg);
  return code;
}

}  // namespace

extern "C" int sext_lmdb_open(const int64_t* path_raw, size_t path_len, int64_t map_size,
                              int64_t max_dbs, int64_t flags, int64_t* info, size_t info_len) try {
  if (!info || info_len < 1 || path_len == 0 || path_len > 4096) {
    return fail_msg("invalid open arguments");
  }
  std::string path;
  if (!sext::decode_cstr(path_raw, path_len, path)) {
    return fail_msg("invalid UTF-8/C path");
  }
  MDB_env* env = nullptr;
  int rc = mdb_env_create(&env);
  if (rc != 0) return fail_mdb("mdb_env_create", rc);

  if (map_size > 0) {
    rc = mdb_env_set_mapsize(env, static_cast<size_t>(map_size));
    if (rc != 0) {
      mdb_env_close(env);
      return fail_mdb("mdb_env_set_mapsize", rc);
    }
  }
  if (max_dbs > 0) {
    rc = mdb_env_set_maxdbs(env, static_cast<MDB_dbi>(max_dbs));
    if (rc != 0) {
      mdb_env_close(env);
      return fail_mdb("mdb_env_set_maxdbs", rc);
    }
  }

  unsigned int mdb_flags = 0;
  const bool read_only = (flags & 1) != 0;
  if (read_only) mdb_flags |= MDB_RDONLY;
  if ((flags & 2) != 0) mdb_flags |= MDB_NOSUBDIR;

  rc = mdb_env_open(env, path.c_str(), mdb_flags, 0664);
  if (rc != 0) {
    mdb_env_close(env);
    return fail_mdb("mdb_env_open", rc);
  }

  MDB_txn* txn = nullptr;
  rc = mdb_txn_begin(env, nullptr, read_only ? MDB_RDONLY : 0, &txn);
  if (rc != 0) {
    mdb_env_close(env);
    return fail_mdb("mdb_txn_begin", rc);
  }
  MDB_dbi dbi = 0;
  rc = mdb_dbi_open(txn, nullptr, 0, &dbi);
  if (rc != 0) {
    mdb_txn_abort(txn);
    mdb_env_close(env);
    return fail_mdb("mdb_dbi_open", rc);
  }
  if (read_only) {
    mdb_txn_abort(txn);
  } else {
    rc = mdb_txn_commit(txn);
    if (rc != 0) {
      mdb_env_close(env);
      return fail_mdb("mdb_txn_commit", rc);
    }
  }

  std::lock_guard<std::mutex> lock(g_mu);
  if (g_next_id == std::numeric_limits<int64_t>::max()) {
    mdb_env_close(env);
    return fail_msg("handle overflow", 4);
  }
  const int64_t id = ++g_next_id;
  g_handles.emplace(id, LmdbHandle{env, dbi, read_only});
  info[0] = id;
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_lmdb_open", 2);
}

extern "C" int sext_lmdb_close(int64_t handle) try {
  MDB_env* env = nullptr;
  {
    std::lock_guard<std::mutex> lock(g_mu);
    auto it = g_handles.find(handle);
    if (it == g_handles.end()) return fail_msg("invalid LMDB handle");
    env = it->second.env;
    g_handles.erase(it);
  }
  if (env) mdb_env_close(env);
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_lmdb_close", 2);
}

extern "C" int sext_lmdb_get(int64_t handle, const int64_t* key_raw, size_t key_len,
                             int64_t* out, size_t out_cap, int64_t* meta, size_t meta_cap) try {
  std::string key;
  if (!sext::decode_bytes(key_raw, key_len, key)) return fail_msg("invalid key bytes");
  if (key.empty()) return fail_msg("LMDB key cannot be empty");

  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid LMDB handle");

  MDB_txn* txn = nullptr;
  int rc = mdb_txn_begin(it->second.env, nullptr, MDB_RDONLY, &txn);
  if (rc != 0) return fail_mdb("mdb_txn_begin", rc);

  MDB_val k{key.size(), const_cast<char*>(key.data())};
  MDB_val v{0, nullptr};
  rc = mdb_get(txn, it->second.dbi, &k, &v);
  if (rc == MDB_NOTFOUND) {
    mdb_txn_abort(txn);
    if (meta && meta_cap >= 2) {
      meta[0] = 0;
      meta[1] = 0;
    }
    return 10;
  }
  if (rc != 0) {
    mdb_txn_abort(txn);
    return fail_mdb("mdb_get", rc);
  }
  std::string payload(static_cast<const char*>(v.mv_data), v.mv_size);
  mdb_txn_abort(txn);
  return g_bufs.deliver(std::move(payload), out, out_cap, meta, meta_cap);
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_lmdb_get", 2);
}

extern "C" int sext_lmdb_put(int64_t handle, const int64_t* key_raw, size_t key_len,
                             const int64_t* val_raw, size_t val_len, int64_t flags) try {
  std::string key, val;
  if (!sext::decode_bytes(key_raw, key_len, key) || !sext::decode_bytes(val_raw, val_len, val)) {
    return fail_msg("invalid key or value bytes");
  }
  if (key.empty()) return fail_msg("LMDB key cannot be empty");

  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid LMDB handle");
  if (it->second.read_only) return fail_msg("LMDB environment is read-only");

  MDB_txn* txn = nullptr;
  int rc = mdb_txn_begin(it->second.env, nullptr, 0, &txn);
  if (rc != 0) return fail_mdb("mdb_txn_begin", rc);

  MDB_val k{key.size(), const_cast<char*>(key.data())};
  MDB_val v{val.size(), const_cast<char*>(val.data())};
  unsigned int put_flags = (flags & 1) != 0 ? MDB_NOOVERWRITE : 0;
  rc = mdb_put(txn, it->second.dbi, &k, &v, put_flags);
  if (rc == MDB_KEYEXIST) {
    mdb_txn_abort(txn);
    return 11;
  }
  if (rc != 0) {
    mdb_txn_abort(txn);
    return fail_mdb("mdb_put", rc);
  }
  rc = mdb_txn_commit(txn);
  if (rc != 0) return fail_mdb("mdb_txn_commit", rc);
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_lmdb_put", 2);
}

extern "C" int sext_lmdb_del(int64_t handle, const int64_t* key_raw, size_t key_len) try {
  std::string key;
  if (!sext::decode_bytes(key_raw, key_len, key)) return fail_msg("invalid key bytes");
  if (key.empty()) return fail_msg("LMDB key cannot be empty");

  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid LMDB handle");
  if (it->second.read_only) return fail_msg("LMDB environment is read-only");

  MDB_txn* txn = nullptr;
  int rc = mdb_txn_begin(it->second.env, nullptr, 0, &txn);
  if (rc != 0) return fail_mdb("mdb_txn_begin", rc);

  MDB_val k{key.size(), const_cast<char*>(key.data())};
  rc = mdb_del(txn, it->second.dbi, &k, nullptr);
  if (rc == MDB_NOTFOUND) {
    mdb_txn_abort(txn);
    return 10;
  }
  if (rc != 0) {
    mdb_txn_abort(txn);
    return fail_mdb("mdb_del", rc);
  }
  rc = mdb_txn_commit(txn);
  if (rc != 0) return fail_mdb("mdb_txn_commit", rc);
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_lmdb_del", 2);
}

extern "C" int sext_lmdb_write_batch(int64_t handle, const int64_t* ops_raw, size_t ops_len) try {
  std::string encoded;
  if (!sext::decode_bytes(ops_raw, ops_len, encoded)) return fail_msg("invalid batch bytes");
  sext::ByteReader reader(encoded);
  uint32_t count = 0;
  if (!reader.read_u32_le(count)) return fail_msg("truncated batch header");

  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid LMDB handle");
  if (it->second.read_only) return fail_msg("LMDB environment is read-only");

  MDB_txn* txn = nullptr;
  int rc = mdb_txn_begin(it->second.env, nullptr, 0, &txn);
  if (rc != 0) return fail_mdb("mdb_txn_begin", rc);

  for (uint32_t i = 0; i < count; ++i) {
    uint8_t tag = 0;
    std::string key;
    if (!reader.read_u8(tag) || !reader.read_len_bytes(key) || key.empty()) {
      mdb_txn_abort(txn);
      return fail_msg("malformed batch operation");
    }
    MDB_val k{key.size(), const_cast<char*>(key.data())};
    if (tag == 1) {
      std::string val;
      if (!reader.read_len_bytes(val)) {
        mdb_txn_abort(txn);
        return fail_msg("malformed batch put value");
      }
      MDB_val v{val.size(), const_cast<char*>(val.data())};
      rc = mdb_put(txn, it->second.dbi, &k, &v, 0);
      if (rc != 0) {
        mdb_txn_abort(txn);
        return fail_mdb("mdb_put", rc);
      }
    } else if (tag == 2) {
      rc = mdb_del(txn, it->second.dbi, &k, nullptr);
      if (rc != 0 && rc != MDB_NOTFOUND) {
        mdb_txn_abort(txn);
        return fail_mdb("mdb_del", rc);
      }
    } else {
      mdb_txn_abort(txn);
      return fail_msg("unknown batch tag");
    }
  }

  rc = mdb_txn_commit(txn);
  if (rc != 0) return fail_mdb("mdb_txn_commit", rc);
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_lmdb_write_batch", 2);
}

extern "C" int sext_lmdb_scan(int64_t handle, const int64_t* prefix_raw, size_t prefix_len,
                              int64_t limit, int64_t* out, size_t out_cap, int64_t* meta,
                              size_t meta_cap) try {
  std::string prefix;
  if (!sext::decode_bytes(prefix_raw, prefix_len, prefix)) return fail_msg("invalid prefix bytes");

  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid LMDB handle");

  MDB_txn* txn = nullptr;
  int rc = mdb_txn_begin(it->second.env, nullptr, MDB_RDONLY, &txn);
  if (rc != 0) return fail_mdb("mdb_txn_begin", rc);

  MDB_cursor* cur = nullptr;
  rc = mdb_cursor_open(txn, it->second.dbi, &cur);
  if (rc != 0) {
    mdb_txn_abort(txn);
    return fail_mdb("mdb_cursor_open", rc);
  }

  std::vector<std::pair<std::string, std::string>> rows;
  MDB_val k{0, nullptr};
  MDB_val v{0, nullptr};
  if (prefix.empty()) {
    rc = mdb_cursor_get(cur, &k, &v, MDB_FIRST);
  } else {
    k.mv_size = prefix.size();
    k.mv_data = const_cast<char*>(prefix.data());
    rc = mdb_cursor_get(cur, &k, &v, MDB_SET_RANGE);
  }

  while (rc == 0) {
    if (limit > 0 && static_cast<int64_t>(rows.size()) >= limit) break;
    const auto* kp = static_cast<const char*>(k.mv_data);
    if (!prefix.empty()) {
      if (k.mv_size < prefix.size() || std::memcmp(kp, prefix.data(), prefix.size()) != 0) {
        break;
      }
    }
    rows.emplace_back(std::string(kp, k.mv_size),
                      std::string(static_cast<const char*>(v.mv_data), v.mv_size));
    rc = mdb_cursor_get(cur, &k, &v, MDB_NEXT);
  }

  mdb_cursor_close(cur);
  mdb_txn_abort(txn);
  if (rc != 0 && rc != MDB_NOTFOUND) return fail_mdb("mdb_cursor_get", rc);

  sext::ByteWriter w;
  w.write_u32_le(static_cast<uint32_t>(rows.size()));
  for (const auto& row : rows) {
    w.write_len_string(row.first);
    w.write_len_string(row.second);
  }
  return g_bufs.deliver(std::move(w.buf), out, out_cap, meta, meta_cap);
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_lmdb_scan", 2);
}

extern "C" int sext_lmdb_sync(int64_t handle, int64_t force) try {
  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid LMDB handle");
  int rc = mdb_env_sync(it->second.env, force != 0 ? 1 : 0);
  if (rc != 0) return fail_mdb("mdb_env_sync", rc);
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_lmdb_sync", 2);
}

extern "C" int sext_lmdb_buf_read(int64_t id, int64_t offset, int64_t* out, size_t out_cap) {
  return g_bufs.read(id, offset, out, out_cap);
}

extern "C" int sext_lmdb_buf_free(int64_t id) {
  return g_bufs.free(id);
}

extern "C" int sext_lmdb_last_error(int64_t* out, size_t out_cap, int64_t* meta, size_t meta_cap) {
  return g_err.read(out, out_cap, meta, meta_cap);
}
