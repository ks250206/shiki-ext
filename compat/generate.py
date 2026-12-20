"""Generate typed Shiki calls and a closed, ahead-of-time numerical kernel.

Inputs are the published .mbti interfaces in moon.mod. We never compile user data.
Run from any directory with python3 compat/generate.py after moon check.
"""

from pathlib import Path
import re
from collections import defaultdict

ROOT = Path(__file__).resolve().parent
K = ROOT / "kernel"
SRC = ROOT / "src"
MODULES = {}
PARAMETERS = {}
for repo in ("moonScienceCore", "moonMatlib"):
    folder = K / ".mooncakes/ks250206" / repo
    for file in [
        folder / "pkg.generated.mbti",
        *sorted(folder.glob("*/pkg.generated.mbti")),
    ]:
        name = repo.lower() if file.parent == folder else file.parent.name
        assert name not in MODULES
        MODULES[name] = file.read_text()
        for src in sorted(file.parent.glob("*.mbt")):
            if src.stem.endswith("_test"):
                continue
            for func, params in re.findall(
                r"^pub fn(?:\[T\])? ([\w:]+)\((.*?)\) -> [^{\n]+\{",
                src.read_text(),
                re.S | re.M,
            ):
                PARAMETERS[name, func] = re.findall(
                    r"(?:^|,)\s*(\w+)[~?]?\s*:(?!:)", params
                )
assert len(MODULES) > 40


def split(s):
    """Split parameters, retaining nested arrays, tuples and callbacks."""
    depth, start, out = 0, 0, []
    for i, ch in enumerate(s):
        if ch in "([":
            depth += 1
        if ch in ")]":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(s[start:i].strip())
            start = i + 1
    assert depth == 0, s
    if s[start:]:
        out.append(s[start:].strip())
    return out


def after_parens(s):
    depth = 0
    for i, ch in enumerate(s):
        depth += (ch == "(") - (ch == ")")
        if not depth:
            return s[1:i], s[i + 1 :]
    raise ValueError(s)


def qualify(mod, s, owner=""):
    s = re.sub(r"\bSelf\b", owner, s)
    s = re.sub(r"\bT\b", "Double", s)
    return re.sub(
        r"(?<![.\w])([A-Z]\w*)",
        lambda m: "@" + mod + "." + m[1] if m[1] in names[mod] else m[1],
        s,
    )


decl = re.compile(
    r"^pub(\(all\))? (struct|enum|suberror) (\w+)(?:\[P\])? \{\n(.*?)^\}", re.M | re.S
)
names = {m: {row[2] for row in decl.findall(s)} for m, s in MODULES.items()}
records, enums, errors, signatures, writable = {}, {}, {}, {}, set()
for m, s in MODULES.items():
    for access, kind, n, fields in decl.findall(s):
        t = "@" + m + "." + n
        if kind == "struct":
            for arg in (
                ["DualRcParams", "RandlesParams"] if n == "EisFitResult" else [""]
            ):
                full = t + ("[@eis." + arg + "]" if arg else "")
                records[full] = {
                    k: qualify(m, re.sub(r"\bP\b", arg, v))
                    for k, v in re.findall(r"^  (?:mut )?(\w+) : (.*)$", fields, re.M)
                    if " -> " not in v
                }
                if access:
                    writable.add(full)
        elif kind == "enum":
            enums[t] = {
                k: split(qualify(m, v))
                for k, v in re.findall(r"^  (\w+)(?:\((.*)\))?$", fields, re.M)
            }
        else:
            errors[t] = fields
    for name, tail in re.findall(r"^pub fn(?:\[T\])? ([\w:]+)(\(.*)$", s, re.M):
        params, out = after_parens(tail)
        owner = name.partition("::")[0]
        args = []
        for p in split(params):
            key, sep, ty = p.partition("? : ")
            args.append((key if sep else "", qualify(m, ty if sep else p, owner)))
        assert out.startswith(" -> "), out
        result = qualify(m, out[4:].split(" raise")[0], owner)
        signatures[m, name] = (args, result, "@" + m + "." + name)
    for name, t in re.findall(r"^pub (?:let|const) (\w+) : ([^\n=]+)", s, re.M):
        signatures[m, name] = ([], qualify(m, t.strip()), "@" + m + "." + name)
