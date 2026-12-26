---
title: HTML documentation generator (book)
description: Zero-Node, pure-Shiki Starlight/Fumadocs-class static HTML documentation generator.
---

`book` is a zero-Node, pure-Shiki static documentation generator designed for full Starlight migration parity—featuring splash hero landing pages, a 3-column responsive light/dark & print UI, Starlight nested YAML frontmatter, sanitized raw HTML passthrough, Expressive-Code-class syntax highlighting, arbitrary-depth recursive & hybrid sidebars, heading-anchored per-locale search, static link/anchor verification, declarative `book.toml` configuration, incremental `public/` asset builds, and a `std.web` local preview server.

```sh
shiki add book --path ../shiki-ext/book
```

## 1. Build a Starlight-compatible multi-locale site

Configure locales (`ja` / `en`) and hybrid `SidebarSpec` definitions (explicit pages, translated groups, and recursive `Autogenerate` directories) with `SiteConfig`, add `template: splash` hero pages and standard docs to `SiteBuilder`, and call `.build()` to emit HTML, CSS, JS, per-locale `search-index-<locale>.json`, `sitemap.xml`, `robots.txt`, and `404.html`. Enable `.strict()` to fail the build on any broken internal link or `#anchor`.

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

  let hits = bundle.search_index.query("Setup", "en", 5)
  println("routes=" + bundle.routes.len().to_string() + " files=" + bundle.files.len().to_string() + " has_en_idx=" + bundle.files.get("search-index-en.json").is_some().to_string() + " hits=" + hits.len().to_string())
  Ok(())
}
```

```text title="Output"
routes=4 files=12 has_en_idx=true hits=2
```

## 2. Declarative `book.toml` configuration

Declare site metadata, theme colors, locales, top navigation, and translated `autogenerate` sidebars in `book.toml` and load them into a `SiteConfig` with `book.parse_book_toml` or `book.load_book_toml("book.toml")`.

```shiki
import book

fn main() -> Result[Unit, String] effects { Console } {
  let toml = "[site]\ntitle = \"Shiki Ext\"\nbase_path = \"/shiki-ext\"\n\n[theme]\naccent = \"#0ea5e9\"\nfavicon = \"/favicon.svg\"\n\n[[locales]]\ncode = \"ja\"\nlabel = \"日本語\"\nlang = \"ja\"\ndefault = true\n\n[[locales]]\ncode = \"en\"\nlabel = \"English\"\nlang = \"en\"\n\n[[sidebar]]\nlabel = \"API リファレンス\"\ntranslations.en = \"API Reference\"\ncollapsed = true\nautogenerate = \"reference\"\n"
  let cfg = book.parse_book_toml(toml)?
  println("title=" + cfg.title + " locales=" + cfg.locales.len().to_string() + " specs=" + cfg.sidebar_specs.unwrap().len().to_string())
  Ok(())
}
```

```text title="Output"
title=Shiki Ext locales=2 specs=1
```

## 3. Extended Markdown, components & Expressive-Code highlighting

`book.render_markdown` renders the following features with zero external dependencies:

- **Starlight YAML frontmatter**: `title`, `description`, `template: splash`, `hero:` (`title`, `tagline`, `image`, `actions`), nested `sidebar:` (`label`, `order`, `badge`, `hidden`), `last_updated`, `og_image`, `draft`, `tags`
- **Expressive-Code-class code blocks**: Pure-Shiki highlighting (`shiki` with full proof/contract keywords, `rust`, `ts`, `js`, `python`, `json`, `toml`, `yaml`, `bash`, `sql`, `html`, `css`, `diff`), multi-line block comments, `title="main.shiki"`, `{2,4-5}` / `ins={3}` / `del={6}` line markers, copy button, and `mermaid` diagram blocks
- **Documentation components**: Callouts (`:::tip[Title]` / `> [!WARNING]`), interactive tabs (`:::tabs`), link cards (`:::cards`), numbered steps (`:::steps`), and file trees (`:::filetree`)
- **GFM, math & safe HTML**: Aligned tables, nested lists, footnotes (`[^id]`), reference links, autolinks, multi-backtick code spans, `$...$` / `$$...$$`, and XSS-sanitized raw HTML (`<details>`, `<summary>`, `<figure>`, `<figcaption>`, `<img>`, `<sub>`, `<sup>`, `<svg>`)

## 4. Incremental `public/` asset builds & local preview

Use `book.build_dir_with_public(cfg, "docs/src/content/docs", "docs/public", "dist")` to build Markdown and static assets together with incremental writes (`write_bundle_incremental`), and serve both text and binary assets locally over `std.web` via `book.resolve_request` / `book.serve_bundle`.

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

```text title="Output"
home=200 svg=200
```

See the [book API reference](../../reference/book/) for full module documentation.
