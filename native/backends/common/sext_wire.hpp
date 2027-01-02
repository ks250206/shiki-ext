#pragma once

#include <algorithm>
#include <cstdint>
#include <cstring>
#include <limits>
#include <map>
#include <mutex>
#include <string>
#include <vector>

namespace sext {

inline bool decode_bytes(const int64_t* src, size_t len, std::string& out) {
  out.clear();
  if (len == 0) return true;
  if (!src) return false;
  out.reserve(len);
  for (size_t i = 0; i < len; ++i) {
    if (src[i] < 0 || src[i] > 255) return false;
    out.push_back(static_cast<char>(static_cast<uint8_t>(src[i])));
  }
  return true;
}

inline bool decode_cstr(const int64_t* src, size_t len, std::string& out) {
  if (!decode_bytes(src, len, out)) return false;
  return out.find('\0') == std::string::npos;
}

struct ByteWriter {
  std::string buf;

  void write_u8(uint8_t v) { buf.push_back(static_cast<char>(v)); }

  void write_u32_le(uint32_t v) {
    buf.push_back(static_cast<char>(v & 0xFFu));
    buf.push_back(static_cast<char>((v >> 8) & 0xFFu));
    buf.push_back(static_cast<char>((v >> 16) & 0xFFu));
    buf.push_back(static_cast<char>((v >> 24) & 0xFFu));
  }

  void write_i64_le(int64_t v) {
    uint64_t u = static_cast<uint64_t>(v);
    for (int i = 0; i < 8; ++i) {
      buf.push_back(static_cast<char>((u >> (8 * i)) & 0xFFu));
    }
  }

  void write_f64_le(double v) {
    uint64_t u = 0;
    std::memcpy(&u, &v, sizeof(u));
    write_i64_le(static_cast<int64_t>(u));
  }

  void write_len_bytes(const char* data, size_t len) {
    write_u32_le(static_cast<uint32_t>(len));
    if (len > 0 && data) buf.append(data, len);
  }

  void write_len_string(const std::string& s) {
    write_len_bytes(s.data(), s.size());
  }
};

struct ByteReader {
  const char* data = nullptr;
  size_t size = 0;
  size_t pos = 0;

  explicit ByteReader(const std::string& s) : data(s.data()), size(s.size()), pos(0) {}

  bool read_u8(uint8_t& out) {
    if (pos + 1 > size) return false;
    out = static_cast<uint8_t>(data[pos++]);
    return true;
  }

  bool read_u32_le(uint32_t& out) {
    if (pos + 4 > size) return false;
    const auto* p = reinterpret_cast<const uint8_t*>(data + pos);
    out = static_cast<uint32_t>(p[0]) | (static_cast<uint32_t>(p[1]) << 8) |
          (static_cast<uint32_t>(p[2]) << 16) | (static_cast<uint32_t>(p[3]) << 24);
    pos += 4;
    return true;
  }

  bool read_i64_le(int64_t& out) {
    if (pos + 8 > size) return false;
    const auto* p = reinterpret_cast<const uint8_t*>(data + pos);
    uint64_t u = 0;
    for (int i = 0; i < 8; ++i) {
      u |= static_cast<uint64_t>(p[i]) << (8 * i);
    }
    out = static_cast<int64_t>(u);
    pos += 8;
    return true;
  }

  bool read_f64_le(double& out) {
    int64_t bits = 0;
    if (!read_i64_le(bits)) return false;
    uint64_t u = static_cast<uint64_t>(bits);
    std::memcpy(&out, &u, sizeof(out));
    return true;
  }

  bool read_len_bytes(std::string& out) {
    uint32_t len = 0;
    if (!read_u32_le(len)) return false;
    if (len > size - pos) return false;
    out.assign(data + pos, len);
    pos += len;
    return true;
  }
};

class BufferStore {
 public:
  int deliver(std::string payload, int64_t* out, size_t out_cap, int64_t* meta, size_t meta_cap) {
    if (!meta || meta_cap < 2) return 1;
    const size_t total = payload.size();
    const size_t n = std::min(total, out_cap);
    if (n > 0 && !out) return 1;
    for (size_t i = 0; i < n; ++i) {
      out[i] = static_cast<int64_t>(static_cast<uint8_t>(payload[i]));
    }
    meta[0] = static_cast<int64_t>(total);
    if (total <= out_cap) {
      meta[1] = 0;
      return 0;
    }
    std::lock_guard<std::mutex> lock(mu_);
    if (next_id_ == std::numeric_limits<int64_t>::max()) return 4;
    const int64_t id = ++next_id_;
    buffers_.emplace(id, std::move(payload));
    meta[1] = id;
    return 0;
  }

  int read(int64_t id, int64_t offset, int64_t* out, size_t out_cap) {
    if (id <= 0 || offset < 0) return 1;
    if (out_cap > 0 && !out) return 1;
    std::lock_guard<std::mutex> lock(mu_);
    auto it = buffers_.find(id);
    if (it == buffers_.end()) return 2;
    const std::string& s = it->second;
    const size_t off = static_cast<size_t>(offset);
    if (off > s.size() || out_cap > s.size() - off) return 1;
    for (size_t i = 0; i < out_cap; ++i) {
      out[i] = static_cast<int64_t>(static_cast<uint8_t>(s[off + i]));
    }
    return 0;
  }

  int free(int64_t id) {
    if (id <= 0) return 1;
    std::lock_guard<std::mutex> lock(mu_);
    return buffers_.erase(id) > 0 ? 0 : 2;
  }

 private:
  std::mutex mu_;
  int64_t next_id_ = 0;
  std::map<int64_t, std::string> buffers_;
};

class ErrorStore {
 public:
  void set(const std::string& msg) {
    std::lock_guard<std::mutex> lock(mu_);
    last_ = msg;
  }

  void clear() {
    std::lock_guard<std::mutex> lock(mu_);
    last_.clear();
  }

  int read(int64_t* out, size_t out_cap, int64_t* meta, size_t meta_cap) {
    if (!meta || meta_cap < 1) return 1;
    std::lock_guard<std::mutex> lock(mu_);
    const size_t n = std::min(last_.size(), out_cap);
    if (n > 0 && !out) return 1;
    for (size_t i = 0; i < n; ++i) {
      out[i] = static_cast<int64_t>(static_cast<uint8_t>(last_[i]));
    }
    meta[0] = static_cast<int64_t>(n);
    return 0;
  }

 private:
  std::mutex mu_;
  std::string last_;
};

}  // namespace sext
