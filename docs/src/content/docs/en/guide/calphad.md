---
title: Phase diagrams and solidification
description: Compute equilibria, binary and ternary diagrams and Scheil solidification from TDB databases.
---

`matlib.calphad` reads a thermodynamic database (a TDB file), which gives the Gibbs energy of each phase over composition and temperature, and computes equilibria. No database is included. Pass the text of a file that you may use to `Database.parse`.

```sh
shiki add matlib --path ../shiki-ext/matlib
```

## Equilibrium, diagram and solidification

This database is a made-up system.

```shiki
import matlib.calphad
import matlib.calphad.{Database, Invariant}

// A made-up system. It does not describe a real alloy.
const TDB: String = """
ELEMENT A FCC_A1 27.0 0 0 !
ELEMENT B FCC_A1 63.0 0 0 !
PHASE LIQUID % 1 1.0 !
CONSTITUENT LIQUID :A,B: !
PARAMETER G(LIQUID,A;0) 298.15 +9000-10*T; 3000 N !
PARAMETER G(LIQUID,B;0) 298.15 +12000-10*T; 3000 N !
PARAMETER L(LIQUID,A,B;0) 298.15 -8000; 3000 N !
PHASE FCC_A1 % 1 1.0 !
CONSTITUENT FCC_A1 :A,B: !
PARAMETER G(FCC_A1,A;0) 298.15 0; 3000 N !
PARAMETER G(FCC_A1,B;0) 298.15 0; 3000 N !
PARAMETER L(FCC_A1,A,B;0) 298.15 +18000; 3000 N !
"""

fn main() -> Result[Unit, String] effects { Console } {
  let show = fn(x: F64, digits: Int) { x.to_fixed(digits).unwrap_or("?") }
  let db = Database.parse(TDB)?
  let alloy = [("A", 0.8), ("B", 0.2)]
  for p in calphad.equilibrium(db, alloy, 700.0, [])?.phases {
    println(p.name + " " + show(p.amount, 3) + " with " + show(p.composition[1], 3) + " B")
  }
  println("liquidus " + show(calphad.crossing(db, alloy, [], "LIQUID", 0.999999, 600.0, 1000.0)?, 1) + " K")

  let diagram = calphad.binary(db, ("A", "B"), [], 400.0, 1250.0, 34)?
  for i in diagram.invariants.iter().filter(fn(i: Invariant) { i.phases.len() == 3 }).collect() {
    println("eutectic at " + show(i.temperature, 1) + " K")
  }

  let cast = calphad.solidify(db, alloy, "LIQUID", [], 900.0, 400.0, 1.0, 0.001)?
  println("last liquid " + show(cast.liquid[cast.liquid.len() - 2], 3))
  Ok(())
}
```

```text title="Output"
LIQUID 0.820 with 0.241 B
FCC_A1 0.180 with 0.013 B
liquidus 737.4 K
eutectic at 536.2 K
last liquid 0.467
```

- The amount of a phase is the moles of its atoms, for one mole of atoms in the system. Energies are in J per mole of atoms.
- An empty list of phases takes all of the database. Leaving out phases that cannot appear makes it faster.
- A phase with a miscibility gap appears as one `PhaseState` for each composition.
- `binary` divides the range of temperatures. It misses a region that opens and closes within one step, so use finer steps where you suspect one.
- `ternary` returns the tie lines and tie triangles of an isothermal section. Use `equilibrium` for more than three components.
- `solidify` assumes no diffusion in the solids and complete mixing in the liquid. Real castings often lie between this and freezing in equilibrium.

## What is covered

Sublattice models (the compound energy formalism), Redlich–Kister interactions, magnetism after Inden, Hillert and Jarl, and species are covered. Ionic liquids, order–disorder partitioning (`DIS_PART`), permutations of ordered sublattices and newer models of magnetism are not: a phase that needs them is an error once a calculation includes it. Entries that are read but not used, such as volumes and mobilities, are listed in `Database.ignored`.

`Database.parse` uses ambient pressure. For expressions that depend on P, set the pressure with `at_pressure`.

Temperatures have to lie within the ranges of the functions in the database. Outside them the result is an error, not an extrapolation. Check the source of the database for the compositions and temperatures that were assessed.

## Draw the results

| Function | Figure |
| --- | --- |
| `diagram.plot.gibbs_panel` | Gibbs energies of the phases at one temperature, with common tangents |
| `diagram.plot.binary_panel`, `ternary_panel` | Binary diagram, isothermal section of three components |
| `diagram.plot.amounts_panel` | Amounts of the phases against temperature |
| `diagram.plot.freezing_panel` | Temperature against the fraction of solid |

`shiki run manual -- alloy_suite` draws a phase diagram, solidification, a cluster expansion, separation, a transformation and precipitation on one page. All of the systems are made up. [Code](https://github.com/ks250206/shiki-ext/blob/main/manual/src/materials.shiki)

<img src="../../../alloy_suite.svg" alt="Binary diagram, Scheil solidification, formation energies of a cluster expansion, spinodal decomposition, TTT diagram and precipitation of made-up alloys" />
