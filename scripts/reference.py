"""Regenerate beginner-friendly, bilingual (Japanese & English) API reference pages
from the installed Shiki CLI, scripts/reference_meta.py, and scripts/reference_ja.json.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

from reference_meta import MODULES, PACKAGES, TYPE_GUIDE

root = Path(__file__).resolve().parents[1]
ja_path = Path(__file__).resolve().parent / "reference_ja.json"
JA_TRANSLATIONS: dict[str, str] = json.loads(ja_path.read_text()) if ja_path.exists() else {}


def slugify_heading(text: str) -> str:
    """Match Starlight / github-slugger anchor generation."""
    s = text.strip().lower().replace("`", "")
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"\s+", "-", s)
    return s


def escape_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ").strip()


def split_top_level(text: str, sep: str = ",") -> list[str]:
    """Split text on `sep` only at bracket nesting depth 0."""
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    in_str = False
    escape = False
    for ch in text:
        if in_str:
            buf.append(ch)
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
            buf.append(ch)
        elif ch in "([{":
            depth += 1
            buf.append(ch)
        elif ch in ")]}":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif ch == sep and depth == 0:
            part = "".join(buf).strip()
            if part:
                parts.append(part)
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def split_comment(line: str) -> tuple[str, str, str]:
    """Like line.partition("//"), but not inside a string such as "http://..."."""
    found = re.match(r'((?:[^"/]|"(?:\\.|[^"\\])*"|/(?!/))*)//(.*)$', line)
    return (found[1], "//", found[2]) if found else (line, "", "")


def imports(package: str, item: str) -> dict[str, str]:
    """Map each name that the module of an item can put before a dot to its full path."""
    parts = item.split(".")[:-1]
    while not (path := root / package / "src" / ("/".join(parts) + ".shiki")).exists():
        parts.pop()
    names: dict[str, str] = {}
    for line in path.read_text().splitlines():
        found = re.match(r"(?:pub )?import ([\w.]+)(?: as (\w+))?\s*$", line)
        if found:
            full = found[1]
            if (root / package / "src" / (full.replace(".", "/") + ".shiki")).exists():
                full = package + "." + full
            names[found[2] or found[1].split(".")[-1]] = full
    return names


def translate_text(text: str, locale: str) -> str:
    """Return Japanese translation on Japanese pages and original English on English pages."""
    cleaned = text.strip()
    if not cleaned:
        return ""
    if locale == "en":
        return cleaned
    if cleaned in JA_TRANSLATIONS:
        return JA_TRANSLATIONS[cleaned]
    # Try normalized whitespace match if multiline wrapping differs slightly.
    compact = re.sub(r"\s+", " ", cleaned)
    if compact in JA_TRANSLATIONS:
        return JA_TRANSLATIONS[compact]
    return cleaned


def qualify_signature(package: str, item: dict, locale: str) -> str:
    names = imports(package, item["name"])
    lines: list[str] = []
    for line in item["signature"].split("\n"):
        code, mark, comment = split_comment(line)
        code = re.sub(r"(?<![\w.])(\w+)\.(?=\w)", lambda m: names.get(m[1], m[1]) + ".", code)
        if mark and locale == "":
            # Preserve /// vs // prefix and translate prose comments on Japanese pages.
            slash_prefix = "///" if comment.startswith("/") else "//"
            body = comment[1:].strip() if comment.startswith("/") else comment.strip()
            if body:
                translated = translate_text(body, locale)
                lines.append(f"{code}{slash_prefix} {translated}")
            else:
                lines.append(code + mark + comment)
        else:
            lines.append(code + mark + comment)
    return "\n".join(lines)


def describe_type(t: str, locale: str, depth: int = 0) -> str:
    """Produce a newcomer-friendly Japanese or English explanation of a Shiki type."""
    t = t.strip()
    is_ja = locale == ""
    primitives_ja = {
        "F64": "実数（倍精度浮動小数点）",
        "Int": "整数",
        "Bool": "真偽値（`true` / `false`）",
        "String": "文字列",
        "Char": "1 文字",
        "Unit": "値なし（`()`）",
        "Self": "この型自身の値",
    }
    primitives_en = {
        "F64": "64-bit float",
        "Int": "integer",
        "Bool": "boolean (`true` / `false`)",
        "String": "string",
        "Char": "single character",
        "Unit": "unit (`()`)",
        "Self": "value of this type",
    }
    if t in primitives_ja:
        return primitives_ja[t] if is_ja else primitives_en[t]

    if t.startswith("Array[") and t.endswith("]"):
        inner = t[6:-1].strip()
        if inner == "F64":
            return "数値の配列（例: `[1.0, 2.0]`）" if is_ja else "array of floats (e.g. `[1.0, 2.0]`)"
        if inner == "Int":
            return "整数の配列（例: `[0, 1, 2]`）" if is_ja else "array of integers (e.g. `[0, 1, 2]`)"
        if inner == "String":
            return "文字列の配列" if is_ja else "array of strings"
        if depth >= 2:
            return f"`{inner}` の配列" if is_ja else f"array of `{inner}`"
        return (
            f"{describe_type(inner, locale, depth + 1)}の配列"
            if is_ja
            else f"array of {describe_type(inner, locale, depth + 1)}"
        )

    if t.startswith("Option[") and t.endswith("]"):
        inner = t[7:-1].strip()
        inner_desc = describe_type(inner, locale, depth + 1) if depth < 2 else f"`{inner}`"
        return (
            f"省略可能（`Some(...)` または `None`、中身: {inner_desc}）"
            if is_ja
            else f"optional (`Some(...)` or `None`; inner: {inner_desc})"
        )

    if t.startswith("Result[") and t.endswith("]"):
        args = split_top_level(t[7:-1])
        ok_t = args[0] if args else "Unit"
        err_t = args[1] if len(args) > 1 else "String"
        ok_desc = describe_type(ok_t, locale, depth + 1) if depth < 2 else f"`{ok_t}`"
        if is_ja:
            if ok_t == "Unit":
                return f"成功時は `Ok(())`、失敗時は `Err({err_t})`（`?` でエラー伝播）"
            return f"成功時は {ok_desc}、失敗時は `Err({err_t})`（`?` で値を取り出し）"
        if ok_t == "Unit":
            return f"`Ok(())` on success or `Err({err_t})` on failure (propagate with `?`)"
        return f"`Ok` with {ok_desc}, or `Err({err_t})` on failure (unwrap with `?`)"

    if t.startswith("Complex[") and t.endswith("]"):
        return "複素数" if is_ja else "complex number"

    if t.startswith("fn("):
        return "関数（クロージャ）" if is_ja else "callback function / closure"

    if t.startswith("(") and t.endswith(")"):
        elems = split_top_level(t[1:-1])
        if len(elems) >= 2:
            return (
                f"{len(elems)} 要素のタプル"
                if is_ja
                else f"{len(elems)}-element tuple"
            )

    short = t.split(".")[-1]
    return f"`{short}` 型" if is_ja else f"`{short}` value"


PARAM_HINTS_JA: dict[str, str] = {
    "self": "メソッドの呼び出し対象（レシーバ）",
    "slot": "描画先のパネル領域（`plate.compose` / `plate.single` から渡されます）",
    "style": "寸法・フォント・配色・目盛り向きなどの図スタイル設定",
    "preset": "論文誌または発表向けプリセット（例: `JournalPreset.NatureSingle`）",
    "palette": "配色パレット（`None` ならプリセット既定色を使用）",
    "m": "データ座標から SVG 座標（pt）への変換マップ",
    "base": "基準となる主軸の座標変換マップ",
    "parent": "親プロットの座標変換マップ",
    "x": "X 座標（横軸）データ",
    "y": "Y 座標（縦軸）データ",
    "z": "Z 値（2D 場のスカラー値、行優先配列）",
    "u": "ベクトルの X 成分",
    "v": "ベクトルの Y 成分",
    "x_label": "X 軸タイトル文字列（空文字なら非表示）",
    "y_label": "Y 軸タイトル文字列（空文字なら非表示）",
    "xlabel": "X 軸タイトル文字列（空文字なら非表示）",
    "ylabel": "Y 軸タイトル文字列（空文字なら非表示）",
    "top_label": "上側換算軸のタイトル文字列",
    "label": "ラベル文字列",
    "labels": "各項目・群のラベル配列",
    "title": "図またはパネルのタイトル",
    "name": "パネルタイトルまたは系列名",
    "color": "描画色（`\"#0072B2\"` のような CSS カラー文字列）",
    "fill": "塗りつぶし色（`\"none\"` で塗りなし）",
    "stroke": "輪郭線の色（`\"none\"` で線なし）",
    "width": "幅または線幅（pt）",
    "height": "高さ（pt）",
    "stroke_width": "輪郭線の太さ（pt）",
    "dash": "破線パターン（実線は `\"\"`、破線は `\"3 2\"` など）",
    "opacity": "不透明度（`0.0`〜`1.0`）",
    "radius": "マーカー半径（pt）",
    "radii": "各点のマーカー半径配列（pt）",
    "every": "マーカー間引き間隔（`1` で全点、`5` で 5 点ごと）",
    "kind": "種別・形式の指定",
    "mode": "動作モードの指定",
    "scale": "表示倍率・スケール係数",
    "offset": "系列間の垂直オフセット量",
    "baseline": "基準線の値",
    "cap": "誤差棒の端キャップ半幅（pt、`0.0` でキャップなし）",
    "columns": "並べる列数",
    "col_width": "1 列あたりの幅（pt）",
    "col_ratios": "各列の相対幅比率の配列",
    "row_ratios": "各行の相対高さ比率の配列",
    "cells": "グリッド内に配置するセル定義の配列",
    "entries": "凡例項目の配列",
    "series": "描画または解析対象の系列配列",
    "curves": "描画対象の曲線配列",
    "panels": "並べるパネルの配列",
    "renderers": "各パネルを描画するコールバック関数の配列",
    "draw": "パネル内容を描画するコールバック関数",
    "map": "カラーマップの指定（例: `ColorMap.Viridis`）",
    "norm": "値のカラーマップ正規化方法（`Linear` / `Log` / `TwoSlope` / `Discrete`）",
    "levels": "抽出する等高線レベルの配列",
    "x_edges": "X 方向のセル境界座標（セル数 + 1 個）",
    "y_edges": "Y 方向のセル境界座標（セル数 + 1 個）",
    "x_ticks": "X 軸目盛り指定（`None` で自動配置）",
    "y_ticks": "Y 軸目盛り指定（`None` で自動配置）",
    "show_grid": "枠内に主グリッド線を描画するか",
    "mirror_top": "上辺に対辺ミラー目盛りを描くか",
    "mirror_right": "右辺に対辺ミラー目盛りを描くか",
    "stacked": "`true` で積み上げ、`false` でグループ並列表示",
    "boxed": "`true` でテキスト周囲に白背景の枠を描画",
    "framed_box": "`true` で凡例周囲に白背景の枠を描画",
    "connect": "`true` で拡大領域とインセット枠を破線で接続",
    "categories": "カテゴリ名の配列",
    "groups": "各群のデータ配列の配列",
    "values": "数値データの配列",
    "svg": "変換対象の SVG 文字列",
    "dpi": "ラスタ出力の解像度（dpi、既定 600）",
    "regular": "通常体 TrueType フォント（`.ttf`）のバイト列",
    "bold": "太字 TrueType フォント（`.ttf`）のバイト列",
    "r_max": "極座標の外周最大半径（正の値）",
    "theta_rad": "方位角配列（ラジアン）",
    "db": "読み込み済みの熱力学データベース（`Database`）",
    "phases": "対象とする相名の配列（空配列 `[]` で全相を対象）",
    "components": "対象成分（元素）名の指定",
    "composition": "成分名とモル分率の組の配列",
    "temperature": "温度（K）",
    "temperatures": "温度の配列（K）",
    "pressure": "圧力",
    "steps": "分割数または反復ステップ数",
    "seed": "再現可能な乱数シード（整数）",
    "grid": "2 次元計算格子（`Grid`）",
    "state": "現在のシミュレーション状態",
    "duration": "進めるシミュレーション時間",
    "dt": "時間刻み幅",
    "system": "対象の原子系（`AtomicSystem`）",
    "model": "エネルギー・力を計算するモデル（計算器）",
    "options": "アルゴリズムの収束条件・動作オプション",
    "f": "対象とする数式関数（クロージャ）",
    "peak": "回折ピーク情報",
    "peaks": "回折ピークの配列",
    "wavelength": "波長",
    "index": "0 始まりの番号（インデックス）",
    "gap_mm": "パネル間の余白（mm）",
    "gap_pt": "破断軸の隙間幅（pt）",
    "x_low": "X 軸の開始値（反転軸では `x_low > x_high` も可）",
    "x_high": "X 軸の終了値",
    "y_low": "Y 軸の開始値（反転軸では `y_low > y_high` も可）",
    "y_high": "Y 軸の終了値",
    "x_scale": "X 軸のスケール（`Linear` / `Log10` / `SymLog`）",
    "y_scale": "Y 軸のスケール（`Linear` / `Log10` / `SymLog`）",
    "left": "プロット枠の左端 X 座標（pt）",
    "top": "プロット枠の上端 Y 座標（pt）",
    "right": "プロット枠の右端 X 座標（pt）",
    "bottom": "プロット枠の下端 Y 座標（pt）",
    "col": "0 始まりの列位置",
    "row": "0 始まりの行位置",
    "col_span": "占有する列数（1 以上）",
    "row_span": "占有する行数（1 以上）",
    "render": "パネル内容を描画するコールバック関数",
    "x0": "開始点の X 座標",
    "y0": "開始点の Y 座標",
    "x1": "終了点の X 座標",
    "y1": "終了点の Y 座標",
    "r": "対象矩形または半径・動径座標",
    "text": "対象テキスト文字列",
    "size_pt": "フォントサイズ（pt）",
    "json": "JSON 形式の文字列",
}

PARAM_HINTS_EN: dict[str, str] = {
    "self": "Method receiver (instance of this type)",
    "slot": "Target panel box supplied by `plate.compose` / `plate.single`",
    "style": "Figure styling (dimensions, fonts, palette, tick style)",
    "preset": "Journal or presentation preset (e.g. `JournalPreset.NatureSingle`)",
    "palette": "Optional color palette (`None` uses the preset default)",
    "m": "Coordinate transform mapping data values to SVG points",
    "base": "Primary axis `ScaleMap`",
    "parent": "Parent plot `ScaleMap`",
    "x": "X-axis coordinates",
    "y": "Y-axis coordinates",
    "z": "2D scalar field values (row-major array)",
    "u": "Vector X components",
    "v": "Vector Y components",
    "x_label": "X-axis title (empty string hides the title)",
    "y_label": "Y-axis title (empty string hides the title)",
    "xlabel": "X-axis title (empty string hides the title)",
    "ylabel": "Y-axis title (empty string hides the title)",
    "top_label": "Converted top-axis title",
    "label": "Label text",
    "labels": "Group or item label strings",
    "title": "Figure or panel title",
    "name": "Panel title or series name",
    "color": "CSS color string (e.g. `\"#0072B2\"`)",
    "fill": "Fill color (`\"none\"` for unfilled)",
    "stroke": "Stroke color (`\"none\"` for no stroke)",
    "width": "Width or stroke width in pt",
    "height": "Height in pt",
    "stroke_width": "Outline stroke width in pt",
    "dash": "SVG dash pattern (`\"\"` for solid, e.g. `\"3 2\"` for dashed)",
    "opacity": "Opacity in `[0.0, 1.0]`",
    "radius": "Marker radius in pt",
    "radii": "Per-point marker radii in pt",
    "every": "Marker stride (`1` draws every point, `5` draws every 5th)",
    "kind": "Variant / format selector",
    "mode": "Mode selector",
    "scale": "Scale factor",
    "offset": "Vertical spacing between stacked curves",
    "baseline": "Reference baseline value",
    "cap": "Error-bar end-cap half-width in pt (`0.0` for no caps)",
    "columns": "Number of columns",
    "col_width": "Column width in pt",
    "col_ratios": "Relative width weights per column",
    "row_ratios": "Relative height weights per row",
    "cells": "Grid cell specifications",
    "entries": "Legend entries",
    "series": "Input data series",
    "curves": "Curves to draw",
    "panels": "Panels to lay out",
    "renderers": "Panel renderer callbacks",
    "draw": "Panel renderer callback",
    "map": "Colormap selection (e.g. `ColorMap.Viridis`)",
    "norm": "Scalar-to-color normalization (`Linear` / `Log` / `TwoSlope` / `Discrete`)",
    "levels": "Iso-contour levels to extract",
    "x_edges": "Cell boundary coordinates along X (`nx + 1` values)",
    "y_edges": "Cell boundary coordinates along Y (`ny + 1` values)",
    "x_ticks": "Custom X ticks (`None` for automatic ticks)",
    "y_ticks": "Custom Y ticks (`None` for automatic ticks)",
    "show_grid": "Whether to draw interior major grid lines",
    "mirror_top": "Whether to draw mirrored ticks on the top spine",
    "mirror_right": "Whether to draw mirrored ticks on the right spine",
    "stacked": "`true` for stacked bars, `false` for grouped bars",
    "boxed": "`true` to draw a white bordered box behind the text",
    "framed_box": "`true` to draw a bordered box behind the legend",
    "connect": "`true` to connect the zoomed region to the inset with dashed lines",
    "categories": "Category labels",
    "groups": "Sample arrays for each group",
    "values": "Numeric data array",
    "svg": "Input SVG string",
    "dpi": "Raster output resolution in dpi (default 600)",
    "regular": "Regular TrueType font (`.ttf`) bytes",
    "bold": "Bold TrueType font (`.ttf`) bytes",
    "r_max": "Outer radial limit (positive)",
    "theta_rad": "Angular coordinates in radians",
    "db": "Parsed thermodynamic `Database`",
    "phases": "Phase names to include (empty array `[]` uses all phases)",
    "components": "Component (element) names",
    "composition": "Pairs of component name and mole fraction",
    "temperature": "Temperature (K)",
    "temperatures": "Temperatures (K)",
    "pressure": "Pressure",
    "steps": "Number of subdivisions or iterations",
    "seed": "Deterministic RNG seed",
    "grid": "2D periodic simulation `Grid`",
    "state": "Current simulation state",
    "duration": "Simulation duration to advance",
    "dt": "Time step size",
    "system": "Target `AtomicSystem`",
    "model": "Energy/force calculator model",
    "options": "Solver convergence and configuration options",
    "f": "Target function / closure",
    "peak": "Diffraction peak specification",
    "peaks": "List of diffraction peaks",
    "wavelength": "Wavelength",
    "index": "Zero-based index",
    "gap_mm": "Gap between panels in mm",
    "gap_pt": "Gap width in pt",
    "x_low": "X-axis start bound (`x_low > x_high` reverses the axis)",
    "x_high": "X-axis end bound",
    "y_low": "Y-axis start bound (`y_low > y_high` reverses the axis)",
    "y_high": "Y-axis end bound",
    "x_scale": "X-axis scale (`Linear` / `Log10` / `SymLog`)",
    "y_scale": "Y-axis scale (`Linear` / `Log10` / `SymLog`)",
    "left": "Left edge of the plot frame in pt",
    "top": "Top edge of the plot frame in pt",
    "right": "Right edge of the plot frame in pt",
    "bottom": "Bottom edge of the plot frame in pt",
    "col": "Zero-based column index",
    "row": "Zero-based row index",
    "col_span": "Number of columns spanned (>= 1)",
    "row_span": "Number of rows spanned (>= 1)",
    "render": "Panel renderer callback",
    "x0": "Start X coordinate",
    "y0": "Start Y coordinate",
    "x1": "End X coordinate",
    "y1": "End Y coordinate",
    "r": "Clipping rectangle or radial coordinate",
    "text": "Input text string",
    "size_pt": "Font size in pt",
    "json": "JSON string",
}


def describe_param(name: str, type_str: str, locale: str) -> str:
    hints = PARAM_HINTS_JA if locale == "" else PARAM_HINTS_EN
    if name in hints:
        return hints[name]
    return describe_type(type_str, locale)


def parse_fn_signature(sig: str) -> tuple[list[tuple[str, str]], str, str] | None:
    """Parse `pub [async] fn name(p1: T1, ...) -> Ret [effects { ... }]`."""
    flat = " ".join(line.strip() for line in sig.splitlines())
    m = re.match(r"pub\s+(?:async\s+)?fn\s+\w+\s*(?:\[[^\]]*\])?\s*\(", flat)
    if not m:
        return None
    start = m.end()
    depth = 1
    i = start
    while i < len(flat) and depth > 0:
        if flat[i] == "(":
            depth += 1
        elif flat[i] == ")":
            depth -= 1
        i += 1
    params_raw = flat[start : i - 1].strip()
    rest = flat[i:].strip()
    effects = ""
    eff_m = re.search(r"\beffects\s*\{([^}]*)\}", rest)
    if eff_m:
        effects = eff_m.group(1).strip()
        rest = rest[: eff_m.start()].strip()
    ret = "Unit"
    if rest.startswith("->"):
        ret = rest[2:].strip()
    params: list[tuple[str, str]] = []
    if params_raw:
        for p in split_top_level(params_raw):
            if ":" in p:
                pname, ptype = p.split(":", 1)
                params.append((pname.strip(), ptype.strip()))
    return params, ret, effects


def parse_struct_fields(sig: str) -> tuple[bool, list[tuple[str, str, str]]]:
    """Return (is_private, [(field_name, field_type, comment)])."""
    if "/* private fields */" in sig:
        return True, []
    brace_start = sig.find("{")
    brace_end = sig.rfind("}")
    if brace_start < 0 or brace_end <= brace_start:
        return False, []
    inner = sig[brace_start + 1 : brace_end]
    fields: list[tuple[str, str, str]] = []
    pending_comment: list[str] = []
    for raw_line in inner.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("//"):
            c = line.lstrip("/").strip()
            if c:
                pending_comment.append(c)
            continue
        code, _, inline_c = split_comment(line)
        comment = " ".join(pending_comment)
        if inline_c.strip():
            ic = inline_c.lstrip("/").strip()
            comment = (comment + " " + ic).strip() if comment else ic
        pending_comment = []
        for piece in split_top_level(code):
            pm = re.match(r"(?:pub\s+)?(\w+)\s*:\s*(.+)$", piece.strip())
            if pm:
                fields.append((pm.group(1), pm.group(2).strip(), comment))
                comment = ""
    return False, fields


def parse_enum_variants(sig: str) -> list[tuple[str, str, str]]:
    """Return [(variant_name, payload, comment)]."""
    brace_start = sig.find("{")
    brace_end = sig.rfind("}")
    if brace_start < 0 or brace_end <= brace_start:
        return []
    inner = sig[brace_start + 1 : brace_end]
    variants: list[tuple[str, str, str]] = []
    pending_comment: list[str] = []
    for raw_line in inner.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("//"):
            c = line.lstrip("/").strip()
            if c:
                pending_comment.append(c)
            continue
        code, _, inline_c = split_comment(line)
        comment = " ".join(pending_comment)
        if inline_c.strip():
            ic = inline_c.lstrip("/").strip()
            comment = (comment + " " + ic).strip() if comment else ic
        pending_comment = []
        for piece in split_top_level(code):
            piece = piece.strip()
            if not piece:
                continue
            vm = re.match(r"(\w+)\s*(?:\((.+)\))?$", piece)
            if vm:
                variants.append((vm.group(1), (vm.group(2) or "").strip(), comment))
                comment = ""
    return variants


def fallback_doc(item: dict, kind: str, locale: str) -> str:
    """Short localized fallback when an item has no explicit docstring."""
    name = item["name"].split(".")[-1]
    is_ja = locale == ""
    if kind == "const":
        return f"定数 `{name}`。" if is_ja else f"Constant `{name}`."
    if kind == "struct":
        return f"構造体 `{name}`。" if is_ja else f"Struct `{name}`."
    if kind == "enum":
        return f"列挙型 `{name}`。" if is_ja else f"Enum `{name}`."
    return ""


def is_file_module(package: str, module: str) -> bool:
    if module == "lib":
        return True
    return (root / package / "src" / (module.replace(".", "/") + ".shiki")).exists()


def render_item(package: str, module: str, namespace: str, item: dict, kind: str, locale: str, is_type_ns: bool) -> list[str]:
    is_ja = locale == ""
    name = item["name"].split(".")[-1]
    sig = qualify_signature(package, item, locale)
    out = [f"### `{name}`", ""]

    doc = translate_text(item.get("documentation") or "", locale)
    if not doc:
        doc = fallback_doc(item, kind, locale)
    if doc:
        out.extend([doc, ""])

    out.extend(["```shiki", sig, "```", ""])

    if kind == "fn":
        parsed = parse_fn_signature(sig)
        if parsed:
            params, ret, effects = parsed
            has_self = bool(params and params[0][0] == "self")
            if has_self:
                call_args = ", ".join(p[0] for p in params[1:])
                call_hint = f"`value.{name}({call_args})`"
                role = "メソッド" if is_ja else "method"
            elif is_type_ns:
                type_short = namespace.split(".")[-1]
                call_args = ", ".join(p[0] for p in params)
                call_hint = f"`{type_short}.{name}({call_args})`"
                role = "関連関数" if is_ja else "associated function"
            else:
                mod_short = namespace.split(".")[-1]
                call_args = ", ".join(p[0] for p in params)
                call_hint = f"`{mod_short}.{name}({call_args})`"
                role = "関数" if is_ja else "function"

            if is_ja:
                eff_note = f" · 必要なエフェクト: `effects {{ {effects} }}`" if effects else ""
                out.append(f"- **呼び出し方（{role}）:** {call_hint}{eff_note}")
            else:
                eff_note = f" · Required effects: `effects {{ {effects} }}`" if effects else ""
                out.append(f"- **Call ({role}):** {call_hint}{eff_note}")

            ret_desc = describe_type(ret, locale)
            if is_ja:
                out.append(f"- **戻り値:** `{ret}` — {ret_desc}")
            else:
                out.append(f"- **Returns:** `{ret}` — {ret_desc}")
            out.append("")

            visible_params = params[1:] if has_self else params
            if visible_params:
                if is_ja:
                    out.extend(["| 引数 | 型 | 説明 |", "| --- | --- | --- |"])
                else:
                    out.extend(["| Parameter | Type | Description |", "| --- | --- | --- |"])
                for pname, ptype in visible_params:
                    pdesc = describe_param(pname, ptype, locale)
                    out.append(f"| `{pname}` | `{escape_cell(ptype)}` | {escape_cell(pdesc)} |")
                out.append("")

    elif kind == "struct":
        is_priv, fields = parse_struct_fields(sig)
        if is_priv:
            if is_ja:
                out.extend(["- **フィールド:** 非公開（関連関数・コンストラクタから生成し、下のメソッドから操作します）", ""])
            else:
                out.extend(["- **Fields:** Private (construct via associated functions and operate via the methods below).", ""])
        elif fields:
            if is_ja:
                out.extend(["| フィールド | 型 | 説明 |", "| --- | --- | --- |"])
            else:
                out.extend(["| Field | Type | Description |", "| --- | --- | --- |"])
            for fname, ftype, fcomment in fields:
                fdesc = translate_text(fcomment, locale) if fcomment else describe_param(fname, ftype, locale)
                out.append(f"| `{fname}` | `{escape_cell(ftype)}` | {escape_cell(fdesc)} |")
            out.append("")

    elif kind == "enum":
        variants = parse_enum_variants(sig)
        if variants:
            if is_ja:
                out.extend(["| バリアント | 保持する値 | 説明 |", "| --- | --- | --- |"])
            else:
                out.extend(["| Variant | Payload | Description |", "| --- | --- | --- |"])
            for vname, vpay, vcomment in variants:
                pay_cell = f"`({escape_cell(vpay)})`" if vpay else ("なし" if is_ja else "none")
                vdesc = translate_text(vcomment, locale) if vcomment else (
                    f"`{name}.{vname}`" if not vpay else f"`{name}.{vname}(...)`（{describe_type('(' + vpay + ')' if ',' in vpay else vpay, locale)}）"
                    if is_ja
                    else f"`{name}.{vname}`" if not vpay else f"`{name}.{vname}(...)` ({describe_type('(' + vpay + ')' if ',' in vpay else vpay, locale)})"
                )
                out.append(f"| `{vname}` | {pay_cell} | {escape_cell(vdesc)} |")
            out.append("")

    elif kind == "const":
        cm = re.match(r"pub\s+const\s+\w+\s*:\s*([^=]+?)\s*=\s*(.+)$", sig.strip())
        if cm:
            ctype, cval = cm.group(1).strip(), cm.group(2).strip()
            if is_ja:
                out.extend([f"- **型:** `{ctype}`（{describe_type(ctype, locale)}） · **値:** `{cval}`", ""])
            else:
                out.extend([f"- **Type:** `{ctype}` ({describe_type(ctype, locale)}) · **Value:** `{cval}`", ""])

    return out


def item_kind(item: dict, bucket: str) -> str:
    if bucket == "constants":
        return "const"
    if bucket == "functions":
        return "fn"
    sig = item["signature"].lstrip()
    if sig.startswith("pub enum "):
        return "enum"
    return "struct"


def owning_file_module(package: str, module: str) -> str:
    """Return the file module that owns `module` (handling nested Type namespaces)."""
    if module == "lib":
        return "lib"
    parts = module.split(".")
    while parts:
        cand = ".".join(parts)
        if is_file_module(package, cand):
            return cand
        parts.pop()
    return "lib"


def rel_url(cur_mod: str, dst_mod: str) -> str:
    """Return a URL-relative link from `cur_mod` page to `dst_mod` page (trailingSlash: always)."""
    cur = [] if cur_mod == "lib" else cur_mod.split(".")
    dst = [] if dst_mod == "lib" else dst_mod.split(".")
    k = 0
    while k < len(cur) and k < len(dst) and cur[k] == dst[k]:
        k += 1
    ups = len(cur) - k
    downs = dst[k:]
    if ups == 0 and not downs:
        return "./"
    if ups == 0:
        return "./" + "/".join(downs) + "/"
    return "../" * ups + ("/".join(downs) + "/" if downs else "")


def yaml_str(text: str) -> str:
    """Serialize a plain string safely as a single-line YAML double-quoted scalar."""
    return json.dumps(re.sub(r"\s+", " ", text).strip(), ensure_ascii=False)


def generate_package(package: str) -> None:
    api = json.loads(subprocess.check_output(
        ["shiki", "doc", package, "--format", "json"], cwd=root
    ))
    groups: dict[str, list[tuple[str, dict]]] = {}
    for bucket in ("constants", "types", "functions"):
        for item in api[bucket]:
            # Shiki 0.14.3 separates the local name and its module-qualified name.
            item["name"] = item.get("qualifiedName", item["name"])
            module, _ = item["name"].rsplit(".", 1)
            groups.setdefault(module, []).append((item_kind(item, bucket), item))

    reexport_by_mod: dict[str, dict[str, list[str]]] = {}
    for entry in api["reexports"]:
        module, name = entry.get("qualifiedName", entry["name"]).rsplit(".", 1)
        groups.setdefault(module, [])
        reexport_by_mod.setdefault(module, {}).setdefault(entry["from"], []).append(name)

    # Collect all file modules and map associated type namespaces to their owning file module.
    file_module_set: set[str] = {"lib"}
    type_ns_by_file: dict[str, list[str]] = {}
    for mod in sorted(groups):
        if is_file_module(package, mod):
            file_module_set.add(mod)
        else:
            owner = owning_file_module(package, mod)
            file_module_set.add(owner)
            type_ns_by_file.setdefault(owner, []).append(mod)

    # Ensure every ancestor prefix of a file module is present in the tree.
    for mod in list(file_module_set):
        if mod == "lib":
            continue
        parts = mod.split(".")
        for i in range(1, len(parts)):
            file_module_set.add(".".join(parts[:i]))

    file_modules = sorted(file_module_set)

    # Direct children of each module in the hierarchy.
    children_of: dict[str, list[str]] = {m: [] for m in file_modules}
    for mod in file_modules:
        if mod == "lib":
            continue
        parent = mod.rsplit(".", 1)[0] if "." in mod else "lib"
        children_of[parent].append(mod)
    for m in children_of:
        children_of[m].sort()

    def count_descendants(m: str) -> int:
        return sum(1 + count_descendants(c) for c in children_of[m])

    pkg_meta = PACKAGES[package]

    for locale, lang in [("", "ja"), ("en", "en")]:
        is_ja = lang == "ja"
        meta = pkg_meta[lang]
        ref_root = root / "docs/src/content/docs" / locale / "reference"
        ref_root.mkdir(parents=True, exist_ok=True)

        # Remove legacy single-file reference and any stale pages under reference/<package>/.
        legacy_file = ref_root / f"{package}.md"
        if legacy_file.exists():
            legacy_file.unlink()
        pkg_dir = ref_root / package
        if pkg_dir.exists():
            shutil.rmtree(pkg_dir)
        pkg_dir.mkdir(parents=True, exist_ok=True)

        for module in file_modules:
            is_root = module == "lib"
            namespace = package if is_root else f"{package}.{module}"
            children = children_of[module]
            has_children = bool(children)
            mod_info = MODULES.get(namespace, {})

            if is_root:
                out_file = pkg_dir / "index.md"
                sidebar_label = "概要" if is_ja else "Overview"
                sidebar_order = 0
                page_desc = f"{package} · {meta['summary']}"
            elif has_children:
                out_file = pkg_dir / Path(*module.split(".")) / "index.md"
                sidebar_label = "概要" if is_ja else "Overview"
                sidebar_order = 0
                page_desc = f"{namespace} · {mod_info.get(lang, '')}".rstrip(" ·")
            else:
                parts = module.split(".")
                out_file = pkg_dir / Path(*parts[:-1]) / f"{parts[-1]}.md"
                sidebar_label = parts[-1]
                sidebar_order = None
                page_desc = f"{namespace} · {mod_info.get(lang, '')}".rstrip(" ·")

            out_file.parent.mkdir(parents=True, exist_ok=True)

            out: list[str] = [
                "---",
                f"title: {yaml_str(namespace)}",
                f"description: {yaml_str(page_desc)}",
                "sidebar:",
                f"  label: {yaml_str(sidebar_label)}",
            ]
            if sidebar_order is not None:
                out.append(f"  order: {sidebar_order}")
            out.extend([
                "---",
                "",
                f"<!-- Generated by scripts/reference.py from shiki doc {package} -->",
                "",
            ])

            if is_root:
                if "deprecated" in meta:
                    out.extend([meta["deprecated"], ""])
                out.extend([meta["summary"], ""])
                if is_ja:
                    out.extend([
                        f"- **関連ガイド:** {meta['guide']}",
                        f"- **パッケージ追加:** `{meta['install']}`",
                        "",
                        "## はじめに（クイックスタート）",
                        "",
                        meta["quickstart_note"],
                        "",
                        "```shiki",
                        pkg_meta["quickstart"],
                        "```",
                        "",
                        TYPE_GUIDE["ja"].strip(),
                        "",
                    ])
                else:
                    out.extend([
                        f"- **Related guide:** {meta['guide']}",
                        f"- **Install:** `{meta['install']}`",
                        "",
                        "## Quickstart",
                        "",
                        meta["quickstart_note"],
                        "",
                        "```shiki",
                        pkg_meta["quickstart"],
                        "```",
                        "",
                        TYPE_GUIDE["en"].strip(),
                        "",
                    ])
            else:
                # Clickable breadcrumb along the module hierarchy.
                segs = module.split(".")
                crumbs: list[str] = [f"[`{package}`]({rel_url(module, 'lib')})"]
                for i in range(len(segs) - 1):
                    anc = ".".join(segs[: i + 1])
                    crumbs.append(f"[`{segs[i]}`]({rel_url(module, anc)})")
                crumbs.append(f"`{segs[-1]}`")
                crumb_label = "モジュール階層" if is_ja else "Module path"
                out.extend([f"**{crumb_label}:** " + " / ".join(crumbs), ""])

                if mod_info.get(lang):
                    out.extend([mod_info[lang], ""])
                imp = mod_info.get("import", f"import {namespace}")
                if is_ja:
                    out.extend([f"- **読み込み方:** `{imp}`", ""])
                else:
                    out.extend([f"- **Import:** `{imp}`", ""])
                if mod_info.get("example"):
                    ex_title = "使用例" if is_ja else "Example"
                    out.extend([f"**{ex_title}:**", "", "```shiki", mod_info["example"], "```", ""])

            # Direct submodules table (hierarchical, never flattened).
            if has_children:
                if is_root:
                    heading = "## モジュール一覧" if is_ja else "## Modules"
                else:
                    heading = "## サブモジュール" if is_ja else "## Submodules"
                if is_ja:
                    out.extend([heading, "", "| モジュール | 役割・概要 |", "| --- | --- |"])
                else:
                    out.extend([heading, "", "| Module | Summary |", "| --- | --- |"])
                for child in children:
                    child_ns = f"{package}.{child}"
                    child_short = child.split(".")[-1]
                    child_desc = MODULES.get(child_ns, {}).get(lang, "")
                    sub_n = count_descendants(child)
                    if sub_n > 0:
                        unit = "submodule" if sub_n == 1 else "submodules"
                        badge = f"（サブモジュール {sub_n} 件）" if is_ja else f" ({sub_n} {unit})"
                        child_desc = (child_desc + badge) if child_desc else badge.strip()
                    out.append(f"| [`{child_short}`]({rel_url(module, child)}) | {escape_cell(child_desc)} |")
                out.append("")

            # Re-exported symbols belonging to this module.
            if module in reexport_by_mod:
                if is_ja:
                    out.extend([
                        "## 再公開シンボル",
                        "",
                        "以下のシンボルは元のモジュールを直接 import せず、このモジュールからそのまま利用できます。",
                        "",
                    ])
                else:
                    out.extend([
                        "## Re-exported symbols",
                        "",
                        "These symbols can be imported directly from this module without importing their defining module.",
                        "",
                    ])
                for origin, names in sorted(reexport_by_mod[module].items()):
                    origin_mod = origin.removeprefix(package + ".") if origin.startswith(package + ".") else origin
                    if origin_mod in file_module_set:
                        origin_ns = package if origin_mod == "lib" else f"{package}.{origin_mod}"
                        origin_ref = f"[`{origin_ns}`]({rel_url(module, origin_mod)})"
                    else:
                        origin_ref = f"`{origin}`"
                    out.append(f"- {origin_ref} · " + ", ".join(f"`{n}`" for n in names))
                out.append("")

            # Direct declarations in this module.
            direct_items = groups.get(module, [])
            if direct_items:
                out.extend(["## 公開 API" if is_ja else "## Public API", ""])
                for kind, item in direct_items:
                    out.extend(render_item(package, module, namespace, item, kind, locale, False))

            # Associated functions & methods on types declared in this module.
            for type_mod in sorted(type_ns_by_file.get(module, [])):
                type_ns = f"{package}.{type_mod}"
                type_short = type_mod.split(".")[-1]
                out.extend([f"## `{type_short}`", ""])
                if is_ja:
                    out.extend([f"`{type_short}` 型の関連関数（`{type_short}.関数名(...)`）およびメソッド（`値.メソッド名(...)`）です。", ""])
                else:
                    out.extend([f"Associated functions (`{type_short}.fn_name(...)`) and methods (`value.method(...)`) on `{type_short}`.", ""])
                for kind, item in groups[type_mod]:
                    out.extend(render_item(package, type_mod, type_ns, item, kind, locale, True))

            out_file.write_text("\n".join(out).rstrip() + "\n")


def main() -> None:
    for package in ("plot", "tune", "parse", "observe", "observe_michi", "state", "flow", "lab", "book"):
        generate_package(package)


if __name__ == "__main__":
    main()
