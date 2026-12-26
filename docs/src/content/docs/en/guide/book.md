---
title: HTML documentation generator (book)
description: Zero-Node, pure-Shiki Starlight/Fumadocs-class static HTML documentation generator.
---

`book` builds complete static documentation sites in pure Shiki without Node.js or JavaScript toolchains—featuring a 3-column responsive light/dark UI, extended Markdown (frontmatter, GFM tables, callouts, interactive tabs), pure-Shiki syntax highlighting, bilingual `Cmd+K` full-text search, multi-locale i18n, static link/anchor checking, and a `std.web` local preview server.

```sh
shiki add book --path ../shiki-ext/book
```

## 1. Build a multi-locale documentation site

Configure site metadata, `base_path`, and locales with `SiteConfig`, add pages via `SiteBuilder`, and call `.build()` to generate clean-URL HTML pages, CSS, JS, `search-index.json`, `sitemap.xml`, `robots.txt`, and `404.html`. Enable `.strict()` to fail the build on broken internal links or `#anchor` fragments.

```shiki
import book

fn main() -> Result[Unit, String] effects { Console } {
  let cfg = book.SiteConfig.new("Shiki Docs")
    .with_site_url("https://example.github.io")
    .with_base_path("/my-docs")
    .with_locales([
      book.LocaleConfig.root("ja", "日本語", "ja"),
      book.LocaleConfig.prefixed("en", "English", "en"),
    ])
    .strict()

  let bundle = book.SiteBuilder.new(cfg)
    .add_locale_page("ja", "index.md", "---\ntitle: ホーム\norder: 1\n---\n\n[ガイドへ](/guide/start#導入)\n")
    .add_locale_page("ja", "guide/start.md", "---\ntitle: スタートガイド\norder: 2\n---\n\n## 導入\n\n:::tip[ヒント]\nNode.js なしで高速ビルドできます。\n:::\n")
    .add_locale_page("en", "index.md", "---\ntitle: Home\norder: 1\n---\n\nGo to [Start](/en/guide/start#setup).\n")
    .add_locale_page("en", "guide/start.md", "---\ntitle: Getting Started\norder: 2\n---\n\n## Setup\n\nZero-Node docs in pure Shiki.\n")
    .build()?

  let hits = bundle.search_index.query("Getting Started", "en", 5)
  println("routes=" + bundle.routes.len().to_string() + " files=" + bundle.files.len().to_string() + " hits=" + hits.len().to_string())
  Ok(())
}
```

```text title="Output"
routes=4 files=10 hits=1
```

## 2. Extended Markdown & syntax highlighting

`book.render_markdown` renders the following features with zero external dependencies:

- **YAML frontmatter**: `title`, `description`, `order`, `draft`, `badge`, `tags`
- **Code blocks**: Pure-Shiki highlighting (`shiki`, `rust`, `ts`, `js`, `python`, `json`, `toml`, `yaml`, `bash`, `sql`, `html`, `css`), `title="main.shiki"`, line highlights `{2,4-5}`, copy button, and `mermaid` diagram blocks
- **Callouts**: Starlight/Docusaurus `:::tip[Title] ... :::` and GitHub alerts `> [!WARNING]`
- **Interactive tabs**: `:::tabs` with `=== Tab Label` panes
- **GFM & math**: Aligned tables, task lists (`- [x]`), strikethrough (`~~...~~`), and `$...$` / `$$...$$` passthrough

## 3. Filesystem builds & local preview

Use `book.build_dir(cfg, "docs/src", "dist")` to build directly from Markdown files on disk, and `book.resolve_request` / `book.serve_bundle` to serve the generated `SiteBundle` locally over `std.web`.

```shiki
import std.http
import book

fn main() -> Result[Unit, String] effects { Console } {
  let cfg = book.SiteConfig.new("Preview Demo")
  let bundle = book.SiteBuilder.new(cfg)
    .add_page("index.md", "---\ntitle: Top\n---\n\nHello from **book**!\n")
    .build()?
  let res = book.resolve_request(bundle, "", http.get("/"))?
  println("status=" + res.status.to_string())
  Ok(())
}
```

```text title="Output"
status=200
```

See the [book API reference](../../reference/book/) for full module documentation.
