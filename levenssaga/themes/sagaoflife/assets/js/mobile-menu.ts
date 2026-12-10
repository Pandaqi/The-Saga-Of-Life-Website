/**
 * Full-screen menu for narrow screens.
 *
 * The header button row is hidden below the main breakpoint and replaced by a
 * single hamburger button. This module opens and closes that overlay and wires
 * the bookshelf and "go to bottom" entries. The font, language and theme
 * entries reuse the classes the other modules already listen to.
 */
export default class MobileMenu {
  menu: HTMLElement | null
  openBtn: HTMLButtonElement | null
  closeBtn: HTMLButtonElement | null

  constructor() {
    this.menu = document.getElementById("mobile-menu")
    this.openBtn = document.getElementById("mobileMenuBtn") as HTMLButtonElement | null
    this.closeBtn = document.getElementById("mobileMenuClose") as HTMLButtonElement | null
    this.setup()
  }

  setup() {
    if (!this.menu || !this.openBtn) { return }

    this.openBtn.addEventListener("click", () => this.toggle())
    this.closeBtn?.addEventListener("click", () => this.close(true))

    // Every entry closes the overlay. The timeout lets the click reach the
    // font, language or theme handler first, so that menu opens on top.
    for (const item of Array.from(this.menu.querySelectorAll<HTMLElement>(".mobile-menu-item"))) {
      item.addEventListener("click", () => window.setTimeout(() => this.close(), 0))
    }

    const bookshelf = this.menu.querySelector<HTMLElement>(".menu-bookshelf")
    bookshelf?.addEventListener("click", () => {
      const url = bookshelf.dataset.url
      if (url) { window.location.href = url }
    })

    const bottom = this.menu.querySelector<HTMLElement>(".menu-goto-bottom")
    bottom?.addEventListener("click", () => {
      document.getElementById("site-footer")?.scrollIntoView({ behavior: "smooth" })
    })

    document.addEventListener("keydown", (event) => {
      if (!this.isOpen()) { return }
      if (event.key === "Escape") { this.close(true); return }
      if (event.key === "Tab") { this.trapFocus(event) }
    })

    // A resize to a wide screen leaves the overlay stranded otherwise.
    window.addEventListener("resize", () => {
      const buttonHidden = !!this.openBtn && window.getComputedStyle(this.openBtn).display === "none"
      if (buttonHidden && this.isOpen()) { this.close() }
    })
  }

  // The page behind the menu is not usable, so Tab must stay inside it.
  trapFocus(event: KeyboardEvent) {
    if (!this.menu) { return }
    const items = Array.from(this.menu.querySelectorAll<HTMLElement>(
      'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
    )).filter((item) => item.getClientRects().length > 0)
    if (!items.length) { return }

    const first = items[0]
    const last = items[items.length - 1]
    const active = document.activeElement as HTMLElement | null
    const inside = !!active && this.menu.contains(active)

    if (event.shiftKey && (!inside || active === first)) {
      event.preventDefault()
      last.focus()
    } else if (!event.shiftKey && (!inside || active === last)) {
      event.preventDefault()
      first.focus()
    }
  }

  isOpen() {
    return !!this.menu && !this.menu.hidden
  }

  toggle() {
    if (this.isOpen()) { this.close(true) } else { this.open() }
  }

  open() {
    if (!this.menu) { return }
    this.menu.hidden = false
    this.openBtn?.setAttribute("aria-expanded", "true")
    document.body.style.overflow = "hidden"
    this.closeBtn?.focus()
  }

  close(restoreFocus = false) {
    if (!this.menu) { return }
    this.menu.hidden = true
    this.openBtn?.setAttribute("aria-expanded", "false")

    // Another full-screen menu may have opened from this one. Keep the page
    // locked in that case, so it does not scroll behind that menu.
    const fontMenu = document.getElementById("font-menu")
    const languageMenu = document.getElementById("language-picker")
    const otherOpen = fontMenu?.style.display === "block" || languageMenu?.style.display === "block"
    if (!otherOpen) { document.body.style.overflow = "" }
    if (restoreFocus) { this.openBtn?.focus() }
  }
}
