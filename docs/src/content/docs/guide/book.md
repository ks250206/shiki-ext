---
title: HTML ドキュメント生成（book）
description: Node.js 不要・純 Shiki 製の Starlight / Fumadocs 級静的ドキュメントサイト生成パッケージです。
---

`book` は、Markdown から 3 カラム レスポンシブ UI（ライト／ダーク切替）・GFM テーブル・コールアウト・対話タブ・純 Shiki シンタックスハイライト・日英 `Cmd+K` 全文検索・多言語 i18n・静的リンク切れ検査・`std.web` ローカルプレビューサーバーまでを一貫して提供する HTML ドキュメント生成パッケージです。

```sh
shiki add book --path ../shiki-ext/book
```

## 1. 多言語ドキュメントサイトをビルドする

`SiteConfig` でタイトル・`base_path`・多言語ロケール（`ja` / `en`）を設定し、`SiteBuilder` でページを追加して `.build()` を呼び出すだけで、HTML・CSS・JS・`search-index.json`・`sitemap.xml`・`robots.txt`・`404.html` が一括生成されます。`.strict()` を付けると内部リンクや `#anchor` 切れをビルド時にエラー検出できます。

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

  let hits = bundle.search_index.query("スタート", "ja", 5)
  println("routes=" + bundle.routes.len().to_string() + " files=" + bundle.files.len().to_string() + " hits=" + hits.len().to_string())
  Ok(())
}
```

```text title="実行結果"
routes=4 files=10 hits=1
```

## 2. 拡張 Markdown 記法とシンタックスハイライト

`book.render_markdown` は以下の記法をすべてゼロ依存で変換します。

- **YAML Frontmatter**: `title`, `description`, `order`, `draft`, `badge`, `tags`
- **コードブロック**: 言語指定（`shiki`, `rust`, `ts`, `js`, `python`, `json`, `toml`, `yaml`, `bash`, `sql`, `html`, `css`）、ファイル名 `title="main.shiki"`、行ハイライト `{2,4-5}`、コピーボタン、`mermaid` 図ブロック
- **コールアウト**: Starlight/Docusaurus 形式 `:::tip[タイトル] ... :::` および GitHub 形式 `> [!WARNING]`
- **対話タブ**: `:::tabs` 内の `=== タブ名` ペイン
- **GFM**: 列揃え付きテーブル（`:---` / `:---:` / `---:`）、タスクリスト（`- [x]`）、打ち消し線（`~~...~~`）、数式（`$...$` / `$$...$$`）

## 3. ディレクトリ一括ビルドとローカルプレビュー

実ファイルシステム上の Markdown ディレクトリを一括変換するには `book.build_dir(cfg, "docs/src", "dist")` を使います。また、`book.resolve_request` / `book.serve_bundle` で `std.web` ベースのローカルプレビューサーバーをそのまま起動できます。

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

```text title="実行結果"
status=200
```

詳細は [book API リファレンス](../../reference/book/) を参照してください。