assert len(signatures) == 1913, len(signatures)

primitives = {
    "Int32": "Int",
    "Double": "F64",
    "Float": "F64",
    "Bool": "Bool",
    "Int64": "Int",
    "UInt32": "Int",
    "UInt64": "Int",
    "String": "String",
    "Byte": "Int",
    "Char": "String",
    "Unit": "Unit",
    "Bytes": "Array[Int]",
    "StringBuilder": "String",
    "@rational.Rational[Int64]": "String",
    "@moonbit_image.Image": "Image",
}
types = {}


def register(t):
    if t in types:
        return
    types[t] = len(types)
    kind, children = parts(t)
    for child in children:
        register(child)


def parts(t):
    if t in primitives or t in records or t in enums:
        return "value", []
    if t.startswith("("):
        a, tail = after_parens(t)
        if tail.startswith(" -> "):
            return "callback", split(a) + [tail[4:].split(" raise")[0]]
    if t.endswith("?"):
        return "option", [t[:-1]]
    if t.startswith("("):
        return "tuple", split(t[1:-1])
    for kind in ("Array", "FixedArray", "Map"):
        if t.startswith(kind + "["):
            return kind, split(t[len(kind) + 1 : -1])
    raise ValueError(t)


for t in [*primitives, *records, *enums]:
    register(t)
for fields in records.values():
    for t in fields.values():
        register(t)
for variants in enums.values():
    for fields in variants.values():
        for t in fields:
            register(t)
for args, result, _ in signatures.values():
    for key, t in args:
        register(t)
    register(result)


def encode(t, v="x"):
    return f"w{types[t]}({v})"


def decode(t, v, env="e"):
    return f"r{types[t]}({v},{env})"


def box(t, v):
    return f"V{types[t]}({v})"


def writer(t):
    k, c = parts(t)
    if k == "option":
        return "match x {None => Json::null(); Some(a) => " + encode(c[0], "a") + "}"
    if k == "tuple":
        return (
            "Json::array(["
            + ", ".join(encode(a, f"x.{i}") for i, a in enumerate(c))
            + "])"
        )
    if k in ("Array", "FixedArray"):
        return (
            "Json::array(Array::makei(x.length(), i => " + encode(c[0], "x[i]") + "))"
        )
    if k == "Map":
        return (
            "let out : Array[Json] = []; for key, val in x { out.push(Json::array([Json::string(key),"
            + encode(c[1], "val")
            + "])) }; Json::array(out)"
        )
    if t in records:
        if not records[t]:
            return 'Json::object({"opaque": Json::string("' + t + '")})'
        return (
            "Json::object({"
            + ", ".join(
                '"' + key + '": ' + encode(a, "x." + key)
                for key, a in records[t].items()
            )
            + "})"
        )
    if t in enums:
        cases = []
        for tag, fields in enums[t].items():
            args = [f"v{i}" for i in range(len(fields))]
            payload = ",".join(map(encode, fields, args))
            cases.append(
                tag
                + ("(" + ",".join(args) + ")" if args else "")
                + ' => Json::object({"tag":Json::string("'
                + tag
                + '"),"payload":Json::string(Json::array(['
                + payload
                + "]).stringify())})"
            )
        return "match x { " + "; ".join(cases) + " }"
    if k == "callback":
        return "Json::null()"
    if t == "@moonbit_image.Image":
        return (
            'Json::object({"width":@json.to_json(x.width),"height":@json.to_json(x.height),"rgba":'
            + encode("Bytes", "x.to_rgba8().data")
            + "})"
        )
    if t in ("Bytes", "Byte"):
        return (
            "@json.to_json(x.to_array().map(b => b.to_int()))"
            if t == "Bytes"
            else "@json.to_json(x.to_int())"
        )
    if t in ("Char", "StringBuilder", "@rational.Rational[Int64]"):
        return "Json::string(x.to_string())"
    if t == "Unit":
        return "Json::null()"
    if t in ("Int64", "UInt64", "UInt32"):
        return "Json::number(x.to_double(),repr=x.to_string())"
    return "@json.to_json(x)"


