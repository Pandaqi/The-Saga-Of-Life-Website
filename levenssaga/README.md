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

## Proofreading check

`scripts/check-text.sh` checks spelling (Hunspell dictionaries) and grammar
(LanguageTool) for the stories. It skips every story whose `_index.md` has
`reviewed: true`, so a normal run only touches the stories that still need a
look. A story with `reviewed: false`, or with no `reviewed` field, is checked.

```bash
scripts/check-text.sh --list          # what is skipped and what will be checked
scripts/check-text.sh                 # check the rest, both languages
scripts/check-text.sh --lang nl --no-grammar
scripts/check-text.sh --all           # check every story again
```

The grammar part needs a local LanguageTool folder with
`languagetool-server.jar` and a Java runtime:

```bash
scripts/check-text.sh --languagetool "C:/tools/LanguageTool-6.6" --java "C:/tools/jre/bin/java.exe"
```

Set `reviewed: true` in a story's `_index.md` when you finish checking it.

## Content layout

```
content/<lang>/
  books/<cycle>/<story>/        # _index.md, chapter-1.md ... notes.md, print.md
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

## Export a bundle to PDF and EPUB

```bash
scripts/export-bundle.sh rivers-conquerers
scripts/export-bundle.sh rivers-conquerers --lang nl --format epub
scripts/export-bundle.sh rivers-conquerers --format both
```

Every bundle gets one folder with a subfolder per language that has it. The
covers and wraparounds live in the same folder. The deliverables are one level
above this site, in `../deliverables/`, so they stay out of the site repository.

```
../deliverables/rivers-conquerers/
    manifest.json
    publish.json
    en/rivers-conquerers-en.pdf
    en/rivers-conquerers-en.epub
    en/cover.jpg
    en/paperback-wraparound.pdf
    en/paperback-wraparound-d2d.pdf
    en/hardcover-wraparound.pdf
    nl/rivieren-koningsdieren-nl.pdf
    nl/rivieren-koningsdieren-nl.epub
    nl/cover.jpg
    nl/paperback-wraparound.pdf
    nl/paperback-wraparound-d2d.pdf
    nl/hardcover-wraparound.pdf
