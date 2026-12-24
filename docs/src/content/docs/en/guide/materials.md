---
title: Materials models
description: Choose input units, fit regions and physical assumptions.
---

## Diffraction

Import `matlib.xrd`. Williamson–Hall fits β cos θ against 4 sin θ using corrected widths in radians. The slope gives signed microstrain and the intercept gives Kλ/D. Inspect negative slopes and the assumption of isotropic broadening. The fit rejects unresolved peaks and nonpositive intercepts. [Plot the residuals](../plot/).

## Optical gap

Select the linear region before fitting. The direct allowed transform is (αE)² and the indirect allowed transform is √(αE). This synthetic edge has a gap of 1.5 eV.
```shiki
import matlib.optics

fn main() -> Result[Unit, String] effects { Console } {
  let e = [2.0, 3.0, 4.0, 5.0]
  let alpha = e.iter().map(fn(v: F64) { (v - 1.5).sqrt() / v }).collect()
  let result = optics.tauc(e, alpha, optics.Transition.Direct)?
  println(result.gap_ev.to_fixed(2).unwrap_or("?") + " eV")
  Ok(())
}
```

```text title="Output"
1.50 eV
```

## Inputs and assumptions

| Module | Interpretation |
| --- | --- |
| composition, crystal | Unique positive coefficients for fractions and mixing entropy. CIF density uses expanded sites and occupancies. |
| eis, xps | Equivalent circuits sampled in Hz and XPS analysis with a reversed binding energy axis. |
| raman | Response-corrected Stokes and anti-Stokes intensities, shift in cm⁻¹. Use the appropriate photon or energy detector. |
| xafs, xrr | Largest positive interior derivative on increasing energies in eV. Fresnel reflection uses a sharp nonabsorbing interface and contrast in 10⁻⁶ Å⁻². |
| electrochem | Select a single Tafel branch in mA/cm² with signed overpotential in V. |
| thermal, thermo | Three or more heating rates in K/min with peak temperatures in K. Symmetric binary regular solution with interaction in J/mol. |
| sorption | Preselect a valid BET range. Use mmol/g and molecular area in nm². |
| mechanics | Uniform deformation at constant volume before necking. Supply true plastic strain for Hollomon. |
| afm, sem, tem | Leveled heights in nm, 8-bit Otsu threshold, relativistic electron wavelength in m from volts. |
| discovery | Pareto indices preserve ties. Set true to maximize an objective. |

## Material types

Construct `Structure` in `matlib.crystal`, `Circuit` in `matlib.eis`, and each `Spectrum` in its own module, `matlib.xps` or `matlib.eis`. Update imports where values are constructed as well as where they are used. Battery integration and spectroscopy live in `matlib.battery` and `matlib.spectroscopy`.

## Phase stability

Supply pure references and energies in eV per atom. In this synthetic system Li₃Si lies 0.2 eV/atom above a mixture of Li and LiSi. The calculation considers only the supplied phases.

```shiki
import matlib.thermo

fn main() -> Result[Unit, String] effects { Console } {
  let li = thermo.PhaseEntry.new("Li", "Li", 0.0)?
  let si = thermo.PhaseEntry.new("Si", "Si", 0.0)?
  let stable = thermo.PhaseEntry.from_total_energy("LiSi", "LiSi", -2.0)?
  let pd = thermo.PhaseDiagram.build([li, si, stable])?
  let candidate = thermo.PhaseEntry.new("Li3Si", "Li3Si", -0.3)?
  let d = pd.evaluate(candidate, 1.0e-7, false)?
  println(d.e_above_hull_ev_atom.to_fixed(2).unwrap_or("?") + " eV/atom")
  Ok(())
}
```

```text
0.20 eV/atom
```

Use `binary_hull` and `pourbaix` in `matlib.thermo.plot` for phase diagrams. See `thermo.phase`, `thermo.solution` and `thermo.aqueous` in the [materials API](../../reference/matlib/).

## Thin films

`optics.fit_tmm_thickness` fits unpolarized reflectance versus wavelength in nm. Refractive indices and extinction coefficients are constant across the spectrum. Set the mask to false for fixed layers. Specify thickness bounds in nm. A coarse scan of individual layers seeds a joint local fit. Vary bounds and initial values to check for other minima.

In `xrr.fit_reflectivity`, use Å for thickness and roughness and 10⁻⁶ Å⁻² for scattering length density. Pass `[xrr.Variable.Thickness(0), xrr.Variable.Scale]` to fit just the first layer thickness and intensity scale. Log fitting floors intensity at 10⁻³⁰. Check `result.fit.converged` and `result.rms_log_residual`.