def reader(t):
    k, c = parts(t)
    if k == "option":
        return (
            'match j { Null => None; { "$some": a, .. } => Some('
            + decode(c[0], "a")
            + "); _ => Some("
            + decode(c[0], "j")
            + ")}"
        )
    if k == "tuple":
        return (
            "let a = items(j); require_size(a,"
            + str(len(c))
            + "); ("
            + ",".join(decode(a, f" a[{i}]") for i, a in enumerate(c))
            + ")"
        )
    if k in ("Array", "FixedArray"):
        array = "xs.map(fn(v) { " + decode(c[0], "v") + " })"
        return "let xs = items(j); " + (
            "FixedArray::from_array(" + array + ")" if k == "FixedArray" else array
        )
    if k == "Map":
        return (
            "let out = {}; for pair in items(j) { let a = items(pair); require_size(a,2); out[@json.from_json(a[0])] = "
            + decode(c[1], "a[1]")
            + " }; out"
        )
    if k == "callback":
        args = [f"arg{i}" for i in range(len(c) - 1)]
        bindings = "".join(
            f'local["arg{i}" + suffix] = ' + box(a, args[i]) + "; " for i, a in enumerate(c[:-1])
        )
        return (
            "let (suffix, body) = callback_body(j); fn("
            + ",".join(args)
            + ") {let local = e.copy(); "
            + bindings
            + decode(c[-1], "body", "local")
            + " catch { err => fail(err) }}"
        )
    if t in writable:
        return (
            'guard j is Object(obj) else {raise InvalidPlan("expected record")}; {'
            + ", ".join(
                key + ": " + decode(a, 'field(obj,"' + key + '")')
                for key, a in records[t].items()
            )
            + "}"
        )
    if t == "Char":
        return 'let s : String = @json.from_json(j); guard s.to_array() is [ch] else { raise InvalidPlan("expected one character") }; ch'
    if t == "Bytes":
        return "Bytes::from_array(items(j).map(fn(b) { " + decode("Byte", "b") + " }))"
    if t == "Byte":
        return 'let n : Int = @json.from_json(j); guard n>=0 && n<256 else {raise InvalidPlan("expected byte")}; n.to_byte()'
    if t == "StringBuilder":
        return "let buf = StringBuilder(); let s : String = @json.from_json(j); buf.write_string(s); buf"
    if t == "@rational.Rational[Int64]":
        return 'let xs = items(j); require_size(xs,2); guard @rational.new(@json.from_json(xs[0]),@json.from_json(xs[1])) is Some(q) else {raise InvalidPlan("invalid rational")}; q'
    if t == "Unit":
        return "()"
    if t not in primitives or t == "@moonbit_image.Image":
        return 'raise InvalidPlan("use a constructor for ' + t + '")'
    return "@json.from_json(j)"


def snake(n):
    return (
        re.sub("([a-z])([A-Z])", r"\1_\2", re.sub("(.)([A-Z][a-z]+)", r"\1_\2", n))
        .lower()
        .replace("__", "_")
    )


def is_value(m, n):
    return "::" not in n and (n.isupper() or n == "spacegroup_table")


def endpoints():
    for (m, n), (args, res, path) in signatures.items():
        if m == "gpu" and (
            n.startswith(("GpuContext::", "ComputeKernel::")) or n.startswith("wgsl_")
        ):
            continue
        args = [(k, t) for k, t in args if k != "prefer_gpu" and t != "@gpu.GpuContext"]
        if m == "gpu":
            m = "cpu"
        yield m, n, args, res, path, "value" if is_value(m, n) else "call"
    for t, variants in enums.items():
        m, owner = t[1:].split(".", 1)
        for name, children in variants.items():
            yield (
                m,
                owner + "::" + name,
                [("", x) for x in children],
                t,
                t + "::" + name,
                "ctor",
            )
    for t, fields in records.items():
        m, owner = t[1:].split(".", 1)
        if "[" in owner:
            continue
        for name, ty in fields.items():
            if (m, owner + "::" + name) not in signatures:
                yield m, owner + "::field_" + name, [("", t)], ty, name, "field"
    for op in "+-*/":
        for t in [
            "Double",
            "Int32",
            "@complex.Complex",
            "@fit.Model",
        ]:
            if t == "@fit.Model" and op not in "+*":
                continue
            name = {"+": "add", "-": "sub", "*": "mul", "/": "div"}[op]
            yield (
                "ops",
                snake(t.split(".")[-1]) + "_" + name,
                [("", t), ("", t)],
                t,
                op,
                "binary",
            )
    for op in ("sin", "cos", "exp", "log", "sqrt", "abs", "pow"):
        yield (
            "ops",
            op,
            [("", "Double")] * (2 if op == "pow" else 1),
            "Double",
            "@math." + op,
            "call",
        )


