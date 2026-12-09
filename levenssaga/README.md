# The Saga of Life — website

Hugo site for [thesagaoflife.com](https://thesagaoflife.com). Two languages,
short stories, bundles and character pages. The theme is `themes/sagaoflife`.

## Quick start

```bash
scripts/serve.sh
```

Open <http://127.0.0.1:1313/>. The dev server rebuilds when you edit content.

## Filtered builds (fast development)

A full build takes about a minute. These commands build only what you are
working on, which takes a few seconds:

```bash
# One story (slug or title)
scripts/build.sh --story gupramils

# Several stories
scripts/build.sh --story gupramils --story the-sign-of-the-river

# One bundle (slug or title)
scripts/build.sh --bundle rivers-conquerers

# One cycle
scripts/build.sh --cycle "The People of Promise"

# One language
scripts/build.sh --story gupramils --lang en

# Any combination. Filters are a union.
scripts/build.sh --cycle "The Fires of Force" --lang nl
```

Add `--serve` to any command to start the dev server with that filter:

```bash
scripts/serve.sh --bundle rivers-conquerers --port 1314
```

Other options:

```bash
scripts/build.sh --list                  # list every story, bundle and cycle
scripts/build.sh --story gupramils --out "$TEMP/saga"   # other output folder
scripts/build.sh --story gupramils --draft --future     # include drafts/future pages
scripts/build.sh --story gupramils --minify --production
```

`--lang` disables the other language. Without `--lang`, both languages build.
A story that exists in both languages stays in both when its slug is selected.

## Content layout

```
content/<lang>/
  books/<cycle>/<story>/        # _index.md, chapter-1.md ... notes.md, print.md
  bundle/<cycle>/<bundle>/      # bundle page, grouped by cycle
  characters/<character>.md     # character pages, linked from stories automatically
  cycle/<cycle>/_index.md       # cycle intro
  timeperiod/<period>/_index.md
```

- Story frontmatter lists `character` names. The character page with the same
  `title` is linked automatically. If no page exists, the story links to the
  `character` taxonomy page.
- The bundle page lists its stories automatically: stories point to it with
  `bundle: "<bundle-slug>"`.
- Old `/oebps/` content paths and old top-level bundle URLs are redirected in
  `static/_redirects`.

## Export a bundle to PDF and EPUB

```bash
scripts/export-bundle.sh rivers-conquerers
scripts/export-bundle.sh rivers-conquerers --lang nl --format epub
scripts/export-bundle.sh rivers-conquerers --format both --out exports
scripts/export-bundle.sh rivers-conquerers --cover my-cover.png
```

Output goes to `exports/` by default (ignored by git). The script uses the
bundle blurb, story blurbs, chapter Markdown, story icons and the site fonts.
The cover is made from `scripts/export/cover.html`; replace that file to change
the cover design. `--cover` uses a ready image instead.

## Themes

The site has three themes: light (default), dark and high contrast. Use the
sun button in the header or “Change theme” in the footer. The choice is stored
in the browser. A link can force one with `?theme=dark` or `?theme=contrast`.

Colours stay per cycle in every theme. Dark mode tints each cycle colour into a
near-black background; high contrast keeps white surfaces, black text and the
cycle colour as a strong accent.

## Search

Hugo's built-in search (`[search]` in `config.toml`). The index is generated at
`/en/_search/` and `/nl/_search/`; `assets/js/search.ts` is the UI.

## Deploy

Cloudflare Pages builds with `hugo --gc --minify`. `static/_headers` sets
security and cache headers; `static/_redirects` keeps old URLs working.
