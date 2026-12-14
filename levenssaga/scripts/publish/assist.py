#!/usr/bin/env python3
"""Drive a store's book setup from the first page to the final review.

The assistant fills the fields, uploads the interior and the cover at the
right step, chooses the edition, language, series, categories and price, and
clicks Save and Continue. It stops on any page with a Publish, Release or
Submit button and never clicks that button. The only exception is the Submit
inside Draft2Digital's "Edit Book Metadata" dialog, which stores the shared
metadata and publishes nothing.

    scripts/publish/launch-chrome.sh kdp
    scripts/publish-json.sh rivers-conquerers
    python scripts/publish/assist.py rivers-conquerers --lang en --platform kdp --edition ebook
    python scripts/publish/assist.py rivers-conquerers --lang en --platform kdp --edition paperback
    python scripts/publish/assist.py rivers-conquerers --lang nl --platform kdp --edition hardcover

D2D does ebooks and paperbacks. The ebook flow creates the ebook and uploads the
EPUB and cover. The paperback flow opens that ebook, starts its print book and
uploads the interior and the D2D wraparound:

    python scripts/publish/assist.py rivers-conquerers --lang en --platform d2d --edition ebook
    python scripts/publish/assist.py rivers-conquerers --lang en --platform d2d --edition paperback

The default daily flow is one book in one language, all its editions:

    python scripts/publish/assist.py --next

The finished editions are saved in deliverables/.publish-state.json, so a
later run skips everything that already reached the review page. --status lists
every book, its editions and the next one, without opening the browser. A book
without a publish.json shows as `not built`. The run stops at once when a store
is signed out. Use --next-target to print the next
`slug lang`. --all fills every book and is only for special cases.

The selectors live in scripts/publish/selectors.json, because the stores
change their pages. Edit that file, not this script.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]  # levenssaga/
EXPORTS = BASE.parent / "deliverables"
sys.path.insert(0, str(BASE / "scripts"))
from covers import data as cover_data  # noqa: E402
DEFAULT_SELECTORS = Path(__file__).resolve().with_name("selectors.json")
STATE_FILE = EXPORTS / ".publish-state.json"
D2D_BOOKS = "https://draft2digital.com/book"
KDP_BOOKS = "https://kdp.amazon.com/en_US/bookshelf"
D2D_BISAC = {
    "fantasy": ("FIC009000", "FICTION / Fantasy / General"),
    "short stories": ("FIC029000", "FICTION / Short Stories (single author)"),
    "mythology": ("FIC010000", "FICTION / Fairy Tales, Folk Tales, Legends & Mythology"),
    "fairy tales": ("FIC010000", "FICTION / Fairy Tales, Folk Tales, Legends & Mythology"),
    "sagas": ("FIC008000", "FICTION / Sagas"),
    "action & adventure": ("FIC002000", "FICTION / Action & Adventure"),
}
D2D_METADATA_LINK = "Edit shared metadata and cover"
PLATFORM_EDITIONS = {
    "d2d": ("ebook", "paperback"),
    "kdp": ("ebook", "paperback", "hardcover"),
}
UPLOAD_FILES = (
    "interior_pdf",
    "epub",
    "cover_jpg",
    "paperback_wraparound_pdf",
    "d2d_paperback_wraparound_pdf",
    "hardcover_wraparound_pdf",
)
EDITION_FILES = {
    "paperback": ("interior_pdf", "paperback_wraparound_pdf"),
    "hardcover": ("interior_pdf", "hardcover_wraparound_pdf"),
    "ebook": ("epub", "cover_jpg"),
}
EDITION_LABEL = {
    "kdp": {"paperback": "Paperback", "hardcover": "Hardcover", "ebook": "Kindle eBook"},
    "d2d": {"paperback": "Paperback", "ebook": "Ebook"},
}
LANGUAGE_LABEL = {"en": "English", "nl": "Dutch"}
COVER_HINTS = ("cover", "book cover", "cover image", "upload cover", "cover design")
EPUB_HINTS = ("manuscript", "epub", "digital book", "book file", "upload your book")


def edition_files(platform: str, edition: str) -> tuple[str, ...]:
    """The files for one edition on one platform.

    D2D and KDP use different paperback wraps: the spine width is an estimate
    for each store, so each store gets its own file.
    """
    if platform == "d2d" and edition == "paperback":
        return ("interior_pdf", "d2d_paperback_wraparound_pdf")
    return EDITION_FILES[edition]
FORBIDDEN = re.compile(r"\b(publish|release|submit|confirm and publish|place order)\b", re.I)
CONTINUE = re.compile(r"\b(save and continue|save & continue|continue|next)\b", re.I)
INTERIOR_HINTS = (
    "print interior",
    "manuscript",
    "interior file",
    "upload your manuscript",
    "print book details",
    "print book description",
)
WRAP_HINTS = (
    "wraparound",
    "wrap around",
    "upload custom print",
    "upload a cover",
    "cover you already have",
    "cover image",
    "print cover",
)
INTERIOR_SKIP = ("print book inside", "print book price", "print book approval")


class NotLoggedIn(Exception):
    """The store session ended. Stop the whole run and keep the saved state."""


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def load_state() -> set[str]:
    """The editions that already reached the review page."""
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    return {str(item) for item in data} if isinstance(data, list) else set()


def save_state(done: set[str]) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(sorted(done), indent=2) + "\n", encoding="utf-8")


def job_key(job: tuple[str, str, str, str]) -> str:
    return ":".join(job)


def mark_done(done: set[str], job: tuple[str, str, str, str]) -> None:
    done.add(job_key(job))
    save_state(done)


def page_text(page) -> str:
    try:
        return page.locator("body").inner_text(timeout=8000).lower()
    except Exception:  # noqa: BLE001
        return ""


def load_publish(slug: str) -> tuple[Path, dict]:
    bundles = cover_data.bundle_slugs(slug)
    if not bundles:
        fail(f"bundle '{slug}' not found")
    key = cover_data.canonical_slug(next(iter(bundles.values())))
    path = EXPORTS / key / "publish.json"
    if not path.is_file():
        fail(f"no publish.json for '{slug}'. Run: scripts/publish-json.sh {slug}")
    return path, json.loads(path.read_text(encoding="utf-8"))


def field_values(entry: dict) -> dict[str, str]:
    isbn = entry.get("isbn") or {}
    prices = entry.get("prices") or {}
    series = entry.get("series") or {}
    print_options = entry.get("print") or {}
    language = entry.get("language") or ""
    return {
        "title": entry.get("title") or "",
        "subtitle": entry.get("subtitle") or "",
        "author": entry.get("author") or "",
        "description": entry.get("description") or "",
        "keywords": ", ".join(entry.get("keywords") or []),
        "language": LANGUAGE_LABEL.get(language, language),
        "isbn_paperback": isbn.get("paperback") or "",
        "isbn_hardcover": isbn.get("hardcover") or "",
        "price_ebook": str(prices.get("ebook") or ""),
        "price_paperback": str(prices.get("paperback") or ""),
        "price_hardcover": str(prices.get("hardcover") or ""),
        "series_title": series.get("title") or "",
        "series_number": str(series.get("number") or ""),
        "trim_size": print_options.get("trim_size") or "",
        "bleed": print_options.get("bleed") or "",
        "paper": print_options.get("paper") or "",
        "cover_finish": print_options.get("cover_finish") or "",
    }


def file_values(bundle_dir: Path, entry: dict) -> dict[str, Path]:
    files: dict[str, Path] = {}
    for name, relative in (entry.get("files") or {}).items():
        if relative and (bundle_dir / relative).is_file():
            files[name] = bundle_dir / relative
    return files


def fill_field(page, selectors: list[str], value: str) -> str | None:
    for selector in selectors:
        try:
            locator = page.locator(selector)
            count = locator.count()
        except Exception:  # noqa: BLE001  (bad selector in the config)
            continue
        for index in range(min(count, 4)):
            item = locator.nth(index)
            try:
                if not item.is_visible() or not item.is_enabled():
                    continue
                tag = item.evaluate("el => el.tagName.toLowerCase()")
                if tag == "select":
                    try:
                        item.select_option(value=value)
                    except Exception:  # noqa: BLE001
                        item.select_option(label=re.compile(re.escape(value), re.I))
                else:
                    item.fill(value)
                return selector
            except Exception:  # noqa: BLE001
                continue
    return None


def click_first(page, selectors: list[str]) -> str | None:
    for selector in selectors:
        try:
            locator = page.locator(selector)
            count = locator.count()
        except Exception:  # noqa: BLE001
            continue
        for index in range(min(count, 6)):
            item = locator.nth(index)
            try:
                if not item.is_visible() or not item.is_enabled():
                    continue
                item.click()
                return selector
            except Exception:  # noqa: BLE001
                continue
    return None


def choose_combo(page, selectors: list[str], label: str) -> str | None:
    """Pick an item from a custom combobox (a div with role=combobox).

    Draft2Digital and KDP use these instead of a native select on some pages.
    """
    if not label:
        return None
    wanted = label.casefold()
    for selector in selectors:
        try:
            root = page.locator(selector).first
            if root.count() == 0 or not root.is_visible():
                continue
            root.scroll_into_view_if_needed()
            root.click()
            page.wait_for_timeout(600)
            listbox_id = root.get_attribute("aria-controls") or ""
            scope = page.locator(f"#{listbox_id}") if listbox_id else page
            options = scope.locator("[role=option]")
            fallback = None
            for index in range(options.count()):
                option = options.nth(index)
                text = " ".join((option.inner_text() or "").split())
                if not text:
                    continue
                if text.casefold() == wanted:
                    option.click()
                    return text
                if fallback is None and wanted in text.casefold():
                    fallback = option
            if fallback is not None:
                fallback.click()
                return " ".join((fallback.inner_text() or "").split())
            page.keyboard.press("Escape")
        except Exception:  # noqa: BLE001
            continue
    return None


def click_text(page, text: str) -> bool:
    """Click the first visible button, link or label with this text."""
    if FORBIDDEN.search(text):
        return False
    try:
        locator = page.get_by_text(text, exact=False)
        for index in range(min(locator.count(), 8)):
            item = locator.nth(index)
            if item.is_visible() and item.is_enabled():
                item.click()
                return True
    except Exception:  # noqa: BLE001
        pass
    return False


def upload_file(page, selectors: list[str], path: Path, used: set[str]) -> str | None:
    for selector in selectors:
        if selector in used:
            continue
        try:
            locator = page.locator(selector)
            if locator.count() == 0:
                continue
            locator.first.set_input_files(str(path))
            used.add(selector)
            return selector
        except Exception:  # noqa: BLE001
            continue
    return None


def visible_forbidden(page) -> str | None:
    """Return the final-action text that is on this page, if any."""
    if FORBIDDEN.search(page.title()):
        return page.title()
    try:
        buttons = page.locator("button, input[type=submit], [role=button]")
        for index in range(min(buttons.count(), 80)):
            item = buttons.nth(index)
            if not item.is_visible():
                continue
            text = (item.inner_text() or item.get_attribute("value") or "").strip()
            if text and FORBIDDEN.search(text):
                return text
    except Exception:  # noqa: BLE001
        pass
    return None


def click_continue(page, selectors: list[str], timeout: int = 60) -> str | None:
    """Click Save and Continue, but never a final Publish/Release button.

    A store may keep the button disabled while it processes an upload. Wait for
    it to become enabled instead of leaving the page half finished.
    """
    deadline = time.time() + timeout
    while True:
        for selector in selectors:
            try:
                locator = page.locator(selector)
                for index in range(min(locator.count(), 6)):
                    item = locator.nth(index)
                    if not item.is_visible() or not item.is_enabled():
                        continue
                    text = (item.inner_text() or item.get_attribute("value") or "").strip()
                    if not FORBIDDEN.search(text):
                        item.click()
                        return text
            except Exception:  # noqa: BLE001
                continue
        try:
            buttons = page.locator("button, input[type=submit], a[role=button]")
            for index in range(min(buttons.count(), 80)):
                item = buttons.nth(index)
                if not item.is_visible() or not item.is_enabled():
                    continue
                text = (item.inner_text() or item.get_attribute("value") or "").strip()
                if text and CONTINUE.search(text) and not FORBIDDEN.search(text):
                    item.click()
                    return text
        except Exception:  # noqa: BLE001
            pass
        if time.time() >= deadline:
            return None
        page.wait_for_timeout(1000)


def _has_book_form(page) -> bool:
    try:
        fields = page.locator("input#title, input[name='title'], input[name*='title']")
        for index in range(min(fields.count(), 4)):
            if fields.nth(index).is_visible():
                return True
    except Exception:  # noqa: BLE001
        pass
    return False


def _login_page(page) -> bool:
    """True when this page asks for a login, not just when it mentions one."""
    try:
        url = page.url.lower()
        title = page.title().lower()
    except Exception:  # noqa: BLE001
        url, title = page.url.lower(), ""
    if any(word in url for word in ("login", "signin", "sign-in", "/ap/signin")):
        return True
    if any(word in title for word in ("sign in", "log in", "login")):
        return True
    try:
        if page.locator("input[type=password]").first.is_visible():
            return True
    except Exception:  # noqa: BLE001
        pass
    return False


def _go_to_books(page, platform: str) -> None:
    page.goto(
        D2D_BOOKS if platform == "d2d" else KDP_BOOKS,
        wait_until="domcontentloaded",
        timeout=30000,
    )
    page.wait_for_timeout(1500)
    if _login_page(page):
        raise NotLoggedIn(
            f"{'Draft2Digital' if platform == 'd2d' else 'Amazon KDP'} is not logged in."
        )


def ensure_login(page, platform: str) -> None:
    """Stop the run at the first sign of a login page.

    A page that is already inside the store keeps its open form: going back
    to the bookshelf would make D2D create a second draft.
    """
    page.bring_to_front()
    if _login_page(page):
        raise NotLoggedIn(
            f"{'Draft2Digital' if platform == 'd2d' else 'Amazon KDP'} is not logged in."
        )
    if platform == "d2d" and "/book/" in page.url:
        return
    _go_to_books(page, platform)


def _same_text(text: str, title: str) -> bool:
    """True when this page text holds the book title.

    The store prints curly quotes, the publish.json holds straight ones, so a
    plain comparison misses Dutch titles such as "Droomdino's".
    """
    def clean(value: str) -> str:
        for curly, straight in (("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"')):
            value = value.replace(curly, straight)
        return " ".join(value.casefold().split())

    return not title or clean(title) in clean(text)


def _click_book(page, title: str) -> bool:
    """Open one book from the bookshelf by its title."""
    if not title:
        return False
    # The bookshelf is filled by script, so the list can be empty at first.
    deadline = time.time() + 15
    while time.time() < deadline:
        try:
            links = page.locator("a.viewbook-link")
            count = links.count()
            for index in range(min(count, 60)):
                link = links.nth(index)
                if link.is_visible() and _same_text(link.inner_text() or "", title):
                    link.click()
                    page.wait_for_timeout(2000)
                    return True
            if count:
                break
        except Exception:  # noqa: BLE001
            pass
        page.wait_for_timeout(700)
    try:
        links = page.get_by_role("link", name=re.compile(re.escape(title), re.I))
        for index in range(min(links.count(), 6)):
            item = links.nth(index)
            if item.is_visible():
                item.click()
                page.wait_for_timeout(1800)
                return True
    except Exception:  # noqa: BLE001
        pass
    return click_text(page, title)


def choose_edition(
    page,
    context,
    edition: str,
    selectors: dict,
    platform: str,
    title: str = "",
    fresh: bool = False,
    book_id: str = "",
) -> object:
    """Open the right store page for the edition.

    ``fresh`` goes back to the bookshelf first. Batch mode uses it so every
    book starts from the same place. ``book_id`` opens one known Draft2Digital
    book directly, without searching the bookshelf.
    """
    if platform == "d2d":
        if _login_page(page):
            raise NotLoggedIn("Draft2Digital signed out during the run.")
        if book_id:
            target = (
                f"https://draft2digital.com/book/{book_id}"
                if edition == "paperback"
                else f"https://draft2digital.com/book/e/{book_id}"
            )
            page.goto(target, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(1500)
            if _login_page(page):
                raise NotLoggedIn("Draft2Digital signed out during the run.")
        if fresh:
            _go_to_books(page, "d2d")

        if edition == "paperback":
            text = page_text(page)
            # Any open print page is a good place to resume: details, cover,
            # price or approval. The book dashboard is not, even though it
            # names the print book in its tab list.
            on_dashboard = bool(
                re.match(r"^https://draft2digital\.com/book/\d+/?$", page.url.split("#")[0])
            )
            on_print = "/book/p/" in page.url or (
                not on_dashboard
                and (
                    "start your print book" in text
                    or "print book details" in text
                    or "print book description" in text
                )
            )
            if not on_print:
                in_book = "/book/" in page.url and not page.url.rstrip("/").endswith("/book")
                if not in_book or not _same_text(text, title):
                    _go_to_books(page, "d2d")
                    if not _click_book(page, title):
                        fail(
                            f"Could not find the D2D book '{title}'. Open it once by hand, then run again."
                        )
                # The ebook pages have no print tab: open the book dashboard.
                match = re.search(r"/book/(?:e/|m/)?(\d+)", page.url)
                if match and not re.search(rf"/book/{match.group(1)}/?$", page.url):
                    page.goto(
                        f"https://draft2digital.com/book/{match.group(1)}",
                        wait_until="domcontentloaded",
                        timeout=30000,
                    )
                    page.wait_for_timeout(1500)
                # Open the print tab of the book dashboard. The dashboard
                # names the print book in its tab list, so its text alone does
                # not prove the print form is open.
                if not (
                    click_first(page, selectors.get("print_tab") or [])
                    or click_text(page, "Print Book")
                ):
                    fail(
                        "Could not open the D2D Print Book tab. Open the book by hand, then run again."
                    )
                page.wait_for_timeout(1800)
                text = page_text(page)
                if "start your print book" in text:
                    if not (
                        click_first(page, selectors.get("start_print") or [])
                        or click_text(page, "Start Your Print Book")
                    ):
                        fail(
                            "Could not start the D2D print book. Open the ebook and its Print Book tab by hand, then run again."
                        )
                    page.wait_for_timeout(1800)
                elif "print details" in text or "print book details" in text:
                    # The print book already exists: go to its Approve step.
                    click_first(page, selectors.get("approve_step") or []) or click_text(
                        page, "APPROVE"
                    )
                    page.wait_for_timeout(1800)
            return page

        # D2D ebook: use the open form, the open details page, an existing
        # book, or a new ebook. Resuming on the details page avoids a second
        # draft.
        if _has_book_form(page):
            return page
        if "/book/e/" in page.url and _same_text(page_text(page), title):
            return page
        # On the book dashboard, open the existing ebook instead of making one.
        dashboard = re.match(
            r"^https://draft2digital\.com/book/(\d+)(?:#[\w-]+)?/?$", page.url
        )
        if dashboard and _same_text(page_text(page), title):
            page.goto(
                f"https://draft2digital.com/book/e/{dashboard.group(1)}",
                wait_until="domcontentloaded",
                timeout=30000,
            )
            page.wait_for_timeout(1500)
            return page
        # This point is only reached when the open page is not this book's
        # form, so start from the bookshelf and pick the existing book there.
        _go_to_books(page, "d2d")
        if _click_book(page, title):
            # The bookshelf opens the book dashboard; the details page is the
            # first step of the ebook. Only a missing book gets a new draft.
            page.wait_for_timeout(1200)
            opened = re.match(r"^https://draft2digital\.com/book/(\d+)/?$", page.url)
            if opened:
                page.goto(
                    f"https://draft2digital.com/book/e/{opened.group(1)}",
                    wait_until="domcontentloaded",
                    timeout=30000,
                )
                page.wait_for_timeout(1500)
            return page
        click_first(page, selectors.get("create") or []) or click_text(
            page, "Create New Book"
        ) or click_text(page, "Create")
        page.wait_for_timeout(1500)
        click_first(page, selectors.get("ebook") or []) or click_text(page, "Ebook")
        page.wait_for_timeout(1800)
        if not _has_book_form(page):
            fail(
                "Could not open a D2D ebook form. Open the new ebook form by hand, then run again."
            )
        return page

    # KDP: the create menu starts every edition.
    if _has_book_form(page) and not fresh:
        return page
    if fresh or not _has_book_form(page):
        if not re.search(r"bookshelf|dashboard", page.url, re.I):
            _go_to_books(page, "kdp")
        click_first(page, selectors.get("create") or []) or click_text(page, "Create")
        page.wait_for_timeout(1200)
    label = EDITION_LABEL["kdp"][edition]
    click_first(page, selectors.get(edition) or []) or click_text(page, label)
    page.wait_for_timeout(1800)
    return page


def _bisac_leaf(page, code: str):
    """The checkbox of one BISAC subject, in the create form or the editor."""
    for selector in (f"#bisac-checkbox-{code}", f'button[data-code="{code}"]'):
        try:
            leaf = page.locator(selector)
            if leaf.count():
                return leaf.first
        except Exception:  # noqa: BLE001
            continue
    return None


def select_d2d_bisac(page, categories: list[str]) -> int:
    """Pick BISAC subjects in the D2D subject list.

    The picker is a checkbox tree: open FICTION, open the group, then click
    the leaf. The store needs at least one subject. Draft2Digital accepts up
    to five. Unknown plain categories are ignored.
    """
    picked = 0
    for category in categories[:5]:
        code, literal = D2D_BISAC.get(str(category).strip().casefold(), ("", ""))
        if not code:
            continue
        try:
            # The tree is closed at first: open FICTION, then the group, so
            # the leaf checkbox exists and is visible.
            parts = literal.split(" / ")
            for depth in range(1, len(parts)):
                group = page.locator(f'button[data-literal="{" / ".join(parts[:depth])}"]')
                if group.count() and group.first.get_attribute("aria-expanded") != "true":
                    group.first.click()
                    page.wait_for_timeout(600)
            leaf = _bisac_leaf(page, code)
            if leaf is None:
                continue
            leaf.scroll_into_view_if_needed()
            if leaf.get_attribute("aria-checked") != "true":
                leaf.click()
                page.wait_for_timeout(600)
            picked += 1
        except Exception:  # noqa: BLE001
            continue
    return picked


def save_d2d_metadata(page) -> bool:
    """Press SUBMIT inside the 'Edit Book Metadata' dialog.

    That SUBMIT only stores the shared metadata. The dialog says the changes
    reach the stores only at Publish. It is not the final publish button, and
    this function clicks nothing unless the metadata form itself is open.
    """
    try:
        dialog = page.locator("[role=dialog]").filter(has_text="Edit Book Metadata")
        if dialog.count() == 0:
            return False
        scope = dialog.last
        field = scope.locator("#volumeNumber").first
        if field.count() == 0 or not field.is_visible():
            return False
        submit = scope.get_by_role("button", name=re.compile(r"^SUBMIT$", re.I))
        if submit.count() == 0 or not submit.first.is_visible() or not submit.first.is_enabled():
            return False
        submit.first.click()
        page.wait_for_timeout(2500)
        return True
    except Exception:  # noqa: BLE001
        return False


def add_search_terms(page, selectors: list[str], value: str) -> int:
    """Type each search term and press Enter.

    Draft2Digital only moves a typed term into the Prioritized Search Terms
    list when Enter is pressed. A term left in the box is lost.
    """
    terms = [part.strip() for part in re.split(r"[,;]", value or "") if part.strip()]
    if not terms:
        return 0
    box = None
    for selector in selectors:
        try:
            candidate = page.locator(selector).first
            if candidate.count() and candidate.is_visible():
                box = candidate
                break
        except Exception:  # noqa: BLE001
            continue
    if box is None:
        return 0
    try:
        existing = {
            (item.get_attribute("aria-label") or "Remove ")[len("Remove "):].casefold()
            for item in page.locator("button[aria-label^='Remove ']").all()
        }
    except Exception:  # noqa: BLE001
        existing = set()
    added = 0
    for term in terms:
        if term.casefold() in existing:
            continue
        try:
            box.fill(term)
            box.press("Enter")
            page.wait_for_timeout(400)
            added += 1
        except Exception:  # noqa: BLE001
            continue
    return added


def handle_d2d_create(page, values: dict[str, str], selectors: dict) -> None:
    """Fill the extra fields on Draft2Digital's Create New Ebook page.

    That page uses radio tiles and custom comboboxes, so fill_field cannot
    reach the cover choice, the audience or the language. The store will not
    start the ebook without a language.
    """
    try:
        start = page.locator("button#start-ebook-button")
        if start.count() == 0 or not start.first.is_visible():
            return
    except Exception:  # noqa: BLE001
        return
    click_first(page, selectors.get("cover_art_own") or [])
    click_first(page, selectors.get("audience_general") or [])
    if values.get("language"):
        choose_combo(page, selectors.get("language_combo") or [], values["language"])
    if values.get("series_title"):
        choose_combo(page, selectors.get("series_combo") or [], values["series_title"])
    volume = re.sub(r"^0+(?=\d)", "", values.get("series_number") or "")
    if volume:
        fill_field(page, selectors.get("volume_number") or [], volume)
    added = add_search_terms(page, selectors.get("search_terms") or [], values.get("search_terms") or "")
    picked = select_d2d_bisac(page, values.get("categories") or [])
    print(
        f"  D2D create form: cover, audience, language, series "
        f"{values.get('series_title') or '(none)'} #{volume or '-'}, "
        f"{added} search terms, {picked} BISAC"
    )


def handle_d2d_shared_metadata(page, values: dict[str, str], selectors: dict) -> None:
    """Fill the shared metadata of a book that already exists.

    Series, volume number, search terms and BISAC subjects live in the shared
    metadata. On an existing book they are read-only until the 'Edit shared
    metadata and cover' panel is open and EDIT SHARED METADATA is clicked.
    The page's own Save and Continue then stores them.
    """
    if not values.get("series_title"):
        return
    try:
        start = page.locator("#start-ebook-button")
        if start.count() and start.first.is_visible():
            return  # the create page; handle_d2d_create fills this already
        volume_field = page.locator("#volumeNumber")
        if not (volume_field.count() and volume_field.first.is_visible()):
            trigger = page.get_by_text(D2D_METADATA_LINK, exact=False)
            if trigger.count() == 0 or not trigger.first.is_visible():
                return
            trigger.first.click()
            page.wait_for_timeout(1200)
            confirm = page.get_by_role("button", name=re.compile("EDIT SHARED METADATA", re.I))
            if confirm.count() == 0 or not confirm.first.is_visible():
                return
            confirm.first.click()
            page.wait_for_timeout(1500)
            if not (volume_field.count() and volume_field.first.is_visible()):
                return
        choose_combo(page, selectors.get("series_combo") or [], values["series_title"])
        volume = re.sub(r"^0+(?=\d)", "", values.get("series_number") or "")
        if volume:
            fill_field(page, selectors.get("volume_number") or [], volume)
        added = add_search_terms(page, selectors.get("search_terms") or [], values.get("search_terms") or "")
        picked = select_d2d_bisac(page, values.get("categories") or [])
        saved = save_d2d_metadata(page)
        print(
            f"  shared metadata: series {values['series_title']} #{volume or '-'}, "
            f"+{added} search terms, {picked} BISAC"
            + (" (saved)" if saved else " (not saved; check the page)")
        )
    except Exception:  # noqa: BLE001
        return


def handle_d2d_final(
    page, edition: str, values: dict[str, str], selectors: dict
) -> None:
    """Fill the last D2D page so the user only has to press the final button."""
    if edition == "ebook" and values.get("price_ebook"):
        where = fill_field(page, selectors.get("final_price_ebook") or [], values["price_ebook"])
        if where:
            print(f"  final page: ebook price {values['price_ebook']}")
        return
    if edition != "paperback":
        return
    for key in ("proof_approval", "distribution_toggle"):
        for selector in selectors.get(key) or []:
            try:
                tile = page.locator(selector).first
                if tile.count() == 0 or not tile.is_visible():
                    continue
                if tile.get_attribute("aria-checked") != "true":
                    tile.click()
                    page.wait_for_timeout(400)
                break
            except Exception:  # noqa: BLE001
                continue
    print("  final page: proof approval and distribution")


def tick_boxes(page, selectors: list[str]) -> int:
    """Tick each checkbox or role=checkbox tile that is on this page."""
    ticked = 0
    for selector in selectors:
        try:
            box = page.locator(selector).first
            if box.count() == 0 or not box.is_visible():
                continue
            if box.get_attribute("aria-checked") == "true":
                continue
            if (box.get_attribute("type") or "").lower() == "checkbox" and box.is_checked():
                continue
            box.click()
            page.wait_for_timeout(300)
            ticked += 1
        except Exception:  # noqa: BLE001
            continue
    return ticked


def handle_d2d_preview(page, selectors: dict) -> None:
    """Tick 'I have reviewed this manuscript' on the D2D preview step."""
    for selector in selectors.get("preview_approve") or []:
        try:
            box = page.locator(selector).first
            if box.count() == 0 or not box.is_visible():
                continue
            if box.get_attribute("aria-checked") == "true":
                return
            box.click()
            page.wait_for_timeout(500)
            return
        except Exception:  # noqa: BLE001
            continue


def handle_rights(page, selectors: dict) -> None:
    if click_first(page, selectors.get("rights_own") or []):
        return
    for text in ("I own the copyright", "I own the rights", "I have the rights", "I own all rights"):
        if click_text(page, text):
            return


def handle_series(page, values: dict[str, str], selectors: dict) -> None:
    if not values.get("series_title"):
        return
    click_first(page, selectors.get("series_checkbox") or []) or click_text(page, "part of a series")
    page.wait_for_timeout(500)
    for key in ("series_title", "series_number"):
        if values.get(key):
            fill_field(page, selectors.get(key) or [], values[key])


def handle_isbn(page, selectors: dict) -> None:
    if click_first(page, selectors.get("isbn_free") or []):
        return
    for text in ("free KDP ISBN", "free Draft2Digital ISBN", "Give me a free", "free ISBN"):
        if click_text(page, text):
            return


def handle_cover(
    page, selectors: dict, path: Path, used: set[str], platform: str, key: str
) -> str | None:
    # D2D has no cover-choice screen: the wraparound goes straight into the
    # Browse button under "Upload Custom Print Wrap Around Cover Image".
    if platform != "d2d":
        click_first(page, selectors.get("cover_option") or []) or click_text(
            page, "Upload a cover you already have"
        )
        page.wait_for_timeout(800)
    selector_key = "paperback_wraparound_pdf" if key == "d2d_paperback_wraparound_pdf" else key
    return upload_file(page, selectors.get(selector_key) or [], path, used)


def handle_print_options(page, values: dict[str, str], selectors: dict) -> None:
    for key in ("trim_size", "bleed"):
        if values.get(key):
            fill_field(page, selectors.get(key) or [], values[key])
    for key in ("paper", "cover_finish"):
        if values.get(key):
            click_first(page, selectors.get(key) or []) or click_text(page, values[key])


def handle_categories(page, categories: list[str], selectors: dict) -> None:
    if not categories:
        return
    opened = click_first(page, selectors.get("categories_button") or [])
    if not opened:
        opened = click_text(page, "Choose categories") or click_text(page, "Add categories")
    if not opened:
        return
    page.wait_for_timeout(1000)
    dialogs = page.locator("[role=dialog]")
    scope = dialogs.last if dialogs.count() else page
    search = scope.locator("input[type=search], input[placeholder*='Search'], input[placeholder*='search']")
    if search.count() == 0:
        search = page.locator("input[type=search]:visible")
    for category in categories:
        if search.count() == 0:
            break
        try:
            search.first.fill(category)
            page.wait_for_timeout(900)
            options = scope.locator(
                "li[role=option], button[role=option], div[role=option], li"
            ).filter(has_text=category)
            if options.count():
                options.first.click()
                print(f"  category: {category}")
                page.wait_for_timeout(400)
        except Exception:  # noqa: BLE001
            continue
    saves = scope.locator("button:has-text('Save'), button:has-text('Done'), button:has-text('Apply')")
    for index in reversed(range(min(saves.count(), 10))):
        item = saves.nth(index)
        try:
            if item.is_visible() and item.is_enabled():
                item.click()
                return
        except Exception:  # noqa: BLE001
            continue
    click_first(page, selectors.get("categories_save") or [])


def upload_for_page(
    page, edition: str, files: dict[str, Path], selectors: dict, used: set[str], platform: str
) -> dict[str, str]:
    """Upload only the files that belong on this step of the store's flow.

    The generic file-input fallback is useful on a cover page, but dangerous on
    a details page: it would put the wraparound into the interior field. The
    page text tells us which step we are on.
    """
    text = page_text(page)
    wrap_page = any(hint in text for hint in WRAP_HINTS)
    skip_interior = any(hint in text for hint in INTERIOR_SKIP)
    interior_page = any(hint in text for hint in INTERIOR_HINTS) and not wrap_page and not skip_interior
    cover_page = any(hint in text for hint in COVER_HINTS)
    epub_page = any(hint in text for hint in EPUB_HINTS)
    uploaded: dict[str, str] = {}
    for key in edition_files(platform, edition):
        path = files.get(key)
        if not path:
            continue
        if key == "interior_pdf" and not interior_page:
            continue
        if key in (
            "paperback_wraparound_pdf",
            "d2d_paperback_wraparound_pdf",
            "hardcover_wraparound_pdf",
        ):
            if not wrap_page:
                continue
            where = handle_cover(page, selectors, path, used, platform, key)
        elif key == "cover_jpg":
            if not cover_page:
                continue
            if edition == "ebook":
                click_first(page, selectors.get("ebook_cover_option") or []) or click_text(
                    page, "Upload a cover"
                )
                page.wait_for_timeout(500)
            where = upload_file(page, selectors.get("cover_jpg") or [], path, used)
        elif key == "epub":
            if not epub_page:
                continue
            where = upload_file(page, selectors.get(key) or [], path, used)
        else:
            where = upload_file(page, selectors.get(key) or [], path, used)
        if where:
            uploaded[key] = where
    return uploaded


def screenshot(page, target: Path, platform: str, lang: str, label: str) -> Path:
    target.mkdir(parents=True, exist_ok=True)
    path = target / f"{platform}-{lang}-{label}.png"
    page.screenshot(path=str(path), full_page=True)
    return path


def run_flow(
    page,
    context,
    edition: str,
    lang: str,
    values: dict[str, str],
    files: dict[str, Path],
    selectors: dict,
    platform: str,
    log_dir: Path,
    max_pages: int,
) -> str:
    """Fill and advance until the store shows its final Publish button."""
    for step in range(1, max_pages + 1):
        # Keep the tab that choose_edition opened. Only follow a new tab when
        # the store opened one itself (the print book does that), never one
        # the user left open.
        if page.is_closed() and context.pages:
            page = context.pages[-1]
        try:
            page.wait_for_load_state("domcontentloaded", timeout=15000)
        except Exception:  # noqa: BLE001
            pass
        page.wait_for_timeout(1200)
        if _login_page(page):
            raise NotLoggedIn(
                f"{'Draft2Digital' if platform == 'd2d' else 'Amazon KDP'} signed out during the flow."
            )
        forbidden = visible_forbidden(page)
        if forbidden:
            if platform == "d2d":
                handle_d2d_final(page, edition, values, selectors)
            path = screenshot(page, log_dir, platform, lang, f"step-{step:02d}-final")
            print(f"STOP: this page has a final action: {forbidden!r}")
            print(f"Screenshot: {path}")
            return "final"

        print(f"Step {step}: {page.title()} — {page.url}")
        if platform == "d2d":
            handle_d2d_create(page, values, selectors)
            handle_d2d_shared_metadata(page, values, selectors)
        handle_rights(page, selectors)
        handle_series(page, values, selectors)
        if edition != "ebook" or platform == "d2d":
            handle_isbn(page, selectors)
        if edition != "ebook":
            handle_print_options(page, values, selectors)
        if platform == "d2d":
            tick_boxes(page, selectors.get("print_approvals") or [])
        handle_categories(page, values.get("categories") or [], selectors)

        filled: dict[str, str] = {}
        for key, value in values.items():
            if not value or key in ("categories", "paper", "cover_finish", "trim_size", "bleed"):
                continue
            where = fill_field(page, selectors.get(key) or [], value)
            if where:
                filled[key] = where
        if filled:
            print("  filled: " + ", ".join(filled))

        used: set[str] = set()
        uploaded = upload_for_page(page, edition, files, selectors, used, platform)
        if uploaded:
            print("  uploaded: " + ", ".join(uploaded))

        if platform == "d2d":
            handle_d2d_preview(page, selectors)
        path = screenshot(page, log_dir, platform, lang, f"step-{step:02d}")
        print(f"  screenshot: {path}")
        action = click_continue(page, selectors.get("continue") or [])
        if not action:
            print("No Save and Continue button on this page; stopping for a check.")
            return "stopped"
        print(f"  clicked: {action}")
        page.wait_for_timeout(1800)
        try:
            page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:  # noqa: BLE001
            pass
        if _login_page(page):
            raise NotLoggedIn(
                f"{'Draft2Digital' if platform == 'd2d' else 'Amazon KDP'} signed out during the flow."
            )
    print(f"Stopped after {max_pages} pages without finding the final page.")
    return "limit"


def content_books() -> list[dict]:
    """The whole queue: every bundle and language that has stories.

    The list comes from content/, not from deliverables/, so a book without a
    publish.json is in the queue too. Bundles without stories (the upcoming
    ones) are not books yet and stay out.
    """
    books: list[dict] = []
    for bundle in cover_data.bundles_overview():
        for lang, index in cover_data.bundle_slugs(bundle["slug"]).items():
            if cover_data.bundle_stories(lang, index.parent.name):
                books.append({
                    "slug": bundle["slug"],
                    "lang": lang,
                    "number": bundle["number"],
                })
    books.sort(key=lambda book: (book["number"], book["lang"] != "en"))
    return books


def built_books() -> set[tuple[str, str]]:
    """The books that have a publish.json."""
    built: set[tuple[str, str]] = set()
    for path in EXPORTS.glob("*/publish.json"):
        try:
            publish = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        slug = publish.get("bundle") or path.parent.name
        for lang in publish.get("languages") or {}:
            built.add((slug, lang))
    return built


def jobs_for(book: dict, platform: str, edition: str) -> list[tuple[str, str, str, str]]:
    """The store editions of one book, in upload order."""
    platforms = PLATFORM_EDITIONS if platform == "all" else (platform,)
    jobs = []
    for store in platforms:
        editions = PLATFORM_EDITIONS[store] if edition == "all" else (edition,)
        for one in editions:
            if one in PLATFORM_EDITIONS[store]:
                jobs.append((book["slug"], book["lang"], store, one))
    return jobs


def next_book(platform: str, edition: str, lang: str, done: set[str]) -> dict | None:
    """The first book that still needs a build or an upload."""
    built = built_books()
    for book in content_books():
        if lang not in ("all", book["lang"]):
            continue
        if (book["slug"], book["lang"]) not in built:
            return book
        if any(job_key(job) not in done for job in jobs_for(book, platform, edition)):
            return book
    return None


def print_status(done: set[str]) -> None:
    """List every book and its editions in queue order, without the browser."""
    books = content_books()
    if not books:
        print("No bundles with stories found.")
        return
    built = built_books()
    waiting: list[str] = []
    for book in books:
        label = f"{book['number']:03d} {book['slug']} ({book['lang']})"
        if (book["slug"], book["lang"]) not in built:
            print(f"{label}: not built")
            waiting.append(f"{label} — build first")
            continue
        jobs = jobs_for(book, "all", "all")
        finished = [job for job in jobs if job_key(job) in done]
        names = ", ".join(f"{job[2]} {job[3]}" for job in finished)
        detail = f" — {names}" if names else ""
        print(f"{label}: {len(finished)}/{len(jobs)} at review{detail}")
        if len(finished) < len(jobs):
            todo = next(job for job in jobs if job_key(job) not in done)
            waiting.append(f"{label} — {todo[2]} {todo[3]}")
    print()
    print(f"Next: {waiting[0]}" if waiting else "Next: none, every book is at the review page.")


def selected_books(args) -> list[dict]:
    """The books named by this command, in store and book order."""
    books = content_books()
    if args.bundle:
        _path, publish = load_publish(args.bundle)
        slug = publish.get("bundle") or args.bundle
        books = [book for book in books if book["slug"] == slug]
    chosen = [book for book in books if args.lang in ("all", book["lang"])]
    if args.bundle and not chosen:
        fail(f"'{args.bundle}' has no '{args.lang}' edition to publish")
    return chosen


def process_one(
    context,
    page,
    slug: str,
    lang: str,
    platform: str,
    edition: str,
    args,
    done: set[str],
    selectors: dict,
) -> str:
    publish_path, publish = load_publish(slug)
    entry = (publish.get("languages") or {}).get(lang)
    if not entry:
        fail(f"publish.json has no '{lang}' entry for '{slug}'")
    values = field_values(entry)
    values["categories"] = entry.get("categories") or []
    values["search_terms"] = ", ".join(entry.get("keywords") or [])
    if edition == "ebook":
        for key in ("price_paperback", "price_hardcover", "isbn_paperback", "isbn_hardcover"):
            values.pop(key, None)
    elif edition == "paperback":
        for key in ("price_ebook", "price_hardcover", "isbn_hardcover"):
            values.pop(key, None)
    else:
        for key in ("price_ebook", "price_paperback", "isbn_paperback"):
            values.pop(key, None)
    for key in ("title", "author", "description", "language"):
        if not values[key]:
            fail(f"publish.json is missing '{key}' for {slug} ({lang})")
    bundle_dir = publish_path.parent
    available_files = file_values(bundle_dir, entry)
    platform_selectors = selectors.get(platform) or {}

    wanted = args.file or edition_files(platform, edition)
    absent = sorted(set(wanted) - set(available_files))
    if absent:
        fail(f"files are not made for {slug} ({lang}): {', '.join(absent)}")
    upload_files = {key: available_files[key] for key in wanted}

    print(f"Bundle: {publish.get('title')} ({lang}) · {(publish.get('number') or 0):03d}")
    print(f"Platform: {platform} · edition: {edition}")
    print(f"Fields: {', '.join(k for k, v in values.items() if v and k != 'categories')}")
    print(f"Categories: {', '.join(values['categories']) or '(none)'}")
    print(f"Files: {', '.join(upload_files) or '(none)'}")
    if args.dry_run:
        print("Dry run: no browser connection, no changes.")
        return "dry"

    ensure_login(page, platform)
    page = choose_edition(
        page,
        context,
        edition,
        platform_selectors,
        platform,
        values["title"],
        fresh=False,
        book_id=args.book_id or "",
    )
    page.bring_to_front()
    print(f"Form: {page.title()} — {page.url}")

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    label = re.sub(
        r"[^a-z0-9]+", "-", (args.label or f"{slug}-{lang}-{edition}").lower()
    ).strip("-") or "run"
    log_dir = EXPORTS / publish.get("bundle", slug) / "upload-log" / f"{stamp}-{label}"
    result = run_flow(
        page, context, edition, lang, values, upload_files,
        platform_selectors, platform, log_dir, args.max_pages,
    )
    print(f"\nResult: {result}")
    print(f"Log: {log_dir}")
    if result == "final":
        mark_done(done, (publish.get("bundle", slug), lang, platform, edition))
        print("The assistant stopped before the final Publish button. Review the page and publish yourself.")
    else:
        print("The assistant stopped early. Check the screenshots and the store page.")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="assist.py",
        description="Fill a store's book setup and stop before Publish.",
    )
    parser.add_argument("bundle", nargs="?", help="bundle slug, e.g. rivers-conquerers")
    parser.add_argument("--lang", default=None, choices=("all", "en", "nl"))
    parser.add_argument("--platform", default=None, choices=("all", "kdp", "d2d"))
    parser.add_argument("--edition", default=None,
                        choices=("all", "paperback", "hardcover", "ebook"))
    parser.add_argument("--next", action="store_true",
                        help="do the next book (all its editions) and save that it is at the review page")
    parser.add_argument("--next-target", action="store_true",
                        help="print the slug and language of the next book, then exit")
    parser.add_argument("--all", action="store_true",
                        help="run every bundle and language in deliverables/*/publish.json")
    parser.add_argument("--status", action="store_true",
                        help="list every book, its editions and the next one, then exit")
    parser.add_argument("--tab", type=int, default=None, help="tab number; default: first tab")
    parser.add_argument("--cdp", default="http://127.0.0.1:9222", help="Chrome debugging address")
    parser.add_argument("--selectors", default=str(DEFAULT_SELECTORS))
    parser.add_argument("--label", default="", help="name of this run in the screenshots")
    parser.add_argument("--book-id", default="",
                        help="open this Draft2Digital book directly instead of searching the bookshelf")
    parser.add_argument("--force", action="store_true",
                        help="do the editions again, even if they are already at the review page")
    parser.add_argument("--file", action="append", choices=UPLOAD_FILES,
                        help="upload only this file (repeatable). Omit it to upload the edition's files automatically.")
    parser.add_argument("--max-pages", type=int, default=12, help="safety limit for the page loop")
    parser.add_argument("--list-tabs", action="store_true", help="list the open tabs and exit")
    parser.add_argument("--dry-run", action="store_true", help="show the plan without connecting")
    args = parser.parse_args()

    if args.all and args.bundle:
        parser.error("give one bundle or --all, not both")
    if args.next and args.bundle:
        parser.error("give one bundle or --next, not both")
    if args.next and args.all:
        parser.error("use --next or --all, not both")
    if args.next_target and (args.bundle or args.all):
        parser.error("--next-target asks for the next book; give no bundle")
    if (args.all or args.next) and args.file:
        parser.error("--file works with one bundle only")
    if args.file and (args.edition == "all" or args.platform == "all"):
        parser.error("--file needs one edition and one platform")
    if args.bundle and args.lang == "all":
        parser.error("--lang all works with --next or --all; give en or nl for one bundle")

    batch = args.all or args.next or args.next_target
    if args.lang is None:
        args.lang = "all" if batch else "en"
    if args.platform is None:
        args.platform = "all" if batch else "kdp"
    if args.edition is None:
        args.edition = "all" if batch else "paperback"
    if args.platform == "d2d" and args.edition == "hardcover":
        fail("Draft2Digital has no hardcover. Use --edition ebook, paperback or all.")

    done = load_state()
    if args.status:
        print_status(done)
        return
    if not (args.all or args.next or args.next_target or args.bundle):
        parser.error("give a bundle, --next, --all or --status")

    if args.next or args.next_target:
        first = next_book(args.platform, args.edition, args.lang, done)
        jobs = jobs_for(first, args.platform, args.edition) if first else []
    else:
        jobs = [
            job
            for book in selected_books(args)
            for job in jobs_for(book, args.platform, args.edition)
        ]

    if args.next_target:
        print(f"{jobs[0][0]} {jobs[0][1]}" if jobs else "DONE")
        return

    if not args.force:
        jobs = [job for job in jobs if job_key(job) not in done]
    if not jobs:
        print("All requested editions are already at the review page.")
        return
    selectors = json.loads(Path(args.selectors).read_text(encoding="utf-8"))
    if args.dry_run:
        for slug, lang, platform, edition in jobs:
            print(f"\n=== {slug} ({lang}) · {platform} · {edition} ===")
            process_one(None, None, slug, lang, platform, edition, args, done, selectors)
        return

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        fail("Playwright is not installed. Run: python -m pip install playwright")

    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.connect_over_cdp(args.cdp)
        except Exception as error:  # noqa: BLE001
            fail(f"cannot connect to Chrome at {args.cdp}. Start it with scripts/publish/launch-chrome.sh. ({error})")
        context = browser.contexts[0] if browser.contexts else None
        if context is None:
            fail("Chrome has no browser context")
        pages = context.pages
        if args.list_tabs:
            for number, page in enumerate(pages):
                print(f"[{number}] {page.title()} — {page.url}")
            return
        if not pages:
            fail("Chrome has no open tab. Open the store page first.")
        page = pages[args.tab] if args.tab is not None and 0 <= args.tab < len(pages) else pages[0]
        page.bring_to_front()
        print(f"Tab: {page.title()} — {page.url}")

        finished = 0
        for index, (slug, lang, platform, edition) in enumerate(jobs, start=1):
            print(f"\n=== {index}/{len(jobs)}: {slug} ({lang}) · {platform} · {edition} ===")
            try:
                result = process_one(
                    context, page, slug, lang, platform, edition, args, done, selectors
                )
            except NotLoggedIn as error:
                print(f"\nSTOP: {error}")
                print("Log in, then run the same command again. Finished editions are skipped.")
                break
            except SystemExit as error:
                print(f"\nSTOP: this edition failed: {error}")
                print("Fix the page, then run the same command again. Finished editions are skipped.")
                break
            if result != "final":
                print("\nSTOP: the flow did not reach the review page.")
                print("Fix the page, then run the same command again. Finished editions are skipped.")
                break
            finished += 1
            if page.is_closed() and context.pages:
                page = context.pages[-1]
        print(f"\nDone. {finished}/{len(jobs)} edition(s) reached the review page.")


if __name__ == "__main__":
    main()
