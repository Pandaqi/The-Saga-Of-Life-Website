/**
 * Bundle overview tools. Hugo renders the bundles newest first; this adds
 * live search by bundle name or number and a reverse-order toggle.
 */
type BundleGroup = {
  el: HTMLElement
  grid: HTMLElement | null
  cards: HTMLElement[]
}

export default {
  app: null as HTMLElement | null,
  groupsRoot: null as HTMLElement | null,
  queryInput: null as HTMLInputElement | null,
  toggleButton: null as HTMLButtonElement | null,
  orderNote: null as HTMLElement | null,
  noResults: null as HTMLElement | null,
  groups: [] as BundleGroup[],
  reversed: false,
  query: "",
  timer: 0,
  labelNewest: "Newest bundles first",
  labelOldest: "Oldest bundles first",

  initialize() {
    this.app = document.getElementById("bundle-overview")
    this.groupsRoot = document.getElementById("bundle-groups")
    if (!this.app || !this.groupsRoot) { return }

    this.queryInput = document.getElementById("bundle-query") as HTMLInputElement | null
    this.toggleButton = document.getElementById("bundle-sort-toggle") as HTMLButtonElement | null
    this.orderNote = document.getElementById("bundle-order-note")
    this.noResults = document.getElementById("bundle-no-results")
    this.labelNewest = this.app.dataset.labelNewest || this.labelNewest
    this.labelOldest = this.app.dataset.labelOldest || this.labelOldest

    this.groups = Array.from(this.groupsRoot.querySelectorAll<HTMLElement>("[data-bundle-group]")).map((el) => {
      const grid = el.querySelector<HTMLElement>(".summary-grid")
      const cards = Array.from(el.querySelectorAll<HTMLElement>(".summary--bundle"))
      return { el, grid, cards }
    })

    this.toggleButton?.addEventListener("click", () => {
      this.reversed = !this.reversed
      this.toggleButton?.setAttribute("aria-pressed", String(this.reversed))
      if (this.orderNote) {
        this.orderNote.textContent = this.reversed ? this.labelOldest : this.labelNewest
      }
      this.applyOrder()
      this.applySearch()
    })

    this.queryInput?.addEventListener("input", () => {
      window.clearTimeout(this.timer)
      this.timer = window.setTimeout(() => {
        this.query = this.queryInput?.value.trim() || ""
        this.applySearch()
      }, 120)
    })
  },

  normalize(text: string) {
    return text.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase()
  },

  cardMatches(card: HTMLElement, query: string) {
    if (!query) { return true }
    const title = this.normalize(card.dataset.bundleTitle || "")
    if (title.includes(query)) { return true }
    if (!/^\d+$/.test(query)) { return false }
    const number = (card.dataset.bundleNumber || "").padStart(3, "0")
    return number.includes(query)
  },

  applyOrder() {
    if (!this.groupsRoot) { return }
    const groups = this.reversed ? [...this.groups].reverse() : this.groups
    for (const group of groups) {
      this.groupsRoot.appendChild(group.el)
      if (!group.grid) { continue }
      const cards = this.reversed ? [...group.cards].reverse() : group.cards
      for (const card of cards) { group.grid.appendChild(card) }
    }
  },

  applySearch() {
    const query = this.normalize(this.query)
    let totalVisible = 0
    for (const group of this.groups) {
      let groupVisible = 0
      for (const card of group.cards) {
        const match = this.cardMatches(card, query)
        card.hidden = !match
        if (match) { groupVisible += 1 }
      }
      group.el.hidden = groupVisible === 0
      totalVisible += groupVisible
    }
    if (this.noResults) {
      this.noResults.hidden = !(query && totalVisible === 0)
    }
  },
}
