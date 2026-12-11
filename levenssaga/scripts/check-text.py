#!/usr/bin/env python3
"""Spelling and grammar check for the story text.

A story is skipped when its `_index.md` sets `reviewed: true`. Stories with
`reviewed: false` or with no `reviewed` field are checked, so a normal run only
touches the stories that still need a look.

Spelling uses Hunspell dictionaries (English and Dutch) through `spylls`.
Grammar uses a local LanguageTool server. Both parts are optional:

    python scripts/check-text.py --list
    python scripts/check-text.py
    python scripts/check-text.py --lang nl --no-grammar
    python scripts/check-text.py --story the-planeaters
    python scripts/check-text.py --all

Run through scripts/check-text.sh so the paths are resolved from the repo root.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
LANGS = ("en", "nl")
CACHE = Path(os.environ.get("SAGA_CHECK_CACHE") or (Path.home() / ".cache" / "saga-textcheck"))
DICT_URL = "https://raw.githubusercontent.com/wooorm/dictionaries/main/dictionaries/{lang}/index.{ext}"

# The Dutch rules that describe a real language error. The other Dutch rules
# comment on style or word choice and give too much noise for prose.
NL_KEEP_CATEGORIES = {
    "CONSTRUCTIEFOUT",
    "CONGRUENTIE",
    "VORMFOUTEN",
    "REPETITIONS",
    "CONFUSED_WORDS",
    "GRAMMAR",
    "BE_NL",
    "MOM__GRAMMAR__CONSTITUENT_AGREEMENT__NOUN_PHRASE",
}
NL_KEEP_RULES = {
    "HET_FIETS",
    "DIE_DAT",
    "HUN_ALS_ONDERWERP",
    "HUN_HEBBEN",
    "MULTITOKEN_SPELLING",
    "DUBBEL_WOORD",
}
SKIP_CATEGORIES = "STYLE,PUNCTUATION,TYPOGRAPHY,REDUNDANCY,COLLOCATIONS"

WORD_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ]+(?:['’\-][A-Za-zÀ-ÖØ-öø-ÿ]+)*")


def fail(message: str) -> "NoReturn":
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def split_page(text: str) -> tuple[dict[str, str], str]:
    """Return the frontmatter values and the body of a markdown page."""
    text = text.lstrip("\ufeff")
    if not text.startswith("---"):
        return {}, text
    lines = text.splitlines(keepends=True)
    for number, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            data: dict[str, str] = {}
            for row in lines[1:number]:
                match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", row)
                if not match:
                    continue
                value = match.group(2).strip()
                if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                    value = value[1:-1]
                data[match.group(1)] = value
            return data, "".join(lines[number + 1:])
    return {}, text


def clean_line(line: str) -> str:
    line = re.sub(r"\{\{[<%].*?[%>]\}\}", " ", line)
    line = re.sub(r"https?://\S+", " ", line)
    line = re.sub(r"\]\([^)]*\)", "] ", line)
    line = re.sub(r"`[^`]*`", " ", line)
    line = re.sub(r"^#{1,6}\s*", "", line)
    line = re.sub(r"[*_~#>|]", " ", line)
    return line.replace("&nbsp;", " ")


NAME_FIELDS = ("character", "godlink", "refers")


def collect_names(langs: list[str]) -> set[str]:
    """Collect the names the site already declares as characters or places."""
    names = set()
    for lang in langs:
        base = CONTENT / lang / "books"
        for index in sorted(base.glob("*/*/_index.md")):
            meta, _ = split_page(read(index))
            values = [meta.get(field, "") for field in NAME_FIELDS]
            values.append(meta.get("title", ""))
            for value in values:
                for word in WORD_RE.findall(value):
                    names.add(word.lower())
    return names


def collect_stories(lang: str) -> list[dict]:
    stories = []
    base = CONTENT / lang / "books"
    if not base.is_dir():
        return stories
    for index in sorted(base.glob("*/*/_index.md")):
        meta, _ = split_page(read(index))
        if not meta.get("title"):
            continue
        folder = index.parent
        # Story text is _index.md plus the chapters. notes.md, outline.md and
        # print.md are scratch files and are not part of the story.
        files = sorted(
            p for p in folder.glob("*.md")
            if p.name == "_index.md" or p.name.startswith("chapter-")
        )
        stories.append(
            {
                "lang": lang,
                "slug": folder.name,
                "cycle": folder.parent.name,
                "title": meta.get("title", ""),
                "reviewed": meta.get("reviewed", "").strip().lower(),
                "folder": folder,
                "files": files,
            }
        )
    return stories


def is_reviewed(story: dict) -> bool:
    return story["reviewed"] == "true"


def ensure_dictionary(lang: str, folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for ext in ("aff", "dic"):
        target = folder / f"{lang}.{ext}"
        if target.is_file() and target.stat().st_size > 0:
            continue
        url = DICT_URL.format(lang=lang, ext=ext)
        print(f"Downloading {url} ...", file=sys.stderr)
        for attempt in range(3):
            try:
                request = urllib.request.Request(url, headers={"User-Agent": "saga-check"})
                with urllib.request.urlopen(request, timeout=120) as response:
                    data = response.read()
                if not data:
                    raise OSError("empty file")
                target.write_bytes(data)
                break
            except (urllib.error.URLError, OSError) as error:
                if attempt == 2:
                    fail(f"could not download {url}: {error}")
                time.sleep(2)
    return folder


def load_dictionaries(langs: list[str], folder: Path) -> dict:
    try:
        from spylls.hunspell import Dictionary
    except ImportError:
        fail("spylls is missing. Install it with: pip install spylls")
    dictionaries = {}
    for lang in langs:
        ensure_dictionary(lang, folder)
        dictionaries[lang] = Dictionary.from_files(str(folder / lang))
    return dictionaries


def known(dictionary, word: str) -> bool:
    try:
        return bool(dictionary.lookup(word))
    except Exception:
        return False


def word_ok(dictionary, token: str) -> bool:
    word = token.strip("'’-")
    if not word or any(ch.isdigit() for ch in word):
        return True
    if known(dictionary, word):
        return True
    possessive = re.match(r"^(.*?)['’]s$", word)
    if possessive and known(dictionary, possessive.group(1)):
        return True
    contraction = re.match(r"^(.*?)['’](t|re|ve|ll|d|m)$", word)
    if contraction and known(dictionary, contraction.group(1)):
        return True
    if "-" in word:
        parts = [part for part in word.split("-") if part]
        if parts and all(known(dictionary, part) or known(dictionary, part.lower()) for part in parts):
            return True
    return False


def spelling_hits(story: dict, path: Path, body: str, dictionary, names: set[str]) -> list[dict]:
    hits = []
    for number, raw in enumerate(body.splitlines(), 1):
        line = clean_line(raw)
        for match in WORD_RE.finditer(line):
            token = match.group(0)
            if token.lower() in names or word_ok(dictionary, token):
                continue
            hits.append(
                {
                    "kind": "spelling",
                    "file": path,
                    "line": number,
                    "bad": token,
                    "rule": "",
                    "suggestions": [],
                    "context": line[max(0, match.start() - 60):match.end() + 60].strip(),
                }
            )
    return hits


def text_blocks(body: str) -> list[tuple[int, str]]:
    """Return runs of text as (first line number, text), split to a safe size."""
    blocks: list[tuple[int, str]] = []
    current: list[str] = []
    first = 0
    for number, raw in enumerate(body.splitlines(), 1):
        line = clean_line(raw).rstrip()
        if not line.strip():
            if current:
                blocks.append((first, "\n".join(current)))
                current = []
            continue
        if not current:
            first = number
        current.append(line)
    if current:
        blocks.append((first, "\n".join(current)))

    # Short blocks keep LanguageTool fast; very long blocks slow it down a lot.
    result = []
    for first, text in blocks:
        while len(text) > 5000:
            cut = text.rfind("\n", 0, 5000)
            cut = cut if cut > 0 else 5000
            result.append((first, text[:cut]))
            first += text[:cut].count("\n")
            text = text[cut:].lstrip("\n")
            if text.startswith("\n"):
                first += 1
        if text.strip():
            result.append((first, text))
    return result


class LanguageTool:
    def __init__(self, folder: Path, java: Path, port: int = 8081):
        self.folder = folder
        self.java = java
        self.port = port
        self.process: subprocess.Popen | None = None

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}/v2/check"

    def start(self) -> bool:
        jar = self.folder / "languagetool-server.jar"
        if not jar.is_file():
            print(f"Grammar check skipped: {jar} not found.", file=sys.stderr)
            return False
        try:
            self.process = subprocess.Popen(
                [str(self.java), "-cp", str(jar), "org.languagetool.server.HTTPServer",
                 "--port", str(self.port), "--allow-origin"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError as error:
            print(f"Grammar check skipped: cannot start Java ({error}).", file=sys.stderr)
            return False
        deadline = time.time() + 120
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/v2/languages", timeout=5):
                    return True
            except (urllib.error.URLError, OSError):
                if self.process.poll() is not None:
                    break
                time.sleep(1)
        print("Grammar check skipped: LanguageTool did not start.", file=sys.stderr)
        self.stop()
        return False

    def stop(self) -> None:
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=20)
            except subprocess.TimeoutExpired:
                self.process.kill()

    def check(self, text: str, lang: str) -> list[dict]:
        fields = {
            "text": text,
            "language": "en-US" if lang == "en" else "nl",
            "level": "picky",
            "enabledOnly": "false",
            "disabledCategories": SKIP_CATEGORIES,
            "maxCheckTimeMillis": "60000",
        }
        data = urllib.parse.urlencode(fields).encode()
        request = urllib.request.Request(self.url, data=data)
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=180) as response:
                    return json.loads(response.read().decode("utf-8")).get("matches", [])
            except (urllib.error.URLError, OSError, ValueError) as error:
                if attempt == 2:
                    raise
                print(f"  retry after error: {error}", file=sys.stderr)
                time.sleep(3)
        return []


def grammar_hits(path: Path, body: str, lang: str, tool: LanguageTool) -> list[dict]:
    hits = []
    for first, block in text_blocks(body):
        for match in tool.check(block, lang):
            rule = match["rule"]
            if lang == "nl" and not (
                rule["category"]["id"] in NL_KEEP_CATEGORIES or rule["id"] in NL_KEEP_RULES
            ):
                continue
            offset = match["offset"]
            length = match["length"]
            start = max(0, offset - 70)
            end = offset + length + 70
            hits.append(
                {
                    "kind": "grammar",
                    "file": path,
                    "line": first + block.count("\n", 0, offset),
                    "bad": block[offset:offset + length],
                    "rule": rule["id"],
                    "suggestions": [item["value"] for item in match.get("replacements", [])][:3],
                    "context": block[start:end].replace("\n", " ").strip(),
                }
            )
    return hits


def find_java(value: str | None, tool_folder: Path) -> Path | None:
    candidates = []
    if value:
        candidates.append(Path(value))
    if os.environ.get("JAVA"):
        candidates.append(Path(os.environ["JAVA"]))
    if shutil.which("java"):
        candidates.append(Path(shutil.which("java")))
    for base in (tool_folder, tool_folder.parent):
        for pattern in ("jre/*/bin/java", "jre/*/bin/java.exe", "*/bin/java.exe"):
            candidates.extend(sorted(base.glob(pattern)))
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def relative(path: Path) -> str:
    try:
        return path.relative_to(CONTENT).as_posix()
    except ValueError:
        return str(path)


def shorten(context: str, limit: int = 110) -> str:
    context = " ".join(context.split())
    return context[: limit - 1] + "…" if len(context) > limit else context


def print_report(checked: list[dict], results: dict, skipped: list[dict]) -> None:
    spelling_total = 0
    spelling_words = 0
    grammar_total = 0
    for story in checked:
        key = f"{story['lang']}/{story['cycle']}/{story['slug']}"
        hits = results.get(key, [])
        print(f"\n== {key}  ({story['title']})")
        if not hits:
            print("   nothing found")
            continue

        words: dict[str, list[dict]] = {}
        for hit in hits:
            if hit["kind"] == "spelling":
                words.setdefault(hit["bad"].lower(), []).append(hit)
        spelling_words += len(words)
        for word in sorted(words, key=lambda item: (-len(words[item]), item)):
            group = words[word]
            spelling_total += len(group)
            first = group[0]
            print(f"   spelling {word!r} ({len(group)}x) e.g. {first['file'].name}:{first['line']}")
            print(f"            …{shorten(first['context'])}…")

        for hit in hits:
            if hit["kind"] != "grammar":
                continue
            grammar_total += 1
            detail = hit["bad"]
            if hit["suggestions"]:
                detail += " -> " + " / ".join(hit["suggestions"])
            print(f"   grammar  [{hit['rule']}] {detail}  ({hit['file'].name}:{hit['line']})")
            print(f"            …{shorten(hit['context'])}…")
    print()
    print(f"Skipped {len(skipped)} stories with reviewed: true.")
    print(f"Checked {len(checked)} stories, {sum(len(s['files']) for s in checked)} files.")
    print(f"Spelling: {spelling_total} hit(s) in {spelling_words} word(s).")
    print(f"Grammar: {grammar_total} remark(s).")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Spelling and grammar check for the stories that are not reviewed yet.",
        epilog="A story counts as reviewed when its _index.md has reviewed: true. "
               "Use --all to check every story again.",
    )
    parser.add_argument("--lang", action="append", help="language to check (repeatable or comma separated; default both)")
    parser.add_argument("--story", action="append", help="story slug or title (repeatable or comma separated)")
    parser.add_argument("--all", action="store_true", help="also check stories with reviewed: true")
    parser.add_argument("--list", action="store_true", help="list the stories to check, then exit")
    parser.add_argument("--no-spelling", action="store_true", help="skip the spelling check")
    parser.add_argument("--no-grammar", action="store_true", help="skip the grammar check")
    parser.add_argument("--languagetool", help="folder of a LanguageTool download (holds languagetool-server.jar)")
    parser.add_argument("--java", help="path to the java executable")
    parser.add_argument("--dict-dir", help=f"folder with the Hunspell dictionaries (default {CACHE / 'dict'})")
    parser.add_argument("--port", type=int, default=8081, help="port for the LanguageTool server (default 8081)")
    args = parser.parse_args()

    for key in ("lang", "story"):
        values = getattr(args, key)
        if values:
            merged = []
            for value in values:
                merged.extend(part.strip() for part in value.split(",") if part.strip())
            setattr(args, key, merged)

    langs = list(dict.fromkeys(args.lang or LANGS))
    unknown = [lang for lang in langs if lang not in LANGS]
    if unknown:
        parser.error(f"unknown language: {', '.join(unknown)} (choose from {', '.join(LANGS)})")

    stories = [story for lang in langs for story in collect_stories(lang)]
    if args.story:
        wanted = {part.lower() for part in args.story}
        stories = [
            story for story in stories
            if story["slug"].lower() in wanted or story["title"].lower() in wanted
        ]
        if not stories:
            fail("the story filter matched no stories")

    skipped = [story for story in stories if is_reviewed(story) and not args.all]
    checked = [story for story in stories if story not in skipped]

    if args.list:
        print(f"Skip {len(skipped)} story/stories with reviewed: true:")
        for story in skipped:
            print(f"  - {story['lang']}/{story['cycle']}/{story['slug']}  ({story['title']})")
        print(f"Check {len(checked)} story/stories:")
        for story in checked:
            value = story["reviewed"] or "missing"
            print(f"  + {story['lang']}/{story['cycle']}/{story['slug']}  ({story['title']}) [reviewed: {value}]")
        return

    if not checked:
        print(f"Nothing to check: all {len(skipped)} selected stories have reviewed: true.")
        print("Use --all to check them again.")
        return

    names = collect_names(list({story["lang"] for story in checked}))
    dictionaries = {}
    if not args.no_spelling:
        dictionaries = load_dictionaries([story["lang"] for story in checked], Path(args.dict_dir) if args.dict_dir else CACHE / "dict")

    tool = None
    if not args.no_grammar:
        folder = Path(args.languagetool) if args.languagetool else Path(os.environ.get("LANGUAGETOOL", ""))
        if not folder or not folder.is_dir():
            print("Grammar check skipped: pass --languagetool <folder> to enable it.", file=sys.stderr)
            folder = None
        if folder:
            java = find_java(args.java, folder)
            if java is None:
                print("Grammar check skipped: no java found (pass --java <path>).", file=sys.stderr)
            else:
                tool = LanguageTool(folder, java, args.port)
                if not tool.start():
                    tool = None

    results: dict[str, list[dict]] = {}
    try:
        for story in checked:
            key = f"{story['lang']}/{story['cycle']}/{story['slug']}"
            print(f"Checking {key} ...", file=sys.stderr, flush=True)
            hits = []
            for path in story["files"]:
                print(f"  {path.name}", file=sys.stderr, flush=True)
                _, body = split_page(read(path))
                if dictionaries:
                    hits.extend(spelling_hits(story, path, body, dictionaries[story["lang"]], names))
                if tool is not None:
                    hits.extend(grammar_hits(path, body, story["lang"], tool))
            hits.sort(key=lambda hit: (hit["file"].name, hit["line"]))
            results[key] = hits
    finally:
        if tool is not None:
            tool.stop()

    print_report(checked, results, skipped)


if __name__ == "__main__":
    main()
