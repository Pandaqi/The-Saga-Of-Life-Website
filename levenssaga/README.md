# The Saga of Life — website

Hugo site for [thesagaoflife.com](https://thesagaoflife.com). Two languages,
short stories, bundles and character pages. The theme is `themes/sagaoflife`.

The build and maintenance scripts live in the parent project, two levels above
this folder.

## Quick start

```bash
../../scripts/serve.sh
```

Open <http://127.0.0.1:1313/>. The dev server rebuilds when you edit content.

## Filtered builds (fast development)

A full build takes about a minute. These commands build only what you are
working on, which takes a few seconds:

```bash
# One story (slug or title)
../../scripts/build.sh --story gupramils

# Several stories
../../scripts/build.sh --story gupramils --story the-sign-of-the-river

# One bundle (slug or title)
../../scripts/build.sh --bundle rivers-conquerers

# One cycle
../../scripts/build.sh --cycle "The People of Promise"

# One language
../../scripts/build.sh --story gupramils --lang en

# Any combination. Filters are a union.
../../scripts/build.sh --cycle "The Fires of Force" --lang nl
```

Add `--serve` to any command to start the dev server with that filter:

```bash
../../scripts/serve.sh --bundle rivers-conquerers --port 1314
```

Other options:

```bash
../../scripts/build.sh --list                  # list every story, bundle and cycle
../../scripts/build.sh --story gupramils --out "$TEMP/saga"   # other output folder
../../scripts/build.sh --story gupramils --draft --future     # include drafts/future pages
../../scripts/build.sh --story gupramils --minify --production
```

`--lang` disables the other language. Without `--lang`, both languages build.
A story that exists in both languages stays in both when its slug is selected.

## Proofreading check

`../../scripts/check-text.sh` checks spelling (Hunspell dictionaries) and grammar
(LanguageTool) for the stories. It skips every story whose `_index.md` has
`reviewed: true`, so a normal run only touches the stories that still need a
look. A story with `reviewed: false`, or with no `reviewed` field, is checked.

```bash
../../scripts/check-text.sh --list          # what is skipped and what will be checked
../../scripts/check-text.sh                 # check the rest, both languages
../../scripts/check-text.sh --lang nl --no-grammar
../../scripts/check-text.sh --all           # check every story again
```

The grammar part needs a local LanguageTool folder with
`languagetool-server.jar` and a Java runtime:

```bash
../../scripts/check-text.sh --languagetool "C:/tools/LanguageTool-6.6" --java "C:/tools/jre/bin/java.exe"
```

Set `reviewed: true` in a story's `_index.md` when you finish checking it.

## Content layout

```
content/<lang>/
  melodies/<cycle>/<story>/     # _index.md, chapter-1.md ... notes.md, print.md
  harmonies/<story>/            # _index.md (harmony: true), any number of chapters, notes.md
  bundle/<cycle>/<bundle>/      # bundle page, grouped by cycle
  characters/<character>.md     # character pages, linked from stories automatically
  cycle/<cycle>/_index.md       # cycle intro
  timeperiod/<period>/_index.md
data/timeline-events.yaml       # optional dated events on the timeline
```

- Story frontmatter lists `character` names. The character page with the same
  `title` or `alsoKnownAs` is linked automatically. If no page exists, the story
  links to the `character` taxonomy page.
- Character pages live at `/characters/<slug>/`. The taxonomy that lists every
  character is at `/people/`; old `/character/` URLs redirect there.
- The bundle page lists its stories automatically: stories point to it with
  `bundle: "<bundle-slug>"`.
- Old `/oebps/` content paths and old top-level bundle URLs are redirected in
  `static/_redirects`.

## Harmonies (spin-off stories)

Harmonies live in `content/<lang>/harmonies/<story>/`. They are standalone
spin-offs outside the main cycles and physical books.

- Mark the story's `_index.md` with `harmony: true`. `cycle`, `bundle` and
  `timeline` are optional; `timeperiod` can hold one or more values, or none
  (for example `timeperiod: ["first-steps", "second-conflict"]`).
  A harmony does not need exactly 10 chapters or a target word count.
- Chapters are still `chapter-1.md`, `chapter-2.md`, ... with a `weight`. The
  site counts the chapter pages, so progress, percentage and navigation work
  for any count. A scaffold can add `draft: true` plus a `cascade` block (see
  `content/en/harmonies/the-moths-and-the-morelight/`).
- Harmonies get a purple **Harmony** badge on cards and headers, their own
  overview at `/harmonies/`, a home-page section when published, footer and
  lookup entries, bookshelf and reading-progress support, and search/prev-next
  navigation among harmonies.
- They are left out of cycle listings, the timeline and the physical bundle
  flow. To print a harmony in a book later, add `bundle: "<bundle-slug>"`;
  the book lookup, buy buttons, free-release lock and `export-bundle.py` then
  pick it up like a melody.
- `scripts/build.py --story <slug>` and the proofreading/readability scripts
  include harmonies automatically.

## Print this book

The story page can link to a printable version (`print.md` in the story folder,
rendered by `layouts/print/single.html`). The browser bundle of
`@pandaqi/pq-webprint` paginates the chapters with the CSS in
`assets/sass/pdf.scss`. On desktop it opens the print dialog. On every device a
button downloads the same pages as a PDF with the 5.5 × 8.5 in sheet size, so
phones do not fall back to A4.

The toggle lives under `[params]` in `config.toml`:

```toml
printStories = "all"      # "all" | "selected" | "off"
printGenres = ["Starter"] # used when "selected"
printStoryIDs = []        # uniqueIDs, used when "selected"
```

- `"all"` shows the print link for every story that has a print page.
- `"selected"` shows it only for stories with `print: true` in `_index.md`, a
genre in `printGenres`, or a uniqueID in `printStoryIDs`.
- `"off"` hides the link everywhere and disables the print page.

The package is a normal NPM dependency in `package.json`. The browser bundle is
vendored into `themes/sagaoflife/assets/vendor/pq-webprint/` so the Hugo build
needs no Node installation. After installing or updating the package, run:

```bash
npm install
npm run vendor:webprint
```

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

## Timeline

The interactive timeline is at `/en/timeline/` and `/nl/timeline/`. It reads
the `timeline` frontmatter of every story, the time-period ranges in
`content/<lang>/timeperiod/`, and optional dated events from
`data/timeline-events.yaml`.

The page uses the vendored `vis-timeline` library. It is loaded only on the
timeline page; no other page pays for it. Time is counted from the Soulsaw
(year 0): earlier years are BSW (Before Soulsaw), later years are plain. Deep
time is compressed by default so 14 billion years and the last 17 million years
can share one line; the “Relative spacing” button gives each period room
according to its real length. Story blocks never overlap: the layout packs them
into rows, and can sort by start date, longest first, or by cycle. Zoom, pan,
the era buttons and search all work without a build step.

The map is a separate future feature and is not part of this timeline.

## Fonts

All reader fonts are self-hosted as WOFF2 subsets in
`themes/sagaoflife/static/fonts/`. The default Gentium Book Plus and Camelot
Caps files are in `static/css/`. The site makes no runtime request to Google
Fonts. Licences and regeneration steps are in `FONT-LICENSES.md`.

To add characters or stories, regenerate the subsets:

```bash
python ../../scripts/fetch-fonts.py
```

## Deploy

Cloudflare Pages builds with `hugo --gc --minify`. `static/_headers` sets
security and cache headers; `static/_redirects` keeps old URLs working.
