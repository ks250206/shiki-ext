# 参照版の数値計算を式から呼ぶ

`compat` は **任意の互換パッケージ**です。式だけで動く `science`・`matlib`・`plot` からは参照しません。まだ式本体に移せない計算や、参照版固有のフィット・描画オプションに使えます。[対応表](bindings.tsv) の右列は式の公開名です。

## ビルドと検証

Linux、Python 3.10 以降、式 CLI 0.9.0 以降、MoonBit CLI（検証版 0.1.20261207）、C コンパイラを使用します。初回は Mooncakes のパッケージを取得します。

```sh
moon update
bash compat/build.sh
python3 compat/check.py
```

ビルドは `kernel/moon.mod` のバージョンを解決し、公開インターフェースから式の関数と静的な分岐を再生成します。実行時に必要な外部プログラムは `compat/kernel/_build/native/debug/build/shiki_ext_kernel.exe` です。拡張子は Linux でも .exe です。実行時にコードの生成やコンパイルは行いません。

## 式から使う

[式の実行例](integration.shiki) と [検証用の実行ポリシー](check.py) を参照してください。自分のアプリに `shiki add compat --path ../shiki-ext/compat` で追加し、次の例のパスをビルドしたファイルの絶対パスに置き換えます。

```shiki
import compat as c
import compat.crystal as crystal

async fn main() -> Result[Unit, String] effects { Async, Process, Console } {
  let group = crystal.space_group_from_number(c.literal(225))
  let order = crystal.space_group_order(group)
  println(await c.run("/opt/shiki/shiki_ext_kernel.exe", c.plan(), order)?)
  Ok(())
}
```

`policy.json` の許可はこの実行ファイルと標準入力に限定できます。

```json
{
  "spawns": [{"argv": ["/opt/shiki/shiki_ext_kernel.exe"], "stdin": true}],
  "timeout_ms": 20000,
  "receive_limit": 524288
}
```

`shiki run --policy policy.json` の出力は `192` です。実行ごとに新しいプロセスを起動します。実行するファイルとホストのライブラリは信頼できるものを使用してください。任意の入力を受け付ける公開サービス用のサンドボックスではありません。

## 値と計算の渡し方

- `c.literal` は手元の値、`c.array` と `c.pair` は複数の計算をまとめます。戻り値の `Expr[T]` は計算を表し、`c.run` は `Result[T, String]`、`c.run_json` は JSON 文字列を返します。整数は式の Int の範囲、実数は有限値を使用してください。Bytes は 0〜255 の整数配列、Map はキーと値のペアの配列です。列挙値は生成されたコンストラクタで渡し、出力は `tag` と JSON 文字列の `payload` で読みます。
- メソッド名は `SpaceGroup::from_number` なら `space_group_from_number` です。`_with` 版の各オプションは `None` で既定値を使用します。引数自体がオプションなら `Some(c.some(expr))` で指定します。
- 配列の要素は `c.item`、ペアは `c.first`・`c.second`、辞書は `c.key` で参照します。テープや最適化器の内部状態は式に戻さず `c.bind` で同じ計算内で共有します。更新には `c.then` を使います。
- コールバックは `c.unary`、`c.binary`、`c.ternary` と `compat.ops` などで式を構成します。任意の式のクロージャーを別プロセスで実行することはできません。参照版の汎用シャッフル・FFT シフトの互換呼び出しは実数配列向けです。
- `compat.cpu` は参照版の数値計算を CPU に固定しています。デバイス管理や WGSL のコンパイル・実行は提供しません。GPU 実行は [式本体の開発](https://github.com/ks250206/shiki-lang/issues/550) に合わせます。
- 大きなデータ・投稿図ではホストの入出力上限に注意してください。大きな SVG はファイルに保存して `render`（[式だけで図を変換](../docs/src/content/docs/guide/plot.md)） で変換できます。互換実行ではプロセス間の転送にも時間がかかります。
