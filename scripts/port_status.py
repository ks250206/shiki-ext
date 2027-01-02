"""Index public MoonBit declarations against Shiki's typed package docs.

Run with zairyo and the two reference checkouts next to shiki-ext at the commits in DESIGN.md.
The index tracks destinations. Signature and numerical parity require separate tests.
"""
from collections import Counter
from functools import cache
import json
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[1]
repos = {"science": "moonScienceCore", "zairyo": "moonMatlib"}
# Shiki idioms and deliberate module moves. Use qualified destinations when
# the implementation belongs to another module.
moves = {
    "tensor": "Tensor=NDArray Tensor.new=array Tensor.from_fixed=array Tensor.get=at Tensor.broadcast_zip=zip_with Tensor.mul=multiply Tensor.div=divide Tensor.sub=subtract Tensor.transpose=permute Tensor.slice_axis=slice Tensor.set_in_place=with_set",
    "control": "PidController=PidState PidController.new=pid StateSpace.new=state_space KalmanFilter.new=kalman_filter",
    "sparse": "CsrMatrix=CSR CsrMatrix.mat_vec=mul CsrMatrix.mat_vec_into=mul sparse_cholesky=cholesky sparse_cholesky_solve=cholesky_solve sparse_lu=lu sparse_lu_solve=lu_solve SparseCholeskyFactor.solve=cholesky_solve SparseLuFactor.solve=lu_solve",
    "fft": "fft_in_place=fft ifft_in_place=ifft FftPlan.fft_into=FftPlan.forward FftPlan.ifft_into=FftPlan.inverse FftPlan.transform_split_in_place=FftPlan.transform_split",
    "uncertainty": "UFloat=Uncertain UFloat.new=new UFloat.exact=exact",
    "numeric": "neumaier_sum=compensated_sum",
    "vector": "Vector.from_fixed=Vector.new Vector.axpy_in_place=Vector.axpy Vector.scale_in_place=Vector.scale Vector.set_in_place=Vector.with_set Vector.unsafe_get=Vector.get",
    "graph": "Graph.add_edge=add_edge Graph.new=directed ShortestPathResult.reconstruct_path=reconstruct_path",
    "linalg": "lstsq=least_squares eigh=jacobi_eigen eig_values=eigvals solve_vector=solve solve_symmetric_pentadiagonal=science.banded.solve_pentadiagonal solve_tridiagonal=science.sparse.tridiagonal_solve",
    "geometry": "Quaternion.new=quaternion Quaternion.from_axis_angle=quaternion_from_axis_angle Quaternion.identity=identity Quaternion.inv=inv Quaternion.slerp=slerp Quaternion.from_euler_zyx=from_euler_zyx Quaternion.from_rotation_matrix=from_rotation_matrix Quaternion.to_rotation_matrix=to_rotation_matrix",
    "matrix": "ComplexMatrix.set=ComplexMatrix.with_set ComplexMatrix.unsafe_get_im=ComplexMatrix.get ComplexMatrix.unsafe_get_re=ComplexMatrix.get ComplexMatrix.unsafe_set_parts=ComplexMatrix.with_set Matrix.from_fn=from_fn Matrix.with_set=with_set Matrix.set_in_place=with_set Matrix.unsafe_set=with_set Matrix.view=view Matrix.approx_eq=approx_eq Matrix.is_symmetric=is_symmetric Matrix.shape=shape Matrix.ones=ones Matrix.norm_inf=norm_inf Matrix.norm_1=norm_1 Matrix.new=from_flat Matrix.from_fixed=from_flat Matrix.from_rows=from_rows Matrix.identity=identity Matrix.diag=diagonal Matrix.zeros=zeros",
    "signal": "baseline_als=asls baseline_snip=snip butter_lowpass=butterworth_lowpass butter_highpass=butterworth_highpass butter_bandpass=butterworth_bandpass median_filter1d=median_filter savgol_filter=savitzky_golay welch=welch_psd",
    "special": "betainc=regularized_incomplete_beta gammainc=regularized_incomplete_gamma_p",
    "stats": "adjust_pvalues_bh=benjamini_hochberg adjust_pvalues_holm=holm chi2_test=chi2_gof kde_1d=kde logsumexp=log_sum_exp mae_score=mae r2_score=r2 rmse_score=rmse std_dev=std spearman_r=spearman pearson_r=pearson student_t_cdf=t_cdf",
    "bayes": "bayesian_optimize=minimize GaussianProcess=GpModel GaussianProcess.fit=fit GaussianProcess.fit_auto=fit_tuned GaussianProcess.predict=predict_many GaussianProcess.predict_one=predict",
    "roots": "brentq=brent poly_fit=fit poly_roots=complex_roots",
    "random": "Rng.new=rng Rng.shuffle=next_shuffle",
    "optimize": "l_bfgs_b=lbfgsb",
    "ode": "rk45_events=rk45_solve",
    "interpolate": "interp1d_linear=interpolate PchipInterpolator.new=pchip Akima1DInterpolator.new=akima BilinearInterpolator.new=grid2d BicubicInterpolator.new=grid2d",
    "crystal": "NeighborSite=Neighbor SymOp.apply_frac=Operation.apply CrystalStructure.unit_cell_composition=Structure.composition parse_cif_number=parse_measurement CrystalStructure=Structure CrystalStructure.from_cif=from_cif CrystalStructure.neighbors=neighbors CrystalStructure.expanded_sites=expand CrystalStructure.density_g_cm3=density_g_cm3 Element.from_symbol=zairyo.elements.Element.from_symbol Element.from_z=zairyo.elements.Element.from_z SymOp=Operation SymOp.parse_xyz=parse_operation SymOp.identity=identity SymOp.to_xyz=Operation.to_xyz SymOp.compose=Operation.compose",
    "xps": "XpsSpectrum=Spectrum XpsSpectrum.length=Spectrum.len XpsSpectrum.shift_energy=Spectrum.shift XpsSpectrum.slice=Spectrum.crop parse_vamas=from_vamas fit_xps=fit shirley_background=shirley XpsFitOptions.default=fit_options XpsFitOptions=FitOptions",
    "xrd": "PeakWidthInput.new=Peak.new Radiation=Source Radiation.wavelength_angstrom=Source.wavelength_angstrom Radiation.components=Source.components BroadeningSubtraction=Broadening ReflectionIndex=zairyo.crystal.Reflection FormFactorCoeffs.eval=zairyo.crystal.FormFactorCoeffs.eval generate_reflection_indices=zairyo.crystal.reflection_indices scherrer_size_nm=scherrer_nm williamson_hall_analysis=williamson_hall PeakWidthInput=Peak",
    "xrr": "two_theta_to_qz=qz",
    "optics": "fit_tauc_bandgap=tauc ev_to_wavelength_nm=science.units.ev_to_wavelength_nm",
    "thermal": "kissinger_analysis=kissinger",
    "raman": "stokes_antistokes_temperature_k=temperature",
    "mechanics": "fit_hollomon=hollomon",
    "eis": "eval_impedance=impedance simulate_circuit=simulate EisSpectrum=Spectrum CircuitElement=Circuit",
    "plot": (
        "AfmPlotConfig=zairyo.afm.plot.AfmPlotConfig "
        "AfmPlotConfig.default=zairyo.afm.plot.AfmPlotConfig.default "
        "ColorMap=plot.raster.ColorMap "
        "CrystalPlotConfig=zairyo.crystal.plot.CrystalPlotConfig "
        "CrystalPlotConfig.default=zairyo.crystal.plot.CrystalPlotConfig.default "
        "EisPlotConfig=zairyo.eis.plot.EisPlotConfig "
        "EisPlotConfig.default=zairyo.eis.plot.EisPlotConfig.default "
        "FractionalBounds=zairyo.crystal.plot.FractionalBounds "
        "FractionalBounds.new=zairyo.crystal.plot.FractionalBounds.new "
        "FractionalBounds.uniform=zairyo.crystal.plot.FractionalBounds.uniform "
        "PdfBondMarker=zairyo.xrd.plot.PdfBondMarker "
        "PdfBondMarker.new=zairyo.xrd.plot.PdfBondMarker.new "
        "PdfPlotConfig=zairyo.xrd.plot.PdfPlotConfig "
        "PdfPlotConfig.default=zairyo.xrd.plot.PdfPlotConfig.default "
        "PolyhedronSpec=zairyo.crystal.plot.PolyhedronSpec "
        "PolyhedronSpec.new=zairyo.crystal.plot.PolyhedronSpec.new "
        "RamanPlotConfig=zairyo.raman.plot.RamanPlotConfig "
        "RamanPlotConfig.default=zairyo.raman.plot.RamanPlotConfig.default "
        "RsmPlotConfig=zairyo.xrd.plot.RsmPlotConfig "
        "RsmPlotConfig.default=zairyo.xrd.plot.RsmPlotConfig.default "
        "SaedPlotConfig=zairyo.tem.plot.SaedPlotConfig "
        "SaedPlotConfig.default=zairyo.tem.plot.SaedPlotConfig.default "
        "SemPlotConfig=zairyo.sem.plot.SemPlotConfig "
        "SemPlotConfig.default=zairyo.sem.plot.SemPlotConfig.default "
        "StereogramPlotConfig=zairyo.tem.plot.StereogramPlotConfig "
        "StereogramPlotConfig.default=zairyo.tem.plot.StereogramPlotConfig.default "
        "WilliamsonHallPlotConfig=zairyo.xrd.plot.WilliamsonHallPlotConfig "
        "WilliamsonHallPlotConfig.default=zairyo.xrd.plot.WilliamsonHallPlotConfig.default "
        "XafsPlotConfig=zairyo.xafs.plot.XafsPlotConfig "
        "XafsPlotConfig.default=zairyo.xafs.plot.XafsPlotConfig.default "
        "XpsPlotConfig=zairyo.xps.plot.XpsPlotConfig "
        "XpsPlotConfig.default=zairyo.xps.plot.XpsPlotConfig.default "
        "XrdPlotConfig=zairyo.xrd.plot.XrdPlotConfig "
        "XrdPlotConfig.default=zairyo.xrd.plot.XrdPlotConfig.default "
        "XrdStackSeries=zairyo.xrd.plot.XrdStackSeries "
        "XrdStackSeries.new=zairyo.xrd.plot.XrdStackSeries.new "
        "XrrPlotConfig=zairyo.xrr.plot.XrrPlotConfig "
        "XrrPlotConfig.default=zairyo.xrr.plot.XrrPlotConfig.default "
        "plot_multiphase_rietveld_svg=zairyo.xrd.plot.rietveld "
        "plot_rietveld_svg=zairyo.xrd.plot.plot_rietveld_svg "
        "plot_xps_svg=zairyo.xps.plot.plot_xps_svg "
        "plot_xrd_stack_svg=zairyo.xrd.plot.plot_xrd_stack_svg "
        "render_afm_svg=zairyo.afm.plot.render_afm_svg "
        "render_binary_hull_svg=zairyo.thermo.plot.binary_hull "
        "render_bjh_svg=zairyo.sorption.plot.bjh "
        "render_crystal_structure_svg=zairyo.crystal.plot.render_crystal_structure_svg "
        "render_cv_svg=zairyo.electrochem.plot.cv "
        "render_dqdv_svg=zairyo.electrochem.plot.dqdv "
        "render_dsc_svg=zairyo.thermal.plot.dsc "
        "render_eis_drt_svg=zairyo.eis.plot.drt "
        "render_eis_nyquist_svg=zairyo.eis.plot.render_eis_nyquist_svg "
        "render_elastic_polar_svg=zairyo.mechanics.plot.render_elastic_polar_svg "
        "render_exafs_k_svg=zairyo.xafs.plot.render_exafs_k_svg "
        "render_exafs_r_svg=zairyo.xafs.plot.render_exafs_r_svg "
        "render_isotherm_svg=zairyo.sorption.plot.isotherm "
        "render_pareto_svg=zairyo.discovery.plot.pareto "
        "render_pdf_svg=zairyo.xrd.plot.render_pdf_svg "
        "render_pourbaix_svg=zairyo.thermo.plot.pourbaix "
        "render_raman_svg=zairyo.raman.plot.render_raman_svg "
        "render_rsm_svg=zairyo.xrd.plot.render_rsm_svg "
        "render_saed_svg=zairyo.tem.plot.render_saed_svg "
        "render_sem_histogram_svg=zairyo.sem.plot.histogram "
        "render_sem_svg=zairyo.sem.plot.render_sem_svg "
        "render_stereogram_svg=zairyo.tem.plot.render_stereogram_svg "
        "render_stress_strain_svg=zairyo.mechanics.plot.stress_strain "
        "render_tafel_svg=zairyo.electrochem.plot.tafel "
        "render_tauc_svg=zairyo.optics.plot.tauc "
        "render_ternary_phase_svg=zairyo.thermo.plot.render_ternary_phase_svg "
        "render_tga_svg=zairyo.thermal.plot.tga "
        "render_williamson_hall_svg=zairyo.xrd.plot.render_williamson_hall_svg "
        "render_xafs_norm_svg=zairyo.xafs.plot.normalized "
        "render_xrr_svg=zairyo.xrr.plot.render_xrr_svg "
        "v02_species_markup=zairyo.thermo.plot.species_markup "
        "v02_species_markup_with_charge=zairyo.thermo.plot.species_markup_with_charge "
    ),
}
# Shiki 0.9 exposes several constructors as module functions.
moves["geometry"] += " Transform3D.from_rotation_translation=transform3d Transform3D.identity=std.geometry.identity_transform"
moves["matrix"] += " ComplexMatrix.mat_mul=ComplexMatrix.matmul ComplexMatrix.mat_vec=ComplexMatrix.mul_vec"
for constructor in ("from_rows", "from_real", "from_real_imag", "identity", "zeros"):
    moves["matrix"] += f" ComplexMatrix.{constructor}=complex_{constructor}"
