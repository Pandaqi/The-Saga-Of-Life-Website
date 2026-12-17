const STORAGE_KEY = "levenssagaTextSize"

const SCALES: Record<string, string> = {
  sm: "0.9",
  md: "1",
  lg: "1.15",
  xl: "1.3",
}

const ORDER = ["sm", "md", "lg", "xl"]

// Reading size is applied through one CSS variable on the root element, so
// every font class scales with it and the choice persists across pages.
export default class ReadingSettings {
  current: string

  constructor() {
    this.current = this.read()
    this.apply()
    this.setupUI()
  }

  read() {
    try {
      const value = localStorage.getItem(STORAGE_KEY)
      return value && value in SCALES ? value : "md"
    } catch (error) {
      return "md"
    }
  }

  apply() {
    document.documentElement.style.setProperty("--text-scale", SCALES[this.current] || "1")
    const buttons = Array.from(document.querySelectorAll<HTMLButtonElement>("[data-text-size]"))
    for (const button of buttons) {
      const isActive = button.dataset.textSize === this.current
      button.classList.toggle("currently-active", isActive)
      button.setAttribute("aria-pressed", isActive ? "true" : "false")
    }
  }

  set(size: string) {
    if (!(size in SCALES)) { return }
    this.current = size
    try { localStorage.setItem(STORAGE_KEY, size) } catch (error) { /* storage can be blocked */ }
    this.apply()
  }

  step(direction: number) {
    const index = Math.max(0, ORDER.indexOf(this.current))
    const next = Math.min(ORDER.length - 1, Math.max(0, index + direction))
    this.set(ORDER[next])
  }

  setupUI() {
    const buttons = Array.from(document.querySelectorAll<HTMLButtonElement>("[data-text-size]"))
    for (const button of buttons) {
      button.addEventListener("click", () => this.set(button.dataset.textSize || "md"))
    }
  }
}
