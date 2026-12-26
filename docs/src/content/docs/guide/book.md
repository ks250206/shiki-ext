---
title: HTML ドキュメント生成（book）
description: Node.js 不要・純 Shiki 製の Starlight / Fumadocs 級静的ドキュメントサイト生成パッケージです。
---

`book` は、Starlight からの移行も視野に入れた純 Shiki・ゼロ Node.js の静的ドキュメントサイト生成パッケージです。スプラッシュヒーローランディング・3 カラム レスポンシブ UI（ライト／ダーク切替＆印刷用 CSS）・Starlight 互換 Frontmatter・安全 HTML パススルー・Expressive Code 級シンタックスハイライト・任意深度＆ハイブリッドサイドバー・見出し `#anchor` 深層リンク対応のロケール別全文検索・静的リンク切れ検査・`book.toml` 設定・`public/` アセットの差分出力・`std.web` ローカルプレビューサーバーを一貫して提供します。

```sh
shiki add book --path ../shiki-ext/book
```

## 1. Starlight 互換の多言語サイトをビルドする

`SiteConfig` で多言語ロケール（`ja` / `en`）やハイブリッド `SidebarSpec`（明示ページ＋翻訳グループ＋`Autogenerate`）を設定し、`SiteBuilder` に `template: splash` ヒーローページや通常ドキュメントを追加して `.build()` を呼び出すだけで、HTML・CSS・JS・ロケール別 `search-index-<locale>.json`・`sitemap.xml`・`robots.txt`・`404.html` が一括生成されます。`.strict()` を付けると内部リンクや `#anchor` 切れをビルド時にエラー検出できます。

```shiki
import book

fn main() -> Result[Unit, String] effects { Console } {
  let sidebar = [
    book.SidebarSpec.Group("ガイド", [("en", "Guide")], false, [
      book.SidebarSpec.Page("guide/start"),
    ]),
  ]
  let cfg = book.SiteConfig.new("Shiki Docs")
    .with_site_url("https://example.github.io")
    .with_base_path("/my-docs")
    .with_locales([
      book.LocaleConfig.root("ja", "日本語", "ja"),
      book.LocaleConfig.prefixed("en", "English", "en"),
    ])
    .with_sidebar_specs(sidebar)
    .strict()

  let hero_ja = "---\ntitle: ホーム\ntemplate: splash\nhero:\n  title: 'Shiki <span>ドキュメント</span>'\n  tagline: Node.js 不要の高速静的サイト生成\n  actions:\n    - text: はじめる\n      link: /guide/start/\n      variant: primary\n      icon: right-arrow\n---\n\n[ガイドへ](/guide/start#導入)\n"
  let bundle = book.SiteBuilder.new(cfg)
    .add_locale_page("ja", "index.md", hero_ja)
    .add_locale_page("ja", "guide/start.md", "---\ntitle: スタートガイド\nsidebar:\n  label: はじめに\n  order: 1\n---\n\n## 導入\n\n:::tip[ヒント]\nNode.js なしで高速ビルドできます。\n:::\n")
    .add_locale_page("en", "index.md", "---\ntitle: Home\ntemplate: splash\n---\n\nGo to [Start](/en/guide/start#setup).\n")
    .add_locale_page("en", "guide/start.md", "---\ntitle: Getting Started\n---\n\n## Setup\n\nZero-Node docs in pure Shiki.\n")
    .build()?

  let hits = bundle.search_index.query("導入", "ja", 5)
  println("routes=" + bundle.routes.len().to_string() + " files=" + bundle.files.len().to_string() + " has_ja_idx=" + bundle.files.get("search-index-ja.json").is_some().to_string() + " hits=" + hits.len().to_string())
  Ok(())
}
```

```text title="実行結果"
routes=4 files=12 has_ja_idx=true hits=2
```

## 2. `book.toml` で宣言的に設定する

コードを書かずに `book.toml` でサイト設定・テーマ・多言語ロケール・サイドバー（翻訳と `autogenerate` を含む）を宣言し、`book.parse_book_toml` または `book.load_book_toml("book.toml")` で `SiteConfig` を読み込めます。

