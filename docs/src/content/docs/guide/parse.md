---
title: パーサーコンビネーター（parse）
description: std.diag と連携したテキスト・科学データ・バイナリ向けパーサーコンビネーターの使い方を紹介します。
---

`parse` は、CIF・POSCAR・TDB・計測器生データ・設定ファイル・小型 DSL・バイナリパケットなどを安全かつ宣言的に解析するための純 Shiki パーサーコンビネーターパッケージです。`std.diag` と直結しており、エラー位置の行・列・抜粋・波線・修正ヒントをそのまま出力できます。

```sh
shiki add parse --path ../shiki-ext/parse
```

## 1. 基本のテキスト解析と `std.diag` 診断

`parse.run_pretty` を使うと、解析失敗時に `std.diag.render` で整形された人間可読なエラーを返します。`parse.cut` を挟むと、それ以降の失敗で `alt` によるバックトラックを止め、真の原因位置を正確に報告します。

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

```text title="実行結果"
lattice_a=5.431
```

## 2. 優先順位付き数式（`fold_left`）

`parse.fold_left` を使うと左結合の二項演算子チェーンを簡潔に組み立てられます。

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

```text title="実行結果"
14
```

## 3. バイナリフレーム解析（`parse.binary`）

`ByteInput` と `tag_bytes`・`u8`・`u16_be`・`u32_le`・`f64_le`・`repeat_bytes` で、計測器のバイナリ出力やカスタムプロトコルをバイトオフセット付きエラーで安全に読み取れます。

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

```text title="実行結果"
v2 lambda=1.5406
```
