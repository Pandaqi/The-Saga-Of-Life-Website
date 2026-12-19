import ProgressSaver from "./progress-saver"
import Data from "./data"

type ShelfItem = {
  url: string
  id: string
  title: string
  content: string
  search: string
  icon: string
  timeperiodClass: string
  chapters: number
  harmony: boolean
  status: string
}

type SectionName = "progress" | "unread" | "read"

const PAGE_SIZE = 10
const MIN_LIMIT = 5
const MAX_LIMIT = 100000

export default {
  containers: {} as Record<SectionName, HTMLElement | null>,
  sections: {} as Record<SectionName, HTMLElement | null>,
  dataNode: null as HTMLElement | null,
  appNode: null as HTMLElement | null,
  searchForm: null as HTMLFormElement | null,
  searchInput: null as HTMLInputElement | null,
  statusNode: null as HTMLElement | null,
  moreButton: null as HTMLButtonElement | null,
  allButton: null as HTMLButtonElement | null,
  items: [] as ShelfItem[],
  limit: PAGE_SIZE,
  query: "",
  timer: 0,
  showingLabel: "",
  noneLabel: "",
  emptyLabel: "",

  initialize() {
    this.setupHTML()
    if (!this.shouldLoad()) { return }
    this.parse()
    this.readURL()
    this.bind()
    this.render()
  },

  setupHTML() {
    this.containers = {
      progress: document.getElementById("stories-progress"),
      unread: document.getElementById("stories-unread"),
      read: document.getElementById("stories-read"),
    }
    this.sections = {
      progress: document.querySelector('[data-shelf-section="progress"]'),
      unread: document.querySelector('[data-shelf-section="unread"]'),
      read: document.querySelector('[data-shelf-section="read"]'),
    }
    this.dataNode = document.getElementById("hidden-bookshelf-metadata")
    this.appNode = document.getElementById("bookshelf-app")
    this.searchForm = document.getElementById("bookshelf-search") as HTMLFormElement
    this.searchInput = document.getElementById("bookshelf-query") as HTMLInputElement
    this.statusNode = document.getElementById("bookshelf-status")
    this.moreButton = document.getElementById("bookshelf-more") as HTMLButtonElement
    this.allButton = document.getElementById("bookshelf-all") as HTMLButtonElement

    this.showingLabel = this.appNode?.dataset.labelShowing || "{shown} / {total}"
    this.noneLabel = this.appNode?.dataset.labelNone || "No stories match."
    this.emptyLabel = this.appNode?.dataset.labelEmpty || "This category is empty."
  },

  shouldLoad() { return this.allHTMLPresent() },
  allHTMLPresent() {
    return this.containers.unread && this.containers.progress && this.containers.read && this.dataNode
  },

  parse() {
    const children = Array.from(this.dataNode!.children) as HTMLSpanElement[]
    this.items = children.map((child) => ({
      url: child.dataset.url || "",
      id: child.dataset.storyId || "",
      title: child.dataset.title || "",
      content: child.dataset.content || "",
      search: child.dataset.search || "",
      icon: child.dataset.icon || "",
      timeperiodClass: child.dataset.timeperiod || "",
      chapters: parseInt(child.dataset.chapters || "10", 10) || 10,
      harmony: child.dataset.harmony === "true",
      status: child.dataset.status || "available",
    })).filter((item) => item.url && item.id && item.title)
    for (const item of this.items) { Data.migrateStoryData(item.title, item.id) }
  },

  readURL() {
    const params = new URLSearchParams(window.location.search)
    this.query = (params.get("q") || "").trim()
    const limit = parseInt(params.get("limit") || "", 10)
    this.limit = Number.isFinite(limit) && limit >= MIN_LIMIT ? Math.min(limit, MAX_LIMIT) : PAGE_SIZE
    if (this.searchInput) { this.searchInput.value = this.query }
  },

  writeURL() {
    const url = new URL(window.location.href)
    if (this.query) { url.searchParams.set("q", this.query) }
    else { url.searchParams.delete("q") }
    if (this.limit !== PAGE_SIZE) { url.searchParams.set("limit", String(this.limit)) }
    else { url.searchParams.delete("limit") }
    window.history.replaceState({}, "", url)
  },

  bind() {
    if (this.searchForm) {
      this.searchForm.addEventListener("submit", (event) => {
        event.preventDefault()
        this.query = this.searchInput?.value.trim() || ""
        this.render()
      })
    }

    if (this.searchInput) {
      this.searchInput.addEventListener("input", () => {
        window.clearTimeout(this.timer)
        this.timer = window.setTimeout(() => {
          this.query = this.searchInput?.value.trim() || ""
          this.render()
        }, 120)
      })
    }

    this.moreButton?.addEventListener("click", () => {
      this.limit = Math.min(this.limit + PAGE_SIZE, MAX_LIMIT)
      this.render()
    })

    this.allButton?.addEventListener("click", () => {
      this.limit = MAX_LIMIT
      this.render()
    })

    window.addEventListener("popstate", () => {
      this.readURL()
      this.render()
    })
  },

  normalize(text: string) {
    return text.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase()
  },

  tokenize(text: string) {
    return this.normalize(text).split(/\s+/).filter(Boolean)
  },

  matchesToken(haystack: string, token: string) {
    if (haystack.includes(token)) { return true }
    // Simple plural fallback: "pirates" also finds "pirate", "stories" finds "story".
    if (token.length > 3 && token.endsWith("ies")) {
      if (haystack.includes(token.slice(0, -3) + "y")) { return true }
    }
    if (token.length > 3 && token.endsWith("s")) {
      if (haystack.includes(token.slice(0, -1))) { return true }
    }
    return false
  },

  matches(item: ShelfItem, tokens: string[]) {
    if (!tokens.length) { return true }
    const haystack = this.normalize(item.search || (item.title + " " + item.content))
    return tokens.every((token) => this.matchesToken(haystack, token))
  },

  statusFor(item: ShelfItem): SectionName {
    const num = Data.readStoryData(item.id, "num")
    if (num >= (item.chapters || 10)) { return "read" }
    if (num >= 0) { return "progress" }
    return "unread"
  },

  render() {
    const tokens = this.tokenize(this.query)
    const searching = tokens.length > 0
    const groups: Record<SectionName, ShelfItem[]> = { progress: [], unread: [], read: [] }
    const matched: ShelfItem[] = []

    for (const item of this.items) {
      if (!this.matches(item, tokens)) { continue }
      matched.push(item)
      groups[this.statusFor(item)].push(item)
    }

    let largest = 0
    let shownTotal = 0
    for (const name of Object.keys(groups) as SectionName[]) {
      this.renderSection(name, groups[name], searching)
      largest = Math.max(largest, groups[name].length)
      shownTotal += searching ? groups[name].length : Math.min(this.limit, groups[name].length)
    }

    if (this.statusNode) {
      if (searching && matched.length === 0) {
        this.statusNode.textContent = this.noneLabel.replace("{query}", this.query)
      } else {
        this.statusNode.textContent = this.showingLabel
          .replace("{shown}", String(shownTotal))
          .replace("{total}", String(matched.length))
      }
    }

    const hasMore = !searching && largest > this.limit
    if (this.moreButton) { this.moreButton.hidden = !hasMore }
    if (this.allButton) { this.allButton.hidden = !hasMore }

    this.writeURL()
    ProgressSaver.updateSummaries()
  },

  renderSection(name: SectionName, items: ShelfItem[], searching: boolean) {
    const container = this.containers[name]
    if (!container) { return }
    container.textContent = ""

    const section = this.sections[name]
    if (section) { section.hidden = searching && items.length === 0 }

    const limit = searching ? items.length : this.limit
    if (!items.length) {
      if (!searching) {
        const empty = document.createElement("li")
        const text = document.createElement("em")
        text.textContent = this.emptyLabel
        empty.appendChild(text)
        container.appendChild(empty)
      }
    } else {
      for (const item of items.slice(0, limit)) {
        this.displaySummary(item, item.url, container)
      }
    }

    const count = document.querySelector(`[data-section-status="${name}"]`) as HTMLElement | null
    if (count) {
      count.textContent = items.length ? `${Math.min(limit, items.length)} / ${items.length}` : ""
    }
  },

  // Displays a summary block dynamically
  displaySummary(item: ShelfItem, url: string, container: HTMLElement) {
    const template = Data.getSummaryTemplate()
    if (!template) { return }
    const summaryNode: HTMLElement = template.cloneNode(true) as HTMLElement
    container.appendChild(summaryNode)
    summaryNode.style.display = "block"

    // Other scripts may add classes to clones, so reset the list first.
    summaryNode.className = ""
    summaryNode.classList.add("summary")
    if (item.timeperiodClass) { summaryNode.classList.add(item.timeperiodClass) }

    const link = summaryNode.getElementsByClassName("neutral-link")[0] as HTMLAnchorElement
    if (link) { link.href = url }

    const icons = Array.from(summaryNode.getElementsByClassName("story-icon")) as HTMLImageElement[]
    for (const icon of icons) { icon.src = item.icon }

    const story = item.title
    const storyNames = Array.from(summaryNode.getElementsByClassName("story-name")) as HTMLElement[]
    for (const storyName of storyNames) {
      storyName.innerHTML = story.toUpperCase()
      storyName.setAttribute("story-id", item.id)
      storyName.setAttribute("data-chapter-count", String(item.chapters || 10))
    }

    const chapterNames = Array.from(summaryNode.getElementsByClassName("chapter-name")) as HTMLElement[]
    for (const chapterName of chapterNames) {
      chapterName.innerHTML = story.toUpperCase()
      chapterName.setAttribute("story-id", item.id)
    }

    if (item.harmony) { summaryNode.classList.add("summary--harmony") }
    const harmonyWrap = summaryNode.querySelector(".js-harmony-wrap") as HTMLElement | null
    if (harmonyWrap) { harmonyWrap.hidden = !item.harmony }
    const statusWraps = Array.from(summaryNode.querySelectorAll(".js-story-status-wrap")) as HTMLElement[]
    for (const wrap of statusWraps) { wrap.hidden = wrap.dataset.status !== item.status }

    const heading = summaryNode.getElementsByClassName("summary-title")[0]
    if (heading) { heading.innerHTML = story }

    const contentNode = summaryNode.getElementsByClassName("summary-blurb")[0]
    if (contentNode) { contentNode.innerHTML = item.content }
  },
}