```shiki
import book

fn main() -> Result[Unit, String] effects { Console } {
  let toml = "[site]\ntitle = \"Shiki Ext\"\nbase_path = \"/shiki-ext\"\n\n[theme]\naccent = \"#0ea5e9\"\nfavicon = \"/favicon.svg\"\n\n[[locales]]\ncode = \"ja\"\nlabel = \"日本語\"\nlang = \"ja\"\ndefault = true\n\n[[locales]]\ncode = \"en\"\nlabel = \"English\"\nlang = \"en\"\n\n[[sidebar]]\nlabel = \"API リファレンス\"\ntranslations.en = \"API Reference\"\ncollapsed = true\nautogenerate = \"reference\"\n"
  let cfg = book.parse_book_toml(toml)?
  println("title=" + cfg.title + " locales=" + cfg.locales.len().to_string() + " specs=" + cfg.sidebar_specs.unwrap().len().to_string())
  Ok(())
}
```

```text title="実行結果"
title=Shiki Ext locales=2 specs=1
```

## 3. Starlight 互換 Markdown・コンポーネント・ハイライト

`book.render_markdown` は以下の記法をすべてゼロ依存で変換します。

- **Starlight YAML Frontmatter**: `title`, `description`, `template: splash`, `hero:`（`title`, `tagline`, `image`, `actions`）, 入れ子 `sidebar:`（`label`, `order`, `badge`, `hidden`）, `last_updated`, `og_image`, `draft`, `tags`
- **Expressive Code 級コードブロック**: Shiki（定理証明・契約キーワード完全対応）・Rust・TS/JS・Python・JSON・TOML/YAML・Bash・SQL・HTML/CSS・`diff`、複数行コメント、ファイル名 `title="main.shiki"`、行マーカー `{2,4-5}` / `ins={3}` / `del={6}`、コピーボタン、`mermaid` 図ブロック
- **コンポーネント**: コールアウト（`:::tip[タイトル]` / `> [!WARNING]`）、対話タブ（`:::tabs`）、リンクカード（`:::cards`）、手順リスト（`:::steps`）、ファイルツリー（`:::filetree`）
- **GFM・数式・安全 HTML**: 列揃えテーブル、多段ネストリスト、脚注（`[^id]`）、参照リンク、自動リンク、複数バッククォートコード、`$...$` / `$$...$$`、および XSS サニタイズ付きの安全な生 HTML（`<details>`, `<summary>`, `<figure>`, `<figcaption>`, `<img>`, `<sub>`, `<sup>`, `<svg>`）

## 4. `public/` 静的アセット付き差分ビルドとローカルプレビュー

実ファイルシステム上の Markdown と `public/`（SVG・画像・favicon 等）を一括ビルドするには `book.build_dir_with_public(cfg, "docs/src/content/docs", "docs/public", "dist")` を使います（変更のないファイルは上書きをスキップする差分出力です）。また、`book.resolve_request` / `book.serve_bundle` でテキスト・バイナリ両対応の `std.web` ローカルプレビューサーバーを起動できます。

```shiki
import std.http
import book

fn main() -> Result[Unit, String] effects { Console } {
  let cfg = book.SiteConfig.new("Preview Demo")
  let bundle = book.SiteBuilder.new(cfg)
    .add_page("index.md", "---\ntitle: Top\n---\n\nHello from **book**!\n")
    .add_asset_text("favicon.svg", "<svg xmlns=\"http://www.w3.org/2000/svg\"></svg>")
    .build()?
  let r_home = book.resolve_request(bundle, "", http.get("/"))?
  let r_svg = book.resolve_request(bundle, "", http.get("/favicon.svg"))?
  println("home=" + r_home.status.to_string() + " svg=" + r_svg.status.to_string())
  Ok(())
}
```

```text title="実行結果"
home=200 svg=200
```

詳細は [book API リファレンス](../../reference/book/) を参照してください。