def branch(m, n, args, res, path, kind):
    params = []
    for i, (key, t) in enumerate(args):
        a = f"a[{i}]"
        read = decode(t, a)
        if key:
            read = key + "?=(if omitted(" + a + ") {None} else {Some(" + read + ")})"
        params.append(read)
    if n.endswith("::unsafe_get"):
        value = path.replace("unsafe_get", "get") + "(" + ", ".join(params) + ")"
    elif n == "Matrix::unsafe_set":
        value = "@matrix.Matrix::set_in_place(" + ", ".join(params) + ")"
    elif n.startswith("ComplexMatrix::unsafe_get_"):
        value = "@matrix.ComplexMatrix::get(" + ", ".join(params) + ")." + n[-2:]
    elif n == "ComplexMatrix::unsafe_set_parts":
        value = (
            "@matrix.ComplexMatrix::set("
            + ", ".join(params[:3])
            + ", @complex.Complex::new("
            + ", ".join(params[3:])
            + "))"
        )
    elif path in ("@math.sqrt", "@math.abs"):
        value = params[0] + "." + path[6:] + "()"
    elif path == "@math.log":
        value = "@math.ln(" + params[0] + ")"
    elif kind == "binary":
        value = (" " + path + " ").join(params)
    elif kind == "field":
        value = params[0] + "." + path
    elif kind == "value" or kind == "ctor" and not args:
        value = path
    else:
        if m == "cpu":
            for i, (_, ty) in enumerate(signatures["gpu", n][0]):
                if ty == "@gpu.GpuContext":
                    params.insert(i, "cpu_context")
        if path in ("@sem.gaussian_blur_gpu", "@raman.batch_fit_gaussian_map"):
            params.append("prefer_gpu=false")
        if path == "@blas.load":
            policy = "MOONSCI_BLAS_LIB"
            params[0] = f'library_path("{policy}",{params[0]})'
        value = path + "(" + ", ".join(params) + ")"
    return f'"{m}.{n}" => {{ require_size(a,{len(args)}); ' + box(res, value) + " }"


