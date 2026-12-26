---
title: Parser combinators (parse)
description: Build text, scientific metadata, mini-DSL, and structured binary parsers with std.diag diagnostics.
---

`parse` is a pure-Shiki parser combinator package for text formats, scientific data headers (CIF, POSCAR, TDB, instrument logs), mini-DSLs, and binary protocols. Failures integrate directly with `std.diag` to render line/column numbers, source snippets, carets, and help hints.

```sh
shiki add parse --path ../shiki-ext/parse
```

## 1. Text parsing and `std.diag` diagnostics

Use `parse.run_pretty` to parse a complete input string and render any failure with `std.diag.render`. Wrapping a step in `parse.cut` prevents enclosing `alt` combinators from backtracking past a committed syntax branch.

```shiki
import parse

fn main() -> Result[Unit, String] effects { Console } {
  let kv = fn(i: parse.Input) {
    parse.label("key-value entry", fn(a: parse.Input) {
      let (k, b) = parse.ident(a)?
      let (_, c) = parse.padded(fn(x: parse.Input) { parse.char_eq('=', x) }, b)?
      let (v, d) = parse.cut(
        fn(x: parse.Input) { parse.with_help("write a number after '='", parse.f64_lit, x) },
        c
      )?
      Ok(((k, v), d))
    }, i)
  }
  let (key, val) = parse.run_pretty(kv, "cell.cfg", "lattice_a = 5.431")?
  println(key + "=" + val.to_string())
  Ok(())
}
```

```text title="Output"
lattice_a=5.431
```

## 2. Left-associative expressions (`fold_left`)

`parse.fold_left` builds operator-precedence expression parsers without left recursion.

```shiki
import parse

fn atom(inp: parse.Input) -> Result[(F64, parse.Input), parse.ParseError] {
  parse.padded(parse.f64_lit, inp)
}

fn term(inp: parse.Input) -> Result[(F64, parse.Input), parse.ParseError] {
  parse.fold_left(
    atom,
    fn(i: parse.Input) {
      parse.pair(fn(a: parse.Input) { parse.padded(fn(b: parse.Input) { parse.one_of("*/", b) }, a) }, atom, i)
    },
    fn(l: F64, op: Char, r: F64) { if op == '*' { l * r } else { l / r } },
    inp
  )
}

fn main() -> Result[Unit, String] effects { Console } {
  let expr = fn(inp: parse.Input) {
    parse.fold_left(
      term,
      fn(i: parse.Input) {
        parse.pair(fn(a: parse.Input) { parse.padded(fn(b: parse.Input) { parse.one_of("+-", b) }, a) }, term, i)
      },
      fn(l: F64, op: Char, r: F64) { if op == '+' { l + r } else { l - r } },
      inp
    )
  }
  let v = parse.run_pretty(expr, "expr.txt", "2 + 3 * 4")?
  println(v.to_string())
  Ok(())
}
```

```text title="Output"
14
```

## 3. Structured binary parsing (`parse.binary`)

Use `ByteInput` together with `tag_bytes`, `u8`, `u16_be`, `u32_le`, `f64_le`, and `repeat_bytes` to decode binary instrument frames with byte-offset diagnostics.

```shiki
import std.bytes
import parse

fn main() -> Result[Unit, String] effects { Console } {
  let mut buf: Array[Int] = [0x53, 0x4B, 2]
  for b in bytes.f64_to_le(1.5406)? { buf = buf.push(b) }
  let i0 = parse.ByteInput.new(buf)?
  let (_, i1) = parse.tag_bytes([0x53, 0x4B], i0).map_err(fn(e: parse.ByteError) { e.summary() })?
  let (ver, i2) = parse.u8(i1).map_err(fn(e: parse.ByteError) { e.summary() })?
  let (wl, i3) = parse.f64_le(i2).map_err(fn(e: parse.ByteError) { e.summary() })?
  let (_, _) = parse.byte_eof(i3).map_err(fn(e: parse.ByteError) { e.summary() })?
  println("v" + ver.to_string() + " lambda=" + wl.to_string())
  Ok(())
}
```

```text title="Output"
v2 lambda=1.5406
```
