#include <duckdb.h>

#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>
#include <map>
#include <mutex>
#include <string>
#include <vector>

#include "../common/sext_wire.hpp"

namespace {

struct DuckHandle {
  duckdb_database db = nullptr;
  duckdb_connection con = nullptr;
};

std::mutex g_mu;
std::map<int64_t, DuckHandle> g_handles;
int64_t g_next_id = 0;
sext::BufferStore g_bufs;
sext::ErrorStore g_err;

int fail_msg(const std::string& msg, int code = 1) {
  g_err.set(msg);
  return code;
}

std::string format_date(duckdb_date d) {
  duckdb_date_struct ds = duckdb_from_date(d);
  char buf[32];
  std::snprintf(buf, sizeof(buf), "%04d-%02d-%02d", ds.year, ds.month, ds.day);
  return std::string(buf);
}

std::string format_time(duckdb_time t) {
  duckdb_time_struct ts = duckdb_from_time(t);
  char buf[32];
  if (ts.micros == 0) {
    std::snprintf(buf, sizeof(buf), "%02d:%02d:%02d", ts.hour, ts.min, ts.sec);
  } else {
    std::snprintf(buf, sizeof(buf), "%02d:%02d:%02d.%06d", ts.hour, ts.min, ts.sec, ts.micros);
  }
  return std::string(buf);
}

std::string format_timestamp(duckdb_timestamp ts_raw) {
  duckdb_timestamp_struct ts = duckdb_from_timestamp(ts_raw);
  char buf[64];
  if (ts.time.micros == 0) {
    std::snprintf(buf, sizeof(buf), "%04d-%02d-%02dT%02d:%02d:%02d", ts.date.year, ts.date.month,
                  ts.date.day, ts.time.hour, ts.time.min, ts.time.sec);
  } else {
    std::snprintf(buf, sizeof(buf), "%04d-%02d-%02dT%02d:%02d:%02d.%06d", ts.date.year,
                  ts.date.month, ts.date.day, ts.time.hour, ts.time.min, ts.time.sec,
                  ts.time.micros);
  }
  return std::string(buf);
}

struct Cell {
  uint8_t tag = 0;  // 0=Null, 1=Bool, 2=Int, 3=Float, 4=Text, 5=Blob
  int64_t i = 0;
  double f = 0.0;
  std::string s;
};

Cell read_cell(duckdb_vector vec, duckdb_type col_type, duckdb_logical_type logical_type,
               idx_t row) {
  Cell c{};
  uint64_t* validity = duckdb_vector_get_validity(vec);
  if (validity && !duckdb_validity_row_is_valid(validity, row)) {
    c.tag = 0;
    return c;
  }
  void* data = duckdb_vector_get_data(vec);
  switch (col_type) {
    case DUCKDB_TYPE_BOOLEAN:
      c.tag = 1;
      c.i = static_cast<const bool*>(data)[row] ? 1 : 0;
      return c;
    case DUCKDB_TYPE_TINYINT:
      c.tag = 2;
      c.i = static_cast<int64_t>(static_cast<const int8_t*>(data)[row]);
      return c;
    case DUCKDB_TYPE_SMALLINT:
      c.tag = 2;
      c.i = static_cast<int64_t>(static_cast<const int16_t*>(data)[row]);
      return c;
    case DUCKDB_TYPE_INTEGER:
      c.tag = 2;
      c.i = static_cast<int64_t>(static_cast<const int32_t*>(data)[row]);
      return c;
    case DUCKDB_TYPE_BIGINT:
      c.tag = 2;
      c.i = static_cast<const int64_t*>(data)[row];
      return c;
    case DUCKDB_TYPE_UTINYINT:
      c.tag = 2;
      c.i = static_cast<int64_t>(static_cast<const uint8_t*>(data)[row]);
      return c;
    case DUCKDB_TYPE_USMALLINT:
      c.tag = 2;
      c.i = static_cast<int64_t>(static_cast<const uint16_t*>(data)[row]);
      return c;
    case DUCKDB_TYPE_UINTEGER:
      c.tag = 2;
      c.i = static_cast<int64_t>(static_cast<const uint32_t*>(data)[row]);
      return c;
    case DUCKDB_TYPE_UBIGINT: {
      uint64_t u = static_cast<const uint64_t*>(data)[row];
      if (u <= static_cast<uint64_t>(std::numeric_limits<int64_t>::max())) {
        c.tag = 2;
        c.i = static_cast<int64_t>(u);
      } else {
        c.tag = 4;
        c.s = std::to_string(u);
      }
      return c;
    }
    case DUCKDB_TYPE_FLOAT:
      c.tag = 3;
      c.f = static_cast<double>(static_cast<const float*>(data)[row]);
      return c;
    case DUCKDB_TYPE_DOUBLE:
      c.tag = 3;
      c.f = static_cast<const double*>(data)[row];
      return c;
    case DUCKDB_TYPE_HUGEINT: {
      duckdb_hugeint h = static_cast<const duckdb_hugeint*>(data)[row];
      if ((h.upper == 0 && h.lower <= static_cast<uint64_t>(std::numeric_limits<int64_t>::max())) ||
          (h.upper == -1 && h.lower >= static_cast<uint64_t>(std::numeric_limits<int64_t>::min()))) {
        c.tag = 2;
        c.i = static_cast<int64_t>(h.lower);
      } else {
        c.tag = 3;
        c.f = duckdb_hugeint_to_double(h);
      }
      return c;
    }
    case DUCKDB_TYPE_UHUGEINT: {
      duckdb_uhugeint h = static_cast<const duckdb_uhugeint*>(data)[row];
      if (h.upper == 0 && h.lower <= static_cast<uint64_t>(std::numeric_limits<int64_t>::max())) {
        c.tag = 2;
        c.i = static_cast<int64_t>(h.lower);
      } else {
        c.tag = 3;
        c.f = duckdb_uhugeint_to_double(h);
      }
      return c;
    }
    case DUCKDB_TYPE_DECIMAL: {
      uint8_t width = duckdb_decimal_width(logical_type);
      uint8_t scale = duckdb_decimal_scale(logical_type);
      duckdb_type internal = duckdb_decimal_internal_type(logical_type);
      duckdb_decimal dec{};
      dec.width = width;
      dec.scale = scale;
      switch (internal) {
        case DUCKDB_TYPE_SMALLINT: {
          int64_t v = static_cast<const int16_t*>(data)[row];
          dec.value.lower = static_cast<uint64_t>(v);
          dec.value.upper = v < 0 ? -1 : 0;
          break;
        }
        case DUCKDB_TYPE_INTEGER: {
          int64_t v = static_cast<const int32_t*>(data)[row];
          dec.value.lower = static_cast<uint64_t>(v);
          dec.value.upper = v < 0 ? -1 : 0;
          break;
        }
        case DUCKDB_TYPE_BIGINT: {
          int64_t v = static_cast<const int64_t*>(data)[row];
          dec.value.lower = static_cast<uint64_t>(v);
          dec.value.upper = v < 0 ? -1 : 0;
          break;
        }
        case DUCKDB_TYPE_HUGEINT:
          dec.value = static_cast<const duckdb_hugeint*>(data)[row];
          break;
        default:
          break;
      }
      c.tag = 3;
      c.f = duckdb_decimal_to_double(dec);
      return c;
    }
    case DUCKDB_TYPE_VARCHAR: {
      duckdb_string_t str = static_cast<const duckdb_string_t*>(data)[row];
      uint32_t len = duckdb_string_t_length(str);
      const char* ptr = duckdb_string_t_data(&str);
      c.tag = 4;
      c.s.assign(ptr ? ptr : "", len);
      return c;
    }
    case DUCKDB_TYPE_BLOB: {
      duckdb_string_t str = static_cast<const duckdb_string_t*>(data)[row];
      uint32_t len = duckdb_string_t_length(str);
      const char* ptr = duckdb_string_t_data(&str);
      c.tag = 5;
      c.s.assign(ptr ? ptr : "", len);
      return c;
    }
    case DUCKDB_TYPE_DATE:
      c.tag = 4;
      c.s = format_date(static_cast<const duckdb_date*>(data)[row]);
      return c;
    case DUCKDB_TYPE_TIME:
      c.tag = 4;
      c.s = format_time(static_cast<const duckdb_time*>(data)[row]);
      return c;
    case DUCKDB_TYPE_TIMESTAMP:
    case DUCKDB_TYPE_TIMESTAMP_TZ:
      c.tag = 4;
      c.s = format_timestamp(static_cast<const duckdb_timestamp*>(data)[row]);
      return c;
    default:
      c.tag = 4;
      c.s = "<unsupported DuckDB type " + std::to_string(static_cast<int>(col_type)) + ">";
      return c;
  }
}

int serialize_result(duckdb_result& result, int64_t* out, size_t out_cap, int64_t* meta,
                     size_t meta_cap) {
  const idx_t col_count = duckdb_column_count(&result);
  const idx_t rows_changed = duckdb_rows_changed(&result);

  std::vector<std::string> col_names;
  std::vector<duckdb_type> col_types;
  std::vector<duckdb_logical_type> col_ltypes;
  col_names.reserve(col_count);
  col_types.reserve(col_count);
  col_ltypes.reserve(col_count);
  for (idx_t c = 0; c < col_count; ++c) {
    const char* name = duckdb_column_name(&result, c);
    col_names.emplace_back(name ? name : "");
    col_types.push_back(duckdb_column_type(&result, c));
    col_ltypes.push_back(duckdb_column_logical_type(&result, c));
  }

  std::vector<std::vector<Cell>> rows;
  while (true) {
    duckdb_data_chunk chunk = duckdb_fetch_chunk(result);
    if (!chunk) break;
    const idx_t n = duckdb_data_chunk_get_size(chunk);
    std::vector<duckdb_vector> vecs(col_count);
    for (idx_t c = 0; c < col_count; ++c) {
      vecs[c] = duckdb_data_chunk_get_vector(chunk, c);
    }
    for (idx_t r = 0; r < n; ++r) {
      std::vector<Cell> row_cells;
      row_cells.reserve(col_count);
      for (idx_t c = 0; c < col_count; ++c) {
        row_cells.push_back(read_cell(vecs[c], col_types[c], col_ltypes[c], r));
      }
      rows.push_back(std::move(row_cells));
    }
    duckdb_destroy_data_chunk(&chunk);
  }

  for (auto& lt : col_ltypes) {
    if (lt) duckdb_destroy_logical_type(&lt);
  }

  sext::ByteWriter w;
  w.write_i64_le(static_cast<int64_t>(rows_changed));
  w.write_u32_le(static_cast<uint32_t>(col_count));
  for (const auto& name : col_names) {
    w.write_len_string(name);
  }
  w.write_u32_le(static_cast<uint32_t>(rows.size()));
  for (const auto& row : rows) {
    for (const auto& cell : row) {
      w.write_u8(cell.tag);
      switch (cell.tag) {
        case 0:
          break;
        case 1:
          w.write_u8(cell.i != 0 ? 1 : 0);
          break;
        case 2:
          w.write_i64_le(cell.i);
          break;
        case 3:
          w.write_f64_le(cell.f);
          break;
        case 4:
        case 5:
          w.write_len_string(cell.s);
          break;
      }
    }
  }
  return g_bufs.deliver(std::move(w.buf), out, out_cap, meta, meta_cap);
}

}  // namespace