def generate_kernel():
    imports = [s.split('"')[1] for s in MODULES.values()]
    imports += [
        "moonbitlang/core/" + m for m in ("env", "json", "encoding/utf8", "math")
    ]
    imports += ["moonbitlang/x/rational", "riantr/moonbit_image"]
    (K / "moon.pkg").write_text(
        "import {\n"
        + "".join(
            f'  "{p}"'
            + (
                " @" + p.split("/")[-1].lower()
                if p in ["ks250206/moonScienceCore", "ks250206/moonMatlib"]
                else ""
            )
            + ",\n"
            for p in imports
        )
        + '}\nsupported_targets = "+native"\npkgtype(kind: "executable")\n'
    )
    out = ["// Generated by compat/generate.py, do not edit.", "enum Value {"]
    out.extend(["  Literal(Json)", "  Sequence(Array[Value])", "  Present(Value)"])
    for t, i in types.items():
        out.append(f"  V{i}({t})")
    out.append("}")
    out.append(
        "let cpu_context : @gpu.GpuContext = @gpu.GpuContext::new(prefer_gpu=false)"
    )
    enc = ["Literal(j) => j", "Sequence(xs) => Json::array(xs.map(encode))", "Present(v) => encode(v)"]
    idx = ['Sequence(xs) => { guard n>=0 && n<xs.length() else {raise InvalidPlan("index out of range")}; xs[n] }']
    keyed = ["Sequence(xs) => sequence_key(xs, key)"]
    for t, i in types.items():
        body = reader(t)
        if parts(t)[0] != "callback":
            body = (
                f"if is_call(j) {{ let value = evaluate(j,e); if value is V{i}(v) {{ return v }}; "
                f"let local = e.copy(); return r{i}(argument(value,local),local) }}; "
                + body
            )
        out.append(
            f"fn r{i}(j: Json, e: Env) -> {t if parts(t)[0] != 'callback' else '(' + t + ')'} raise {{ "
            + body
            + " }"
        )
        out.append(f"fn w{i}(x: {t}) -> Json {{ " + writer(t) + " }")
        enc.append(f"V{i}(x) => w{i}(x)")
        k, c = parts(t)
        if k in ("Array", "FixedArray"):
            idx.append(
                f'V{i}(x) => {{ guard n>=0 && n<x.length() else {{raise InvalidPlan("index out of range")}}; '
                + box(c[0], "x[n]")
                + " }"
            )
        if k == "tuple":
            idx.append(
                f"V{i}(x) => match n {{ "
                + "; ".join(
                    str(j) + " => " + box(a, "x." + str(j)) for j, a in enumerate(c)
                )
                + '; _ => raise InvalidPlan("tuple index out of range") }'
            )
        if k == "Map":
            keyed.append(
                f'V{i}(x) => {{ guard x.get(key) is Some(v) else {{raise InvalidPlan("unknown map key")}}; '
                + box(c[1], "v")
                + " }"
            )
    out.append("fn encode(x: Value) -> Json { match x {\n" + "\n".join(enc) + "\n} }")
    out.append(
        "fn project(x: Value, n: Int) -> Value raise { match x {\n"
        + "\n".join(idx)
        + '\n_ => raise InvalidPlan("expected array or tuple")\n} }'
    )
    out.append(
        "fn lookup(x: Value, key: String) -> Value raise { match x {\n"
        + "\n".join(keyed)
        + '\n_ => raise InvalidPlan("expected map")\n} }'
    )
    groups = defaultdict(list)
    for endpoint in endpoints():
        groups[endpoint[0]].append(branch(*endpoint))
    signature = "(name:String, a:Array[Json], e:Env) -> Value raise {"
    dispatch = []
    for m, cases in groups.items():
        out.append(
            "fn invoke_"
            + m
            + signature
            + "match name {\n"
            + "\n".join(cases)
            + '\n_ => raise InvalidPlan("unknown operation "+name)\n} }'
        )
        dispatch.append('"' + m + '" => invoke_' + m + "(name,a,e)")
    out.append(
        "fn dispatch"
        + signature
        + 'match name.split(".").collect()[0].to_string() {\n'
        + "\n".join(dispatch)
        + '\n_ => raise InvalidPlan("unknown module")\n} }'
    )
    (K / "generated.mbt").write_text("\n\n".join(out) + "\n")


# Field accessors and tagged constructors are portable even for private records.
def typename(t):
    mod, n = t[1:].split(".", 1)
    if mod == "gpu":
        return n.replace("Gpu", "Cpu")
    if n in ("PcaResult", "StandardScaler", "Complex", "Tensor", "Quantity"):
        return {
            "Complex": "ComplexValue",
            "Tensor": "DenseTensor",
            "Quantity": "DynamicQuantity",
        }.get(n, mod.capitalize() + n)
    if n.startswith("EisFitResult["):
        return "EisFitResult" + n.split(".")[-1][:-1]
    return n


def shiki(t, pre="t."):
    if t in primitives:
        return pre + "Image" if t == "@moonbit_image.Image" else primitives[t]
    k, c = parts(t)
    a = [shiki(child, pre) for child in c]
    if k == "option":
        return "Option[" + a[0] + "]"
    if k == "Map":
        return "Array[(" + ", ".join(a) + ")]"
    if k == "tuple":
        return "(" + ", ".join(a) + ")"
    if k == "callback":
        return "fn(" + ", ".join(a[:-1]) + ") -> " + a[-1]
    if k in ("Array", "FixedArray"):
        return "Array[" + a[0] + "]"
    return pre + typename(t)


domains = {
    "crystal": "crystal fractional_bounds polyhedron unit_cell_box",
    "xrd": "xrd rietveld pdf rsm williamson_hall",
    "tem": "saed stereogram",
    "xafs": "xafs exafs",
    "xrr": "xrr",
    "xps": "xps",
    "afm": "afm",
    "eis": "eis",
    "sem": "sem",
    "raman": "raman",
    "discovery": "pareto",
    "sorption": "isotherm bjh",
    "thermal": "tga dsc",
    "mechanics": "elastic_polar stress_strain",
    "electrochem": "dqdv cv tafel",
    "optics": "tauc",
    "thermo": "binary_hull ternary_phase pourbaix species_markup",
}


