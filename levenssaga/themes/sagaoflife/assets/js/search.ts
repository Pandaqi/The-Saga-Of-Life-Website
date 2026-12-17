// Client-side search powered by Hugo's built-in search index.
// The language-specific client module is imported on demand.

type Hit = {
  id?: string
  url: string
  pageUrl?: string
  title: string
  snippet?: string
  pageCrumbs?: string[]
  localCrumbs?: string[]
}

type SearchClient = {
  init: () => Promise<void>
  search: (query: string, options?: object) => Promise<{ total: number; results: Hit[] }>
  filters: () => Promise<Record<string, Record<string, number>>>
}

type FilterValue = { value: string; count: number | null }

const FACETS = ["cycle", "timeperiod", "bundle", "genre"]

export default {
  app: null as HTMLElement | null,
  client: null as SearchClient | null,
  input: null as HTMLInputElement | null,
  results: null as HTMLElement | null,
  status: null as HTMLElement | null,
  filtersNode: null as HTMLDetailsElement | null,
  filterGroups: null as HTMLElement | null,
  icons: {} as Record<string, string>,
  cycleTitles: {} as Record<string, string>,
  timeperiodTitles: {} as Record<string, string>,
  labels: {} as Record<string, string>,
  active: {} as Record<string, Set<string>>,
  pageFacets: {} as Record<string, string[]>,
  lockedChapters: [] as string[],
  timer: 0,
  requestId: 0,

  async initialize() {
    this.app = document.getElementById("search-app")
    if (!this.app) { return }

    this.input = document.getElementById("search-page-input") as HTMLInputElement
    this.results = document.getElementById("search-results")
    this.status = document.getElementById("search-status")
    this.filtersNode = document.getElementById("search-filters") as HTMLDetailsElement
    this.filterGroups = document.getElementById("search-filter-groups")

    this.labels = {
      resultOne: this.app.dataset.labelResultOne || "result",
      resultMany: this.app.dataset.labelResultMany || "results",
      noResults: this.app.dataset.labelNoResults || "No results found.",
      error: this.app.dataset.labelError || "Search is not available right now.",
      loading: this.app.dataset.labelLoading || "Searching ...",
      cycle: this.app.dataset.labelCycle || "Cycle",
      timeperiod: this.app.dataset.labelTimeperiod || "Time period",
      bundle: this.app.dataset.labelBundle || "Bundle",
      genre: this.app.dataset.labelGenre || "Genre",
    }

    try {
      this.icons = JSON.parse(this.app.dataset.icons || "{}")
    } catch (error) {
      this.icons = {}
    }

    try {
      this.cycleTitles = JSON.parse(this.app.dataset.cycleTitles || "{}")
    } catch (error) {
      this.cycleTitles = {}
    }

    try {
      this.timeperiodTitles = JSON.parse(this.app.dataset.timeperiodTitles || "{}")
    } catch (error) {
      this.timeperiodTitles = {}
    }

    try {
      const locked = JSON.parse(this.app.dataset.lockedChapters || "[]")
      this.lockedChapters = Array.isArray(locked) ? locked.filter((url) => typeof url === "string") : []
    } catch (error) {
      this.lockedChapters = []
    }

    const queryParam = new URLSearchParams(window.location.search).get("query") || ""
    if (this.input) { this.input.value = queryParam }

    const form = document.getElementById("search-page-form") as HTMLFormElement
    if (form) {
      form.addEventListener("submit", (ev) => {
        ev.preventDefault()
        this.updateURL()
        this.runSearch()
      })
    }

    if (this.input) {
      this.input.addEventListener("input", () => {
        window.clearTimeout(this.timer)
        this.timer = window.setTimeout(() => {
          this.updateURL()
          this.runSearch()
        }, 150)
      })
    }

    const clearBtn = document.getElementById("search-clear-filters")
    if (clearBtn) {
      clearBtn.addEventListener("click", () => {
        this.active = {}
        this.renderFilterState()
        this.runSearch()
      })
    }

    await this.loadClient()
    await this.loadMeta()
    await this.loadFilters()
    await this.runSearch()
  },

  async loadClient() {
    const url = this.app?.dataset.searchClient
    if (!url) { return }
    try {
      const base = new URL(".", new URL(url, window.location.href)).pathname
      const module = await import(/* @vite-ignore */ url)
      this.client = module.createSearch({ base })
      await this.client?.init()
    } catch (error) {
      console.error("Search client failed to load", error)
      this.client = null
    }
  },

  // Read the index metadata directly to map each page to its facet values
  // (the search client only exposes facet counts).
  async loadMeta() {
    const url = this.app?.dataset.searchClient
    if (!url) { return }
    try {
      const base = new URL(".", new URL(url, window.location.href))
      const response = await fetch(new URL("meta.json", base))
      if (!response.ok) { return }
      const meta = await response.json()
      if (!meta.facets || !meta.pages) { return }

      for (const [facet, values] of Object.entries(meta.facets as Record<string, Record<string, number[]>>)) {
        for (const [value, deltas] of Object.entries(values)) {
          let pageId = 0
          for (const delta of deltas) {
            pageId += delta
            const page = meta.pages[pageId]
            if (!page) { continue }
            const pageURL = page[0]
            this.pageFacets[pageURL] = this.pageFacets[pageURL] || []
            this.pageFacets[pageURL].push(value)
          }
        }
      }
    } catch (error) {
      console.error("Search metadata failed to load", error)
    }
  },

  async loadFilters() {
    if (!this.client || !this.filterGroups) { return }
    try {
      const raw = await this.client.filters()
      let hasAny = false
      for (const facet of FACETS) {
        const values = raw[facet] || {}
        const items: FilterValue[] = Object.entries(values)
          .map(([value, count]) => ({ value, count }))
          .sort((a, b) => this.displayFacetValue(a.value).localeCompare(this.displayFacetValue(b.value)))
        if (!items.length) { continue }
        hasAny = true
        this.filterGroups.appendChild(this.buildFilterGroup(facet, items))
      }
      if (hasAny && this.filtersNode) { this.filtersNode.hidden = false }
    } catch (error) {
      console.error("Search filters failed to load", error)
    }
  },

  buildFilterGroup(facet: string, items: FilterValue[]) {
    const group = document.createElement("fieldset")
    group.className = "search-filter-group"
    group.dataset.facet = facet
    const legend = document.createElement("legend")
    legend.textContent = this.labels[facet] || facet
    group.appendChild(legend)

    for (const item of items) {
      const label = document.createElement("label")
      label.className = "search-filter-option"
      const checkbox = document.createElement("input")
      checkbox.type = "checkbox"
      checkbox.value = item.value
      checkbox.addEventListener("change", () => {
        if (checkbox.checked) {
          this.active[facet] = this.active[facet] || new Set()
          this.active[facet].add(item.value)
        } else {
          this.active[facet]?.delete(item.value)
        }
        this.runSearch()
      })
      label.appendChild(checkbox)
      const text = document.createElement("span")
      const labelText = this.displayFacetValue(item.value)
      text.textContent = item.count === null ? labelText : `${labelText} (${item.count})`
      label.appendChild(text)
      group.appendChild(label)
    }
    return group
  },

  renderFilterState() {
    if (!this.filterGroups) { return }
    const boxes = this.filterGroups.querySelectorAll("input[type=checkbox]") as NodeListOf<HTMLInputElement>
    for (const box of boxes) {
      const facet = box.closest("fieldset")?.dataset.facet || ""
      box.checked = this.active[facet]?.has(box.value) || false
    }
  },

  buildSearchFilters() {
    const filters: Record<string, string[]> = {}
    for (const [facet, values] of Object.entries(this.active)) {
      if (values.size) { filters[facet] = Array.from(values) }
    }
    return filters
  },

  updateURL() {
    const query = this.input?.value.trim() || ""
    const url = new URL(window.location.href)
    if (query) { url.searchParams.set("query", query) }
    else { url.searchParams.delete("query") }
    window.history.replaceState({}, "", url)
  },

  async runSearch() {
    if (!this.results || !this.status) { return }
    const query = this.input?.value.trim() || ""
    const filters = this.buildSearchFilters()
    if (!this.client) {
      this.status.textContent = this.labels.error
      this.results.textContent = ""
      return
    }
    if (!query && Object.keys(filters).length === 0) {
      this.status.textContent = ""
      this.results.textContent = ""
      return
    }

    const requestId = ++this.requestId
    this.status.textContent = this.labels.loading

    try {
      const { total, results } = await this.client.search(query, {
        limit: 30,
        filters,
      })
      if (requestId !== this.requestId) { return }
      const allHits = results || []
      const visibleHits = allHits.filter((hit) => !this.isLockedChapter(hit.url || hit.pageUrl || ""))
      const hidden = allHits.length - visibleHits.length
      this.renderResults(query, hidden > 0 ? visibleHits.length : total, visibleHits)
    } catch (error) {
      if (requestId !== this.requestId) { return }
      console.error("Search failed", error)
      this.status.textContent = this.labels.error
      this.results.textContent = ""
    }
  },

  isLockedChapter(url: string) {
    if (!this.lockedChapters.length) { return false }
    let path = url
    try {
      path = new URL(url, window.location.href).pathname
    } catch (error) {
      // Keep the raw value when the URL cannot be parsed.
    }
    return this.lockedChapters.some((locked) => path === locked || path.startsWith(locked))
  },

  renderResults(query: string, total: number, hits: Hit[]) {
    if (!this.results || !this.status) { return }
    this.results.textContent = ""
    const label = total === 1 ? this.labels.resultOne : this.labels.resultMany
    this.status.textContent = `${total} ${label}`

    if (!hits.length) {
      this.status.textContent = this.labels.noResults
      return
    }

    for (const hit of hits) {
      this.results.appendChild(this.buildResultCard(query, hit))
    }
  },

  appendHighlighted(parent: HTMLElement, text: string, query: string) {
    const terms = query
      .replace(/"/g, " ")
      .trim()
      .split(/\s+/)
      .filter((term) => term.length >= 2)
      .sort((a, b) => b.length - a.length)

    if (!terms.length) {
      parent.textContent = text
      return
    }

    const pattern = terms.map((term) => term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")
    const parts = text.split(new RegExp(`(${pattern})`, "gi"))
    for (const part of parts) {
      if (!part) { continue }
      if (terms.some((term) => term.toLowerCase() === part.toLowerCase())) {
        const mark = document.createElement("mark")
        mark.className = "search-highlight"
        mark.textContent = part
        parent.appendChild(mark)
      } else {
        parent.appendChild(document.createTextNode(part))
      }
    }
  },

  displayFacetValue(value: string) {
    return this.cycleTitles[value] || this.timeperiodTitles[value] || value
  },

  bookIcon(url: string) {
    let match = ""
    for (const bookURL of Object.keys(this.icons)) {
      if (url.startsWith(bookURL) && bookURL.length > match.length) { match = bookURL }
    }
    return match ? this.icons[match] : ""
  },

  // Chapters inherit the facet values of their book for display purposes.
  facetsForPage(pageURL: string) {
    if (this.pageFacets[pageURL]) { return this.pageFacets[pageURL] }
    let match = ""
    for (const bookURL of Object.keys(this.pageFacets)) {
      if (pageURL.startsWith(bookURL) && bookURL.length > match.length) { match = bookURL }
    }
    return match ? this.pageFacets[match] : []
  },

  buildResultCard(query: string, hit: Hit) {
    const card = document.createElement("article")
    card.className = "search-result"

    const pageURL = hit.pageUrl || hit.url

    const icon = this.bookIcon(pageURL)
    if (icon) {
      const thumb = document.createElement("div")
      thumb.className = "search-result-thumb"
      const img = document.createElement("img")
      img.src = icon
      img.alt = ""
      img.width = 64
      img.height = 64
      img.className = "icon-md"
      img.loading = "lazy"
      img.decoding = "async"
      thumb.appendChild(img)
      card.appendChild(thumb)
    }

    const inner = document.createElement("div")
    inner.className = "search-result-inner"

    const heading = document.createElement("h2")
    heading.className = "search-result-title"
    const link = document.createElement("a")
    link.href = hit.url
    this.appendHighlighted(link, hit.title, query)
    heading.appendChild(link)
    inner.appendChild(heading)

    const crumbs = (hit.pageCrumbs || []).filter(Boolean)
    if (crumbs.length > 1) {
      const crumbNode = document.createElement("p")
      crumbNode.className = "section-metadata flex font-bold gap-sm items-center flex-wrap"
      crumbNode.textContent = crumbs.slice(0, -1).join(" / ")
      inner.appendChild(crumbNode)
    }

    if (hit.snippet) {
      const snippet = document.createElement("p")
      snippet.className = "search-result-snippet"
      this.appendHighlighted(snippet, hit.snippet, query)
      inner.appendChild(snippet)
    }

    const facetValues = this.facetsForPage(pageURL)
    if (facetValues.length) {
      const tags = document.createElement("div")
      tags.className = "search-result-tags"
      for (const value of facetValues.slice(0, 6)) {
        const tag = document.createElement("span")
        tag.className = "search-result-tag"
        tag.textContent = this.displayFacetValue(value)
        tags.appendChild(tag)
      }
      inner.appendChild(tags)
    }

    card.appendChild(inner)
    return card
  },
}
