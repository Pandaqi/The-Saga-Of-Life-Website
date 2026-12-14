# Book Covers + Wraparounds Roadmap

The pipeline makes the front cover, the paperback and hardcover wraparound,
the interior PDF, the EPUB and the store listing data. The upload assistant now
drives the store flow from the first page to the final review page. Nothing has
been uploaded, and no bundle has been exported in bulk on purpose: check the
files first.

Book trim: 5.5" x 8.5", plus 0.125" bleed on every side, 300 DPI, black-and-white
interior on white paper.

The deliverables live one level above the site repository:

```
Website/
  levenssaga/          the Hugo site and all scripts
  deliverables/        covers, interiors, EPUBs, publish.json, upload logs
  marketing/           source art and marketing material
```

`deliverables/` is outside the site repository, so the covers are not committed
there. The old `levenssaga/exports/` folder is gone.

---

## Bundle numbers

One rule everywhere: **cycle first, then the time-period pairs 1-10** (12, 34,
56, 78, 910). The first pair of a cycle is 1, the second is 2, and so on:

| Cycle | Number |
| --- | --- |
| The Creation of Somnia | 1-5 |
| The Chain of Food | 6-10 |
| The People of Promise | 11-15 |
| The Fires of Force | 16-18 |
| Upcoming | 19-20 |

So Dreamdinos is 001, Himaherders is 008, Rivers is 012 and Thunderkings is 018.
The formula is `(cycle_weight - 1) * 5 + ceil(lowest story period / 2)`.
Unknown cycles are numbered after the known ones.

There is one implementation: `levenssaga/scripts/bundle_number.py`. The covers
and the exporter import it; `scripts/write-bundle-numbers.sh` writes
`data/bundle_numbers.json`, which Hugo reads through
`layouts/_partials/func/bundle-number.html`. Run the writer with `--check` after
changing a cycle or a bundle. Do not keep a second list anywhere.

---

## STEP 1 — Export per language (done)

`scripts/export-bundle.sh` writes one folder per bundle, with a subfolder per
language that has it. The covers live in the same folder:

```
deliverables/rivers-conquerers/
    manifest.json
    publish.json
    en/rivers-conquerers-en.epub
    en/rivers-conquerers-en.pdf
    en/cover.png  cover.jpg  cover.pdf
    en/paperback-wraparound.pdf
    en/hardcover-wraparound.pdf
    nl/rivieren-koningsdieren-nl.epub
    nl/rivieren-koningsdieren-nl.pdf
    nl/cover.png  cover.jpg  cover.pdf
    nl/paperback-wraparound.pdf
    nl/hardcover-wraparound.pdf
```

* `--lang` accepts `all` (default), `en` or `nl`. Give any language's slug: the
  other languages are found through the shared `uniqueID`.
* `manifest.json` records the slug, title, bundle number, both stories, the
  files, the PDF page size and the page count. The cover scripts and the upload
  assistant read it; no page count is typed by hand.
* The PDF is the **interior only**. Page 1 holds the simple black-and-white
  Saga logo at its native 300 DPI size, centred. Page 2 is the copyright page,
  page 3 is the title page, page 5 starts the first story. The printed cover
  is the wraparound file, not a page in the PDF.
* The EPUB uses the smaller `cover.jpg` as its standard cover image. The cover
  is not a page inside the book.
* The EPUB table of contents has the two story openers at the top level and each
  story's ten chapters as a sublevel, in both `nav.xhtml` and `toc.ncx`.
* EPUB chapter text: first-line indent 1.5em, no extra margin between
  paragraphs, the first paragraph has no indent and a drop cap, and chapter
  headings are 2.2em.

Public metadata:

**PDF:** title is the bundle title only (for example `Rivers & Conquerers`),
author `Tiamo Pastoor`, creator `Tiamo Pastoor`, producer `Rode Panda`. Subject
and keywords still describe the series, cycle, bundle number and both stories.
The PDF has no ISBN field yet.

**EPUB:** title, creator, date (the export date), language, subject (the cycle),
description (the bundle blurb), publisher, rights, series name and group
position 12, a UUID and the JPEG cover. No ISBN until one is assigned.

The date is the export date. When a real publication date is needed, set it in
the OPF; it is not the same as the print date.

---

## STEP 2 — Front cover (done)

```bash
scripts/make-cover.sh --list
scripts/make-cover.sh dreamdinos-animalgods            # both languages
scripts/make-cover.sh rivers-conquerers --lang nl
scripts/make-cover.sh rivers-conquerers --opacity 0.8 --variant 34
```