def destination(m, n):
    fn = snake(n.replace("::", "_"))
    if m == "plot":
        for domain, keywords in domains.items():
            if any(
                re.search(r"(^|_)" + word + r"(_|$)", fn) for word in keywords.split()
            ):
                return domain + "/plot", fn
    if m == "cpu":
        fn = fn.removeprefix("gpu_")
    if m == "sem" and fn == "gaussian_blur_gpu":
        fn = "gaussian_blur_cpu"
    return m, fn


def generate_shiki():
    banner = "// Generated by compat/generate.py from the pinned public interfaces.\n"
    out = ["pub struct Image { pub width: Int, pub height: Int, pub rgba: Array[Int] }"]
    for ty, fields in records.items():
        if ty in ("@gpu.GpuContext", "@gpu.ComputeKernel"):
            continue
        members = (
            ", ".join(f"pub {k}: {shiki(t, '')}" for k, t in fields.items())
            or "pub opaque: String"
        )
        out.append("pub struct " + typename(ty) + " { " + members + " }")
    for ty in enums:
        if ty == "@gpu.GpuBackend":
            continue
        out.append(
            "pub struct " + typename(ty) + " { pub tag: String, pub payload: String }"
        )
    (SRC / "types.shiki").write_text(banner + "\n".join(out) + "\n")
    source = defaultdict(list)
    aliases = set()
    rows = []
    for m, n, args, result, path, kind in endpoints():
        if m == "gpu":
            continue
        mod, fn = destination(m, n)
        params, values = [], []
        param_names = PARAMETERS.get(("gpu" if m == "cpu" else m, n), [])
        if m == "cpu":
            param_names = [x for x in param_names if x != "ctx"]
        identifiers = []
        reserved = "as fn if for mut let yield match struct in assert return while else type pub impl import where enum loop then self try async await mod effect const var end and or c t".split()
        for i, (key, t) in enumerate(args):
            x = key or (param_names[i] if i < len(param_names) else "arg" + str(i))
            if x == "self":
                x = "instance"
            if x in reserved or x in identifiers or x == "_":
                x = "input_" + str(i)
            identifiers.append(x)
            ty = "c.Expr[" + shiki(t) + "]"
            if key:
                ty = "Option[" + ty + "]"
            params.append(x + ": " + ty)
            values.append("c.opt(" + x + ")" if key else x + ".json")
        ret = "c.Expr[" + shiki(result) + "]"

        def render(func, signature, body):
            assert (mod, func) not in aliases, (mod, func)
            aliases.add((mod, func))
            source[mod].append(
                f"pub fn {func}("
                + ", ".join(signature)
                + ") -> "
                + ret
                + " { "
                + body
                + " }"
            )

        if any(k for k, t in args):
            render(
                fn,
                [p for p, (key, _) in zip(params, args) if not key],
                fn
                + "_with("
                + ", ".join(
                    "None" if k else identifiers[i] for i, (k, t) in enumerate(args)
                )
                + ")",
            )
            full = fn + "_with"
        else:
            full = fn
        render(
            full, params, 'c.call("' + m + "." + n + '", [' + ", ".join(values) + "])"
        )
        if kind in ("call", "value"):
            rows.append(
                (
                    ("gpu" if m == "cpu" else m),
                    n,
                    "compat." + mod.replace("/", ".") + "." + fn,
                )
            )
    for mod, lines in source.items():
        path = SRC / (mod + ".shiki")
        path.parent.mkdir(exist_ok=True)
        s = "\n".join(lines) + "\n"
        imports = "import lib as c\n" + (
            "import types as t\n" if re.search(r"\bt\.[A-Z]", s) else ""
        )
        path.write_text(banner + imports + "\n" + s)
    for ty in [*records, *enums]:
        if ty in ("@gpu.GpuContext", "@gpu.ComputeKernel", "@gpu.GpuBackend"):
            continue
        m, n = ty[1:].split(".", 1)
        rows.append((m, n.split("[")[0], "compat.types." + typename(ty)))
    (ROOT / "bindings.tsv").write_text(
        "module\tsymbol\tdestination\n"
        + "".join("\t".join(row) + "\n" for row in sorted(rows))
    )


if __name__ == "__main__":
    generate_kernel()
    generate_shiki()
