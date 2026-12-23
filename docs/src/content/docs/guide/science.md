---
title: 不確かさと背景補正
description: 重み付き直線回帰と、スペクトルの背景を引いて半値全幅を求める例です。
---

:::caution[science は非推奨です]
`science` の関数は式の標準ライブラリに移りました。新しいコードは `std` を直接 import してください。`matlib` と `atomistic` は `science` に依存しません。[対応表](https://github.com/ks250206/shiki-ext/blob/main/DESIGN.md#science-からの移行)に、呼び出し方が変わる関数をまとめています。
:::

## 測定の精度に差があるとき

`science.fit.new` は `std.uncertain.new` の再公開です。第 2 引数に標準不確かさ（1σ）を渡します。中央の測定だけ σ が 2 倍なので、重みは両端の 1/4 です。

```shiki
import science.fit

fn main() -> Result[Unit, String] effects { Console } {
  let y = [fit.new(1.0, 1.0)?, fit.new(12.0, 2.0)?, fit.new(5.0, 1.0)?]
  let m = fit.weighted_line([0.0, 1.0, 2.0], y)?
  println(m.fit.intercept)
  println(m.chi_square)
  Ok(())
}
```

```text title="実行結果"
2
18
```

x の誤差は無視し、y の誤差は独立、σ は既知で正と仮定します。傾きと切片の標準誤差は χ² で再調整しません。残差は観測値から予測値を引いた値で、RMS は重みなしです。この例では自由度 1 に対して χ² が 18 なので、中央の測定やモデルを再確認します。

## 等間隔のスペクトル

```shiki
import science.signal

fn main() -> Result[Unit, String] effects { Console } {
  let x = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
  let y = [2.0, 2.0, 3.0, 6.0, 3.0, 2.0, 2.0]
  let s = signal.snip(y, 2)?
  let peak = signal.fwhm(x, s.corrected, 3)?
  println(peak.width.to_fixed(3).unwrap_or("?"))
  Ok(())
}
```

半値を挟む点の間を線形補間すると、幅は x と同じ単位で 1.333 です。両側に交点が必要です。`snip` は半窓幅を 1 点ずつ縮め、対数変換はしません。`asls(y, 1000.0, 0.01, 20)` は二階差分の罰則を使い、重みが安定しなければ `Err` を返します。λ を増やすほど背景は滑らかになります。測定間隔が変わったら調整してください。

## 標準ライブラリとの分担

等間隔の軸には `std.math.linspace`、積分には `std.numeric`、密行列には `std.linalg`、一般の回帰と検定には `std.stats` を使います。[science の API](../../reference/science/) は補償和に `std.math`、重み付き回帰に `std.stats`、帯行列に `std.sparse`、信号処理に `std.signal` と `std.dsp` を使います。通常の直線回帰は `std.stats.linregress` を使い、相関係数を定義できない定数応答と 2 点は別に処理します。

## 数値積分と変換

`science.integrate.simpson(y, x)` は不等間隔の測定点にも使えます。関数を直接評価できる場合は Gauss–Legendre 求積が使えます。次の例では区間 [−1, 1] で x² を積分します。球面上では `integrate_sphere_lebedev` の重みの総和は 4π です。

`science.fft` は式の `Complex[F64]` を使います。`science.vector` の更新操作は新しい値を返します。`science.units` では既知の次元には `Quantity`、実行時に次元を決める場合には `DynamicQuantity` を使います。

```shiki
import science.integrate

fn main() -> Result[Unit, String] effects { Console } {
  let area = integrate.gauss_legendre(fn(x: F64) { x * x }, -1.0, 1.0, 4)?
  println(area.to_fixed(6).unwrap_or("?"))
  Ok(())
}
```

```text
0.666667
```

## 勾配と測定誤差

式の逆方向自動微分を使い、2 変数の関数の偏微分を入力順に求めます。

```shiki
import science.autodiff as ad

fn main() -> Result[Unit, String] effects { Console } {
  let f = fn(x: Array[F64]) { x[0] * x[0] * x[1] + x[1] * x[1] }
  let (_, gradient) = ad.reverse_gradient(f, [2.0, 3.0])?
  println(gradient[0].to_fixed(1).unwrap_or("?"))
  println(gradient[1].to_fixed(1).unwrap_or("?"))
  Ok(())
}
```

```text
12.0
10.0
```

`ad.hessian` は二階偏微分を行列で返します。測定値に相関があるときは、同じ関数と入力に共分散行列を添えて `science.uncertainty.propagate_correlated` に渡すと、一次近似で標準不確かさを求められます。

## 動的な形状の配列

`science.tensor` の基礎型は `std.numpy.NDArray` です。要素は F64、階数は最大 16、要素数は最大 1,048,576 です。次の例は観測行どうしの内積を求めます。出力の添字を `->` の後に指定し、右辺にない添字 j について和を取ります。

```shiki
import science.tensor

fn main() -> Result[Unit, String] effects { Console } {
  let x = tensor.array([1.0, 2.0, 3.0, 4.0], [2, 2])?
  let gram = tensor.einsum("ij,kj->ik", [x, x])?
  println(gram.at([0, 1])?.to_fixed(1).unwrap_or("?"))
  Ok(())
}
```

```text
11.0
```

`with_set` や `scatter_add` の戻り値は更新後の配列です。元の配列は変わりません。乱数にも同じ考え方を使い、`science.random` の分布から 1 回サンプリングするたびに、値と次の生成器を組で受け取ります。標準の生成器を使うため、同じシードから MoonBit 版と同一の乱数列が得られる保証はありません。

## 主成分分析とクラスタリング

`science.stats.pca` には行を試料、列を変数とする行列を渡します。各変数の平均を引いて特異値分解します。分散の尺度も揃える場合は、学習データで `Scaler.fit` を実行し、同じ変換を予測データにも適用します。`stats.kmeans` と `bayes.SparseGaussianProcess.fit_kmeans` は乱数シードを受け取ります。後者はクラスタ中心を誘導点とする DTC 近似です。`predict_one` は平均と標準偏差を返します。標準の `bayes.predict` の第 2 戻り値は分散です。

## 物理で使う特殊関数

`science.special` は円筒・球ベッセル関数、直交多項式、Fermi–Dirac 積分、Debye 関数、Boys 関数、角運動量の結合係数を式だけで計算します。Fermi–Dirac 積分は Γ(j + 1) で割った値です。球面調和関数は極角 θ、方位角 φ の順にラジアンで渡します。複素球面調和関数は Condon–Shortley 位相を含みます。

Wigner 3j 記号は、正負の項の相殺による桁落ちを避けるため、規格化前の交代和を整数で求めます。上段の j を 3 個、下段の m を 3 個の順に指定します。選択則を満たさない場合は 0、0.3 のように整数でも半整数でもない引数にはエラーを返します。

```shiki
import science.special as s

fn main() -> Result[Unit, String] effects { Console } {
  let w = s.wigner_3j(40.0, 35.0, 25.0, 7.0, -3.0, -4.0)?
  assert (w - 0.011186176174346554).abs() < 1e-15
  let a = s.fermi_dirac(0.5, 0.0)?
  assert (a - 0.765147024625408).abs() < 1e-12
  println("OK")
  Ok(())
}
```

```text
OK
```
