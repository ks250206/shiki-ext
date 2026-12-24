---
title: 電池解析・モデリング・作図
description: 充放電サイクル分割、GITT/PITT・イオン伝導度、劣化モード分離（LLI/LAM）、セル設計・ECM/EKF/SPM、電池特化 EIS 素子、論文用作図の使い方を紹介します。
---

`matlib.battery.*` と `matlib.eis` を使って、サイクラー生データの前処理から輸送特性・劣化診断・時間領域モデリング・第一原理連携・論文用作図までを一貫して実行できます。

<figure>
  <img src="../../battery_suite.svg" alt="充放電曲線、サイクル寿命とクーロン効率、dQ/dV ウォーターフォール、GITT 拡散係数、固体電解質アレニウスプロット、Ragone プロットの 6 パネル図" />
  <figcaption><code>matlib.battery.plot</code> で生成した 6 パネル論文図（<code>shiki run manual -- battery_suite</code>）。</figcaption>
</figure>

## モジュール構成

| モジュール | 主な機能 |
| --- | --- |
| `matlib.battery` | 時系列 `(t, I, V)` の厳密な充放電容量（Ah）・エネルギー（Wh）積分 |
| `matlib.battery.cycling` | 汎用 CSV/TSV・Bio-Logic `.mpt` 読み込み、CC/CV/Rest 自動サイクル分割、正規化、レート特性、Peukert 則、Ragone |
| `matlib.battery.transport` | 連続 GITT（平板/球状）・PITT（Cottrell/長時間）・DCIR/HPPC・イオン伝導度＆アレニウス・Bruce–Vincent 輸率・電子伝導度・CCD |
| `matlib.battery.degradation` | 劣化モード分離（LLI / LAM_PE / LAM_NE）、容量維持率フィット＆80% EOL 予測、ニー点検出、カレンダー劣化 |
| `matlib.battery.design` | 理論容量・N/P 比＆セルエネルギー密度設計、1RC/2RC ECM・パルス同定・EKF SOC 推定、SPM、Bernardi 熱モデル、第一原理凸包 OCV・ESW・Nernst–Einstein/Haven 比 |
| `matlib.battery.plot` | 充放電曲線、2 軸サイクル寿命＆CE、dQ/dV ウォーターフォール、GITT 2 軸、上軸 °C 付きアレニウス、両対数 Ragone、レート特性パネル |
| `matlib.eis` | 電池特化素子 `WarburgSpherical`（球状拡散）・`Gerischer`・`TransmissionLine`（多孔質電極 TLM）を含むインピーダンス計算と非線形フィット |

## サイクラーデータ分割と正規化

`matlib.battery.cycling` は放電電流を正（充電を負）として扱います。Bio-Logic `.mpt` のように充電正の機器データは `parse_biologic_mpt` が自動で符号変換します。

```shiki
import matlib.battery.cycling as cyc

fn main() -> Result[Unit, String] effects { Console } {
  let csv = "t_s,I_mA,V_V\n0,-1000,3.4\n1800,-1000,4.2\n2100,-200,4.2\n2400,0,4.16\n2500,1000,4.1\n4200,1000,3.2\n"
  let pts = cyc.parse_cycler_table(csv, ",", 0, 1, 2, None, 1.0, 0.001)?
  let split = cyc.split_cycles(pts, 0.02, 0.02)?
  let summary = cyc.normalize_cycles(split, cyc.NormalizationSpec {
    active_mass_g: 3.0,
    area_cm2: 150.0,
    nominal_ah: 0.5,
  })?
  println("ICE = " + summary.initial_coulombic_efficiency_pct.to_fixed(1).unwrap_or("?") + " %")
  Ok(())
}
```

## 輸送特性・固体電解質アレニウス解析

`matlib.battery.transport` で連続 GITT パルス列の化学拡散係数 D<sub>chem</sub>(SOC)、PITT、DCIR/HPPC、および固体電解質のイオン伝導度活性化エネルギー E<sub>a</sub> とリチウムイオン輸率 t<sub>Li<sup>+</sup></sub> を求められます。

