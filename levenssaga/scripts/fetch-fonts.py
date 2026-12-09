#!/usr/bin/env python3
"""Rebuild the locally hosted reader fonts.

The script reads every character used by the site, asks Google Fonts for WOFF2
files that contain only those characters, stores the files in the theme, and
writes the @font-face rules. It also stores the matching font licences.

Run from the site root:
    python scripts/fetch-fonts.py
"""
from __future__ import annotations

import hashlib
import html
import re
import subprocess
import urllib.error
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = ROOT / "themes" / "sagaoflife" / "static" / "fonts"
SCSS = ROOT / "themes" / "sagaoflife" / "assets" / "sass" / "_font-faces.scss"
LICENSES = ROOT / "FONT-LICENSES.md"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36"

# key: (Google Fonts family query, visible name, Google Fonts repo folder, repo slug)
FONTS = {
    "baskerville": ("Libre+Baskerville:ital,wght@0,400;0,700;1,400", "Libre Baskerville", "ofl", "librebaskerville"),
    "garamond": ("EB+Garamond:ital,wght@0,400;0,700;1,400", "EB Garamond", "ofl", "ebgaramond"),
    "merriweather": ("Merriweather:ital,wght@0,400;0,700;1,400", "Merriweather", "ofl", "merriweather"),
    "caslon": ("Libre+Caslon+Text:ital,wght@0,400;0,700;1,400", "Libre Caslon Text", "ofl", "librecaslontext"),
    "roboto-serif": ("Roboto+Serif:ital,wght@0,400;0,700;1,400", "Roboto Serif", "ofl", "robotoserif"),
    "vollkorn": ("Vollkorn:ital,wght@0,400;0,700;1,400", "Vollkorn", "ofl", "vollkorn"),
    "literata": ("Literata:ital,wght@0,400;0,700;1,400", "Literata", "ofl", "literata"),
    "imfell": ("IM+Fell+English:ital@0;1", "IM Fell English", "ofl", "imfellenglish"),
    "merriweather-sans": ("Merriweather+Sans:ital,wght@0,400;0,700;1,400", "Merriweather Sans", "ofl", "merriweathersans"),
    "cabin": ("Cabin:ital,wght@0,400;0,700;1,400", "Cabin", "ofl", "cabin"),
    "open-sans": ("Open+Sans:ital,wght@0,400;0,700;1,400", "Open Sans", "ofl", "opensans"),
    "roboto": ("Roboto:ital,wght@0,400;0,700;1,400", "Roboto", "apache", "roboto"),
    "bellota-text": ("Bellota+Text:ital,wght@0,700;1,700", "Bellota Text", "ofl", "bellotatext"),
    "balsamiq-sans": ("Balsamiq+Sans:ital,wght@0,400;0,700;1,400", "Balsamiq Sans", "ofl", "balsamiqsans"),
    "grandstander": ("Grandstander:ital,wght@0,400;0,700;1,400", "Grandstander", "ofl", "grandstander"),
    "nunito": ("Nunito:ital,wght@0,500;0,800;1,500", "Nunito", "ofl", "nunito"),
    "mali": ("Mali:ital,wght@0,500;0,700;1,500", "Mali", "ofl", "mali"),
    "comic-neue": ("Comic+Neue:ital,wght@0,400;0,700;1,400", "Comic Neue", "ofl", "comicneue"),
    "bellota": ("Bellota:ital,wght@0,700;1,700", "Bellota", "ofl", "bellota"),
    "overlock": ("Overlock:ital,wght@0,400;0,700;1,400", "Overlock", "ofl", "overlock"),
    "simonetta": ("Simonetta:ital,wght@0,400;0,900;1,400", "Simonetta", "ofl", "simonetta"),
}


def site_text() -> str:
    chars = set()
    for folder in (
        ROOT / "content",
        ROOT / "themes" / "sagaoflife" / "i18n",
        ROOT / "themes" / "sagaoflife" / "layouts",
    ):
        for path in folder.rglob("*"):
            if path.suffix.lower() not in {".md", ".toml", ".html", ".ts", ".scss"}:
                continue
            try:
                chars.update(html.unescape(path.read_text(encoding="utf-8")))
            except UnicodeDecodeError:
                pass
    # Controls and markup-only characters are not needed in a reading font.
    chars.update(chr(code) for code in range(32, 127))
    chars.difference_update("\r\n\t")
    return "".join(sorted(chars))


def get(url: str) -> bytes:
    # curl is used instead of urllib because some Windows Python builds fail
    # the TLS handshake with fonts.gstatic.com.
    result = subprocess.run(
        ["curl", "-fsSL", "--retry", "4", "--retry-delay", "1", "-A", UA, url],
        capture_output=True,
        timeout=90,
    )
    if result.returncode != 0:
        raise urllib.error.URLError(result.stderr.decode("utf-8", "replace")[:300])
    return result.stdout


