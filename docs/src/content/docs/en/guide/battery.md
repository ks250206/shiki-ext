---
title: Battery analysis, modeling, and plotting
description: End-to-end battery workflows covering cycle splitting, GITT/PITT and ionic conductivity, degradation mode analysis (LLI/LAM), cell design, ECM/EKF/SPM, battery EIS elements, and publication figures.
---

`matlib.battery.*` and `matlib.eis` provide a unified workflow from raw cycler logs to transport parameters, degradation diagnostics, time-domain electrochemical/thermal models, ab-initio/MD bridges, and publication-ready figures.

<figure>
  <img src="../../../battery_suite.svg" alt="Six-panel battery suite showing discharge curves, dual-Y cycling life and Coulombic efficiency, dQ/dV waterfall, dual-Y GITT diffusivity and OCV, Arrhenius solid-electrolyte plot with top Celsius axis, and log-log Ragone plot" />
  <figcaption>Six-panel publication figure rendered with <code>matlib.battery.plot</code> (<code>shiki run manual -- battery_suite</code>).</figcaption>
</figure>

## Module overview

| Module | Highlights |
| --- | --- |
| `matlib.battery` | Exact quadratic charge/discharge capacity (Ah) and energy (Wh) integration on `(t, I, V)` traces |
| `matlib.battery.cycling` | Generic CSV/TSV and Bio-Logic `.mpt` parsers, automatic CC/CV/Rest cycle splitting, normalization, rate capability, Peukert fit, Ragone |
| `matlib.battery.transport` | Multi-pulse GITT (planar/spherical), PITT (Cottrell & long-time), DCIR/HPPC, ionic conductivity & Arrhenius fit, Bruce–Vincent transference, electronic conductivity, CCD |
| `matlib.battery.degradation` | Degradation mode analysis (LLI / LAM_PE / LAM_NE), capacity fade fitting & 80% EOL prediction, knee-point detection, calendar aging |
| `matlib.battery.design` | Theoretical capacity, N/P ratio & cell-stack Wh/kg/Wh/L design, 1RC/2RC ECM & pulse identification, EKF SOC estimation, Single Particle Model (SPM), Bernardi thermal model, convex-hull OCV, ESW, Nernst–Einstein & Haven ratio |
| `matlib.battery.plot` | Voltage curves, dual-Y cycling life + CE, dQ/dV waterfall, dual-Y GITT, Arrhenius with converted top °C axis, log–log Ragone, rate-capability panels |
| `matlib.eis` | Battery EIS elements `WarburgSpherical`, `Gerischer`, and porous-electrode `TransmissionLine` with analytical Jacobian fitting |

## Cycle splitting and normalization

`matlib.battery.cycling` uses the convention positive current = discharge (negative = charge). `parse_biologic_mpt` automatically converts Bio-Logic's sign convention.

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

## Transport and solid-electrolyte Arrhenius analysis

`matlib.battery.transport` extracts chemical diffusivity D<sub>chem</sub>(SOC) from multi-pulse GITT traces, analyzes PITT, DCIR/HPPC, Bruce–Vincent transference numbers t<sub>Li<sup>+</sup></sub>, and fits Arrhenius activation energy E<sub>a</sub>.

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

## Degradation diagnostics (LLI/LAM), knee point, and EOL prediction

`matlib.battery.degradation` separates LLI, LAM_PE, and LAM_NE from half-cell and full-cell OCV curves, fits linear / √N / power-law fade models with 80% EOL prediction, and detects accelerated-fade knee points.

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

## Cell design, ECM/EKF, SPM, and ab-initio/MD bridge

`matlib.battery.design` computes theoretical capacity from chemical formulas, N/P ratio and cell-stack Wh/kg & Wh/L, simulates and identifies 1RC/2RC Thevenin ECMs, estimates SOC via EKF, solves spherical diffusion + Butler–Volmer Single Particle Models and Bernardi thermal dynamics, and links ab-initio convex-hull voltage profiles and electrochemical stability windows (ESW).

```shiki
import matlib.battery.design as des

fn main() -> Result[Unit, String] effects { Console } {
  let lfp = des.theoretical_capacity("LiFePO4", 1.0, 3.42, Some(3.6))?
  let steps = des.intercalation_voltage_profile([0.0, 0.5, 1.0], [-10.0, -13.0, -15.5], -1.9, 1.0)?
  println("LFP = " + lfp.gravimetric_mah_g.to_fixed(1).unwrap_or("?") + " mAh/g, V1 = " + steps[0].voltage_v.to_fixed(2).unwrap_or("?") + " V")
  Ok(())
}
```

## Battery EIS elements

`matlib.eis.Circuit` includes porous-electrode `TransmissionLine(R_ion, R_ct, Q_dl, alpha)`, spherical intercalation `WarburgSpherical(R_d, tau)`, and reaction-coupled `Gerischer(R_g, tau)` with analytical Jacobian fitting via `eis.fit`.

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
