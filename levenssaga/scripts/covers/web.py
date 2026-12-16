"""A local web tool for the cover pipeline.

    scripts/make-covers-web.sh

Open http://127.0.0.1:8765/ . The page shows one bundle, its page count and the
spine width for the chosen edition. The Generate button calls the same
`covers` package as the command line, so the two cannot drift apart.
"""

from __future__ import annotations

import argparse
import html
import json
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import cli, data, pricing, render, spec

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cover workshop — The Saga of Life</title>
<style>
  :root { color-scheme: dark; --ink: #f5ebd6; --dim: #b8ae98; --bg: #171713; --panel: #23231d; --line: #3d3a2e; --accent: #e3e83b; }
  * { box-sizing: border-box; }
  body { margin: 0; padding: 2rem; background: var(--bg); color: var(--ink); font-family: Georgia, "Times New Roman", serif; line-height: 1.45; }
  main { max-width: 980px; margin: 0 auto; }
  h1 { margin: 0 0 .3rem; font-size: 2rem; font-weight: normal; }
  p.lead { margin: 0 0 2rem; color: var(--dim); }
  form, section.card { background: var(--panel); border: 1px solid var(--line); border-radius: 6px; padding: 1.4rem; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 1rem; }
  label { display: block; font-size: .85rem; letter-spacing: .03em; color: var(--dim); margin-bottom: .35rem; }
  select, input[type=number], input[type=range] { width: 100%; padding: .5rem; background: #12120f; color: var(--ink); border: 1px solid var(--line); border-radius: 4px; font: inherit; }
  fieldset { border: 0; margin: 1rem 0 0; padding: 0; }
  legend { color: var(--dim); font-size: .85rem; margin-bottom: .4rem; }
  .checks { display: flex; gap: 1.4rem; flex-wrap: wrap; }
  .checks label { display: flex; align-items: center; gap: .4rem; color: var(--ink); margin: 0; }
  button { margin-top: 1.4rem; padding: .7rem 1.4rem; background: var(--accent); color: #171713; border: 0; border-radius: 4px; font: inherit; font-weight: bold; cursor: pointer; }
  button:hover { filter: brightness(1.08); }
  #settings { margin-top: 1.4rem; }
  table { width: 100%; border-collapse: collapse; font-size: .92rem; }
  th, td { text-align: left; padding: .45rem .6rem; border-bottom: 1px solid var(--line); vertical-align: top; }
  th { color: var(--dim); font-weight: normal; }
  .hint { color: var(--dim); font-size: .85rem; margin-top: .7rem; }
  code { color: var(--accent); }
  .error { color: #ff9a9a; }
  ul.files { padding-left: 1.2rem; }
</style>
</head>
<body>
<main>
  <h1>Cover workshop</h1>
  <p class="lead">Front cover, paperback wraparound and hardcover wraparound. The files go to <code>deliverables/&lt;bundle&gt;/&lt;lang&gt;/</code>.</p>
  <form method="post" action="/generate">
    <div class="grid">
      <div>
        <label for="bundle">Bundle</label>
        <select id="bundle" name="bundle">{{BUNDLES}}</select>
      </div>
      <div>
        <label for="platform">Print platform</label>
        <select id="platform" name="platform">
          <option value="kdp">Amazon KDP</option>
          <option value="d2d">Draft2Digital (paperback only)</option>
        </select>
      </div>
      <div>
        <label for="paper">Paper</label>
        <select id="paper" name="paper">
          <option value="cream">Cream (Draft2Digital)</option>
          <option value="groundwood">Groundwood (climate-friendly, KDP paperback)</option>
          <option value="white">White</option>
        </select>
      </div>
      <div>
        <label for="pages">Page count (empty: read the manifest)</label>
        <input id="pages" name="pages" type="number" min="1" placeholder="from the export">
      </div>
      <div>
        <label for="variant">Background variant</label>
        <select id="variant" name="variant">
          <option value="">Automatic from the time period</option>
          {{VARIANTS}}
        </select>
      </div>
      <div>
        <label for="opacity">Texture overlay opacity: <span id="opacityValue">1.0</span></label>
        <input id="opacity" name="opacity" type="range" min="0" max="1" step="0.05" value="1">
      </div>
    </div>
    <fieldset>
      <legend>Languages</legend>
      <div class="checks">
        <label><input type="checkbox" name="lang" value="en" checked> English</label>
        <label><input type="checkbox" name="lang" value="nl"> Dutch</label>
      </div>
    </fieldset>
    <fieldset>
      <legend>Editions</legend>
      <div class="checks">
        <label><input type="checkbox" name="edition" value="front" checked> Front cover</label>
        <label><input type="checkbox" name="edition" value="paperback"> Paperback wraparound</label>
        <label><input type="checkbox" name="edition" value="hardcover"> Hardcover wraparound</label>
      </div>
    </fieldset>
    <button type="submit">Generate files</button>
    <p class="hint">A wraparound needs the interior PDF. Export it first, or type a page count above.</p>
  </form>

  <section class="card" id="settings">
    <p class="hint">Choose a bundle to see its page count, spine width and price.</p>
  </section>
</main>
<script>
  const form = document.querySelector("form");
  const settings = document.getElementById("settings");
  const opacity = document.getElementById("opacity");
  const opacityValue = document.getElementById("opacityValue");
  opacity.addEventListener("input", () => { opacityValue.textContent = opacity.value; });

  async function refresh() {
    const bundle = document.getElementById("bundle").value;
    const lang = [...document.querySelectorAll("input[name=lang]:checked")].map(x => x.value)[0] || "en";
    const editions = [...document.querySelectorAll("input[name=edition]:checked")].map(x => x.value);
    const platform = document.getElementById("platform").value;
    const paper = document.getElementById("paper").value;
    const pages = document.getElementById("pages").value;
    const query = new URLSearchParams({ bundle, lang, editions: editions.join(","), platform, paper, pages });
    const response = await fetch("/api/settings?" + query.toString());
    const data = await response.json();
    if (!data.rows.length) { settings.innerHTML = '<p class="hint">No settings yet.</p>'; return; }
    let table = '<table><thead><tr><th>Language</th><th>Edition</th><th>Pages</th><th>Spine</th><th>Cover</th><th>Minimum price</th><th>Royalty at suggested</th></tr></thead><tbody>';
    for (const row of data.rows) {
      table += `<tr><td>${row.lang}</td><td>${row.edition}</td><td>${row.pages || "—"}</td><td>${row.spine || "—"}</td><td>${row.cover || "—"}</td><td>${row.minimum || "—"}</td><td>${row.royalty || "—"}</td></tr>`;
    }
    table += "</tbody></table>";
    settings.innerHTML = table + '<p class="hint">Spine and cover sizes are in inches. Prices are in US dollars. Confirm them in the platform calculator before you upload.</p>';
    if (data.warnings.length) {
      settings.innerHTML += '<p class="hint error">' + data.warnings.join("<br>") + "</p>";
    }
  }

  form.addEventListener("change", refresh);
  document.getElementById("bundle").addEventListener("change", refresh);
  refresh();
</script>
</body>
</html>
"""

RESULT = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Cover files</title>
<style>body{margin:0;padding:2rem;background:#171713;color:#f5ebd6;font-family:Georgia,serif}main{max-width:820px;margin:0 auto}a{color:#e3e83b}li{margin:.3rem 0}code{color:#e3e83b}</style>
</head><body><main>
<h1>Made</h1>
<ul class="files">{FILES}</ul>
<p><a href="/">Back to the workshop</a></p>
</main></body></html>
"""


def _bundle_options() -> str:
    rows = data.bundles_overview()
    options = []
    for bundle in rows:
        options.append(
            f'<option value="{html.escape(bundle["slug"])}">'
            f'{bundle["number"]:03d} — {html.escape(bundle["title"])}</option>'
        )
    return "\n".join(options)


def _variant_options(config: dict) -> str:
    return "\n".join(
        f'<option value="{name}">{name}</option>' for name in config["front"]["backgrounds"]
    )


def _money(value: float) -> str:
    return f"${value:,.2f}"


class Handler(BaseHTTPRequestHandler):
    config: dict = {}

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        sys.stderr.write("%s\n" % (format % args))

    def _send(self, body: str, status: int = 200, content_type: str = "text/html") -> None:
        payload = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/settings":
            self._settings(urllib.parse.parse_qs(parsed.query))
            return
        page = PAGE.replace("{{BUNDLES}}", _bundle_options()).replace(
            "{{VARIANTS}}", _variant_options(self.config)
        )
        self._send(page)

    def _settings(self, query: dict) -> None:
        bundle_slug = (query.get("bundle") or [""])[0]
        lang = (query.get("lang") or ["en"])[0]
        editions = [item for item in ((query.get("editions") or ["front"])[0]).split(",") if item]
        platform = (query.get("platform") or ["kdp"])[0]
        paper = (query.get("paper") or ["cream"])[0]
        try:
            pages_override = int((query.get("pages") or ["0"])[0] or 0)
        except ValueError:
            pages_override = 0
        rows = []
        warnings = []
        if not bundle_slug:
            self._send(json.dumps({"rows": rows, "warnings": warnings}), content_type="application/json")
            return
        try:
            bundles = data.bundle_slugs(bundle_slug)
            if lang not in bundles:
                lang = next(iter(bundles))
            bundle = data.load_bundle(lang, bundles[lang])
            output = data.repo_path(self.config["paths"]["output"])
            pages = pages_override or data.page_count(output / bundle["key"], lang)
            for edition in editions:
                if edition == "front":
                    rows.append({
                        "lang": lang, "edition": "front", "pages": 0,
                        "spine": "—", "cover": "5.75 × 8.75", "minimum": "—", "royalty": "—",
                    })
                    continue
                if edition == "hardcover" and platform == "d2d":
                    warnings.append("Draft2Digital does not offer hardcover; that edition will be skipped.")
                    continue
                if not pages:
                    warnings.append(f"{bundle['key']} ({lang}) has no page count yet; export the interior first.")
                    continue
                details = spec.details(
                    platform, edition, pages,
                    self.config["book"]["trim_width_in"], self.config["book"]["trim_height_in"], paper,
                )
                preferred = (self.config.get("pricing") or {}).get(platform, {}).get(edition)
                report = pricing.report(platform, edition, pages, preferred=preferred)
                rows.append({
                    "lang": lang,
                    "edition": edition,
                    "pages": pages,
                    "spine": f"{details['spine_in']:.3f} in",
                    "cover": f"{details['width_in']:.3f} × {details['height_in']:.3f} in",
                    "minimum": _money(report["minimum_price"]),
                    "royalty": _money(report["royalty"]),
                })
                warnings.extend(f"{edition}: {warning}" for warning in details["warnings"])
        except Exception as error:  # noqa: BLE001
            warnings.append(str(error))
        self._send(json.dumps({"rows": rows, "warnings": warnings}), content_type="application/json")

    def do_POST(self) -> None:  # noqa: N802
        if urllib.parse.urlparse(self.path).path != "/generate":
            self._send("Not found", status=404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        fields = urllib.parse.parse_qs(self.rfile.read(length).decode("utf-8"))
        slug = (fields.get("bundle") or [""])[0]
        languages = fields.get("lang") or ["en"]
        editions = fields.get("edition") or ["front"]
        platform = (fields.get("platform") or ["kdp"])[0]
        paper = (fields.get("paper") or ["white"])[0]
        variant = (fields.get("variant") or [""])[0] or None
        try:
            pages = int((fields.get("pages") or [""])[0] or 0) or None
        except ValueError:
            pages = None
        try:
            opacity = float((fields.get("opacity") or ["1"])[0])
        except ValueError:
            opacity = None
        if not slug:
            self._send("No bundle given", status=400)
            return
        try:
            results = cli.generate(
                slug,
                languages,
                editions,
                platform,
                paper,
                pages,
                opacity,
                variant,
                None,
                self.config,
            )
        except SystemExit:
            self._send(RESULT.replace("{FILES}", '<li class="error">Failed. Read the terminal for the error.</li>'), status=500)
            return
        except Exception as error:  # noqa: BLE001
            self._send(RESULT.replace("{FILES}", f'<li class="error">{html.escape(str(error))}</li>'), status=500)
            return
        seen = []
        for path in results:
            try:
                relative = path.relative_to(data.REPO)
            except ValueError:
                relative = path
            item = f"<li><code>{html.escape(str(relative))}</code></li>"
            if item not in seen:
                seen.append(item)
        self._send(RESULT.replace("{FILES}", "\n".join(seen)))


def main() -> None:
    parser = argparse.ArgumentParser(prog="make-covers-web.sh", description="Local cover workshop.")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    Handler.config = data.load_config()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Cover workshop: http://{args.host}:{args.port}/")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