def font_css(family_query: str, text: str) -> str:
    url = (
        "https://fonts.googleapis.com/css2?family="
        + family_query
        + "&display=swap&text="
        + urllib.parse.quote(text, safe="")
    )
    return get(url).decode("utf-8")


def parse_faces(css: str) -> list[dict]:
    faces = []
    for body in re.findall(r"@font-face\s*\{(.*?)\}", css, re.S):
        family = re.search(r"font-family:\s*['\"]([^'\"]+)['\"]", body)
        style = re.search(r"font-style:\s*([^;]+)", body)
        weight = re.search(r"font-weight:\s*([^;]+)", body)
        src = re.search(r"src:\s*url\(([^)]+)\)", body)
        unicode_range = re.search(r"unicode-range:\s*([^;]+)", body)
        if not (family and style and weight and src):
            continue
        faces.append(
            {
                "family": family.group(1).strip(),
                "style": style.group(1).strip(),
                "weight": weight.group(1).strip(),
                "url": src.group(1).strip(),
                "unicode_range": (unicode_range.group(1).strip() if unicode_range else ""),
            }
        )
    return faces


def save_license(key: str, folder: str, slug: str, family: str) -> str:
    candidates = [
        f"https://raw.githubusercontent.com/google/fonts/main/{folder}/{slug}/OFL.txt",
        f"https://raw.githubusercontent.com/google/fonts/main/{folder}/{slug}/LICENSE.txt",
        f"https://raw.githubusercontent.com/google/fonts/main/ofl/{slug}/OFL.txt",
        f"https://raw.githubusercontent.com/google/fonts/main/apache/{slug}/LICENSE.txt",
    ]
    for url in candidates:
        try:
            data = get(url)
            if data and b"404" not in data[:50]:
                (FONT_DIR / "licenses").mkdir(parents=True, exist_ok=True)
                (FONT_DIR / "licenses" / f"{key}.txt").write_bytes(data)
                return url
        except Exception:
            continue
    return f"https://fonts.google.com/specimen/{urllib.parse.quote(family)}/license"


def main() -> None:
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    chars = site_text()
    (ROOT / ".font-characters.txt").write_text(chars, encoding="utf-8")
    print("characters:", len(chars))

    blocks = [
        "// Generated by scripts/fetch-fonts.py. Do not edit by hand.",
        "// The files contain only the glyphs used by this site. Licences are in",
        "// FONT-LICENSES.md and themes/sagaoflife/static/fonts/licenses/.",
        "",
    ]
    rows = []

    for key, (query, family, folder, slug) in FONTS.items():
        print("fetching", family, "...", flush=True)
        css = font_css(query, chars)
        faces = parse_faces(css)
        if not faces:
            raise RuntimeError(f"No faces returned for {family}")
        blocks.append(f"// {family}")
        for face in faces:
            data = get(face["url"])
            digest = hashlib.sha1(data).hexdigest()[:10]
            name = f"{key}-{face['weight']}-{face['style']}-{digest}.woff2"
            target = FONT_DIR / key / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                target.write_bytes(data)
            # A text subset is already exact; keep the returned range so a
            # missing glyph falls back to Georgia instead of showing .notdef.
            unicode_line = f"  unicode-range: {face['unicode_range']};\n" if face["unicode_range"] else ""
            blocks.append(
                "@font-face {\n"
                f"  font-family: \"{face['family']}\";\n"
                f"  font-style: {face['style']};\n"
                f"  font-weight: {face['weight']};\n"
                "  font-display: swap;\n"
                f"  src: url(\"/fonts/{key}/{name}\") format(\"woff2\");\n"
                f"{unicode_line}"
                "}\n"
            )
        license_url = save_license(key, folder, slug, family)
        rows.append((family, key, len(faces), license_url))
        print(" ", len(faces), "faces")

    SCSS.write_text("\n".join(blocks), encoding="utf-8")
    lines = [
        "# Font licences",
        "",
        "The reader fonts are stored in `themes/sagaoflife/static/fonts/`.",
        "Each file is a WOFF2 subset containing only the characters used by this site.",
        "The original licences are stored next to the files under `fonts/licenses/`.",
        "",
        "| Font | Local folder | Files | Licence source |",
        "| --- | --- | --- | --- |",
    ]
    for family, key, count, license_url in rows:
        lines.append(f"| {family} | `{key}` | {count} | {license_url} |")
    lines += [
        "",
        "The default Gentium Book Plus and Camelot Caps files are self-hosted in",
        "`themes/sagaoflife/static/css/`.",
        "",
        "Regenerate after adding new characters or stories:",
        "",
        "```bash",
        "python scripts/fetch-fonts.py",
        "```",
    ]
    LICENSES.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