```shiki
import matlib.battery.transport as tr

fn main() -> Result[Unit, String] effects { Console } {
  let fit = tr.arrhenius_conductivity([
    tr.ConductivityPoint { temp_k: 273.15, sigma_s_cm: 1.5e-4 },
    tr.ConductivityPoint { temp_k: 298.15, sigma_s_cm: 1.1e-3 },
    tr.ConductivityPoint { temp_k: 333.15, sigma_s_cm: 5.8e-3 },
    tr.ConductivityPoint { temp_k: 373.15, sigma_s_cm: 2.2e-2 },
  ])?
  println("Ea = " + fit.activation_energy_ev.to_fixed(3).unwrap_or("?") + " eV")
  Ok(())
}
```

## 劣化診断（LLI / LAM）とニー点・EOL 予測

`matlib.battery.degradation` は正極・負極のハーフセル OCV からフルセル OCV を非線形フィットして LLI・LAM を定量化し、容量維持率カーブの線形／√N／べき乗フィットによる 80% EOL サイクル予測とニー点検出を行います。

```shiki
import matlib.battery.degradation as deg

fn main() -> Result[Unit, String] effects { Console } {
  let cycles = [50.0, 100.0, 200.0, 300.0, 400.0, 450.0, 500.0, 550.0, 600.0]
  let ret = [99.2, 98.4, 96.8, 95.2, 93.6, 89.6, 85.6, 81.6, 77.6]
  let knee = deg.detect_knee_point(cycles, ret)?
  let fit = deg.fit_capacity_fade(cycles, ret, deg.FadeModel.SqrtCycle)?
  println("Knee = " + knee.knee_cycle.to_fixed(0).unwrap_or("?") + " cycles, R2 = " + fit.r_squared.to_fixed(3).unwrap_or("?"))
  Ok(())
}
```

## セル設計・ECM/EKF・SPM・第一原理連携

`matlib.battery.design` は組成式からの理論容量計算、N/P 比・E/C 比・セルレベル Wh/kg・Wh/L の設計、1RC/2RC 等価回路モデル（ECM）、拡張カルマンフィルタ（EKF）による SOC 推定、球状固体拡散＋Butler–Volmer 反応の簡易 Single Particle Model（SPM）、Bernardi 熱モデル、さらに第一原理計算からの凸包電圧プロファイルと電気化学的安定窓（ESW）までカバーします。

```shiki
import matlib.battery.design as des

fn main() -> Result[Unit, String] effects { Console } {
  let lfp = des.theoretical_capacity("LiFePO4", 1.0, 3.42, Some(3.6))?
  let steps = des.intercalation_voltage_profile([0.0, 0.5, 1.0], [-10.0, -13.0, -15.5], -1.9, 1.0)?
  println("LFP = " + lfp.gravimetric_mah_g.to_fixed(1).unwrap_or("?") + " mAh/g, V1 = " + steps[0].voltage_v.to_fixed(2).unwrap_or("?") + " V")
  Ok(())
}
```

## 電池特化 EIS 素子

`matlib.eis.Circuit` に多孔質電極の伝送線モデル `TransmissionLine(R_ion, R_ct, Q_dl, alpha)`、球状拡散 `WarburgSpherical(R_d, tau)`、拡散＋反応結合 `Gerischer(R_g, tau)` を備えており、`eis.simulate`・`eis.fit` で解析的にフィッティングできます。

```shiki
import matlib.eis as eis

fn main() -> Result[Unit, String] effects { Console } {
  let tlm = eis.Circuit.Series(
    eis.Circuit.R(Quantity[F64, Ohm](1.0)),
    eis.Circuit.TransmissionLine(
      Quantity[F64, Ohm](9.0),
      Quantity[F64, Ohm](20.0),
      Quantity[F64, Siemens](5.0e-3),
      Quantity[F64, One](0.9),
    ),
  )
  let z = eis.impedance(tlm, Quantity[F64, Hz](1.0))?
  println("Re(Z) = " + z.real().value().to_fixed(2).unwrap_or("?") + " Ohm")
  Ok(())
}
```
