// A thin progress bar at the top of reading pages that follows the scroll
// position. It only appears when a .reader element is present.
export default class ReadingProgress {
  bar: HTMLElement | null
  ticking = false

  constructor() {
    if (!document.querySelector(".reader")) { return }

    const container = document.createElement("div")
    container.className = "reading-progress"
    container.setAttribute("aria-hidden", "true")
    this.bar = document.createElement("div")
    this.bar.className = "reading-progress-bar"
    container.appendChild(this.bar)
    document.body.appendChild(container)

    window.addEventListener("scroll", () => this.scheduleUpdate(), { passive: true })
    window.addEventListener("resize", () => this.scheduleUpdate(), { passive: true })
    this.update()
  }

  scheduleUpdate() {
    if (this.ticking) { return }
    this.ticking = true
    window.requestAnimationFrame(() => {
      this.ticking = false
      this.update()
    })
  }

  update() {
    if (!this.bar) { return }
    const scrollable = document.documentElement.scrollHeight - window.innerHeight
    const ratio = scrollable > 0 ? Math.min(1, Math.max(0, window.scrollY / scrollable)) : 0
    this.bar.style.transform = `scaleX(${ratio})`
  }
}