## Whole-pattern fitting

Build an `xrd.PhaseSpec` from a `matlib.crystal.Structure`, diffraction settings, profile and scale. `simulate_pattern` distributes integrated intensities over unit-area peaks on an increasing 2θ axis. Both `refine_rietveld` and `refine_multiphase_rietveld` adjust phase scales, Chebyshev background coefficients and an optional common zero shift. Unit cells, sites and peak profiles remain fixed. Supply inverse variances as weights. Use `matlib.xrd.plot.rietveld` to compare the observed pattern, model and residuals.

## Electrochemistry and surface analysis

`matlib.eis.log_freq_grid` produces an array of quantities in Hz. `compute_drt` estimates a nonnegative density over log relaxation time. Check sensitivity to smoothing and grid size. In `kramers_kronig_check`, `is_valid` means the mean absolute relative residual falls within the selected threshold.

`matlib.xps.lookup_orbital_rsf` returns Scofield sensitivity factors relative to C 1s. Sources other than Mg Kα use the Al Kα table. Supply instrument-specific values with `QuantificationInput.rsf_override`. `quantify_atomic_percent` corrects for transmission and a power law in kinetic energy before normalization. Set the exponent to zero to omit the energy correction.

## Electron diffraction and orientation

Compare the angle between [100] and [010] with the angle between the normals to (100) and (010) in a hexagonal cell. The same indices give different angles in direct and reciprocal space.

```shiki
import matlib.crystal
import matlib.tem

fn main() -> Result[Unit, String] effects { Console } {
  let cell = crystal.Lattice.hexagonal(3.0, 5.0)?
  let a = (1, 0, 0)
  let b = (0, 1, 0)
  println(tem.interdirectional_angle_deg(cell, a, b)?.to_fixed(1).unwrap_or("?"))
  println(tem.interplanar_angle_deg(cell, a, b)?.to_fixed(1).unwrap_or("?"))
  Ok(())
}
```

```text
120.0
60.0
```

`tem.simulate_saed(structure, (0, 0, 1), tem.SaedConfig.default())` computes selected-area diffraction along [001] at 200 kV. Reciprocal vectors are in Å⁻¹ without 2π, thickness is in Å, and the strongest spot has intensity 100. This kinematic model includes isotropic thermal motion and finite thickness. It omits multiple scattering. Use `matlib.tem.plot.saed` to plot spot positions.

## Crystal elasticity and tensile tests

Compute Young’s modulus and Poisson’s ratio for an isotropic solid with bulk modulus 100 GPa and shear modulus 60 GPa.

```shiki
import matlib.mechanics

fn main() -> Result[Unit, String] effects { Console } {
  let tensor = mechanics.ElasticTensor.isotropic(100.0, 60.0)?
  let result = tensor.polycrystalline_moduli()?
  println(result.young_hill_gpa.to_fixed(1).unwrap_or("?") + " GPa")
  println(result.poisson_hill.to_fixed(2).unwrap_or("?"))
  Ok(())
}
```

```text
150.0 GPa
0.25
```

Pass a symmetric 6 by 6 stiffness matrix in GPa to `ElasticTensor.from_matrix`. Use Voigt order xx, yy, zz, yz, xz, xy with engineering shear strains. The `is_born_stable` method checks positive definiteness at zero applied stress. The extrema from `young_extrema_gpa` are estimates from sampling directions on a sphere.

`mechanics.analyze_tensile(curve, 0.001, 0.002)` fits the elastic line through 0.1% strain and shifts it right by 0.2% to determine proof stress. Supply stress in MPa and strain as a fraction. A missing intersection within the measured range returns an error.

## Interpret thermal measurements

Pass temperature (°C), mass-normalized heat flow (mW/mg), heating rate (K/min) and the endotherm-up flag to `thermal.DscCurve.new`. The `analyze_dsc_peak` function returns positive J/g for an endotherm regardless of instrument polarity. Include a baseline on both sides of the peak. The sapphire calibration in `compute_specific_heat_cp` takes **unnormalized mW** for the sample, blank and reference.

For thermogravimetry, `compute_dtg` reports mass loss as positive %/°C. It fits a local polynomial over an odd number of points and supports uneven temperature steps. The isoconversional model uses the first crossing of each conversion fraction. It does not separate overlapping reactions.