Output, in `deliverables/<bundle>/<lang>/`: `cover.png`, `cover.jpg` (ebook
upload), `cover.pdf`; 5.75" x 8.75" at 300 DPI, RGB.

How it works: Chrome renders the content layer (title with ornamental capitals,
author, bundle number, both inverted story icons, both story titles); Pillow
puts it on `cover-layer-1-background-<pair>.webp` and stamps
`layer-2-overlay.webp` over everything. Positions, sizes, colours and opacity
are in `scripts/covers/config.json`; the art is in `marketing/covers/assets`.

Design fixes in this round:

* Story titles are centred horizontally under their own icon. The box is
  0.558-0.614 of the height, between the bottom of the icon and the inner arc,
  so the text does not cut the art lines.
* The first title word is offset 0.05W left, the second 0.05W right. The
  offsets are deliberately strong.
* `Tiamo Pastoor`, the ampersand and the bundle number are one block, centred
  vertically between the two title words.
* The extra "Saga" icon at the bottom is not added; the raw template already
  has it.

Long titles shrink to fit. The front background is the time-period pair of the
first story; `--variant 12|34|56|78|910` overrides it. The number uses the second
story's period colour.

---

## STEP 3 — Print wraparounds (done)

```bash
scripts/make-cover.sh rivers-conquerers --edition front
scripts/make-cover.sh rivers-conquerers --edition paperback --pages 149
scripts/make-cover.sh rivers-conquerers --edition hardcover --platform kdp --paper white
scripts/make-cover.sh rivers-conquerers --edition all --lang all
```

`--edition` is `front`, `paperback`, `hardcover` or `all`. `--platform` is `kdp`
or `d2d`; `--paper` is `white` or `cream`. Without `--pages`, the manifest page
count is used. Draft2Digital has no hardcover, so `--platform d2d --edition all`
skips it.

Output per language: `paperback-wraparound.png/.pdf` and
`hardcover-wraparound.png/.pdf`, one page at 300 DPI, in the bundle folder.

Specs in `scripts/covers/spec.py`:

| Edition | Spine | Full cover |
| --- | --- | --- |
| KDP paperback, white | 0.002252" per page | 11.25" + spine x 8.75" |
| KDP paperback, cream | 0.0025" per page | 11.25" + spine x 8.75" |
| KDP hardcover | +0.189" (board 5.697 x 8.736, wrap 0.591) | 12.5748" + spine x 9.917" |
| D2D paperback | 0.0025" per page (estimate) | 11.25" + spine x 8.75" |

The D2D spine is an estimate until D2D's own template for this trim is checked.
The KDP hardcover spine formula comes from the current KDP calculator. Check
both with a printed proof before a large print run.

The wraparound has three parts:

* **Back:** the bundle blurb under "About that time …", the saga description
  under "Saga", and the bundle contents under "Stories" (number, both story
  titles, cycle). The text sits in the three light rectangles and is set larger
  than before. The bottom-right 2" x 1.2" barcode area is kept free of text.
* **Spine:** the supplied `spine-background-overlay.webp` at its native size,
  never stretched. The background is a row-by-row blend from the back's right
  edge to the front's left edge, so both seams match the finished covers. The
  two story icons, the coloured bundle number and the bundle title sit in the
  top block, rotated 90° clockwise. The rest of the spine is empty. The author
  and Saga emblem come from the template and are not added again.
* **Front:** the finished front cover, with 0.125" of its inner edge cropped
  into the spine. The frame lines run from the back, around the outer edges, to
  the front, and are absent at the spine, as on a real wrap.

The hardcover is the paperback art on a thicker spine. The extra area is one
solid background colour, and the board art is scaled uniformly and cropped, so
no image is stretched.

Pricing is in `scripts/covers/pricing.py`:

* KDP paperback: $1.00 + $0.012/page (flat $2.30 up to 110 pages).
* KDP hardcover: $5.65 + $0.012/page (flat $6.80 up to 108 pages).
* D2D print: about $1.34 + $0.0147/page (estimate).
* Royalties: KDP 60% at $9.99 or more, otherwise 50%; KDP ebook 70% in the
  2.99-9.99 band after delivery; D2D print 45%.

At 149 pages the KDP minimums are $5.58 (paperback) and $12.40 (hardcover). The
chosen prices are $14.99 paperback and $19.99 hardcover; the paperback royalty
at $14.99 is $6.69. At 153 pages the minimums are $5.68 and $12.49.

Checks before upload:

* the PDF page is the exact physical size, not only the right pixel count;
* no text in the barcode area; spine text fits the spine at this page count;
* fonts are baked in and images are rasterised;
* no URLs or social handles on the cover.

