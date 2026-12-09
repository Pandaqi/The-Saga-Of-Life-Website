type Theme = "light" | "dark" | "contrast"

const STORAGE_KEY = "levenssagaTheme"
const THEMES: Theme[] = ["light", "dark", "contrast"]

export default class ThemeSelector {
  menu: HTMLElement | null
  toggles: HTMLButtonElement[]
  options: HTMLButtonElement[]

  constructor() {
    this.menu = document.getElementById("theme-menu")
    this.toggles = Array.from(document.querySelectorAll("[data-theme-toggle]")) as HTMLButtonElement[]
    this.options = Array.from(document.querySelectorAll("[data-theme-value]")) as HTMLButtonElement[]
    this.setup()
  }

  static read(): Theme {
    try {
      const params = new URLSearchParams(window.location.search)
      const fromURL = params.get("theme") as Theme | null
      if (fromURL && THEMES.includes(fromURL)) { return fromURL }
      const value = localStorage.getItem(STORAGE_KEY) as Theme | null
      if (value && THEMES.includes(value)) { return value }
    } catch (error) { /* storage can be blocked */ }
    return "light"
  }

  static apply(theme: Theme) {
    if (theme === "light") {
      delete document.documentElement.dataset.theme
    } else {
      document.documentElement.dataset.theme = theme
    }

    const meta = document.querySelector('meta[name="theme-color"]') as HTMLMetaElement | null
    if (meta) {
      meta.content = theme === "dark" ? "#10110e" : theme === "contrast" ? "#ffffff" : "#f0c992"
    }

    try { localStorage.setItem(STORAGE_KEY, theme) } catch (error) { /* ignore */ }
  }

  setup() {
    if (!this.menu || !this.toggles.length) { return }

    this.sync()
    ThemeSelector.apply(ThemeSelector.read())

    for (const toggle of this.toggles) {
      toggle.addEventListener("click", (event) => {
        event.stopPropagation()
        this.toggle()
      })
    }

    for (const option of this.options) {
      option.addEventListener("click", () => {
        const theme = option.dataset.themeValue as Theme
        ThemeSelector.apply(theme)
        this.sync()
        this.close()
      })
    }

    this.menu.addEventListener("keydown", (event) => {
      if (!["ArrowDown", "ArrowUp", "Home", "End"].includes(event.key)) { return }
      event.preventDefault()
      const active = this.options.indexOf(document.activeElement as HTMLButtonElement)
      let next = active
      if (event.key === "ArrowDown") { next = active < 0 ? 0 : (active + 1) % this.options.length }
      if (event.key === "ArrowUp") { next = active < 0 ? this.options.length - 1 : (active - 1 + this.options.length) % this.options.length }
      if (event.key === "Home") { next = 0 }
      if (event.key === "End") { next = this.options.length - 1 }
      this.options[next]?.focus()
    })

    document.addEventListener("click", (event) => {
      if (!this.menu || this.menu.hidden) { return }
      const target = event.target as Node
      if (this.menu.contains(target)) { return }
      if (this.toggles.some((toggle) => toggle.contains(target))) { return }
      this.close()
    })

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") { this.close() }
    })
  }

  isOpen() {
    return !!this.menu && !this.menu.hidden
  }

  toggle() {
    if (this.isOpen()) { this.close() } else { this.open() }
  }

  open() {
    if (!this.menu) { return }
    this.menu.hidden = false
    for (const toggle of this.toggles) { toggle.setAttribute("aria-expanded", "true") }
    const current = this.options.find((option) => option.getAttribute("aria-checked") === "true")
    current?.focus()
  }

  close() {
    if (!this.menu) { return }
    this.menu.hidden = true
    for (const toggle of this.toggles) { toggle.setAttribute("aria-expanded", "false") }
  }

  sync() {
    const theme = ThemeSelector.read()
    for (const option of this.options) {
      option.setAttribute("aria-checked", option.dataset.themeValue === theme ? "true" : "false")
    }
  }
}