## Resolve Raman peaks

`raman.RamanSpectrum` takes increasing shifts in cm⁻¹. Specify the center, **height** and full width at half maximum for each peak. Set the last argument of `fit_raman` to `true` to subtract an AsLS background first. Peak areas are analytic for Gaussian, Lorentzian and pseudo-Voigt shapes. The fit integrates asymmetric BWF peaks over the measured interval. Map fitting uses one Gaussian and a constant background per pixel on the CPU.

## Measure specific surface area

This synthetic nitrogen isotherm uses uptake in mmol/g and relative pressure. The final argument of `fit_bet` enables a search within the selected pressure range for intervals that meet the Rouquerol criteria.

```shiki
import matlib.sorption

fn main() -> Result[Unit, String] effects { Console } {
  let p = [0.01, 0.03, 0.05, 0.08, 0.10, 0.15, 0.20, 0.25, 0.30]
  let q = p.iter().map(fn(x: F64) {
    200.0 * x / ((1.0 - x) * (1.0 + 99.0 * x))
  }).collect()
  let gas = sorption.Adsorbate.Nitrogen77K
  let branch = sorption.IsothermBranch.Adsorption
  let iso = sorption.Isotherm.new(p, q, gas, branch, 0.0)?
  let result = sorption.fit_bet(iso, 0.01, 0.30, true)?
  println(result.surface_area_m2_g.to_fixed(1).unwrap_or("?") + " m²/g")
  Ok(())
}
```

```text
195.1 m²/g
```

Use `split_isotherm_branches` to separate a combined adsorption and desorption run. The BJH calculation assumes cylindrical pores and corrects film thinning starting at the largest pores.

## Differentiate voltage and capacity

Pass voltage (V) and specific capacity (mAh/g) in acquisition order to `electrochem.HalfCycle.new`. The `compute_dqdv` and `compute_dvdq` functions resample on uniform voltage and capacity grids, respectively. A reversal beyond tolerance returns an error. When using `extract_monotonic_voltage_segment`, verify that the selected interval corresponds to the intended charge or discharge segment.

`CvScan` uses current in A and scan rate in V/s. Tafel and Butler–Volmer fits take current density in mA/cm². GITT reports diffusivity in cm²/s.

## Materials discovery

Minimize cost in the first column (`false`) and maximize strength in the second (`true`). C costs more than A and is weaker, so it drops out. Pass a reference point for the dominated area in two dimensions. Plot the result with `matlib.discovery.plot.pareto`.

```shiki
import matlib.discovery

fn main() -> Result[Unit, String] effects { Console } {
  let y = [[1.0, 2.0], [2.0, 3.0], [3.0, 1.0]]
  let front = discovery.extract_pareto_front(y, ["A", "B", "C"], [false, true], Some([4.0, 0.0]))?
  for label in front.front_labels { println(label) }
  Ok(())
}
```

```text
A
B
```

`discovery.featurize_structure` adds seven descriptors, including density and mean coordination, and a radial distribution to the composition features. Distances are in Å. Missing elemental properties return an error.

Composition searches mix endmembers by atomic fraction. A seed reproduces the finite candidate pools. Constraints use g ≤ 0. Check `best_feasible` before interpreting the optimum. Multiobjective search varies the weights on standardized objectives and selects by expected improvement. This may miss the global optimum and portions of the front.

## X-ray absorption spectroscopy

`xafs.XafsSpectrum.from_transmission` takes energy in eV, incident and transmitted intensities to compute ln(I₀/I). `from_fluorescence` divides the fluorescence signal by incident intensity. `find_e0` maximizes the first derivative from local five-point quadratic fits. Both ranges in `normalize_xafs` are relative to E₀. Insufficient data in a specified range return an error.

Use `fit_xanes_lcf` for linear combinations of reference spectra. For EXAFS, `extract_exafs` fits a cubic B-spline background by minimizing low-R Fourier components. Run `forward_ft_exafs` on χ(k). Units are Å⁻¹ for k and Å for R. Uncorrected peak positions may differ from interatomic distances.

Select coordination number, distance, σ², ΔE₀ and the third cumulant in `fit_exafs_kspace` or `fit_exafs_rspace`. Built-in scattering approximations are exploratory. For quantitative work load calculated paths with `parse_feff_dat` and `ExafsShell.from_feff_table`. Inspect convergence and residuals. Fourier samples are correlated. See `normalized`, `k_space` and `r_space` in `matlib.xafs.plot`.

