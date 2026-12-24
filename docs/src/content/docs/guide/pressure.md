---
title: 高圧実験の圧力を決める
description: ルビー蛍光、ダイヤモンドのラマン端、標準物質の状態方程式、衝撃圧縮から圧力を求めます。
---

`matlib.pressure` は、高圧実験でよく使われる圧力の目盛りを文献の定数で計算します。

```shiki
import matlib.pressure
import matlib.pressure.{Dewaele2008, Mao1986, Ruby2020}
import matlib.pressure.shock

fn main() -> Result[Unit, String] effects { Console } {
  let show = fn(x: F64, digits: Int) { x.to_fixed(digits).unwrap_or("?") }
  // The R1 line of the ruby in the cell, at zero pressure and now.
  let (zero, line) = (694.24, 712.10)
  println("Ruby2020 " + show(Ruby2020.pressure(line, zero)?, 2) + " GPa, Dewaele2008 " + show(Dewaele2008.pressure(line, zero)?, 2) + " GPa, Mao1986 " + show(Mao1986.pressure(line, zero)?, 2) + " GPa")
  println("gold with a = 3.900 Å: " + show(pressure.gold().pressure_of_cubic(3.900, 300.0)?, 2) + " GPa at 300 K, " + show(pressure.gold().pressure_of_cubic(3.900, 1500.0)?, 2) + " GPa at 1500 K")

  // Velocities in km/s of a made-up metal.
  let fit = shock.fit(8.93, [0.4, 0.8, 1.2, 1.7, 2.3, 2.9], [4.56, 5.10, 5.75, 6.46, 7.39, 8.24])?
  let (_, target) = shock.impact(fit.law, fit.law, 3.0)?
  println("shock " + show(fit.law.sound, 2) + " + " + show(fit.law.slope, 2) + " u, impact at 3 km/s: " + show(target.pressure, 1) + " GPa, " + show(target.density, 2) + " g/cm³")
  Ok(())
}
```

```text title="実行結果"
Ruby2020 55.08 GPa, Dewaele2008 55.24 GPa, Mao1986 53.39 GPa
gold with a = 3.900 Å: 33.34 GPa at 300 K, 42.46 GPa at 1500 K
shock 3.95 + 1.48 u, impact at 3 km/s: 82.7 GPa, 11.79 g/cm³
```

## 圧力の目盛り

- `Ruby` は、ルビーの R1 線の波長から圧力を求めます。40 GPa 付近より上では、目盛りの選び方で値が変わります。論文には、使った目盛りとゼロ圧の波長を書きます。新しい測定には `Ruby2020` を勧めます。
- ゼロ圧の波長は、同じルビーを同じ温度で測った値を使います。温度が違う場合は `ruby_at` で換算します。
- `DiamondEdge` は、アンビル先端のラマン帯の高波数側の端から圧力を求めます。試料の圧力ではなく、面に垂直な応力です。
- 校正の範囲を超える値はエラーにします。上限は `limit()` で確認できます。

## 標準物質の状態方程式

`gold`、`platinum`、`sodium_chloride_b2`、`neon` は Fei ら（2007）の定数で、体積と温度から圧力を返します。別の文献の定数は `Standard` で作れます。体積弾性率だけを別の文献から持ってくるような混ぜ方はしないでください。定数は組で決められています。

未知の試料には、[matlib.atomistic の状態方程式](../atomistic/#状態方程式と弾性定数) で計算値を当てはめられます。

## 衝撃圧縮

`shock` は、衝撃波速度と粒子速度（km/s）から、圧力、密度、内部エネルギーを求めます。`impact` は衝突した 2 つの板の状態を、`match_impedance` は標準物質と試料の速度から試料の状態を返します。相転移をまたぐ測定点は、1 本の直線に当てはめないでください。温度は計算しません。

`pressure.plot` の `isotherm_panel` と `hugoniot_panel` で図にします。
