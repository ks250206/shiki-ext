"""Bilingual package overviews, module descriptions, type cheat sheets, and runnable code examples
used by scripts/reference.py to generate newcomer-friendly Japanese and English API references.
"""

TYPE_GUIDE = {
    "ja": """\
<details>
<summary>式の型と構文の読み方（はじめての方はこちら）</summary>

| 表記 | 意味 | 値の書き方・使い方 |
| --- | --- | --- |
| `F64` | 倍精度浮動小数点数（実数） | `1.0`、`300.0`、`1.5e-3`（整数ではなく小数点を付けます） |
| `Int` | 整数 | `0`、`5`、`-2` |
| `Bool` | 真偽値 | `true` / `false` |
| `String` | 文字列 | `"Time (s)"`、`"#0072B2"` |
| `Unit` | 値なし（処理のみ） | `()` |
| `Array[T]` | 型 `T` の配列（リスト） | `[1.0, 2.0, 3.0]`、空配列は `[]` |
| `(A, B)` | タプル（固定個の組） | `("Al", 0.5)`、`pair.0` / `pair.1` で要素を参照 |
| `Option[T]` | 省略可能な値 | 値あり `Some(x)` / 省略 `None` |
| `Result[T, String]` | 成功値またはエラー文字列 | `let v = func(...)?` のように末尾に `?` を付けて値を取り出します |
| `fn(A) -> B` | 関数・クロージャ | `fn(x: F64) { x * 2.0 }` |
| `pub struct Name { ... }` | 構造体（名前付きレコード） | `Name { field1: v1, field2: v2 }` で生成、既存値のコピー変更は `Name { field1: new_v, ..base }` |
| `pub enum Name { ... }` | 列挙型（選択肢） | `Name.Variant` または `Name.Variant(arg)` |
| `self: Self` | メソッドのレシーバ | `値.メソッド名(残りの引数)` の形で呼び出します |

</details>
""",
    "en": """\
<details>
<summary>Reading Shiki types and syntax (quick primer for newcomers)</summary>

| Notation | Meaning | How to write / use it |
| --- | --- | --- |
| `F64` | 64-bit floating-point number | `1.0`, `300.0`, `1.5e-3` (include a decimal point) |
| `Int` | Integer | `0`, `5`, `-2` |
| `Bool` | Boolean | `true` / `false` |
| `String` | UTF-8 text | `"Time (s)"`, `"#0072B2"` |
| `Unit` | No return value | `()` |
| `Array[T]` | List of `T` | `[1.0, 2.0, 3.0]`, empty list `[]` |
| `(A, B)` | Fixed-length tuple | `("Al", 0.5)`, access fields with `.0`, `.1` |
| `Option[T]` | Optional value | `Some(x)` or `None` |
| `Result[T, String]` | Value or error message | Unwrap with `?` inside a `Result`-returning function: `let v = func(...)?` |
| `fn(A) -> B` | Function / closure | `fn(x: F64) { x * 2.0 }` |
| `pub struct Name { ... }` | Named record | `Name { field1: v1, field2: v2 }`, update copy via `Name { field1: new_v, ..base }` |
| `pub enum Name { ... }` | Tagged union / enum | `Name.Variant` or `Name.Variant(arg)` |
| `self: Self` | Method receiver | Call with dot syntax: `value.method(remaining_args)` |

</details>
""",
}

PACKAGES = {
    "plot": {
        "ja": {
            "summary": "論文投稿品質の SVG 図（Nature・Science・APS・AIP・Elsevier・Cell・Wiley・RSC・IEEE・スライド・ポスター）を作成し、PDF・EPS・PNG・TIFF 等へ直接変換できる汎用科学作図パッケージです。",
            "guide": "[作図ガイド（実例とギャラリー）](../../guide/plot/)",
            "install": "shiki add plot --path ../shiki-ext/plot",
            "quickstart_note": "最小限の例：配列から曲線パネルを作り、Nature 1 段幅の SVG 文字列として出力します。",
        },
        "en": {
            "summary": "General scientific plotting package for publication-ready SVGs (Nature, Science, APS, AIP, Elsevier, Cell, Wiley, RSC, IEEE, slides and posters) with built-in export to PDF, EPS, PNG and TIFF.",
            "guide": "[Plotting guide (examples & gallery)](../../guide/plot/)",
            "install": "shiki add plot --path ../shiki-ext/plot",
            "quickstart_note": "Minimal example: build a curve panel from arrays and render a Nature single-column SVG.",
        },
        "quickstart": """\
import plot

fn main() -> Result[Unit, String] effects { Console } {
  let panel = plot.curve("Time (s)", "Signal (mV)", "Measured", [0.0, 1.0, 2.0, 3.0], [0.2, 1.4, 2.1, 2.5])?
  let svg = plot.paper(plot.JournalPreset.NatureSingle, [panel])?
  println(svg.slice(0, 42).unwrap_or(""))
  Ok(())
}""",
    },
    "matlib": {
        "ja": {
            "summary": "XRD・XPS・EIS・ラマン・XAFS・XRR・結晶構造・光学・熱分析・熱力学・速度論・力学・信頼性・集合組織・高圧・AFM/SEM/TEM・電池などの材料科学データ解析と専用作図をまとめたパッケージです。",
            "guide": "[材料モデルガイド](../../guide/materials/) · [最初の計算](../../guide/start/)",
            "install": "shiki add matlib --path ../shiki-ext/matlib",
            "quickstart_note": "最小限の例：XRD 回折ピークの半値全幅から Scherrer の式で結晶子サイズ（nm）を求めます。",
        },
        "en": {
            "summary": "Materials science analysis and domain plotting library covering XRD, XPS, EIS, Raman, XAFS, XRR, crystallography, optics, thermal analysis, thermodynamics, kinetics, mechanics, reliability, texture, high pressure, AFM/SEM/TEM and batteries.",
            "guide": "[Materials guide](../../guide/materials/) · [First calculation](../../guide/start/)",
            "install": "shiki add matlib --path ../shiki-ext/matlib",
            "quickstart_note": "Minimal example: estimate crystallite size (nm) from an XRD peak using the Scherrer equation.",
        },
        "quickstart": """\
import matlib.xrd

fn main() -> Result[Unit, String] effects { Console } {
  let peak = xrd.Peak { two_theta_deg: 30.0, fwhm_deg: 0.25, instrument_deg: 0.10 }
  let size = xrd.scherrer_nm(peak, xrd.cu_ka1())?
  println(size.to_fixed(1).unwrap_or("?") + " nm")
  Ok(())
}""",
    },
    "atomistic": {
        "ja": {
            "summary": "原子座標・周期セルの構築、Lennard-Jones 等のエネルギー/力/応力評価、構造・セル緩和、分子動力学（MD）、状態方程式（EOS）、弾性定数、フォノン、NEB 経路探索、合金クラスター展開・モンテカルロ、電子状態・QE/POSCAR/extxyz 入出力を提供するパッケージです。",
            "guide": "[原子シミュレーションガイド](../../guide/atomistic/)",
            "install": "shiki add atomistic --path ../shiki-ext/atomistic",
            "quickstart_note": "最小限の例：周期立方セルに Ar 原子を配置し、Lennard-Jones ポテンシャルで全エネルギー（eV）を計算します。",
        },
        "en": {
            "summary": "Atomistic simulation package for building periodic/molecular systems, evaluating energies/forces/stress, structural and variable-cell relaxation, molecular dynamics (MD), EOS, elastic constants, phonons, NEB barriers, alloy cluster expansions/MC, electronic structure and QE/POSCAR/extxyz I/O.",
            "guide": "[Atomistic simulation guide](../../guide/atomistic/)",
            "install": "shiki add atomistic --path ../shiki-ext/atomistic",
            "quickstart_note": "Minimal example: build a periodic fcc Ar cell and evaluate its Lennard-Jones total energy (eV).",
        },
        "quickstart": """\
import std.geometry.{Vec3}
import atomistic.{AtomicSystem, LennardJones, UnitCell}

fn main() -> Result[Unit, String] effects { Console } {
  let h = 2.65
  let sites = [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)]
  let sys = AtomicSystem.periodic(["Ar", "Ar", "Ar", "Ar"], sites, UnitCell.cubic(2.0 * h)?)?
  let model = LennardJones.new(5.9, true)?.with_pair("Ar", "Ar", 0.0104, 3.40)?
  match model.evaluate(sys, false) {
    Ok(ev) => println((ev.energy / 4.0).to_fixed(5).unwrap_or("?") + " eV/atom"),
    Err(err) => return Err(err.message()),
  }
  Ok(())
}""",
    },
    "calphad": {
        "ja": {
            "summary": "TDB 形式の熱力学データベースを読み込み、多成分平衡計算、2 元・3 元状態図、不変反応点、Scheil–Gulliver 凝固シミュレーションと状態図プロットを行うパッケージです。",
            "guide": "[状態図と凝固ガイド](../../guide/calphad/)",
            "install": "shiki add calphad --path ../shiki-ext/calphad",
            "quickstart_note": "最小限の例：2 元系 TDB を読み込み、700 K での平衡相と相分率を計算します。",
        },
        "en": {
            "summary": "CALPHAD thermodynamics package for parsing TDB databases and computing multicomponent equilibria, binary/ternary phase diagrams, invariant reactions, Scheil–Gulliver solidification and phase diagram plots.",
            "guide": "[Phase diagrams & solidification guide](../../guide/calphad/)",
            "install": "shiki add calphad --path ../shiki-ext/calphad",
            "quickstart_note": "Minimal example: parse a binary TDB string and compute phase fractions at 700 K.",
        },
        "quickstart": """\
import calphad
import calphad.{Database}

const TDB: String = \"\"\"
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
\"\"\"

fn main() -> Result[Unit, String] effects { Console } {
  let db = Database.parse(TDB)?
  let eq = calphad.equilibrium(db, [("A", 0.8), ("B", 0.2)], 700.0, [])?
  println(eq.phases.len())
  Ok(())
}""",
    },
    "phasefield": {
        "ja": {
            "summary": "2 次元周期格子上でスピノーダル分解（Cahn–Hilliard 方程式）、多結晶粒成長、過冷凝固（樹枝状成長）のフェーズフィールドシミュレーションと組織図作成を行うパッケージです。",
            "guide": "[フェーズフィールドガイド](../../guide/phasefield/)",
            "install": "shiki add phasefield --path ../shiki-ext/phasefield",
            "quickstart_note": "最小限の例：二重井戸ポテンシャルの Cahn–Hilliard モデルで平坦界面のエネルギーと幅を求めます。",
        },
        "en": {
            "summary": "2D periodic phase-field simulation package for spinodal decomposition (Cahn–Hilliard), polycrystalline grain growth, dendritic solidification and microstructure plotting.",
            "guide": "[Phase-field guide](../../guide/phasefield/)",
            "install": "shiki add phasefield --path ../shiki-ext/phasefield",
            "quickstart_note": "Minimal example: evaluate planar interface energy and width for a double-well Cahn–Hilliard model.",
        },
        "quickstart": """\
import phasefield.{Separation}

fn main() -> Result[Unit, String] effects { Console } {
  let alloy = Separation.double_well(1.0, 2.0, 0.0625, 0.0, 1.0)?
  let iface = alloy.interface(0.0, 1.0)?
  println("energy=" + iface.energy.to_fixed(3).unwrap_or("?") + ", width=" + iface.width.to_fixed(3).unwrap_or("?"))
  Ok(())
}""",
    },
    "science": {
        "ja": {
            "summary": "数値解析・統計・信号処理・FFT・単位・不確かさ伝播の互換パッケージです。主要機能は式の標準ライブラリ（`std.*`）へ移行済みのため、新規コードでは `std` を直接利用してください。",
            "guide": "[不確かさと背景補正ガイド](../../guide/science/)",
            "install": "shiki add science --path ../shiki-ext/science",
            "deprecated": ":::caution[science は非推奨です]\n`science` の関数は式の標準ライブラリ（`std.stats`・`std.numeric`・`std.signal`・`std.linalg` 等）へ移行しました。新規開発では `std` モジュールを直接 import してください。\n:::",
            "quickstart_note": "最小限の例：標準不確かさ付きの点列に対して重み付き直線回帰を行います。",
        },
        "en": {
            "summary": "Compatibility package for numerical analysis, statistics, signal processing, FFT, units and uncertainty propagation. Most functions have moved to the Shiki standard library (`std.*`); import `std` directly in new code.",
            "guide": "[Uncertainty & baselines guide](../../guide/science/)",
            "install": "shiki add science --path ../shiki-ext/science",
            "deprecated": ":::caution[science is deprecated]\nMost functions from `science` have moved to the Shiki standard library (`std.stats`, `std.numeric`, `std.signal`, `std.linalg`, etc.). Import `std` modules directly in new code.\n:::",
            "quickstart_note": "Minimal example: weighted linear regression with 1-sigma measurement uncertainties.",
        },
        "quickstart": """\
import science.fit

fn main() -> Result[Unit, String] effects { Console } {
  let y = [fit.new(1.0, 1.0)?, fit.new(12.0, 2.0)?, fit.new(5.0, 1.0)?]
  let m = fit.weighted_line([0.0, 1.0, 2.0], y)?
  println("intercept=" + m.fit.intercept.to_fixed(2).unwrap_or("?"))
  Ok(())
}""",
    },
}