extern "C" int sext_duckdb_open(const int64_t* path_raw, size_t path_len, int64_t read_only,
                                int64_t threads, const int64_t* mem_raw, size_t mem_len,
                                int64_t* info, size_t info_len) try {
  if (!info || info_len < 1 || path_len > 4096 || mem_len > 256) {
    return fail_msg("invalid DuckDB open arguments");
  }
  std::string path, mem_limit;
  if (!sext::decode_cstr(path_raw, path_len, path) ||
      !sext::decode_cstr(mem_raw, mem_len, mem_limit)) {
    return fail_msg("invalid UTF-8/C string in DuckDB open");
  }

  duckdb_config cfg = nullptr;
  if (duckdb_create_config(&cfg) == DuckDBError) {
    return fail_msg("duckdb_create_config failed", 2);
  }
  if (read_only != 0) {
    if (duckdb_set_config(cfg, "access_mode", "READ_ONLY") == DuckDBError) {
      duckdb_destroy_config(&cfg);
      return fail_msg("failed to set DuckDB access_mode=READ_ONLY", 2);
    }
  }
  if (threads > 0) {
    std::string t = std::to_string(threads);
    if (duckdb_set_config(cfg, "threads", t.c_str()) == DuckDBError) {
      duckdb_destroy_config(&cfg);
      return fail_msg("failed to set DuckDB threads", 2);
    }
  }
  if (!mem_limit.empty()) {
    if (duckdb_set_config(cfg, "memory_limit", mem_limit.c_str()) == DuckDBError) {
      duckdb_destroy_config(&cfg);
      return fail_msg("failed to set DuckDB memory_limit", 2);
    }
  }

  duckdb_database db = nullptr;
  char* err = nullptr;
  const char* c_path = (path.empty() || path == ":memory:") ? nullptr : path.c_str();
  duckdb_state st = duckdb_open_ext(c_path, &db, cfg, &err);
  duckdb_destroy_config(&cfg);
  if (st == DuckDBError) {
    std::string msg = err ? std::string(err) : "duckdb_open_ext failed";
    if (err) duckdb_free(err);
    if (db) duckdb_close(&db);
    return fail_msg(msg, 2);
  }
  if (err) duckdb_free(err);

  duckdb_connection con = nullptr;
  if (duckdb_connect(db, &con) == DuckDBError) {
    duckdb_close(&db);
    return fail_msg("duckdb_connect failed", 2);
  }

  std::lock_guard<std::mutex> lock(g_mu);
  if (g_next_id == std::numeric_limits<int64_t>::max()) {
    duckdb_disconnect(&con);
    duckdb_close(&db);
    return fail_msg("handle overflow", 4);
  }
  const int64_t id = ++g_next_id;
  g_handles.emplace(id, DuckHandle{db, con});
  info[0] = id;
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_duckdb_open", 2);
}

