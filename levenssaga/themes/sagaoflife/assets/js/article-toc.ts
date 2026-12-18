/**
 * Table of contents tracking for House of Wisdom articles.
 *
 * Marks the heading the reader is currently on in every TOC (mobile and
 * sidebar) and, on wide screens, shifts the sidebar list so the active entry
 * stays vertically centered. The sidebar itself never scrolls: entries that
 * fall outside the viewport are simply clipped.
 */
export default class ArticleToc {
  tocs: HTMLElement[] = []
  headings: { id: string; el: HTMLElement }[] = []
  sidebar: HTMLDetailsElement | null = null
  sidebarSummary: HTMLElement | null = null
  sidebarViewport: HTMLElement | null = null
  sidebarList: HTMLElement | null = null
  summaryObserver: ResizeObserver | null = null
  currentId = ""
  ticking = false

  constructor() {
    this.tocs = Array.from(document.querySelectorAll<HTMLElement>(".article-toc"))
    if (!this.tocs.length) { return }

    this.collectHeadings()
    if (!this.headings.length) { return }

    this.sidebar = document.querySelector<HTMLDetailsElement>("details.article-toc--sidebar")
    this.sidebarSummary = this.sidebar?.querySelector<HTMLElement>("summary") || null
    this.sidebarViewport = this.sidebar?.querySelector<HTMLElement>(".article-toc-viewport") || null
    this.sidebarList = this.sidebarViewport?.querySelector<HTMLElement>(".toc-list") || null

    if (this.sidebar) {
      this.sidebar.addEventListener("toggle", () => this.update())
    }
    if (this.sidebarSummary && "ResizeObserver" in window) {
      this.summaryObserver = new ResizeObserver(() => this.schedule())
      this.summaryObserver.observe(this.sidebarSummary)
    }
    window.addEventListener("scroll", () => this.schedule(), { passive: true })
    window.addEventListener("resize", () => this.schedule(), { passive: true })
    this.update()
  }

  collectHeadings() {
    const seen = new Set<string>()
    for (const toc of this.tocs) {
      const links = Array.from(toc.querySelectorAll<HTMLAnchorElement>('a[href^="#"]'))
      for (const link of links) {
        const id = decodeURIComponent((link.getAttribute("href") || "").slice(1))
        if (!id || seen.has(id)) { continue }
        const el = document.getElementById(id)
        if (!el) { continue }
        seen.add(id)
        this.headings.push({ id, el })
      }
    }
  }

  activeHeading() {
    const threshold = window.innerHeight * 0.35
    let active = this.headings[0]
    for (const item of this.headings) {
      if (item.el.getBoundingClientRect().top <= threshold) { active = item } else { break }
    }
    return active
  }

  schedule() {
    if (this.ticking) { return }
    this.ticking = true
    window.requestAnimationFrame(() => {
      this.ticking = false
      this.update()
    })
  }

  update() {
    const active = this.activeHeading()
    if (!active) { return }
    if (active.id !== this.currentId) {
      this.currentId = active.id
      this.markCurrent(active.id)
    }
    this.updateSidebarWindow()
    this.centerSidebar(active.id)
  }

  // Derive the TOC window from the real summary height, so a wrapped heading
  // or another font can never make the list overlap the summary or leave a
  // gap. Values are relative to the positioned container of the viewport
  // (the sticky sidebar), which is the containing block for `top`/`bottom`.
  updateSidebarWindow() {
    if (!this.sidebar || !this.sidebarSummary || !this.sidebarViewport) { return }
    const container = (this.sidebarViewport.offsetParent as HTMLElement | null) || this.sidebar
    const containerRect = container.getBoundingClientRect()
    if (containerRect.height <= 0) { return }
    const summaryRect = this.sidebarSummary.getBoundingClientRect()
    const summaryStyle = window.getComputedStyle(this.sidebarSummary)
    const containerStyle = window.getComputedStyle(container)
    const marginBottom = parseFloat(summaryStyle.marginBottom) || 0
    const paddingBottom = parseFloat(containerStyle.paddingBottom) || 0
    const top = Math.max(0, summaryRect.bottom - containerRect.top + marginBottom)
    this.sidebar.style.setProperty("--toc-window-top", `${top}px`)
    this.sidebar.style.setProperty("--toc-window-bottom", `${paddingBottom}px`)
  }

  markCurrent(id: string) {
    for (const toc of this.tocs) {
      for (const item of Array.from(toc.querySelectorAll<HTMLElement>(".toc-item"))) {
        item.classList.remove("toc-current")
      }
      for (const link of Array.from(toc.querySelectorAll<HTMLAnchorElement>("a.toc-current, a[aria-current]"))) {
        link.classList.remove("toc-current")
        if (link.getAttribute("aria-current") === "location") { link.removeAttribute("aria-current") }
      }
      const links = Array.from(toc.querySelectorAll<HTMLAnchorElement>('a[href^="#"]'))
      for (const link of links) {
        const linkId = decodeURIComponent((link.getAttribute("href") || "").slice(1))
        if (linkId !== id) { continue }
        link.classList.add("toc-current")
        link.setAttribute("aria-current", "location")
        link.closest(".toc-item")?.classList.add("toc-current")
      }
    }
  }

  centerSidebar(id: string) {
    if (!this.sidebar || !this.sidebarViewport || !this.sidebarList) { return }
    if (!this.sidebar.open) { return }
    if (this.sidebar.offsetParent === null) { return }

    const links = Array.from(this.sidebar.querySelectorAll<HTMLAnchorElement>('a[href^="#"]'))
    const link = links.find((item) => decodeURIComponent((item.getAttribute("href") || "").slice(1)) === id)
    if (!link) { return }

    const viewHeight = this.sidebarViewport.clientHeight
    if (viewHeight <= 0) { return }
    const listRect = this.sidebarList.getBoundingClientRect()
    const linkRect = link.getBoundingClientRect()
    const linkCenter = (linkRect.top - listRect.top) + linkRect.height / 2
    this.sidebarList.style.transform = `translateY(${viewHeight / 2 - linkCenter}px)`
  }
}