moves["stats"] += " LinRegressResult=Regression OnlineStats.new=online_stats OnlineLinRegress.new=online_linregress EmaTracker.new=ema_tracker"
moves["units"] = "Quantity.new=dynamic_quantity Quantity.scalar=scalar"

# Methods inherited through standard types, language operations, and fields.
members = {
    "tensor": "Tensor.ndim=science.tensor.NDArray.ndim Tensor.size=science.tensor.NDArray.size",
    "control": "PidController.integral=science.control.PidState.integral",
    "complex": "Complex=builtin.Complex Complex.new=builtin.Complex Complex.norm=builtin.Complex.abs Complex.arg=builtin.Complex.arg Complex.is_finite=builtin.Complex.is_finite Complex.conj=builtin.Complex.conj",
    "vector": "Vector.copy=assignment",
    "interpolate": "PchipInterpolator.eval=science.interpolate.Pchip.eval Akima1DInterpolator.eval=science.interpolate.Akima.eval BilinearInterpolator.eval=science.interpolate.Grid2D.eval_bilinear BicubicInterpolator.eval=science.interpolate.Grid2D.eval_bicubic",
    "geometry": "Quaternion.norm=science.geometry.Quaternion.norm Quaternion.normalize=science.geometry.Quaternion.normalize Quaternion.rotate_vec3=science.geometry.Quaternion.rotate_vec3 Quaternion.conj=science.geometry.Quaternion.conjugate",
    "matrix": "Matrix.copy=assignment ComplexMatrix.copy=assignment Matrix.mat_mul_into=science.matrix.Matrix.matmul",
    "composition": "Composition.elements=zairyo.composition.Composition.elements Composition.atomic_fractions=zairyo.composition.Composition.atomic_fractions",
    "xps": "XpsSpectrum.new=zairyo.xps.Spectrum.try_from",
    "uncertainty": "UFloat.ln=science.uncertainty.Uncertain.ln UFloat.exp=science.uncertainty.Uncertain.exp UFloat.sqrt=science.uncertainty.Uncertain.sqrt UFloat.pow=science.uncertainty.Uncertain.pow",
    "xrr": "Layer.new=zairyo.xrr.Layer.try_from",
}
for module, owner, entries in [
    ("matrix", "Matrix", "add cols:col_count rows:row_count frobenius_norm get get_col:col get_row:row is_square mat_mul:matmul mat_vec:mul_vec mul_vector:mul_vec raw_data:to_flat scale sub to_rows trace transpose unsafe_get:get"),
    ("control","PidState","step reset"),
    ("control","KalmanFilter","predict update state:x covariance:p"),
    ("random", "Rng", "bernoulli:next_bernoulli exponential:next_exponential int_range:next_int uniform_range:next_range next_u64 normal:next_normal normal_array:fill_normal poisson:next_poisson uniform:next_f64 uniform_array:fill_uniform"),
    ("roots", "Polynomial", "poly_add:add poly_deriv:deriv poly_eval:eval poly_integ:integrate poly_div:divmod poly_mul:mul"),
]:
    for entry in entries.split():
        old, new = (entry.split(":") + [entry])[:2]
        prefix = "" if module == "roots" else owner + "."
        key = prefix.replace("PidState.", "PidController.") + old
        members[module] = members.get(module, "") + f" {key}=science.{module}.{owner}.{new}"