extern "C" int sext_duckdb_close(int64_t handle) try {
  DuckHandle h{};
  {
    std::lock_guard<std::mutex> lock(g_mu);
    auto it = g_handles.find(handle);
    if (it == g_handles.end()) return fail_msg("invalid DuckDB handle");
    h = it->second;
    g_handles.erase(it);
  }
  if (h.con) duckdb_disconnect(&h.con);
  if (h.db) duckdb_close(&h.db);
  return 0;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_duckdb_close", 2);
}

extern "C" int sext_duckdb_query(int64_t handle, const int64_t* sql_raw, size_t sql_len,
                                 int64_t* out, size_t out_cap, int64_t* meta,
                                 size_t meta_cap) try {
  std::string sql;
  if (!sext::decode_cstr(sql_raw, sql_len, sql) || sql.empty()) {
    return fail_msg("invalid SQL string");
  }

  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid DuckDB handle");

  duckdb_result result{};
  if (duckdb_query(it->second.con, sql.c_str(), &result) == DuckDBError) {
    const char* err = duckdb_result_error(&result);
    std::string msg = err ? std::string(err) : "duckdb_query failed";
    duckdb_destroy_result(&result);
    return fail_msg(msg, 2);
  }

  int rc = serialize_result(result, out, out_cap, meta, meta_cap);
  duckdb_destroy_result(&result);
  return rc;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_duckdb_query", 2);
}

