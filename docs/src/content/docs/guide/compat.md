---
title: 参照版の計算を式から使う
description: 互換パッケージの使いどころと、ビルド、計算の組み立て、CPU と GPU の境界。
---

## 使い分け

通常は `science`、`matlib`、`plot` を使います。式の実装にない解法や参照版の引数が必要なときに `compat` を追加します。例えば `compat.ode.dop853`、`compat.xrd.refine_lebail`、`compat.linalg.eigh_generalized` があります。[移植一覧](https://github.com/ks250206/shiki-ext/blob/codex/scientific-libraries/PORTING.md) と [互換 API 一覧](https://github.com/ks250206/shiki-ext/blob/codex/scientific-libraries/compat/bindings.tsv) で対応する名前を確認できます。

## 計算を組み立てる

式のパッケージで `shiki add compat --path ../shiki-ext/compat` を実行します。次は一辺 1 の正方形を三角形に分割し、細分化した後の面積を求める計算です。ここでは計算を JSON として出力します。実行ファイルへのアクセス権限はまだ不要です。

```shiki
import compat as c
import compat.mesh as mesh

fn main() effects { Console } {
  let a = c.literal(0.0)
  let b = c.literal(1.0)
  let n = c.literal(4)
  let grid = mesh.tri_mesh2d_rectangle(a, b, n, a, b, n)
  let area = mesh.tri_mesh2d_total_area(mesh.tri_mesh2d_refine_uniform(grid))
  println(c.request(c.plan(), area))
}
```

## 計算する

初回にリポジトリのルートで `moon update` と `bash compat/build.sh` を実行します。MoonBit と C コンパイラはビルド時のみ使用します。作成した `compat/kernel/_build/native/debug/build/shiki_ext_kernel.exe` に上の JSON を標準入力から渡すと、面積 1 が返ります。

式に直接結果を返すには `async fn` で `await c.run(kernel, c.plan(), area)?` を使います。`kernel` は実行ファイルの絶対パスです。実行するプログラムと標準入力だけを許可します。[実行例とポリシー](https://github.com/ks250206/shiki-ext/tree/codex/scientific-libraries/compat) も参照してください。

`_with` で終わる関数は省略できる引数も受け取ります。既定値を使う項目は `None` とします。分野別の描画は `compat.xrd.plot` や `compat.crystal.plot` にあります。`compat.cpu` は参照版の CPU 計算です。GPU の実行は [式本体 #550](https://github.com/ks250206/shiki-lang/issues/550) に合わせます。