for dist, cls in [("normal","Normal"),("lognormal","LogNormal"),("beta","Beta"),("gamma","Gamma"),("chi2","Chi2"),("binomial","Binomial"),("poisson","Poisson"),("f","FDist")]:
    for method in ("pdf", "pmf", "cdf", "ppf"):
        if (method == "pmf" and cls not in ("Binomial","Poisson")) or (method == "pdf" and cls in ("Binomial","Poisson")):
            continue
        members["stats"] = members.get("stats","") + f" {dist}_{method}=science.stats.{cls}.{method}"
def pairs(table, module):
    return dict(pair.split("=") for pair in table.get(module, "").split())

# Package docs list re-exported types but omit the methods on those types.
# Resolve them against the declaring module, including renamed methods above.
@cache
def standard_functions(module):
    api = json.loads(subprocess.check_output(["shiki", "doc", module, "--format", "json"], cwd=root))
    return {item.get("qualifiedName") or item["name"] for item in api["functions"]}


index = {}
standard_types = {}
for pkg in (*repos, "plot", "compat"):
    api = json.loads(subprocess.check_output(["shiki","doc",str(root.parent / "zairyo") if pkg == "zairyo" else pkg,"--format","json"],cwd=root))
    for kind in ("constants","types","functions","reexports"):
        for item in api[kind]:
            dest = pkg+"."+(item.get("qualifiedName") or item["name"]).removeprefix("lib.")
            origin = item.get("from", "")
            index[dest] = "std" if origin.startswith("std.") else "shiki"
            if origin.startswith("std.") and item["signature"].startswith("pub struct"):
                standard_types[dest] = origin