extern "C" int sext_duckdb_query_params(int64_t handle, const int64_t* sql_raw, size_t sql_len,
                                        const int64_t* params_raw, size_t params_len, int64_t* out,
                                        size_t out_cap, int64_t* meta, size_t meta_cap) try {
  std::string sql, params_buf;
  if (!sext::decode_cstr(sql_raw, sql_len, sql) || sql.empty() ||
      !sext::decode_bytes(params_raw, params_len, params_buf)) {
    return fail_msg("invalid SQL or parameters");
  }

  sext::ByteReader reader(params_buf);
  uint32_t nparams = 0;
  if (!reader.read_u32_le(nparams)) return fail_msg("truncated parameter header");

  std::lock_guard<std::mutex> lock(g_mu);
  auto it = g_handles.find(handle);
  if (it == g_handles.end()) return fail_msg("invalid DuckDB handle");

  duckdb_prepared_statement stmt = nullptr;
  if (duckdb_prepare(it->second.con, sql.c_str(), &stmt) == DuckDBError) {
    const char* err = stmt ? duckdb_prepare_error(stmt) : nullptr;
    std::string msg = err ? std::string(err) : "duckdb_prepare failed";
    if (stmt) duckdb_destroy_prepare(&stmt);
    return fail_msg(msg, 2);
  }

  for (uint32_t i = 0; i < nparams; ++i) {
    uint8_t tag = 0;
    if (!reader.read_u8(tag)) {
      duckdb_destroy_prepare(&stmt);
      return fail_msg("truncated parameter tag");
    }
    const idx_t idx = static_cast<idx_t>(i + 1);
    duckdb_state bst = DuckDBSuccess;
    switch (tag) {
      case 0:
        bst = duckdb_bind_null(stmt, idx);
        break;
      case 1: {
        uint8_t b = 0;
        if (!reader.read_u8(b)) {
          duckdb_destroy_prepare(&stmt);
          return fail_msg("truncated bool param");
        }
        bst = duckdb_bind_boolean(stmt, idx, b != 0);
        break;
      }
      case 2: {
        int64_t v = 0;
        if (!reader.read_i64_le(v)) {
          duckdb_destroy_prepare(&stmt);
          return fail_msg("truncated int param");
        }
        bst = duckdb_bind_int64(stmt, idx, v);
        break;
      }
      case 3: {
        double v = 0.0;
        if (!reader.read_f64_le(v)) {
          duckdb_destroy_prepare(&stmt);
          return fail_msg("truncated float param");
        }
        bst = duckdb_bind_double(stmt, idx, v);
        break;
      }
      case 4: {
        std::string s;
        if (!reader.read_len_bytes(s)) {
          duckdb_destroy_prepare(&stmt);
          return fail_msg("truncated text param");
        }
        bst = duckdb_bind_varchar_length(stmt, idx, s.data(), s.size());
        break;
      }
      case 5: {
        std::string s;
        if (!reader.read_len_bytes(s)) {
          duckdb_destroy_prepare(&stmt);
          return fail_msg("truncated blob param");
        }
        bst = duckdb_bind_blob(stmt, idx, s.data(), s.size());
        break;
      }
      default:
        duckdb_destroy_prepare(&stmt);
        return fail_msg("unknown parameter tag");
    }
    if (bst == DuckDBError) {
      const char* err = duckdb_prepare_error(stmt);
      std::string msg = err ? std::string(err) : "duckdb_bind failed";
      duckdb_destroy_prepare(&stmt);
      return fail_msg(msg, 2);
    }
  }

  duckdb_result result{};
  if (duckdb_execute_prepared(stmt, &result) == DuckDBError) {
    const char* err = duckdb_result_error(&result);
    std::string msg = err ? std::string(err) : "duckdb_execute_prepared failed";
    duckdb_destroy_result(&result);
    duckdb_destroy_prepare(&stmt);
    return fail_msg(msg, 2);
  }
  duckdb_destroy_prepare(&stmt);

  int rc = serialize_result(result, out, out_cap, meta, meta_cap);
  duckdb_destroy_result(&result);
  return rc;
} catch (...) {
  return fail_msg("unexpected C++ exception in sext_duckdb_query_params", 2);
}

extern "C" int sext_duckdb_buf_read(int64_t id, int64_t offset, int64_t* out, size_t out_cap) {
  return g_bufs.read(id, offset, out, out_cap);
}

extern "C" int sext_duckdb_buf_free(int64_t id) {
  return g_bufs.free(id);
}

extern "C" int sext_duckdb_last_error(int64_t* out, size_t out_cap, int64_t* meta,
                                      size_t meta_cap) {
  return g_err.read(out, out_cap, meta, meta_cap);
}
