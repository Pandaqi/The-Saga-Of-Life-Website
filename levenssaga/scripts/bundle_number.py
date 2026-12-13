#!/usr/bin/env python3
"""The single definition of a bundle's number.

A bundle is numbered by its cycle first, then by its pair of time periods:

    cycle 1, periods 1-2   -> 1
    cycle 1, periods 3-4   -> 2
    cycle 1, periods 5-6   -> 3
    cycle 1, periods 7-8   -> 4
    cycle 1, periods 9-10  -> 5
    cycle 2, periods 1-2   -> 6

The cycle number is the `weight` of its cycle page. The pair comes from the
time period of the bundle's stories, not from the bundle weight.

Bundles without stories yet (the upcoming group) and bundles in a cycle that
has no page are numbered after the known bundles, in weight order.

The website reads data/bundle_numbers.json, which this script writes. The
exporter and the cover pipeline import this module directly, so there is only
one implementation of the rule.

    scripts/write-bundle-numbers.sh            # show the table
    scripts/write-bundle-numbers.sh --write    # refresh the website data
    scripts/write-bundle-numbers.sh --check    # fail when the data is stale
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # levenssaga/
LANGS = ("en", "nl")
PAIRS_PER_CYCLE = 5
DATA_FILE = ROOT / "data" / "bundle_numbers.json"


def split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    text = text.lstrip("\ufeff")
    if not text.startswith("---"):
        return {}, text
    end = re.search(r"\n---\s*\n", text[3:])
    if not end:
        return {}, text
    raw = text[3:3 + end.start()]
    body = text[3 + end.end():]
    data: dict[str, str] = {}
    for line in raw.splitlines():
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not match:
            continue
        key, value = match.group(1), match.group(2).strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        data[key] = value
    return data, body


def read_page(path: Path) -> tuple[dict[str, str], str]:
    return split_frontmatter(path.read_text(encoding="utf-8"))


def as_int(value: str | None, default: int = 0) -> int:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower().replace("&", "and")).strip("-")


def _cycle_weights(lang: str) -> dict[str, int]:
    weights: dict[str, int] = {}
    base = ROOT / "content" / lang / "cycle"
    if not base.is_dir():
        return weights
    for index in sorted(base.glob("*/_index.md")):
        meta, _body = read_page(index)
        title = meta.get("title", "").strip().lower()
        if title:
            weights[title] = as_int(meta.get("weight"), 999)
    return weights


def _timeperiod_weight(lang: str, name: str) -> int:
    if not name:
        return 0
    page = ROOT / "content" / lang / "timeperiod" / slugify(name) / "_index.md"
    if not page.is_file():
        return 0
    meta, _body = read_page(page)
    return as_int(meta.get("weight"))


def _story_periods(lang: str) -> dict[str, list[int]]:
    grouped: dict[str, list[int]] = {}
    for index in (ROOT / "content" / lang / "books").glob("*/*/_index.md"):
        meta, _body = read_page(index)
        slug = meta.get("bundle", "").strip()
        if not slug:
            continue
        period = _timeperiod_weight(lang, meta.get("timeperiod", ""))
        if period:
            grouped.setdefault(slug, []).append(period)
    return grouped


def bundle_records(lang: str) -> list[dict]:
    """Every bundle of one language, with its number, in publication order."""
    cycles = _cycle_weights(lang)
    periods = _story_periods(lang)
    rows: list[dict] = []
    for index in (ROOT / "content" / lang / "bundle").glob("*/*/_index.md"):
        meta, _body = read_page(index)
        if not meta.get("bundle"):
            continue
        title = meta.get("title", "")
        if not title:
            continue
        cycle = meta.get("cycle", "").strip()
        rows.append({
            "slug": index.parent.name,
            "title": title,
            "cycle": cycle,
            "cycle_weight": cycles.get(cycle.lower()),
            "weight": as_int(meta.get("weight"), 999),
            "date": meta.get("date", ""),
            "periods": sorted(periods.get(index.parent.name, [])),
        })

    rows.sort(key=lambda row: (
        row["cycle_weight"] if row["cycle_weight"] is not None else 999,
        row["weight"],
        row["date"],
        row["title"],
    ))

    # The place of a bundle inside its own cycle. It is only a fallback for a
    # bundle whose stories (and time periods) are not written yet.
    rank: dict[str, int] = {}
    for row in sorted(rows, key=lambda item: (item["weight"], item["date"], item["title"])):
        cycle = row["cycle"].lower()
        rank[cycle] = rank.get(cycle, 0) + 1
        row["rank"] = rank[cycle]

    known: list[dict] = []
    unknown: list[dict] = []
    for row in rows:
        if row["cycle_weight"] is None:
            unknown.append(row)
            continue
        if row["periods"]:
            pair = (row["periods"][0] - 1) // 2 + 1
        else:
            pair = min(row["rank"], PAIRS_PER_CYCLE)
        row["pair"] = pair
        row["number"] = (row["cycle_weight"] - 1) * PAIRS_PER_CYCLE + pair
        known.append(row)

    # A bundle group that has no cycle page yet (the upcoming bundles) comes
    # after every known cycle, in weight order.
    highest = max((row["number"] for row in known), default=0)
    unknown.sort(key=lambda row: (row["weight"], row["date"], row["title"]))
    for offset, row in enumerate(unknown, start=1):
        row["pair"] = offset
        row["number"] = highest + offset

    rows.sort(key=lambda row: (row["number"], row["weight"], row["title"]))
    return rows


def bundle_numbers(lang: str) -> dict[str, int]:
    """The one function every other tool should call."""
    return {row["slug"]: row["number"] for row in bundle_records(lang)}


def bundle_number(lang: str, slug: str) -> int:
    return bundle_numbers(lang).get(slug, 0)


def bundle_record(lang: str, slug: str) -> dict:
    for row in bundle_records(lang):
        if row["slug"] == slug:
            return row
    return {}


def table() -> dict:
    result: dict = {
        "_rule": "cycle first, then time-period pairs: 1-2, 3-4, 5-6, 7-8, 9-10",
    }
    for lang in LANGS:
        result[lang] = {
            row["slug"]: {
                "number": row["number"],
                "title": row["title"],
                "cycle": row["cycle"],
                "cycle_number": row["cycle_weight"] or 0,
                "pair": row["pair"],
            }
            for row in bundle_records(lang)
        }
    return result


def _print_table() -> None:
    for lang in LANGS:
        print(f"=== {lang}")
        for row in bundle_records(lang):
            periods = ",".join(str(period) for period in row["periods"]) or "?"
            print(
                f"{row['number']:>3}  {row['cycle']:28}  "
                f"{row['slug']:34}  periods {periods:>5}  {row['title']}"
            )
        numbers = [row["number"] for row in bundle_records(lang)]
        duplicates = sorted({number for number in numbers if numbers.count(number) > 1})
        if duplicates:
            print(f"WARNING: duplicate numbers: {', '.join(map(str, duplicates))}", file=sys.stderr)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="write-bundle-numbers.sh",
        description="Compute the bundle numbers, or refresh the data file the website reads.",
    )
    parser.add_argument("--write", action="store_true", help=f"write {DATA_FILE.relative_to(ROOT.parent)}")
    parser.add_argument("--check", action="store_true", help="fail when the data file is out of date")
    args = parser.parse_args()

    current = table()
    if args.write:
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        DATA_FILE.write_text(json.dumps(current, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote {DATA_FILE.relative_to(ROOT.parent)}")
        return
    if args.check:
        stored = {}
        if DATA_FILE.is_file():
            stored = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        if stored != current:
            print(f"STALE: {DATA_FILE.relative_to(ROOT.parent)}", file=sys.stderr)
            raise SystemExit(1)
        print("Bundle numbers are up to date.")
        return
    _print_table()


if __name__ == "__main__":
    main()