bindings = {}
for row in (root/"compat/bindings.tsv").read_text().splitlines()[1:]:
    namespace, symbol, dest = row.split("\t")
    if dest not in index:
        raise ValueError(f"Missing typed binding {dest}")
    bindings.setdefault((namespace, symbol), []).append(dest)

def lookup(pkg, module, original):
    name = original.replace("::",".")
    if name in pairs(members,module):
        return "idiom", pairs(members,module)[name]
    target = pairs(moves,module).get(name,name)
    if module == "plot" and target == name:
        for sub in ("journal", "export", "raster"):
            if f"plot.{sub}.{name}" in index:
                target = f"plot.{sub}.{name}"
                break
    if module == "complex":
        target = target.removeprefix("Complex.")
    if module == "random":
        target = target.removeprefix("Rng.")
    if module == "tensor":
        target = target.removeprefix("Tensor.")
    if module == "units":
        target = target.replace("Quantity","DynamicQuantity")
        if target.startswith("Dimension.") and target.endswith(("_dim", ".dimensionless")):
            target = target.split(".")[-1]
    if target.startswith("std."):
        module_name, function = target.rsplit(".", 1)
        if function in standard_functions(module_name):
            return "std", target
        raise ValueError(f"Missing standard function {target}")
    if not target.startswith(("science.","zairyo.","plot.")):
        target = ".".join(filter(None,(pkg,module,target)))
    if module == "crystal":
        target = target.replace("CrystalStructure.", "Structure.").replace("SymOp.", "Operation.")
        target = target.replace("zairyo.crystal.Lattice.", "zairyo.spectroscopy.Lattice.")
    if module == "stats":
        target = re.sub(r"(Standard|Robust|MinMax)Scaler", "Scaler", target)
    if module == "eis":
        target = target.replace("EisSpectrum.", "Spectrum.")
    if module == "xps":
        target = target.replace("XpsSpectrum.", "Spectrum.")
    submodules = {"thermo": ("phase","aqueous","solution"), "xps": ("profiles","orbitals")}
    if module in submodules and target not in index:
        for sub in submodules[module]:
            nested = target.replace(module+".",f"{module}.{sub}.")
            if nested in index:
                target = nested
                break
    if target in index:
        return index[target],target
    owner, method = target.rsplit(".", 1)
    if owner in standard_types:
        member = owner.rsplit(".", 1)[-1] + "." + method
        if member in standard_functions(standard_types[owner]):
            return "std", target
    if (module,original) in bindings:
        return ("cpu" if module=="gpu" or original=="gaussian_blur_gpu" else "compat"), " / ".join(bindings[module,original])
    if module=="gpu":
        return "runtime",""
    return "open",""