## Diffraction and real-space figures

- `xrd.analyze_rsm_peak` selects the brightest pixel in a region and interpolates its two cuts with local log-quadratics. Widen the region if a half-maximum crossing lies outside. Pass film and substrate peaks of the same asymmetric reflection to `epitaxial_relaxation`. See the [reciprocal-space example](../plot/#map-reciprocal-space).
- `xrd.simulate_pdf` computes the pair distribution function G(r) using isotropic displacements, with 0.004 Å² for missing or nearly zero values. A finite Q cutoff applies a sinc convolution. `matlib.xrd.plot.render_pdf_svg` returns SVG.
- `matlib.crystal.plot.render_crystal_structure_svg` projects along a direct-lattice direction. Both boundary faces include atoms. A distance cutoff in Å enables bonds. Marker radii are illustrative. Coordination polyhedra use a 3D convex hull including periodic images outside the viewing bounds.
- `matlib.mechanics.plot.render_elastic_polar_svg` takes the angles in degrees and moduli in GPa from `young_polar_slice`. `matlib.thermo.plot.render_ternary_phase_svg` places compositions at atomic fractions and joins stable phases sharing a supporting plane of the lower hull. On degenerate facets the connections may be nonunique.

## Thermal ellipsoids and site symmetry

This example uses a synthetic oxygen displacement tensor for cubic SrTiO₃. It rotates the tensor at symmetry-equivalent sites before projection into the image plane. The blue faces outline a TiO₆ octahedron. At 50% probability the ellipsoid semi-axes are approximately 1.538 times the square roots of the principal Cartesian displacements.

<img src="../../../ellipsoid.svg" alt="TiO₆ octahedron with oxygen displacement ellipsoids" />

Use `parse_cif` for data blocks and `parse_cif_structures` for structures. Anisotropic U and B records are matched by site label and enter X-ray and electron diffraction. Select one of 530 settings using `SpaceGroup.from_hm("Fd-3m:1")` or `SpaceGroup.from_hall_number(525)`. The tolerance for `wyckoff_labels` is in fractional coordinates. Use `Site.single` for a single species and `Site.mixed` for partial substitution.

```shiki
import matlib.crystal as c
import matlib.crystal.plot as view
import plot
import std.geometry as vec

fn main() -> Result[Unit, String] effects { Console } {
  let cell = c.Lattice.cubic(3.905)?
  let sr = c.Site.single("Sr1", "Sr", vec.Vec3.zero(), 1.0, 0.4)?
  let ti = c.Site.single("Ti1", "Ti", vec.Vec3.new(0.5, 0.5, 0.5), 1.0, 0.3)?
  let oxygen = c.Site.single("O1", "O", vec.Vec3.new(0.5, 0.5, 0.0), 1.0, 0.0)?
  let u = c.AnisoU.new(0.019, 0.019, 0.005, 0.0, 0.0, 0.0)
  let g = c.SpaceGroup.from_number(221)?
  let s = c.Structure.new(cell, g, [sr, ti, oxygen.with_aniso_u(u, cell)?])?
  let cfg = view.CrystalPlotConfig {
    preset: plot.JournalPreset.NatureSingle, title: "",
    view_along: vec.Vec3.new(0.87, 2.4, 0.76), up_along: vec.Vec3.unit_z(),
    bounds: view.FractionalBounds.uniform(0.0, 1.0),
    show_unit_cell: true, unit_cell_box: view.SingleUnitCell,
    show_axes_triad: true, show_legend: true, atom_radius_scale: 0.22,
    show_ellipsoids: true, ellipsoid_probability: 0.5,
    colors: [("Sr", "#006C54"), ("Ti", "#134E86"), ("O", "#DC3229")],
    bond_cutoff: 2.0, hetero_bonds_only: true,
    polyhedra: [view.PolyhedronSpec.new("Ti", "O", 2.0, "#458BC0", 0.42)?],
  }
  println(view.render_crystal_structure_svg(s, cfg)?)
  Ok(())
}
```

## From a simulation cell to a space group

`Structure.from_poscar` takes an array of symbols for VASP 4 and accepts `[]` for VASP 5. Use `from_extxyz` for the first XYZ frame and `from_qe_output` for the final ATOMIC_POSITIONS block. These readers initially assign P1. A plain XYZ frame receives 5 Å of padding on each side.

A `Structure` stores its lattice as lengths and angles, so the structure is turned to put a along x and b in the xy plane. Atoms keep their arrangement, also for left-handed cell vectors. Forces and stresses of the file do not fit the turned axes. To keep the axes, or to read an extended XYZ file that is periodic along some axes only, use `extxyz`, `poscar` and `qe` of [matlib.atomistic](../atomistic/). `from_extxyz` rejects input such as `pbc="T T F"`.

This example starts from a primitive face-centred cubic cell with one Cu atom. The tolerance is in Å. The conventional POSCAR contains four atoms.

```shiki
import matlib.crystal as cell

fn main() -> Result[Unit, String] effects { Console } {
  let input = "&SYSTEM ibrav=2, A=4, nat=1 /\nATOMIC_POSITIONS crystal\nCu 0 0 0"
  let primitive = cell.Structure.from_qe_input(input)?
  let d = cell.detect_space_group(primitive, 1e-5)?
  println(d.number)
  println(d.point_group)
  let model = primitive.symmetrize(1e-5)?
  let full = cell.Structure.from_poscar(model.to_poscar(false)?, [])?
  println(full.num_sites())
  Ok(())
}
```

```text
225
m-3m
4
```

`detect_space_group` matches the 530 Hall settings, accounting for origin shifts in the supplied axes. It can also convert common cubic primitive cells. For general changes of basis, highly skewed cells or other nonstandard settings, use `compat.crystal.detect_space_group`. Verify the setting, site multiplicities and tolerances before interpreting a result. The equivalent-atom indices refer to the expanded conventional model. Use `niggli_reduce` for a reduced lattice and `find_primitive_cell` for a primitive model.

POSCAR, extended XYZ and QE export require an ordered cell with unit occupancies. They preserve the geometry and species, omitting displacement tensors, charges and symmetry metadata. Use CIF to retain crystallographic information. Replace the .UPF names in the QE template with your pseudopotentials.

## Doublets and intensity extraction

`xrd.parse_xrdml(text, xrd.XrdmlRadiation.FollowIntended)` reads the first scan and the intended source. The `radiation` field is optional. For a Kα doublet, set `DiffractionConfig.radiation` to `Source.CuKa`. Pass `generate_reflections` to `PhaseSpec.from_reflections` for line weights, anomalous dispersion and March–Dollase texture corrections.

- `refine_lebail` extracts integrated intensities from the lattice and space group alone. Each doublet shares one squared structure amplitude. The Shiki implementation fixes the lattice, background, profile and zero point. Use `compat.xrd.refine_lebail_with` for the outer refinement cycles.
- `refine_structure` adjusts a single phase. Select variables in `RefinementFlags.vary`. `Refine.Lattice` varies independent metric components and `Refine.Position(0)` respects the first site's stabilizer. Site numbering starts at zero. Refining a mixed occupancy keeps the species ratio fixed. Allow margin in the angular window because candidates are enumerated on the initial cell.
- Check `result.fit.converged`, `result.metrics.r_wp` and the difference plot. An apparent agreement with a powder trace alone does not validate a crystal model.

## Search structure databases

`optimade` finds crystal structures in databases that follow the OPTIMADE specification, such as the Materials Project and Alexandria.

```shiki
import matlib.crystal.{Structure}
import matlib.optimade
import matlib.optimade.{AtMost, Database, Entry, Filter}

async fn stable(database: Database) -> Result[Array[Structure], String] effects { Async, Network } {
  let filter = Filter.elements(["Mg", "O"])?.and(Filter.number("nsites", AtMost, 8.0)?)
  let found = await optimade.search(database, filter, 20, 100)?
  found.entries.iter().map(fn(e: Entry) { e.structure() }).try_collect()
}

fn main() -> Result[Unit, String] effects { Console } {
  println(Filter.elements(["Mg", "O"])?.and(Filter.number("nsites", AtMost, 8.0)?).to_string())
  Ok(())
}
```

```text title="Output"
((elements HAS ALL "Mg", "O") AND (nelements=2)) AND (nsites<=8)
```

- `Database` takes the host name, the address to connect to and the path with the version, such as `/v1`. The connection needs a network policy.
- The last argument of `search` is the largest number of entries. `Search` tells whether it stopped there. A next page on another host is an error: search that host instead.
- `structure()` returns an error for entries without positions, for disorder that it cannot represent and for bound atoms whose places are unknown (`attached`). The result has no symmetry; find the space group if you need it.
- Databases may hold both calculated and measured structures. Keep `id`, `provider` and `license` of each `Entry` with your results.
