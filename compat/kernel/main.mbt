// The kernel consumes data only. No source or commands are evaluated.
extern "C" fn next_byte() -> Int32 = "getchar"

fn read_input() -> Json raise {
  let buf : Array[Byte] = []
  while true {
    let x = next_byte()
    if x < 0 { break }
    buf.push(x.to_byte())
  }
  @json.parse(@utf8.decode(Bytes::from_array(buf)), max_nesting_depth=256)
}

suberror InvalidPlan {
  InvalidPlan(String)
} derive(Show)

type Env = Map[String, Value]

fn items(j : Json) -> Array[Json] raise {
  guard j is Array(xs) else { raise InvalidPlan("expected array") }
  xs
}

fn evaluate(j : Json, e : Env) -> Value raise {
  guard j is { "$op": String(name), "args": Array(xs), .. } else {
    return match j {
      Array(values) => Sequence(values.map(fn(v) { evaluate(v, e) }))
      { "$some": v, .. } => Present(evaluate(v, e))
      { "$op": _, .. } => raise InvalidPlan("invalid operation")
      _ => Literal(j)
    }
  }
  if name == "ref" {
    guard xs is [String(key)] else { raise InvalidPlan("expected reference") }
    guard e.get(key) is Some(x) else { raise InvalidPlan("unknown binding " + key) }
    return x
  }
  if name == "index" {
    guard xs is [obj, i] else { raise InvalidPlan("expected index") }
    return project(evaluate(obj,e), @json.from_json(i))
  }
  if name == "key" {
    guard xs is [obj, key] else { raise InvalidPlan("expected key") }
    return lookup(evaluate(obj,e), @json.from_json(key))
  }
  dispatch(name, xs, e)
}

// Preserve opaque kernel values inside bound arrays, tuples and options.
// Generated readers decode each component using these private references.
fn argument(x : Value, e : Env) -> Json raise {
  fn bind(v : Value) -> Json {
    let name = "#" + e.length().to_string()
    e[name] = v
    Json::object({ "$op": Json::string("ref"), "args": Json::array([Json::string(name)]) })
  }
  match x {
    Literal(j) => j
    Sequence(xs) => Json::array(xs.map(bind))
    Present(v) => Json::object({ "$some": bind(v) })
    _ => raise InvalidPlan("unexpected argument type")
  }
}

fn sequence_key(xs : Array[Value], key : String) -> Value raise {
  for pair in xs {
    if pair is Sequence([k, v]) && encode(k) is String(name) && name == key { return v }
  }
  raise InvalidPlan("unknown map key")
}

fn callback_body(j : Json) -> (String, Json) raise {
  match j {
    { "$lambda": scope, "body": body, .. } => ("@" + scope.stringify(), body)
    _ => ("", j)
  }
}

// The numerical callback types cannot raise. Report the same structured
// failure as a top-level plan error and exit the single-request kernel.
fn[T] fail(err : Error) -> T {
  println(Json::object({"error": Json::string(err.to_string())}).stringify())
  @env.exit(1)
}

fn run() -> Json raise {
  let request = read_input()
  guard request is { "steps": Array(steps), "result": result, .. } else {
    raise InvalidPlan("expected plan")
  }
  let e : Env = {}
  for i, step in steps {
    e[i.to_string()] = evaluate(step, e)
  }
  encode(evaluate(result,e))
}

fn main {
  let output = run() catch {
    err => fail(err)
  }
  println(output.stringify())
}

fn require_size(xs: Array[Json], n: Int) -> Unit raise {
  guard xs.length() == n else { raise InvalidPlan("argument count mismatch") }
}

fn field(obj: Map[String,Json], key: String) -> Json raise {
  guard obj.get(key) is Some(j) else { raise InvalidPlan("missing field " + key) }
  j
}

fn omitted(j: Json) -> Bool {
  j is { "$omit": True, .. }
}

fn is_call(j: Json) -> Bool {
  j is { "$op": String(_), .. }
}

fn library_path(key: String, path: String) -> String raise {
  guard @env.get_env_var(key) == Some(path) && path.has_prefix("/") else {
    raise InvalidPlan("configure " + key + " on the host before loading a library")
  }
  path
}