decl = re.compile(r"^pub(?:\(all\))? (fn|struct|enum|suberror|const|let)(?:\[.*?\])? ([\w:]+)",re.M)
rows = ["source\tkind\tsymbol\tstatus\tdestination"]
summary = []
categories = ('shiki','std','idiom','compat','cpu','runtime','open')
total = Counter()
for pkg, repo in repos.items():
    folder = root.parent/repo
    for path in [folder/"pkg.generated.mbti", *sorted(folder.glob("*/pkg.generated.mbti"))]:
        module = "" if path.parent == folder else path.parent.name
        counts = Counter()
        for kind, symbol in decl.findall(path.read_text()):
            state, dest = lookup(pkg,module,symbol)
            if kind=="suberror":
                state,dest="idiom","Result[T, String]"
            source = "/".join(filter(None,(repo,module)))
            rows.append("\t".join([source,kind,symbol,state,dest or "-"]))
            if kind == "fn":
                counts[state] += 1
        total.update(counts)
        summary.append(f"| {source} | {counts.total()} | "+ " | ".join(str(counts[k]) for k in categories)+" |")
native=total["shiki"]+total["std"]+total["idiom"]
(root/"api-map.tsv").write_text("\n".join(rows)+"\n")
(root/"PORTING.md").write_text(f"""# MoonBit 版からの API 移植状況

[全宣言の対応表](api-map.tsv) は [参照版](DESIGN.md) の公開宣言 {len(rows)-1:,} 件を収録します。下表はそのうち関数・メソッド {total.total():,} 件を集計したものです。型・定数・公開値・エラー型も TSV で検索できます。

式 CLI 0.9.0 以降では、数値計算と画像出力を `science`・`plot` から標準ライブラリに委ね、材料モデルは `zairyo` で定義します。[移行時の呼び出し例](DESIGN.md#呼び出しの変更) も参照してください。

- 式のパッケージで対応先を確認したものは **{native:,} 件**です。拡張側の関数（薄いラッパーを含む）や型を `shiki`、標準関数・再公開とその型のメソッドを `std`、言語機能・フィールド・標準型のメソッド等を `idiom` に分類します。例外は `Result[T, String]` で扱います。
- **{total["compat"]:,} 件**は [互換パッケージ](compat/README.md) 経由です。式に独立実装した件数には含めません。式に対応先がある場合でも、参照版のオプションを指定するには [互換 API 一覧](compat/bindings.tsv) で同じ記号を検索し、オプション付きの `_with` を使えます。
- **{total["cpu"]} 件**の `cpu` は GPU 関連計算の CPU 実行に限ります。`runtime` **{total["runtime"]} 件**は GPU の低水準操作などで、拡張側では提供していません。実行系は [式本体 #550](https://github.com/ks250206/shiki-lang/issues/550) に合わせます。この Issue は MoonBit の全シンボルとの互換性を約束するものではありません。
- それ以外の未対応または対応未確認は `open` **{total["open"]} 件**です。

これは名前と用途で移植先を探す索引です。引数、戻り値、精度、全オプションの一致を保証しません。分野の `plot` モジュールでパネルを作り、投稿用の `plot.paper` や `plot.paper_fit` に渡せます。式の宣言は [zairyo](https://ks250206.github.io/zairyo/reference/zairyo/)・[plot](docs/src/content/docs/reference/plot/index.md) を参照してください。

| 参照元 | 関数計 | {" | ".join(categories)} |
| --- | ---: | {" | ".join(["---:"]*len(categories))} |
{chr(10).join(summary)}
| 計 | {total.total()} | {" | ".join(str(total[k]) for k in categories)} |

更新時は参照版の `moonScienceCore` と `moonMatlib` をこのリポジトリの隣に置き、`python3 scripts/port_status.py` を実行します。互換パッケージの対応先は式 CLI の型付きドキュメントに存在することを検査します。
""")