The local web tool (`scripts/make-covers-web.sh`, port 8765) shows the bundle,
language, edition, page count, overlay and spine width, and writes the files
with the same `covers` package. It is a preview and a button, not a second
pipeline.

---

## STEP 4 — Upload assistant (built, not yet run against the stores)

**The rule:** the assistant prepares the listing and stops at the review page;
the user reviews and publishes. It clicks Save and Continue, but it never
clicks Publish, Release or Submit.

Neither Amazon KDP nor Draft2Digital has a public publishing API. The assistant
attaches to a normal Chrome window that the user starts and logs into, so
passwords, two-step codes and captchas stay with the user.

### Parts

1. **`publish.json`** in `deliverables/<bundle>/`, made by
   `scripts/publish-json.sh <bundle>`. One entry per language: title,
   description, keywords, categories, language, series number, ISBN fields,
   print options, page count, prices, royalties, minimum prices and relative
   paths to the interior PDF, EPUB, JPEG cover and both wraparound PDFs. Edit
   ISBNs, categories and final prices by hand; run the script again to refresh
   the generated values. The paperback price is 14.99.
2. **`scripts/publish/launch-chrome.sh kdp|d2d`** starts Chrome with a separate
   profile in `.publish-profile/` (gitignored), remote debugging on port 9222,
   and opens the KDP bookshelf or the D2D dashboard.
3. **`scripts/publish/assist.py`** connects over CDP and runs the flow:
   * opens the chosen edition from the bookshelf;
   * fills the title, subtitle, author, description, keywords, language, series
     and rights;
   * chooses the categories from `publish.json`;
   * chooses a free store ISBN (never a typed one);
   * uploads the interior PDF and the paperback or hardcover wraparound at the
     content step, or the EPUB and JPEG cover for the ebook;
   * sets the trim, bleed, paper and cover finish;
   * sets the price from `publish.json`;
   * clicks Save and Continue and waits for the next page;
   * saves a full-page screenshot for every step in
     `deliverables/<bundle>/upload-log/<timestamp>/`;
   * stops as soon as a Publish, Release or Submit button appears.
   Selectors are in `scripts/publish/selectors.json`; edit that file when a
   store changes its page. `--file` is only a manual override for one file.
4. **`scripts/publish/after-publish.sh <bundle> --url "..."`** writes
   `purchaseURL` into the bundle page for each language, makes a small WebP
   cover in `static/media/covers/`, and rebuilds the site unless `--no-build`
   is given.

### Flow for one book per day

A book is one bundle in one language. The stores allow only a few new books a
day, so the default command does exactly one book, all its editions: D2D ebook
and paperback, then KDP ebook, paperback and hardcover.

1. Run `scripts/publish/launch-chrome.sh d2d`, log in to D2D, and open KDP in a
   second tab.
2. Run `bash scripts/publish-all.sh`. It builds the next book, refreshes
   `publish.json`, and fills every edition up to the review page. It stops as
   soon as a store is signed out or one edition fails.
3. Check each preview, price and royalty. Press Publish yourself.
4. Run the same command the next day. The finished editions are in
   `deliverables/.publish-state.json`, so it skips them and starts the next
   book.
5. Run `scripts/publish/after-publish.sh <bundle> --url "..."` when the store
   links are ready.

Quick checks:

```bash
bash scripts/publish-all.sh --status
bash scripts/publish-all.sh --dry-run
python scripts/publish/assist.py --next-target
python scripts/publish/assist.py --next --dry-run
python scripts/publish/assist.py rivers-conquerers --lang en --platform kdp --edition ebook --dry-run
```

Still open: the live selector check against the current KDP and D2D pages.

---

## What is done and what is not

Done:

* bundle numbers in the covers, the exporter, the manifest and the website;
* covers and interiors in `deliverables/`, outside the site repository;
* generated JPEG cover in the EPUB, no cover page in the PDF, PDF metadata with
  title only, creator `Tiamo Pastoor` and producer `Rode Panda`;
* EPUB TOC with two story openers and ten chapters each, first-line indent,
  drop cap, no paragraph spacing and larger chapter headings;
* the front-cover design fixes: centred story titles, stronger title offsets,
  bigger back text in the three rectangles;
* the spine template at native size, matching background blend, clockwise
  icons/number/title in the top block, and the template author/Saga;
* paperback and hardcover wraps for Rivers in English and Dutch, with real page
  counts (149 and 153);
* the local cover web tool;
* the automatic upload assistant and the after-publish step.

Not done on purpose:

* no bulk export or upload of the other bundles;
* no live test of the assistant on KDP or D2D;
* no D2D hardcover (D2D does not offer it for this trim);
* no ISBNs yet, so the EPUB/PDF ISBN fields stay empty.