# Descriptions for all 140 file modules across the 6 packages (bilingual ja/en + optional runnable example).
MODULES = {
    # ---------------- plot (7) ----------------
    "plot": {
        "ja": "最も手軽に使えるトップレベル API。配列から曲線・比較残差パネルを作る `curve` / `comparison` と、`JournalPreset`・`PlotStyle`・`paper`・`paper_fit` などの主要シンボルを再公開します。",
        "en": "High-level entry point providing `curve` and `comparison` helpers alongside re-exports of `JournalPreset`, `PlotStyle`, `Palette`, `paper`, `paper_fit`, and `std.plot` primitives.",
        "import": "import plot",
    },
    "plot.journal": {
        "ja": "主要論文誌（Nature・Science・APS・AIP・Elsevier・Cell・Wiley・RSC・IEEE）および発表向けプリセット、配色パレット、パネル記号、投稿規定の事前検査（`PlotStyle.check`）、および `FigurePanel` の SVG 組版を提供します。",
        "en": "Journal presets (Nature, Science, APS, AIP, Elsevier, Cell, Wiley, RSC, IEEE, slides, posters), qualitative palettes, panel labels, preflight checks (`PlotStyle.check`), and `FigurePanel` SVG composition.",
        "import": "import plot.journal as j",
        "example": """\
import plot
import plot.journal as j

fn main() -> Result[Unit, String] effects { Console } {
  let style = j.PlotStyle.from_preset(j.JournalPreset.ApsSingle, Some(j.Palette.okabe_ito())).with_ticks_inward(false)
  style.check()?
  let panel = plot.curve("Time (s)", "Signal", "Run 1", [0.0, 1.0, 2.0], [0.5, 1.2, 1.9])?
  let fig = j.FigurePanel.new(panel)?
  let svg = j.compose_figure_svg([fig], 1, style, 0.0)?
  println(svg.contains("svg"))
  Ok(())
}""",
    },
    "plot.chart": {
        "ja": "`matplotlib.pyplot` / `Igor Pro` 相当の汎用科学プロットモジュール。線形・対数・`SymLog` 軸、第 2 Y 軸、換算上軸、破断軸、非均等 `compose_grid`、インセット、8 種マーカー、参照線/帯、矢印注釈、Waterfall、ステップ・ステム、XY 誤差棒、`fill_between`、棒グラフ・箱ひげ・バイオリン・ECDF・自動余白計算を提供します。",
        "en": "General scientific plotting primitives comparable to `matplotlib.pyplot` and Igor Pro: linear/log/`SymLog` axes, secondary Y and converted top axes, broken axes, non-uniform `compose_grid`, insets, 8 marker symbols, reference lines/spans, arrow notes, waterfall stacks, step/stem traces, XY error bars, `fill_between`, bar/box/violin/ECDF charts and automatic frame margins.",
        "import": "import plot.chart as ch",
        "example": """\
import plot.chart as ch
import plot.journal as j
import plot.plate as p

fn main() -> Result[Unit, String] effects { Console } {
  let svg = p.single(j.ApsSingle, fn(slot: p.Slot) {
    let rect = ch.auto_frame_rect(slot, ["0", "50", "100"], true, true, true, 0.0, 0.0)?
    let m = ch.ScaleMap.new(0.0, 4.0, 0.0, 100.0, ch.Linear, ch.Linear, rect.x, rect.y, rect.w, rect.h)?
    let pal = j.Palette.okabe_ito()
    let x = [0.0, 1.0, 2.0, 3.0, 4.0]
    let y = [10.0, 42.0, 68.0, 85.0, 95.0]
    Ok(p.title(slot, "Yield") + ch.step_trace(m, x, y, ch.Post, pal.series[0], 1.1, "")? + ch.draw_markers(m, x, y, ch.Diamond, 2.0, "#FFFFFF", pal.series[0], 0.7, 1)? + ch.draw_axes(slot, m, "Cycle", "Yield (%)", None, None, true)?)
  })?
  println(svg.contains("Yield"))
  Ok(())
}""",
    },
    "plot.field": {
        "ja": "2 次元場と極座標の可視化モジュール。`Linear`・`Log`・`TwoSlope`・`Discrete` の正規化、縦横カラーバー、非等間隔メッシュ `pcolormesh`、Marching Squares 等高線 `contour`、ベクトル場 `quiver`、色・半径マップ散布図 `scatter_mapped`、および極座標 `polar_panel` を提供します（`ColorMap` も再公開）。",
        "en": "2D field and polar plotting module offering `Linear`/`Log`/`TwoSlope`/`Discrete` normalizations, vertical and horizontal colorbars, non-uniform `pcolormesh`, Marching Squares `contour`, `quiver` vector fields, mapped scatter and `polar_panel` (also re-exporting `ColorMap`).",
        "import": "import plot.field as fd",
        "example": """\
import plot.chart as ch
import plot.field as fd
import plot.journal as j
import plot.plate as p

fn main() -> Result[Unit, String] effects { Console } {
  let svg = p.single(j.NatureSingle, fn(slot: p.Slot) {
    let rect = ch.auto_frame_rect(slot, ["0", "1", "2"], true, true, true, 28.0, 0.0)?
    let m = ch.ScaleMap.new(0.0, 2.0, 0.0, 2.0, ch.Linear, ch.Linear, rect.x, rect.y, rect.w, rect.h)?
    let norm = fd.TwoSlope(-1.0, 0.0, 1.0)
    let mesh = fd.pcolormesh(m, [0.0, 1.0, 2.0], [0.0, 1.0, 2.0], [-0.8, 0.2, 0.4, 0.9], fd.ColorMap.RdBu, norm)?
    let bar = fd.colorbar_vertical(slot, m.left + m.width + 5.0, m.top, 5.5, m.height, fd.ColorMap.RdBu, norm, "Δ")?
    Ok(p.title(slot, "2D Field") + mesh + ch.draw_axes(slot, m, "x", "y", None, None, false)? + bar)
  })?
  println(svg.contains("2D Field"))
  Ok(())
}""",
    },
    "plot.plate": {
        "ja": "複数パネルの図版を最終印刷サイズで並べる低レベル組版モジュール。各パネルを `Slot` として受け取り、文字サイズや線幅を縮小せずに単一図（`single` / `single_with_style`）や格子図（`compose` / `compose_with_style`）へ合成します。",
        "en": "Multi-panel plate composition module that places heterogeneous panels into `Slot` boxes at final print dimensions without rescaling text or strokes (`single`, `single_with_style`, `compose`, `compose_with_style`).",
        "import": "import plot.plate as p",
        "example": """\
import plot.journal as j
import plot.plate as p

fn main() -> Result[Unit, String] effects { Console } {
  let panel = fn(slot: p.Slot) -> Result[String, String] {
    let m = p.frame(34.0, 16.0, slot.width - 8.0, slot.height - 26.0, 0.0, 4.0, 0.0, 10.0)
    Ok(p.title(slot, "Linear") + p.axes(slot, m, 1.0, 5.0, "x", "y") + p.trace(m, [0.0, 2.0, 4.0], [1.0, 5.0, 9.0], slot.style.palette.series[0], 1.1, "")?)
  }
  let svg = p.compose(j.NatureDouble, 2, [panel, panel])?
  println(svg.contains("panel0") && svg.contains("panel1"))
  Ok(())
}""",
    },
    "plot.raster": {
        "ja": "ヒートマップや顕微鏡画像（AFM・SEM・逆格子マップ等）を埋め込み PNG 付き SVG として描画するモジュール。9 種の組み込みカラーマップ（`ColorMap`）と 256 色 LUT 生成（`colormap_lut`）を提供します。",
        "en": "Raster image and heatmap embedding module for SVG figures (AFM, SEM, RSM), providing 9 built-in `ColorMap` palettes and 256-entry lookup tables (`colormap_lut`).",
        "import": "import plot.raster as r",
    },
    "plot.export": {
        "ja": "生成した SVG 文字列を外部ツールなしで PDF・EPS・PNG・TIFF・JPEG・BMP のバイト列（`Array[Int]`）へ変換するモジュール。カスタム TTF フォントの埋め込みにも対応します。",
        "en": "Pure-Shiki export backend converting generated SVG strings into PDF, EPS, PNG, TIFF, JPEG, or BMP byte arrays (`Array[Int]`), with optional custom TrueType font embedding.",
        "import": "import plot.export as ex",
        "example": """\
import plot
import plot.export as ex

fn main() -> Result[Unit, String] effects { Console } {
  let panel = plot.curve("Time (s)", "Signal", "Fit", [0.0, 1.0], [1.0, 2.0])?
  let svg = plot.paper(plot.JournalPreset.NatureSingle, [panel])?
  let pdf = ex.export_pdf(svg)?
  println(pdf.slice(0, 4).unwrap_or([]))
  Ok(())
}""",
    },

    # ---------------- matlib (65) ----------------
    "matlib": {
        "ja": "`matlib` パッケージのトップレベルモジュール。バージョン情報などを提供します。実務では `import matlib.xrd` のように分野別サブモジュールを直接読み込みます。",
        "en": "Top-level package module for `matlib`. Import domain submodules directly such as `import matlib.xrd` or `import matlib.crystal`.",
        "import": "import matlib",
    },
    "matlib.afm": {
        "ja": "原子間力顕微鏡（AFM）の高さ画像読み込み（GSF / ASCII）、平面傾斜補正（`level_plane`）、表面粗さパラメータ（Sa・Sq・Sz 等）の算出を行います。",
        "en": "Atomic force microscopy (AFM) height-map parsing (GSF / ASCII), plane leveling (`level_plane`), and surface roughness parameters (Sa, Sq, Sz).",
        "import": "import matlib.afm",
    },
    "matlib.afm.plot": {
        "ja": "AFM 高さ像とカラーバー・スケールバー付きの論文用 SVG 図を生成します。",
        "en": "Publication SVG rendering for AFM topography maps with colorbars and scale bars.",
        "import": "import matlib.afm.plot as afm_plot",
    },
    "matlib.battery": {
        "ja": "時系列 `(t, I, V)` から充放電容量（Ah）とエネルギー（Wh）を厳密に積分する電池解析の基盤モジュールです。",
        "en": "Core battery trace module providing exact piecewise quadratic charge/discharge capacity (Ah) and energy (Wh) integration.",
        "import": "import matlib.battery",
        "example": """\
import matlib.battery as bat

fn main() -> Result[Unit, String] effects { Console } {
  let th = bat.integrate([
    bat.Sample { time_s: 0.0, current_a: 1.0, voltage_v: 4.1 },
    bat.Sample { time_s: 3600.0, current_a: 1.0, voltage_v: 3.3 },
  ])?
  println("Q=" + th.discharge_ah.to_fixed(2).unwrap_or("?") + " Ah, E=" + th.discharge_wh.to_fixed(2).unwrap_or("?") + " Wh")
  Ok(())
}""",
    },
    "matlib.battery.cycling": {
        "ja": "汎用 CSV/TSV・Bio-Logic `.mpt` の読み込み、CC/CV/Rest 自動サイクル分割、活物質質量・電極面積による正規化、レート特性、Peukert 則、Ragone 解析を行います。",
        "en": "Cycler log parsing (CSV/TSV and Bio-Logic `.mpt`), automatic CC/CV/Rest cycle splitting, mass/area normalization, rate capability, Peukert fitting, and Ragone analysis.",
        "import": "import matlib.battery.cycling as cyc",
        "example": """\
import matlib.battery.cycling as cyc

fn main() -> Result[Unit, String] effects { Console } {
  let pk = cyc.fit_peukert([0.5, 1.0, 2.0, 4.0], [2.22, 2.0, 1.80, 1.62])?
  println("Peukert k = " + pk.peukert_exponent.to_fixed(2).unwrap_or("?"))
  Ok(())
}""",
    },
    "matlib.battery.transport": {
        "ja": "連続 GITT（平板/球状モデル）、PITT（Cottrell・長時間減衰）、DCIR/HPPC 出力特性、固体電解質イオン伝導度とアレニウス解析、Bruce–Vincent 輸率、電子伝導度、臨界電流密度（CCD）を算出します。",
        "en": "Transport and kinetic analysis: multi-pulse planar/spherical GITT, short/long-time PITT, DCIR/HPPC power, ionic conductivity and Arrhenius activation energy, Bruce–Vincent transference number, electronic conductivity, and CCD.",
        "import": "import matlib.battery.transport as tr",
        "example": """\
import matlib.battery.transport as tr

fn main() -> Result[Unit, String] effects { Console } {
  let fit = tr.arrhenius_conductivity([
    tr.ConductivityPoint { temp_k: 273.15, sigma_s_cm: 1.5e-4 },
    tr.ConductivityPoint { temp_k: 298.15, sigma_s_cm: 1.1e-3 },
    tr.ConductivityPoint { temp_k: 333.15, sigma_s_cm: 5.8e-3 },
  ])?
  println("Ea = " + fit.activation_energy_ev.to_fixed(3).unwrap_or("?") + " eV")
  Ok(())
}""",
    },
    "matlib.battery.degradation": {
        "ja": "ハーフセル OCV からの劣化モード分離（LLI・LAM_PE・LAM_NE）、線形／平方根／べき乗モデルによる容量維持率フィットと 80% EOL 予測、ニー点検出、カレンダー劣化推定を行います。",
        "en": "Battery degradation diagnostics: degradation mode analysis (LLI, LAM_PE, LAM_NE) from half-cell OCV curves, linear/sqrt/power-law capacity-fade fitting with 80% EOL prediction, knee-point detection, and calendar aging.",
        "import": "import matlib.battery.degradation as deg",
        "example": """\
import matlib.battery.degradation as deg

fn main() -> Result[Unit, String] effects { Console } {
  let fit = deg.fit_capacity_fade([1.0, 100.0, 200.0, 400.0], [100.0, 96.0, 92.0, 84.0], deg.FadeModel.Linear)?
  println("EOL80 = " + fit.eol_cycle_80pct.unwrap_or(0.0).to_fixed(0).unwrap_or("?") + " cycles")
  Ok(())
}""",
    },
    "matlib.battery.design": {
        "ja": "組成式からの理論容量計算、N/P 比・セルエネルギー密度（Wh/kg・Wh/L）設計、1RC/2RC 等価回路モデル（ECM）と同定、EKF SOC 推定、簡易 Single Particle Model（SPM）、Bernardi 熱モデル、第一原理凸包電圧プロファイル・電気化学的安定窓（ESW）・Nernst–Einstein/Haven 比を提供します。",
        "en": "Cell design and multiphysics modeling: theoretical capacity, N/P ratio and stack Wh/kg & Wh/L, 1RC/2RC Thevenin ECM simulation and pulse fitting, EKF SOC estimation, Single Particle Model (SPM), Bernardi lumped thermal model, and ab-initio/MD bridges (convex-hull OCV, ESW, Nernst–Einstein, Haven ratio).",
        "import": "import matlib.battery.design as des",
        "example": """\
import matlib.battery.design as des

fn main() -> Result[Unit, String] effects { Console } {
  let cap = des.theoretical_capacity("LiFePO4", 1.0, 3.42, Some(3.6))?
  println("LiFePO4 = " + cap.gravimetric_mah_g.to_fixed(1).unwrap_or("?") + " mAh/g")
  Ok(())
}""",
    },
    "matlib.battery.plot": {
        "ja": "充放電曲線、2 軸サイクル寿命＆クーロン効率、dQ/dV ウォーターフォール、2 軸 GITT 拡散係数＆OCV、上軸 °C 付きアレニウス、両対数 Ragone、レート特性の論文用 SVG パネルを生成します。",
        "en": "Publication SVG panels for battery research: multi-cycle voltage curves, dual-Y cycling life and CE, dQ/dV waterfall, dual-Y GITT diffusivity and OCV, Arrhenius with top Celsius axis, log–log Ragone, and rate capability.",
        "import": "import matlib.battery.plot as bplot",
        "example": """\
import plot.journal as j
import plot.plate as p
import matlib.battery.plot as bplot

fn main() -> Result[Unit, String] effects { Console } {
  let svg = p.single(j.JournalPreset.NatureSingle, fn(slot: p.Slot) {
    bplot.voltage_curves_panel(slot, "Discharge", [("Cyc 1", [0.0, 80.0, 160.0], [4.15, 3.72, 3.15])], "Capacity (mAh g^{−1})")
  })?
  println(svg.len().to_string())
  Ok(())
}""",
    },
    "matlib.composition": {
        "ja": "化学式・元素組成から原子分率、質量分率、式量、理想混合エントロピー、価電子濃度（VEC）などを計算します。",
        "en": "Chemical formula parsing and composition calculations: atomic/mass fractions, molar mass, ideal mixing entropy, and valence electron concentration.",
        "import": "import matlib.composition",
        "example": """\
import matlib.composition as comp

fn main() -> Result[Unit, String] effects { Console } {
  let c = comp.Composition.parse("TiO2")?
  println(c.molar_mass().to_fixed(2).unwrap_or("?") + " g/mol")
  Ok(())
}""",
    },
    "matlib.crystal": {
        "ja": "230 空間群、格子定数、対称展開、CIF 読み込み/書き出し、理論密度、配位解析、粉末回折パターン計算を行う結晶学コアモジュールです。",
        "en": "Core crystallography module covering all 230 space groups, lattice geometry, symmetry expansion, CIF I/O, theoretical density, coordination analysis, and diffraction simulation.",
        "import": "import matlib.crystal",
        "example": """\
import std.geometry.{Vec3}
import matlib.crystal as c

fn main() -> Result[Unit, String] effects { Console } {
  let lat = c.Lattice.cubic(5.431)?
  let s = c.Structure.new(lat, c.SpaceGroup.from_number(227)?, [c.Site.single("Si1", "Si", Vec3.new(0.125, 0.125, 0.125), 1.0, 0.5)?])?
  println(s.formula() + " V=" + s.volume().to_fixed(2).unwrap_or("?") + " Å³")
  Ok(())
}""",
    },
    "matlib.crystal.plot": {
        "ja": "結晶構造の 3D 投影、結合・配位多面体、熱振動楕円体を描画する SVG 作図モジュールです。",
        "en": "3D crystal structure projection SVG renderer supporting bonds, coordination polyhedra, and thermal ellipsoids.",
        "import": "import matlib.crystal.plot as cp",
    },
    "matlib.crystal.reduction": {
        "ja": "Niggli 簡約セル・Delaunay 簡約など、結晶格子の標準化アルゴリズムを提供します。",
        "en": "Lattice reduction algorithms such as Niggli cell reduction for standardizing unit cells.",
        "import": "import matlib.crystal.reduction",
    },
    "matlib.discovery": {
        "ja": "多目的材料探索のためのパレート最適解（非劣解）抽出・スコアリングを提供します。",
        "en": "Multi-objective materials discovery utilities including Pareto front (non-dominated set) extraction and ranking.",
        "import": "import matlib.discovery",
    },
    "matlib.discovery.plot": {
        "ja": "多目的最適化のパレート前線図を SVG として描画します。",
        "en": "Pareto front and trade-off plotting for multi-objective materials discovery.",
        "import": "import matlib.discovery.plot",
    },
    "matlib.eis": {
        "ja": "電気化学インピーダンス分光（EIS）の等価回路モデル評価・非線形フィッティング（球状 Warburg・Gerischer・多孔質電極伝送線 TLM を含む）、DRT、Kramers–Kronig 整合性チェックを提供します。",
        "en": "Electrochemical impedance spectroscopy (EIS) equivalent-circuit modeling and fitting (including spherical Warburg, Gerischer, and porous-electrode transmission line), DRT, and Kramers–Kronig validation.",
        "import": "import matlib.eis",
    },
    "matlib.eis.plot": {
        "ja": "EIS の Nyquist プロット（等軸比）と Bode プロットを論文品質 SVG として出力します。",
        "en": "Publication-grade equal-aspect Nyquist and Bode plot renderers for EIS spectra.",
        "import": "import matlib.eis.plot",
    },
    "matlib.electrochem": {
        "ja": "Tafel 解析、Butler–Volmer 式、交換電流密度・過電圧・拡散限界電流などの電気化学解析を提供します。",
        "en": "Electrochemistry analysis including Tafel slope fitting, Butler–Volmer kinetics, exchange current density, and overpotential models.",
        "import": "import matlib.electrochem",
    },
    "matlib.electrochem.plot": {
        "ja": "Tafel プロットや分極曲線の SVG 作図を提供します。",
        "en": "SVG plot helpers for Tafel plots and polarization curves.",
        "import": "import matlib.electrochem.plot",
    },
    "matlib.elements": {
        "ja": "周期表の元素データ（原子番号、原子量、電気陰性度、原子半径、共有結合半径等）を検索するモジュールです。",
        "en": "Periodic table lookup providing atomic numbers, standard atomic weights, electronegativities, and atomic/covalent radii.",
        "import": "import matlib.elements",
    },
    "matlib.kinetics": {
        "ja": "拡散・相変態・析出を統合する材料速度論モジュール（サブモジュールの主要型・関数を再公開）。",
        "en": "Materials kinetics hub re-exporting diffusion, solid-state transformation, and precipitation models.",
        "import": "import matlib.kinetics",
    },
    "matlib.kinetics.diffusion": {
        "ja": "Fick の法則に基づく 1 次元拡散（誤差関数解・数値差分・Arrhenius 拡散係数・浸炭/相互拡散プロファイル）を計算します。",
        "en": "1D Fickian diffusion solvers (error-function analytical solutions, finite-difference stepping, Arrhenius diffusivity, and concentration profiles).",
        "import": "import matlib.kinetics.diffusion",
    },
    "matlib.kinetics.plot": {
        "ja": "拡散プロファイル、TTT/CCT 変態曲線、析出物半径・体積分率推移の SVG 作図を提供します。",
        "en": "SVG plot panels for diffusion profiles, TTT/CCT transformation diagrams, and precipitation kinetics.",
        "import": "import matlib.kinetics.plot",
    },
    "matlib.kinetics.precipitation": {
        "ja": "古典核生成・成長・オストワルド粗大化（Kampmann–Wagner 数値モデル等）による析出カイネティクスを計算します。",
        "en": "Precipitation kinetics modeling covering classical nucleation, diffusion-controlled growth, and Ostwald ripening.",
        "import": "import matlib.kinetics.precipitation",
    },
    "matlib.kinetics.transformation": {
        "ja": "JMAK（Avrami）式、TTT/CCT 変態線図、Scheil 加成則による非等温変態計算を提供します。",
        "en": "Solid-state phase transformation kinetics: JMAK (Avrami) equations, TTT/CCT diagrams, and Scheil additivity.",
        "import": "import matlib.kinetics.transformation",
    },
    "matlib.mechanics": {
        "ja": "引張試験の応力-ひずみ解析（ヤング率・0.2% 耐力・Hollomon 加工硬化則）および単結晶弾性テンソル・方向依存ヤング率・Voigt/Reuss/Hill 平均を計算します。",
        "en": "Mechanical property analysis: tensile stress-strain curves (Young's modulus, yield strength, Hollomon hardening) and anisotropic elastic stiffness tensors with Voigt/Reuss/Hill averages.",
        "import": "import matlib.mechanics",
    },
    "matlib.mechanics.plot": {
        "ja": "応力-ひずみ曲線や結晶面内ヤング率の極座標異方性プロットを SVG 出力します。",
        "en": "SVG renderers for stress-strain curves and polar directional Young's modulus plots.",
        "import": "import matlib.mechanics.plot",
    },
    "matlib.optics": {
        "ja": "Tauc プロットによる光学バンドギャップ推定（直接/間接遷移）、Urbach 裾、透過・反射スペクトルからの屈折率/吸収係数計算を行います。",
        "en": "Optical spectroscopy analysis: Tauc plot bandgap fitting (direct/indirect transitions), Urbach energy, and refractive index/absorption coefficient extraction.",
        "import": "import matlib.optics",
        "example": """\
import matlib.optics

fn main() -> Result[Unit, String] effects { Console } {
  let e = [2.0, 3.0, 4.0, 5.0]
  let alpha = e.iter().map(fn(v: F64) { (v - 1.5).sqrt() / v }).collect()
  let res = optics.tauc(e, alpha, optics.Transition.Direct)?
  println(res.gap_ev.to_fixed(2).unwrap_or("?") + " eV")
  Ok(())
}""",
    },
    "matlib.optics.plot": {
        "ja": "Tauc プロットと線形回帰・残差の SVG 図を生成します。",
        "en": "SVG figure helpers for Tauc plots with linear extrapolations and residuals.",
        "import": "import matlib.optics.plot",
    },
    "matlib.optimade": {
        "ja": "材料データベース標準 API（OPTIMADE）のフィルタ式構築と JSON レスポンスの結晶構造変換を行います。",
        "en": "OPTIMADE materials-database filter query builder and JSON structure response parser.",
        "import": "import matlib.optimade",
    },
    "matlib.pressure": {
        "ja": "高圧実験におけるルビー蛍光圧力スケール（Dewaele・Mao・Shen 等）や X 線状態方程式圧力マーカーの換算を行います。",
        "en": "High-pressure metrology: ruby fluorescence pressure scales (Dewaele, Mao, Shen) and equation-of-state pressure standards.",
        "import": "import matlib.pressure",
    },
    "matlib.pressure.plot": {
        "ja": "圧力-体積圧縮曲線や衝撃 Hugoniot 図の SVG 出力を提供します。",
        "en": "SVG plot panels for compression curves and shock Hugoniot diagrams.",
        "import": "import matlib.pressure.plot",
    },
    "matlib.pressure.shock": {
        "ja": "Rankine–Hugoniot 関係式と Us–Up 線形関係に基づく衝撃圧縮状態の解析を行います。",
        "en": "Shock compression physics using Rankine–Hugoniot jump conditions and linear Us–Up relations.",
        "import": "import matlib.pressure.shock",
    },
    "matlib.raman": {
        "ja": "ラマン分光スペクトルのピーク分離（ローレンツ/ガウス/Voigt）、Stokes/anti-Stokes 比からの温度推定、グラファイト D/G 比解析を行います。",
        "en": "Raman spectroscopy analysis: peak deconvolution, Stokes/anti-Stokes thermometry, and carbon D/G ratio diagnostics.",
        "import": "import matlib.raman",
    },
    "matlib.raman.plot": {
        "ja": "ラマンスペクトルの成分分解と残差プロットを SVG 出力します。",
        "en": "SVG renderers for deconvolved Raman spectra and fit residuals.",
        "import": "import matlib.raman.plot",
    },
    "matlib.regression": {
        "ja": "`matlib` 内の材料モデルフィッティングで使われる共通の回帰・残差評価ユーティリティです。",
        "en": "Shared regression and residual diagnostics utilities used across `matlib` material models.",
        "import": "import matlib.regression",
    },
    "matlib.reliability": {
        "ja": "ワイブル分布による破壊強度・寿命統計（最尤推定・メジアンランク・B10 寿命・信頼区間）を提供します。",
        "en": "Weibull reliability and fracture statistics: maximum likelihood estimation, median ranks, B-life quantiles, and confidence bounds.",
        "import": "import matlib.reliability",
    },
    "matlib.reliability.creep": {
        "ja": "Larson–Miller パラメータ、Monkman–Grant 則、Norton べき乗則によるクリープ変形・破断寿命解析を行います。",
        "en": "Creep deformation and rupture life models: Larson–Miller parameter, Monkman–Grant relation, and Norton power law.",
        "import": "import matlib.reliability.creep",
    },
    "matlib.reliability.fatigue": {
        "ja": "S–N 曲線（Basquin 則）、Coffin–Manson 則、Paris 疲労き裂進展則、Miner 累積損傷則を計算します。",
        "en": "Fatigue life modeling: Basquin S–N curves, Coffin–Manson strain-life, Paris crack growth, and Miner's rule.",
        "import": "import matlib.reliability.fatigue",
    },
    "matlib.reliability.plot": {
        "ja": "ワイブル確率紙、S–N 曲線、Larson–Miller マスターカーブの SVG 作図を提供します。",
        "en": "SVG plot panels for Weibull probability plots, S–N fatigue curves, and creep master curves.",
        "import": "import matlib.reliability.plot",
    },
    "matlib.sem": {
        "ja": "走査電子顕微鏡（SEM）画像の読み込み、下部スケールバー除去、大津法二値化、連結成分による粒子径・円形度解析を行います。",
        "en": "Scanning electron microscopy (SEM) image processing: scale-bar cropping, Otsu thresholding, and connected-component particle size/morphology analysis.",
        "import": "import matlib.sem",
    },
    "matlib.sem.plot": {
        "ja": "SEM 画像に抽出粒子・等価円・スケールバーを重ねた SVG 図を生成します。",
        "en": "SVG renderer overlaying detected particles, equivalent circles, and scale bars onto SEM micrographs.",
        "import": "import matlib.sem.plot",
    },
    "matlib.sorption": {
        "ja": "ガス吸着等温線からの BET 比表面積、Langmuir/Freundlich 等温式、t-プロット解析を行います。",
        "en": "Gas adsorption isotherm analysis: BET specific surface area, Langmuir/Freundlich fits, and t-plot micropore analysis.",
        "import": "import matlib.sorption",
    },
    "matlib.sorption.plot": {
        "ja": "吸着等温線と BET 線形プロットの SVG 出力を提供します。",
        "en": "SVG plot renderers for adsorption isotherms and BET linear transforms.",
        "import": "import matlib.sorption.plot",
    },
    "matlib.spectroscopy": {
        "ja": "ガウス・ローレンツ・擬 Voigt 形状関数やベースライン処理など、分光モジュール共通の基盤関数を提供します。",
        "en": "Shared spectroscopy primitives: Gaussian, Lorentzian, and pseudo-Voigt line shapes plus baseline helpers.",
        "import": "import matlib.spectroscopy",
    },
    "matlib.tem": {
        "ja": "透過電子顕微鏡（TEM）の相対論的電子波長、制限視野電子回折（SAED）シミュレーション、ステレオ投影（ウルフネット）を計算します。",
        "en": "Transmission electron microscopy (TEM) calculations: relativistic electron wavelength, selected-area electron diffraction (SAED) simulation, and stereographic projections.",
        "import": "import matlib.tem",
    },
    "matlib.tem.plot": {
        "ja": "SAED 回折スポット図とステレオ投影図を論文品質 SVG として描画します。",
        "en": "Publication SVG renderers for SAED diffraction patterns and crystallographic stereograms.",
        "import": "import matlib.tem.plot",
    },
    "matlib.texture": {
        "ja": "結晶方位（オイラー角・回転行列・四元数）、方位差、CSL 粒界、EBSD 集合組織解析のトップレベルモジュールです。",
        "en": "Crystallographic texture and EBSD hub covering orientations (Euler angles, rotation matrices, quaternions), misorientations, and CSL boundaries.",
        "import": "import matlib.texture",
    },
    "matlib.texture.grains": {
        "ja": "EBSD マップからの結晶粒セグメンテーション、粒径分布、粒界性格（LAGB/HAGB/Σ 粒界）の集計を行います。",
        "en": "Grain segmentation from EBSD maps, grain-size statistics, and boundary character classification (LAGB/HAGB/CSL).",
        "import": "import matlib.texture.grains",
    },
    "matlib.texture.plot": {
        "ja": "IPF カラーマップ、極点図（PF）、逆極点図（IPF）の SVG 描画を提供します。",
        "en": "SVG plot renderers for IPF orientation maps, pole figures, and inverse pole figures.",
        "import": "import matlib.texture.plot",
    },
    "matlib.texture.pole": {
        "ja": "極点図・逆極点図の投影座標と密度分布（ODF/極密度）を計算します。",
        "en": "Pole figure and inverse pole figure projections and orientation density calculations.",
        "import": "import matlib.texture.pole",
    },
    "matlib.texture.scan": {
        "ja": "EBSD スキャン格子データ（CTF/ANG 等）の読み込みと前処理を行います。",
        "en": "EBSD grid scan representation, parsing, and cleanup utilities.",
        "import": "import matlib.texture.scan",
    },
    "matlib.thermal": {
        "ja": "DSC/DTA/TGA 熱分析の Kissinger 法活性化エネルギー推定、Ozawa 法、熱伝導・比熱解析を提供します。",
        "en": "Thermal analysis (DSC/DTA/TGA): Kissinger and Ozawa activation energy fits plus heat capacity/thermal transport helpers.",
        "import": "import matlib.thermal",
    },
    "matlib.thermal.plot": {
        "ja": "DSC/TGA 曲線や Kissinger プロットの SVG 図を生成します。",
        "en": "SVG figure renderers for DSC/TGA thermograms and Kissinger plots.",
        "import": "import matlib.thermal.plot",
    },
    "matlib.thermo": {
        "ja": "相安定性（凸包・包絡線エネルギー）、正則溶液、水溶液電位-pH（Pourbaix）図を統合する熱力学モジュールです。",
        "en": "Materials thermodynamics module combining phase stability convex hulls, regular solution models, and aqueous Pourbaix diagrams.",
        "import": "import matlib.thermo",
    },
    "matlib.thermo.aqueous": {
        "ja": "Nernst 式に基づく水溶液中の酸化還元平衡と電位-pH（Pourbaix）図の安定領域を計算します。",
        "en": "Aqueous redox equilibria and Pourbaix (potential–pH) stability region calculations.",
        "import": "import matlib.thermo.aqueous",
    },
    "matlib.thermo.phase": {
        "ja": "2 元・3 元系の形成エネルギーから凸包（Convex Hull）と包絡線からのエネルギー差（E_hull）を判定します。",
        "en": "Binary and ternary convex-hull phase stability evaluation and energy-above-hull calculations.",
        "import": "import matlib.thermo.phase",
    },
    "matlib.thermo.plot": {
        "ja": "2 元凸包図、3 元相図、Pourbaix 図の SVG 描画を提供します。",
        "en": "SVG renderers for binary convex hulls, ternary phase triangles, and Pourbaix diagrams.",
        "import": "import matlib.thermo.plot",
    },
    "matlib.thermo.solution": {
        "ja": "理想溶液・対称/非対称正則溶液（Redlich–Kister）の混合自由エネルギー・活量・スピノーダル点を計算します。",
        "en": "Ideal and regular (Redlich–Kister) solution free energy, chemical activity, and spinodal calculations.",
        "import": "import matlib.thermo.solution",
    },
    "matlib.xafs": {
        "ja": "X 線吸収微細構造（XAFS/EXAFS）の吸収端 E₀ 決定、前後エッジ規格化、k 空間抽出、動径構造関数へのフーリエ変換を行います。",
        "en": "X-ray absorption fine structure (XAFS/EXAFS): edge energy E₀ detection, pre/post-edge normalization, k-space extraction, and radial Fourier transform.",
        "import": "import matlib.xafs",
    },
    "matlib.xafs.plot": {
        "ja": "XANES/EXAFS の k 空間・R 空間プロットを SVG 出力します。",
        "en": "SVG plot panels for XANES, k-weighted EXAFS, and R-space radial transforms.",
        "import": "import matlib.xafs.plot",
    },
    "matlib.xps": {
        "ja": "X 線光電子分光（XPS）の VAMAS/CSV 読み込み、Shirley/Tougaard 背景補正、ピークフィッティング、元素定量を行います。",
        "en": "X-ray photoelectron spectroscopy (XPS): VAMAS/CSV import, Shirley/Tougaard background subtraction, peak fitting, and atomic quantification.",
        "import": "import matlib.xps",
    },
    "matlib.xps.orbitals": {
        "ja": "XPS 用のスピン軌道分裂比（p/d/f ダブレット）と相対感度係数（RSF）データベースを提供します。",
        "en": "Spin–orbit doublet branching ratios (p/d/f orbitals) and relative sensitivity factor (RSF) tables for XPS.",
        "import": "import matlib.xps.orbitals",
    },
    "matlib.xps.plot": {
        "ja": "高結合エネルギーを左側に配置した XPS スペクトル成分分解・残差図を SVG 出力します。",
        "en": "XPS spectrum SVG renderer with reversed binding-energy axis, component envelopes, and fit residuals.",
        "import": "import matlib.xps.plot",
    },
    "matlib.xps.profiles": {
        "ja": "XPS のガウス-ローレンツ積/和（GL/SGL）および非対称 Doniach–Sunjic ライン形状関数を提供します。",
        "en": "XPS peak profile functions including Gaussian–Lorentzian product/sum (GL/SGL) and asymmetric line shapes.",
        "import": "import matlib.xps.profiles",
    },
    "matlib.xrd": {
        "ja": "粉末 X 線回折（XRD）の Scherrer 式、Williamson–Hall 解析、リートベルト精密化、二体分布関数（PDF）、逆格子マップ（RSM）解析を提供します。",
        "en": "X-ray diffraction (XRD): Scherrer crystallite size, Williamson–Hall strain analysis, Rietveld refinement helpers, pair distribution function (PDF), and reciprocal space mapping (RSM).",
        "import": "import matlib.xrd",
    },
    "matlib.xrd.plot": {
        "ja": "Williamson–Hall 回帰図、リートベルト残差図、XRD 積み上げ図、PDF 図、RSM ヒートマップの SVG 描画を提供します。",
        "en": "SVG renderers for Williamson–Hall fits, Rietveld panels, stacked XRD patterns, PDF curves, and RSM maps.",
        "import": "import matlib.xrd.plot",
    },
    "matlib.xrr": {
        "ja": "X 線反射率（XRR）の単一界面 Fresnel 反射と Parratt 多層膜再帰計算、膜厚・粗さ・密度フィッティングを行います。",
        "en": "X-ray reflectivity (XRR): single-interface Fresnel curves, Parratt multilayer recursion, and thickness/roughness/density modeling.",
        "import": "import matlib.xrr",
    },
    "matlib.xrr.plot": {
        "ja": "XRR 反射率曲線（q⁴ 乗表示含む）と散乱長密度（SLD）深さプロファイルの SVG 図を生成します。",
        "en": "SVG renderers for XRR reflectivity curves (including q⁴ scaling) and scattering length density (SLD) profiles.",
        "import": "import matlib.xrr.plot",
    },
    "matlib.xrr.scattering": {
        "ja": "X 線散乱長密度（SLD）と異常分散補正を含む原子散乱因子の計算を行います。",
        "en": "X-ray scattering length density (SLD) and atomic form-factor utilities.",
        "import": "import matlib.xrr.scattering",
    },

    # ---------------- atomistic (33) ----------------
    "atomistic": {
        "ja": "`atomistic` のトップレベルモジュール。`AtomicSystem`・`UnitCell`・`LennardJones`・`Evaluation` など頻繁に使う基本型を再公開します。",
        "en": "Top-level entry point re-exporting core types such as `AtomicSystem`, `UnitCell`, `LennardJones`, and `Evaluation`.",
        "import": "import atomistic",
    },
    "atomistic.alloy": {
        "ja": "合金のクラスター展開（CE）モデル構築・フィッティングと形成エネルギー予測を行います。",
        "en": "Alloy cluster expansion (CE) construction, fitting, and formation-energy prediction.",
        "import": "import atomistic.alloy",
    },
    "atomistic.alloy.monte_carlo": {
        "ja": "クラスター展開を用いた正準/半大正準モンテカルロ法による秩序-無秩序転移・短範囲規則度の計算を行います。",
        "en": "Canonical and semi-grand-canonical Monte Carlo sampling on cluster expansions for alloy ordering and thermodynamics.",
        "import": "import atomistic.alloy.monte_carlo",
    },
    "atomistic.alloy.plot": {
        "ja": "合金の形成エネルギー凸包やモンテカルロ熱容量・規則度曲線の SVG 図を生成します。",
        "en": "SVG plot renderers for alloy formation-energy hulls and Monte Carlo thermodynamic curves.",
        "import": "import atomistic.alloy.plot",
    },
    "atomistic.alloy.sqs": {
        "ja": "不規則固溶体を模擬する特殊準ランダム構造（SQS）の探索と相関関数評価を行います。",
        "en": "Special quasirandom structure (SQS) generation and pair/cluster correlation matching for disordered alloys.",
        "import": "import atomistic.alloy.sqs",
    },
    "atomistic.analysis": {
        "ja": "MD 軌跡や原子配置から動径分布関数（RDF）、平均二乗変位（MSD）、拡散係数、配位数、結合角分布を解析します。",
        "en": "Trajectory and structure analysis: radial distribution function (RDF), mean-square displacement (MSD), diffusivity, coordination numbers, and bond-angle distributions.",
        "import": "import atomistic.analysis",
    },
    "atomistic.analysis.plot": {
        "ja": "RDF・MSD・エネルギー/温度推移などの軌跡解析パネルを SVG 出力します。",
        "en": "SVG plot panels for RDF, MSD, and trajectory diagnostics.",
        "import": "import atomistic.analysis.plot",
    },
    "atomistic.build": {
        "ja": "バルク結晶、表面スラブ（ミラー指数切り出し・真空層）、界面バイクリスタル、点欠陥・置換・吸着構造を構築するビルダーです。",
        "en": "Structure builder for bulk crystals, Miller-index surface slabs with vacuum, interfaces, point defects, and adsorbates.",
        "import": "import atomistic.build",
        "example": """\
import std.geometry.{Vec3}
import atomistic.{AtomicSystem, UnitCell}
import atomistic.build

fn main() -> Result[Unit, String] effects { Console } {
  let h = 1.8075
  let sites = [Vec3.zero(), Vec3.new(0.0, h, h), Vec3.new(h, 0.0, h), Vec3.new(h, h, 0.0)]
  let cu = AtomicSystem.periodic(["Cu", "Cu", "Cu", "Cu"], sites, UnitCell.cubic(2.0 * h)?)?
  let slab = build.slab(cu, (1, 1, 1), 2, 0, 10.0)?
  println("atoms=" + slab.len().to_string())
  Ok(())
}""",
    },
    "atomistic.calculator": {
        "ja": "原子系からエネルギー・力・応力テンソルを返す計算器インターフェース（`Evaluation` 等）を定義します。",
        "en": "Calculator interface and `Evaluation` result structures for energies, atomic forces, and stress tensors.",
        "import": "import atomistic.calculator",
    },
    "atomistic.cell": {
        "ja": "3 次元周期境界セル（`UnitCell`）の体積、逆格子、分数/直交座標変換、最小像規約（MIC）距離計算を提供します。",
        "en": "3D periodic `UnitCell` geometry: volume, reciprocal lattice, fractional/Cartesian transforms, and minimum-image distances.",
        "import": "import atomistic.cell",
    },
    "atomistic.elastic": {
        "ja": "有限ひずみ法による 6×6 弾性スティフネス定数テンソル C_ij とバルク/せん断/ヤング率の算出を行います。",
        "en": "Finite-strain computation of the 6×6 elastic stiffness tensor C_ij and isotropic elastic moduli.",
        "import": "import atomistic.elastic",
    },
    "atomistic.electronic": {
        "ja": "電子バンド構造、状態密度（DOS/PDOS）、フェルミ準位・バンドギャップ解析のデータ型と処理を提供します。",
        "en": "Electronic structure analysis: band structures, density of states (DOS/PDOS), Fermi level, and bandgap extraction.",
        "import": "import atomistic.electronic",
    },
    "atomistic.electronic.plot": {
        "ja": "電子バンド構造と状態密度（DOS）の複合 SVG パネルを描画します。",
        "en": "SVG plot panels for electronic band structures and density of states (DOS).",
        "import": "import atomistic.electronic.plot",
    },
    "atomistic.electronic.qe": {
        "ja": "Quantum ESPRESSO のバンド出力（`bands.x`）や DOS/PDOS 出力を読み込むパーサーです。",
        "en": "Parsers for Quantum ESPRESSO band (`bands.x`) and DOS/PDOS output files.",
        "import": "import atomistic.electronic.qe",
    },
    "atomistic.eos": {
        "ja": "体積-エネルギー曲線の Birch–Murnaghan・Vinet・Murnaghan 状態方程式フィッティングにより平衡体積・体積弾性率を求めます。",
        "en": "Equation-of-state fitting (Birch–Murnaghan, Vinet, Murnaghan) for equilibrium volume, bulk modulus, and pressure derivative.",
        "import": "import atomistic.eos",
    },
    "atomistic.eos.plot": {
        "ja": "エネルギー-体積曲線と EOS フィット・残差の SVG 図を生成します。",
        "en": "SVG renderers for energy–volume EOS fits and residuals.",
        "import": "import atomistic.eos.plot",
    },
    "atomistic.extxyz": {
        "ja": "Extended XYZ（`.extxyz`）形式の単一構造・複数フレーム軌跡の読み込みと書き出しを行います。",
        "en": "Reader and writer for Extended XYZ (`.extxyz`) structures and multi-frame trajectories.",
        "import": "import atomistic.extxyz",
    },
    "atomistic.lj": {
        "ja": "シフト/カットオフ付き Lennard-Jones 2 体ポテンシャル（エネルギー・力・ビリアル応力）を提供します。",
        "en": "Pairwise Lennard-Jones potential with optional potential shift, providing energies, analytical forces, and virial stress.",
        "import": "import atomistic.lj",
    },
    "atomistic.md": {
        "ja": "速度 Verlet 積分による分子動力学（NVE・Langevin/Bussi NVT 熱浴・Maxwell–Boltzmann 初期速度・チェックポイント再開）を実行します。",
        "en": "Molecular dynamics engine with velocity Verlet integration, NVE and NVT (Langevin/Bussi) thermostats, velocity initialization, and JSON checkpointing.",
        "import": "import atomistic.md",
    },
    "atomistic.md.plot": {
        "ja": "MD 計算の温度・エネルギー・圧力時系列を SVG パネルとして描画します。",
        "en": "SVG time-series panels for MD temperature, energy, and pressure traces.",
        "import": "import atomistic.md.plot",
    },
    "atomistic.neb": {
        "ja": "Nudged Elastic Band（NEB / Climbing-Image NEB）法による拡散・反応の最小エネルギー経路と活性化障壁探索を行います。",
        "en": "Nudged Elastic Band (NEB / CI-NEB) minimum-energy path and migration barrier solver.",
        "import": "import atomistic.neb",
    },
    "atomistic.neb.plot": {
        "ja": "NEB 反応座標に沿ったエネルギー障壁プロファイルの SVG 図を生成します。",
        "en": "SVG plot panel for NEB migration barrier energy profiles.",
        "import": "import atomistic.neb.plot",
    },
    "atomistic.neighbor": {
        "ja": "セルリスト法による高速な近接原子リスト構築（周期境界・最小像ベクトル対応）を行います。",
        "en": "Cell-list neighbor finder supporting periodic boundary conditions and minimum-image displacement vectors.",
        "import": "import atomistic.neighbor",
    },
    "atomistic.phase": {
        "ja": "原子計算エネルギーからの多相比較・準調和近似自由エネルギーによる相転移圧力/温度評価を行います。",
        "en": "Phase competition and quasi-harmonic free-energy transition pressure/temperature evaluation.",
        "import": "import atomistic.phase",
    },
    "atomistic.phonon": {
        "ja": "有限変位法による力の定数行列、動的行列、フォノン分散関係、フォノン状態密度、調和自由エネルギー/比熱を計算します。",
        "en": "Finite-displacement harmonic phonons: force-constant matrices, dynamical matrices, dispersion bands, phonon DOS, and vibrational thermodynamics.",
        "import": "import atomistic.phonon",
    },
    "atomistic.phonon.plot": {
        "ja": "フォノン分散曲線とフォノン DOS の SVG パネルを描画します。",
        "en": "SVG plot panels for phonon dispersion curves and vibrational DOS.",
        "import": "import atomistic.phonon.plot",
    },
    "atomistic.poscar": {
        "ja": "VASP の `POSCAR` / `CONTCAR` 形式（Direct/Cartesian・Selective dynamics）の読み込みと書き出しを行います。",
        "en": "VASP `POSCAR` / `CONTCAR` parser and writer supporting Direct/Cartesian coordinates and selective dynamics.",
        "import": "import atomistic.poscar",
    },
    "atomistic.qe": {
        "ja": "Quantum ESPRESSO（`pw.x`）の入力ファイル生成と標準出力からのエネルギー・力・応力・構造パースを行います。",
        "en": "Quantum ESPRESSO (`pw.x`) input generator and output parser for energies, forces, stresses, and relaxed structures.",
        "import": "import atomistic.qe",
    },
    "atomistic.record": {
        "ja": "計算条件・構造・評価値・メタデータを再現可能なレコードとして記録/シリアライズする型定義です。",
        "en": "Reproducible calculation record types for serializing structures, evaluations, and provenance.",
        "import": "import atomistic.record",
    },
    "atomistic.relax": {
        "ja": "FIRE および L-BFGS による原子座標緩和・可変セル（エンタルピー E + PV）緩和と制約（固定原子・座標成分固定）を提供します。",
        "en": "FIRE and L-BFGS structural and variable-cell (enthalpy E + PV) optimization with atom/component constraints and checkpointing.",
        "import": "import atomistic.relax",
    },
    "atomistic.system": {
        "ja": "原子種・座標・速度・質量・周期セルを保持する中核データ型 `AtomicSystem` と構造操作メソッドを定義します。",
        "en": "Core `AtomicSystem` data structure storing species, positions, velocities, masses, and periodic cell, with transformation and query methods.",
        "import": "import atomistic.system",
    },
    "atomistic.system.plot": {
        "ja": "`AtomicSystem` を 2D/3D 投影した原子配置 SVG 図を生成します。",
        "en": "2D/3D projected atomic configuration SVG renderer for `AtomicSystem`.",
        "import": "import atomistic.system.plot",
    },
    "atomistic.units": {
        "ja": "原子シミュレーション標準単位（eV・Å・fs・amu）と GPa・K・THz・kJ/mol 等の物理定数・単位換算を提供します。",
        "en": "Physical constants and unit conversions between atomistic units (eV, Å, fs, amu) and GPa, K, THz, and kJ/mol.",
        "import": "import atomistic.units",
    },

    # ---------------- calphad (9) ----------------
    "calphad": {
        "ja": "`calphad` のトップレベルモジュール。`Database`・`equilibrium`・`binary`・`ternary`・`crossing`・`solidify` など主要 API を再公開します。",
        "en": "Top-level `calphad` hub re-exporting `Database`, `equilibrium`, `binary`, `ternary`, `crossing`, and `solidify`.",
        "import": "import calphad",
    },
    "calphad.diagram": {
        "ja": "2 元系温度-組成状態図（`binary`）、3 元等温断面（`ternary`）、相境界温度探索（`crossing`）、温度掃引平衡（`over_temperature`）を計算します。",
        "en": "Phase diagram builders: binary T–x diagrams (`binary`), ternary isothermal sections (`ternary`), phase-fraction crossing temperatures (`crossing`), and temperature sweeps (`over_temperature`).",
        "import": "import calphad.diagram",
    },
    "calphad.diagram.plot": {
        "ja": "Gibbs エネルギー共通接線、2 元状態図、3 元等温断面、相分率推移、Scheil 凝固曲線の SVG パネルを描画します。",
        "en": "SVG plot panels for Gibbs common tangents, binary/ternary phase diagrams, phase-fraction curves, and Scheil freezing paths.",
        "import": "import calphad.diagram.plot",
    },
    "calphad.equilibrium": {
        "ja": "指定した組成・温度での多成分多相 Gibbs エネルギー最小化（平衡相・化学ポテンシャル・相分率）を解きます。",
        "en": "Multicomponent, multiphase Gibbs energy minimization solver returning equilibrium phase amounts, compositions, and chemical potentials.",
        "import": "import calphad.equilibrium",
    },
    "calphad.expression": {
        "ja": "TDB 内の温度・圧力依存の多項式/対数熱力学関数式（`GHSER` 等）を構文解析・評価・微分します。",
        "en": "Parser, evaluator, and derivative engine for temperature- and pressure-dependent TDB thermodynamic expressions.",
        "import": "import calphad.expression",
    },
    "calphad.model": {
        "ja": "副格子モデル（化合物エネルギー形式）、Redlich–Kister 相互作用、Inden–Hillert–Jarl 磁気寄与の Gibbs エネルギー評価を実装します。",
        "en": "Compound energy formalism (sublattice models), Redlich–Kister excess interactions, and Inden–Hillert–Jarl magnetic Gibbs energy models.",
        "import": "import calphad.model",
    },
    "calphad.samples": {
        "ja": "テスト・チュートリアル用の軽量な架空 2 元/3 元 TDB サンプルを提供します。",
        "en": "Synthetic binary and ternary TDB sample databases for learning and testing.",
        "import": "import calphad.samples",
    },
    "calphad.scheil": {
        "ja": "固相内無拡散・液相完全混合を仮定した Scheil–Gulliver 非平衡凝固シミュレーション（`solidify`）を実行します。",
        "en": "Scheil–Gulliver non-equilibrium solidification simulator (`solidify`) assuming zero solid diffusion and complete liquid mixing.",
        "import": "import calphad.scheil",
    },
    "calphad.tdb": {
        "ja": "Thermo-Calc 互換 TDB テキストを構文解析し、元素・化学種・相・副格子・パラメータを格納した `Database` を構築します。",
        "en": "Thermo-Calc TDB text parser producing a structured `Database` of elements, species, phases, sublattices, and interaction parameters.",
        "import": "import calphad.tdb",
    },

    # ---------------- phasefield (5) ----------------
    "phasefield.grid": {
        "ja": "2 次元周期格子（`Grid`）と離散ラプラシアン、初期ノイズ・核配置、構造因子（`structure`）解析を提供します。",
        "en": "2D periodic `Grid` geometry, discrete Laplacians, noise/seed initializers, and structure-factor (`structure`) length-scale diagnostics.",
        "import": "import phasefield.grid",
    },
    "phasefield.grid.plot": {
        "ja": "2D 秩序変数マップ、結晶粒マップ、構造因子曲線の SVG パネルを描画します。",
        "en": "SVG plot panels for 2D scalar fields, polycrystalline grain maps, and structure factors.",
        "import": "import phasefield.grid.plot",
    },
    "phasefield.separation": {
        "ja": "保存秩序変数に対する Cahn–Hilliard 方程式（スピノーダル分解・界面エネルギーと界面幅・増幅率解析）を解きます。",
        "en": "Cahn–Hilliard solver for conserved-order-parameter spinodal decomposition, planar interface energy/width, and linear dispersion growth rates.",
        "import": "import phasefield.separation",
    },
    "phasefield.grains": {
        "ja": "多秩序変数 Allen–Cahn モデルによる 2 次元多結晶粒成長、Voronoi 初期組織生成、粒ラベル付けと面積統計を行います。",
        "en": "Multi-order-parameter Allen–Cahn 2D polycrystalline grain growth, Voronoi initialization, and grain labeling/area statistics.",
        "import": "import phasefield.grains",
    },
    "phasefield.solidification": {
        "ja": "異方性界面エネルギーと潜熱拡散を連成した小林モデル（Kobayashi）による 2 次元デンドライト凝固シミュレーションを行います。",
        "en": "2D dendritic solidification simulator (Kobayashi model) coupling anisotropic phase evolution with latent heat diffusion.",
        "import": "import phasefield.solidification",
    },

    # ---------------- science (21) ----------------
    "science": {
        "ja": "`science` 互換パッケージのトップレベルモジュール（非推奨：`std.*` の直接利用を推奨）。",
        "en": "Top-level compatibility module for `science` (deprecated; prefer `std.*` directly).",
        "import": "import science",
    },
    "science.autodiff": {
        "ja": "逆モード自動微分による勾配（`reverse_gradient`）、ベクトル-ヤコビアン積（`vjp`）、ヘッセ行列（`hessian`）を計算します。",
        "en": "Reverse-mode automatic differentiation for gradients (`reverse_gradient`), vector–Jacobian products (`vjp`), and Hessians (`hessian`).",
        "import": "import science.autodiff",
    },
    "science.bayes": {
        "ja": "誘導点（明示指定または k-means）を用いたスパースガウス過程回帰（`SparseGaussianProcess`）を提供します。",
        "en": "Sparse Gaussian process regression (`SparseGaussianProcess`) with explicit or k-means inducing points.",
        "import": "import science.bayes",
    },
    "science.complex": {
        "ja": "複素数 `Complex[F64]` の生成・極座標変換・絶対値・共役などの互換ヘルパーです。",
        "en": "Compatibility helpers for `Complex[F64]` construction, polar conversion, norm, and conjugation.",
        "import": "import science.complex",
    },
    "science.fft": {
        "ja": "1 次元・2 次元の高速フーリエ変換（FFT / IFFT）と周波数軸生成の互換ラッパーです（`std.fft` を再公開）。",
        "en": "1D/2D fast Fourier transform (FFT / IFFT) compatibility wrappers around `std.fft`.",
        "import": "import science.fft",
    },
    "science.fit": {
        "ja": "測定不確かさ（1σ）付きの重み付き直線回帰と χ² 適合度評価を提供します。",
        "en": "Weighted linear regression with 1-sigma uncertainties and chi-square goodness-of-fit metrics.",
        "import": "import science.fit",
    },
    "science.geometry": {
        "ja": "3 次元ベクトル・回転・平面・多面体などの幾何演算の互換ラッパーです（`std.geometry` 移行済み）。",
        "en": "3D vector, rotation, and geometry compatibility wrappers (migrated to `std.geometry`).",
        "import": "import science.geometry",
    },
    "science.graph": {
        "ja": "グラフ探索・最短経路・連結成分などのグラフアルゴリズム互換ラッパーです。",
        "en": "Graph traversal, shortest-path, and connected-components compatibility wrappers.",
        "import": "import science.graph",
    },
    "science.integrate": {
        "ja": "Simpson 則、Gauss–Legendre 求積、球面 Lebedev 求積、常微分方程式（ODE）数値積分を提供します。",
        "en": "Numerical quadrature (Simpson, Gauss–Legendre, spherical Lebedev) and ODE integration helpers.",
        "import": "import science.integrate",
    },
    "science.interpolate": {
        "ja": "線形補間・3 次スプライン補間・多項式補間の互換ラッパーです。",
        "en": "Linear, cubic spline, and polynomial interpolation compatibility wrappers.",
        "import": "import science.interpolate",
    },
    "science.least_squares": {
        "ja": "非線形最小二乗法（Levenberg–Marquardt 等）による曲線フィッティングを提供します。",
        "en": "Nonlinear least-squares curve fitting compatibility wrappers.",
        "import": "import science.least_squares",
    },
    "science.matrix": {
        "ja": "密行列の線形代数演算（連立方程式・固有値・SVD 等）の互換ラッパーです（`std.linalg` 移行済み）。",
        "en": "Dense matrix linear algebra compatibility wrappers (migrated to `std.linalg`).",
        "import": "import science.matrix",
    },
    "science.numeric": {
        "ja": "求根・最適化・数値微分などの数値解析互換ラッパーです（`std.numeric` 移行済み）。",
        "en": "Root finding, optimization, and numerical differentiation compatibility wrappers (migrated to `std.numeric`).",
        "import": "import science.numeric",
    },
    "science.random": {
        "ja": "再現可能な擬似乱数生成・確率分布サンプリングの互換ラッパーです。",
        "en": "Deterministic pseudorandom number generator and distribution sampling compatibility wrappers.",
        "import": "import science.random",
    },
    "science.signal": {
        "ja": "スペクトル処理向けの SNIP/AsLS ベースライン除去、Savitzky–Golay 平滑化、ピーク検出、半値全幅（FWHM）測定を提供します。",
        "en": "Signal and spectrum processing: SNIP/AsLS baseline removal, Savitzky–Golay smoothing, peak finding, and FWHM measurement.",
        "import": "import science.signal",
    },
    "science.special": {
        "ja": "誤差関数・ガンマ関数・ベッセル関数・ルジャンドル多項式などの特殊関数互換ラッパーです。",
        "en": "Special mathematical functions (erf, gamma, Bessel, Legendre) compatibility wrappers.",
        "import": "import science.special",
    },
    "science.stats": {
        "ja": "記述統計、仮説検定、相関・回帰の互換ラッパーです（`std.stats` 移行済み）。",
        "en": "Descriptive statistics, hypothesis tests, and regression compatibility wrappers (migrated to `std.stats`).",
        "import": "import science.stats",
    },
    "science.tensor": {
        "ja": "多次元配列・テンソル縮約演算の互換ラッパーです。",
        "en": "Multidimensional tensor and contraction compatibility wrappers.",
        "import": "import science.tensor",
    },
    "science.uncertainty": {
        "ja": "測定値と標準不確かさ（1σ）の誤差伝播計算（`std.uncertain` 互換）を提供します。",
        "en": "Error propagation with 1-sigma standard uncertainties (`std.uncertain` compatibility).",
        "import": "import science.uncertainty",
    },
    "science.units": {
        "ja": "静的次元付き物理量 `Quantity` と実行時次元チェック付き `DynamicQuantity` の単位換算を提供します。",
        "en": "Unit conversion and dimensional analysis with static `Quantity` and runtime `DynamicQuantity`.",
        "import": "import science.units",
    },
    "science.vector": {
        "ja": "数値ベクトル演算（内積・ノルム・要素演算・不変更新）の互換ラッパーです。",
        "en": "Numeric vector operations (dot product, norm, elementwise math, immutable updates) compatibility wrappers.",
        "import": "import science.vector",
    },
}