```

`--lang` defaults to `all`. Any language's slug works: the other languages are
found through the shared `uniqueID`. `manifest.json` records the files, the
page size and the page count of every language; the cover scripts and the
upload assistant read it.

Add `--lossless` to also write `cover.png` and `cover.pdf` when the cover is
generated. The script uses the bundle blurb, story blurbs, chapter Markdown,
story icons and the site fonts. The PDF is the **interior only**: page 1 holds the simple
black-and-white Saga logo, page 2 is the copyright page, page 3 is the title
page. The logo is drawn at its native 300 DPI size and centred. The generated
front cover is not a page inside the PDF. The EPUB uses that cover as its
cover image.

The PDF metadata is the bundle title only, with creator `Tiamo Pastoor` and
producer `Rode Panda`. The EPUB gets title, author, date, language, subject,
description, publisher, rights, series name and position, and the smaller JPEG
cover. Its table of contents has the two story openers at the top level and each
story's ten chapters below it. The chapter text has a first-line indent, no
extra paragraph spacing, a drop cap on the first paragraph, and much larger
chapter headings. The date is the export date. The ISBN fields in `publish.json`
are for the store; the PDF and EPUB themselves have no ISBN yet.

## Book covers and print wraparounds

```bash
scripts/make-cover.sh --list
scripts/make-cover.sh --check-titles
scripts/make-cover.sh rivers-conquerers
scripts/make-cover.sh rivers-conquerers --lang nl --opacity 0.8
scripts/make-cover.sh rivers-conquerers --edition paperback --pages 149
scripts/make-cover.sh rivers-conquerers --edition all --platform kdp --paper cream
scripts/make-cover.sh rivers-conquerers --edition all --platform all
scripts/make-cover.sh rivers-conquerers --lossless   # old PNG + lossless PDF output
```

`--platform all` builds the KDP paperback, the KDP hardcover and the D2D
paperback in one run. The front and back art render once, so the run takes a
quarter of the time of four separate runs.

Output, in `../deliverables/<bundle>/<lang>/`:

* `cover.jpg`: 5.75 x 8.75 inch at 300 DPI, for the ebook cover field.
* `paperback-wraparound.pdf` (KDP) and `paperback-wraparound-d2d.pdf` (D2D):
  the back, spine and front as one page at 300 DPI.
* `hardcover-wraparound.pdf` (KDP): the same, for the hardcover board.

By default the wraps are written as PDF only (with a JPEG inside) and the
cover as `cover.jpg`. A PNG of the same art was large and slow to write, and no
store needed it. Add `--lossless` to write the old `cover.png` and `cover.pdf`
and `*-wraparound.png` files and embed lossless PNGs in the cover PDFs. The
EPUB always carries its own smaller JPEG cover: 1600 pixels wide, which every
reader screen shows in full.

`--edition` is `front`, `paperback`, `hardcover` or `all`. `--platform` is `kdp`
or `d2d`; `--paper` is `white`, `cream` or `groundwood`; without it, the cover
uses the paper saved in `publish.json` for that platform. The paper is a fixed
choice: cream on Draft2Digital, groundwood on the KDP paperback, and the paper
of the earlier run on the KDP hardcover, because KDP has no groundwood
hardcover. Without `--pages`, the page count in
`manifest.json` is used. D2D has no hardcover for this trim, so it is skipped.
The D2D paperback gets its own `...-d2d` file, so it does not overwrite the KDP
wrap. KDP and D2D use different spine widths and wrap sizes. Keep the two files
and rules separate.

The composition (title, author, bundle number, both story icons, both story
titles, logo, texture overlay) is built in Chrome and mixed in Pillow. All
positions, sizes, colours and the overlay opacity live in
`scripts/covers/config.json`; `marketing/covers/assets` holds the art. The back
and spine text come from `templates/back.html` and `templates/spine.html`.
The back cover shows the time period icons above the first heading, the story
and cycle icons inline in the story sentence, and The Wayward Melody mark
inline in the saga text.

The two front title words sit at ±0.1W and are never shrunk. The offset leaves
room for the longest English and Dutch titles. Every front build measures the
title and stops with an error when a title comes closer than 0.08W to the
cover edge. `--check-titles` runs that check on all 35 titles and prints the
free space for each. The front background is picked from the two time periods;
`--variant 12|34|56|78|910` overrides it. The spine uses the
supplied `spine-background-overlay.webp` at its native size and a row-by-row
colour blend from the back's right edge to the front's left edge, so both seams
match the finished covers. The story icons, number and title sit in the top
block; the author and Saga emblem come from the template and are not added
again. The hardcover continues the colour of each edge into the wrap, so the board art
is not stretched.

The bundle number is one rule: cycle first, then the period pairs 1-10. The
Creation of Somnia is 1-5, the Chain of Food 6-10, the People of Promise 11-15,
the Fires of Force 16-18 and Upcoming 19-20. The one implementation is
`scripts/bundle_number.py`; `scripts/write-bundle-numbers.sh` writes
`data/bundle_numbers.json` for the site. Run `--check` after changing a bundle.

Spine widths and printing costs are in `scripts/covers/spec.py` and
`pricing.py`. Use the KDP cover calculator and a printed proof to check the
hardcover. The D2D paperback uses D2D's own spine formula, not KDP's:
`pages / 450 + 0.02 in` at 300 DPI, on 5.5 x 8.5 with 0.125 in bleed. Checked
against live templates: 115 pages -> 3458 x 2625 px, 120 -> 3461 x 2625,
132 -> 3469 x 2625, 138 -> 3473 x 2625.

The local web tool shows the current settings and writes the same files:

```bash
scripts/make-covers-web.sh      # http://127.0.0.1:8765/
```

## Publish a bundle (automatic to the review page)

The assistant drives the store flow: it fills the fields, uploads the interior
and cover at the right step, chooses the language, categories and price, and
stops on the page with the final Publish button. It never clicks Publish.

KDP runs through `scripts/publish/kdp.py` for all three editions:

```bash
scripts/publish-json.sh rivers-conquerers
scripts/publish/launch-chrome.sh kdp
python scripts/publish/kdp.py rivers-conquerers --lang en --edition ebook
python scripts/publish/kdp.py rivers-conquerers --lang en --edition paperback
python scripts/publish/kdp.py rivers-conquerers --lang en --edition hardcover
python scripts/publish/kdp.py rivers-conquerers --lang nl --edition ebook
scripts/publish/after-publish.sh rivers-conquerers --url "https://..."
```

An eBook run fills the Details page, the Content page (EPUB, cover, publisher,
AI answer, DRM off) and the Pricing page. On Pricing it picks the 70% royalty
plan first, because KDP does not take a price before a plan is chosen, then
enters the price, turns KDP Select off and saves the step.

### One entry per book, one entry per language

KDP puts every format of a book under one bookshelf entry. Keep it that way:
one book with a Kindle eBook, a paperback and a hardcover inside it.

- The eBook is made once, with `--edition ebook`.
- The paperback and hardcover are added inside that entry. `kdp.py` finds the
  book on the bookshelf and clicks `+ Create paperback` or `+ Create hardcover`
  there. It never uses "Create a new title" for a format.
- A run first looks for the format inside the entry, and continues an existing
  draft instead of making a second one.
- A new eBook is only started with `--create`. Without it the script stops
  when the title is not on the bookshelf, so a slow or paged bookshelf cannot
  turn into a duplicate title.
- A draft with an ISBN cannot be deleted, only archived. Every extra draft is
  a book that KDP counts and that you keep forever. Do not make test drafts.

The state file `../deliverables/.kdp-state.json` keeps one entry per book per
language, with the id of each format inside it.

D2D does ebooks and paperbacks; it has no hardcover. The ebook flow creates the
ebook and uploads the EPUB and the JPEG cover. The paperback flow opens that
ebook, clicks the Print Book tab, uploads the interior and the D2D wraparound,
and stops before Submit. If the Print Book tab is not on the draft, publish the
ebook first.

```bash
scripts/publish/launch-chrome.sh d2d
python scripts/publish/assist.py rivers-conquerers --lang en --platform d2d --edition ebook
python scripts/publish/assist.py rivers-conquerers --lang en --platform d2d --edition paperback
```

D2D rules for every new bundle:

- Never open or change a published book, except its shared metadata by hand.
  Never buy change tokens. A page that shows "0 change tokens" is published;
  `assist.py` stops there. Do not make extra drafts: one listing per book per
  language, and stop before Publish/Submit.
- Rebuild the D2D wraparound for the bundle before uploading it:
  `bash scripts/make-cover.sh <slug> --lang <lang> --edition paperback --platform d2d`.
  Never leave D2D's default wraparound in place. After the upload the cover
  page must say "Currently using your uploaded print wrap around cover." and
  show no size warning. `assist.py` checks the PDF size against `spec.py`
  before upload and waits for that confirmation before Save and Continue.
- D2D paper is Cream. KDP paperback paper is Groundwood; KDP hardcover keeps
  White.

### Print editions (paperback and hardcover)

A print run opens the format inside the book's entry, or adds it there, then
fills the Details page, sets the ISBN and publisher, the trim size, bleed,
paper and cover finish, uploads the interior and the wraparound, answers the AI
question, approves the previewer, sets the price for all territories, turns on
Expanded Distribution where the page offers it, and stops on Publish Your
Paperback Book or Publish Your Hardcover Book.

- **Series:** every format joins the series. The eBook gets it when it is
  made; the paperback and hardcover get it on their own Details page. Use
  `--no-series` only when a format must stay out of the series.
- **ISBN and publisher:** with an ISBN of your own in `publish.json`, the
  script fills it and sets Publisher to the `publisher` value ("Rode Panda").
  A free KDP ISBN keeps the imprint "Independently published"; KDP does not
  let you change it.
- **Previewer:** KDP takes minutes to prepare files. The script waits and
  approves the preview itself.
- **Reading age:** none for print. KDP's print form needs both a minimum and a
  maximum, or neither, and the saga sets a minimum only.
- **Categories:** the print tree is not the Kindle tree. It splits Short
  Stories into Anthologies and Short Stories, and has no Single Authors. The
  paths are per language in `PRINT_CATEGORY_PATHS` in `kdp.py`. English is
  filled; Dutch is still empty and the script leaves categories empty with a
  note until you fill it.

KDP limits how many new titles one account can make in a week. When the form
reports the limit, stop and run the same command again after it resets. The
first run after the limit resets has a short checklist:
`scripts/publish/KDP-FIRST-RUN.md`.

### One book per day

Build and fill the next book, edition by edition, up to the final Publish
button:

```bash
scripts/publish/launch-chrome.sh d2d
python scripts/publish/assist.py <slug> --lang <lang> --platform d2d --edition ebook
python scripts/publish/assist.py <slug> --lang <lang> --platform d2d --edition paperback
python scripts/publish/kdp.py <slug> --lang <lang> --edition ebook
python scripts/publish/kdp.py <slug> --lang <lang> --edition paperback
python scripts/publish/kdp.py <slug> --lang <lang> --edition hardcover
```

One book means one bundle in one language: D2D ebook + paperback, and one KDP
entry with ebook + paperback + hardcover. That is 2 D2D books and 1 KDP book,
under the limits of both stores. The run stops before every final Publish
button; you click that yourself. `publish-all.sh` rebuilds the covers and D2D
wraparound before uploading; for a manual paperback upload, build the D2D wrap
first with the `make-cover.sh` command above.

`bash scripts/publish-all.sh` runs that list for the next book: first the D2D
editions, then the KDP ebook, paperback and hardcover through `kdp.py`.
`assist.py` alone is Draft2Digital only. `assist.py --platform kdp` stops with
an error, and `--platform all` skips KDP, so the old path cannot make a KDP
title.

The D2D state is in `../deliverables/.publish-state.json`; KDP keeps its own
entry per book in `../deliverables/.kdp-state.json`. The next day start at the
next book; D2D editions already at the review page are skipped, and the KDP
step opens each format again. If a store is signed out, or one edition fails,
the run stops at once. Log in or fix the page, then run again: finished
editions are skipped.

```bash
bash scripts/publish-all.sh --status     # list every book, built or not
bash scripts/publish-all.sh --dry-run    # show the next book's plan
bash scripts/publish-all.sh --build      # rebuild every bundle only
bash scripts/publish-all.sh --upload     # upload every bundle only (rare)
bash scripts/publish-all.sh --all        # build and upload every bundle (rare)
python scripts/publish/assist.py --next --dry-run
python scripts/publish/assist.py --next-target
```

`--status` lists every book in queue order, the D2D editions already at the
review page and the next edition. A book without a publish.json shows as
`not built`, and the queue is only done when every book is built. It does not
open the browser. `--next-target` prints the next `slug lang` and does nothing
else; it prints DONE only when every book's D2D editions are at the review
page. `--next` does that one book. Both are D2D only.

Use a single edition when you need to retry one step:

```bash
python scripts/publish/assist.py rivers-conquerers --lang en --platform d2d --edition ebook
python scripts/publish/kdp.py rivers-conquerers --lang en --edition paperback
```

`--book-id` opens one known Draft2Digital book directly, instead of looking it
up on the bookshelf. `--force` does an edition again even if it is already at
the review page. An existing book is always opened from the bookshelf by its
title, never made a second time; only a title that is not there starts a new
draft. On Draft2Digital the assistant also fills the shared metadata: series,
volume number, search terms (each one needs Enter) and up to five BISAC
subjects.

1. `publish-json.sh` writes `../deliverables/<bundle>/publish.json`: title,
   marketing description, keywords, categories, ISBN fields, print options,
   prices, royalties and the paths to the interior, EPUB, JPEG cover and both
   wraparound PDFs. The description has the bundle blurb, a short explanation
   of the series and the author name. It uses simple HTML (`<b>`, `<i>`) for
   bold keywords and italics, which KDP and Draft2Digital accept. The keywords
   follow the book's language:
   broad genre and audience terms first, then the series, cycle and story
   titles. Edit the ISBNs, categories, prices, print options, publisher and
   reading age by hand; a refresh keeps them. The paperback price is 14.99. A
   language with no exported
   pages, interior or cover is left out of publish.json.
2. `launch-chrome.sh` opens a separate Chrome profile (`.publish-profile/`,
   ignored by git) with remote debugging. Log in and open the KDP bookshelf or
   the D2D dashboard. Chrome drops session cookies when it closes, and a store can use one for the login. `assist.py` and `kdp.py` copy those cookies
   back into the profile with a 30-day expiry after they connect, so the next
   window opens signed in. To keep a fresh login before a run, use
   `python scripts/publish/keep_login.py --save`. Tick "Keep me signed in" on
   Amazon when it is offered.
3. `kdp.py` drives KDP: it opens the book's one bookshelf entry, adds the
   paperback or hardcover inside it when they are missing, fills the fields,
   picks the language, categories and price, uploads the EPUB, interior, cover
   and wraparound, and stops before Publish. `assist.py` does the same for
   Draft2Digital, including BISAC tags and Save and Continue. `assist.py`
   saves a full-page screenshot for every step in
   `../deliverables/<bundle>/upload-log/<timestamp>/`. Both scripts stop as
   soon as a Publish, Release or Submit button appears, and never click it.
   The one Submit `assist.py` presses is the one inside Draft2Digital's "Edit
   Book Metadata" dialog, which only stores the metadata. D2D selectors are in
   `scripts/publish/selectors.json`; edit that file when the store changes its
   page. `--file` is only a manual override for one file.
4. `after-publish.sh` writes `purchaseURL` into the bundle page, makes a small
   web cover and rebuilds the site. Add `--no-build` to skip the rebuild.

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
python scripts/fetch-fonts.py
```

## Deploy

Cloudflare Pages builds with `hugo --gc --minify`. `static/_headers` sets
security and cache headers; `static/_redirects` keeps old URLs working.
