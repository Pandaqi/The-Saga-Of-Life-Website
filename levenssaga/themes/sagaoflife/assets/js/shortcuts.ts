import ReadingSettings from "./reading-settings"

// Keyboard shortcuts for reading and moving around the site. Typing in a form
// field or having a menu open disables them, so they never get in the way.
export default class Shortcuts {
  dialog: HTMLElement | null
  readingSettings: ReadingSettings
  opener: HTMLElement | null = null

  constructor(readingSettings: ReadingSettings) {
    this.readingSettings = readingSettings
    this.dialog = document.getElementById("shortcuts-dialog")
    this.setup()
  }

  setup() {
    const openBtn = document.getElementById("shortcutsOpenBtn")
    const closeBtn = document.getElementById("shortcutsClose")
    openBtn?.addEventListener("click", () => this.open(openBtn))
    closeBtn?.addEventListener("click", () => this.close())
    this.dialog?.addEventListener("click", (event) => {
      if (event.target === this.dialog) { this.close() }
    })

    document.addEventListener("keydown", (event) => this.handle(event))
  }

  isOpen() {
    return !!this.dialog && !this.dialog.hidden
  }

  open(opener: HTMLElement | null = null) {
    if (!this.dialog) { return }
    this.opener = opener || (document.activeElement as HTMLElement | null)
    this.dialog.hidden = false
    document.body.style.overflow = "hidden"
    document.getElementById("shortcutsClose")?.focus()
  }

  close() {
    if (!this.dialog || this.dialog.hidden) { return }
    this.dialog.hidden = true
    document.body.style.overflow = ""
    this.opener?.focus()
    this.opener = null
  }

  otherModalOpen() {
    const fontMenu = document.getElementById("font-menu")
    const languageMenu = document.getElementById("language-picker")
    const mobileMenu = document.getElementById("mobile-menu")
    const themeMenu = document.getElementById("theme-menu")
    return fontMenu?.style.display === "block"
      || languageMenu?.style.display === "block"
      || (!!mobileMenu && !mobileMenu.hidden)
      || (!!themeMenu && !themeMenu.hidden)
  }

  isEditable(target: EventTarget | null) {
    const element = target as HTMLElement | null
    if (!element) { return false }
    const tag = element.tagName.toLowerCase()
    return tag === "input" || tag === "textarea" || tag === "select" || element.isContentEditable
  }

  handle(event: KeyboardEvent) {
    if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey) { return }
    if (this.isEditable(event.target)) { return }

    if (event.key === "Escape") {
      if (this.isOpen()) {
        event.preventDefault()
        this.close()
      }
      return
    }

    if (this.isOpen() || this.otherModalOpen()) { return }

    const key = event.key
    if (key === "?") {
      event.preventDefault()
      this.open()
      return
    }

    if (key === "ArrowLeft" || key === "ArrowRight") {
      const id = key === "ArrowLeft" ? "prev-chapter" : "next-chapter"
      const link = document.getElementById(id) as HTMLAnchorElement | null
      if (link && link.getAttribute("href")) {
        event.preventDefault()
        window.location.href = link.href
      }
      return
    }

    if (key === "-" || key === "_") {
      event.preventDefault()
      this.readingSettings.step(-1)
      return
    }

    if (key === "+" || key === "=") {
      event.preventDefault()
      this.readingSettings.step(1)
      return
    }

    const lower = key.toLowerCase()
    if (lower === "f") {
      event.preventDefault()
      this.clickFirst(".changeFontBtn")
    } else if (lower === "l") {
      event.preventDefault()
      this.clickFirst(".changeLanguageBtn")
    } else if (lower === "t") {
      event.preventDefault()
      this.clickFirst("[data-theme-toggle]")
    } else if (lower === "b") {
      event.preventDefault()
      const bookshelf = document.getElementById("bookshelfBtn")
      if (bookshelf) { bookshelf.click() }
    } else if (key === "/") {
      event.preventDefault()
      this.focusSearch()
    }
  }

  clickFirst(selector: string) {
    const element = document.querySelector<HTMLElement>(selector)
    element?.click()
  }

  focusSearch() {
    const searchPageInput = document.getElementById("search-page-input") as HTMLInputElement | null
    if (searchPageInput) {
      searchPageInput.focus()
      searchPageInput.select()
      return
    }
    const input = document.getElementById("zoekopdracht-input") as HTMLInputElement | null
    if (input) {
      input.scrollIntoView({ behavior: "smooth", block: "center" })
      input.focus({ preventScroll: true })
      return
    }
    const meta = document.getElementById("hidden-javascript-metadata") as HTMLElement | null
    if (meta?.dataset.searchUrl) { window.location.href = meta.dataset.searchUrl }
  }
}
