// Selecting a word or name in the reader opens a small popup with a
// dictionary entry (English only, free dictionary API), a Wiktionary link, a
// link into the site search and a direct link when the text matches a
// character, story, cycle, time period, bundle or article on this site.

type LookupEntry = [string, string, string]

type LookupData = {
  entries: Record<string, LookupEntry>
  labels: Record<string, string>
}

type DefinitionResult = {
  partOfSpeech?: string
  definition?: string
}

export default class SelectionLookup {
  static data: LookupData | null = null
  static popup: HTMLElement | null = null
  static title: HTMLElement | null = null
  static actions: HTMLElement | null = null
  static result: HTMLElement | null = null
  static currentWord = ""
  static requestId = 0
  static controller: AbortController | null = null

  static initialize() {
    if (!document.querySelector(".reader")) { return }
    const dataNode = document.getElementById("selection-lookup-data")
    if (!dataNode) { return }
    try {
      let parsed = JSON.parse(dataNode.textContent || "{}")
      if (typeof parsed === "string") { parsed = JSON.parse(parsed) }
      this.data = parsed
    } catch (error) {
      this.data = null
    }
    if (!this.data || !this.data.labels) { return }

    this.buildPopup()

    document.addEventListener("mouseup", (event) => this.handleMouseUp(event))
    document.addEventListener("touchend", () => {
      window.setTimeout(() => this.handleSelection(), 10)
    }, { passive: true })
    document.addEventListener("keyup", (event) => {
      if (event.key === "Shift" || event.shiftKey) { this.handleSelection() }
    })
    document.addEventListener("pointerdown", (event) => {
      if (!this.popup || this.popup.hidden) { return }
      if (this.popup.contains(event.target as Node)) { return }
      this.close()
    })
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && this.popup && !this.popup.hidden) { this.close() }
    })
    window.addEventListener("scroll", () => this.close(), { passive: true })
    window.addEventListener("resize", () => this.close(), { passive: true })
  }

  static buildPopup() {
    const popup = document.createElement("div")
    popup.className = "lookup-popup"
    popup.id = "selection-lookup"
    popup.setAttribute("role", "dialog")
    popup.setAttribute("aria-label", this.data?.labels.heading.replace("{word}", "") || "Lookup")
    popup.hidden = true

    const header = document.createElement("div")
    header.className = "lookup-header"
    this.title = document.createElement("p")
    this.title.className = "lookup-title"
    header.appendChild(this.title)

    const close = document.createElement("button")
    close.type = "button"
    close.className = "lookup-close"
    close.textContent = "×"
    close.setAttribute("aria-label", this.data?.labels.close || "Close")
    close.title = this.data?.labels.close || "Close"
    close.addEventListener("click", () => this.close())
    header.appendChild(close)
    popup.appendChild(header)

    this.actions = document.createElement("div")
    this.actions.className = "lookup-actions"
    popup.appendChild(this.actions)

    this.result = document.createElement("div")
    this.result.className = "lookup-result"
    this.result.setAttribute("aria-live", "polite")
    popup.appendChild(this.result)

    document.body.appendChild(popup)
    this.popup = popup
  }

  static normalize(text: string) {
    return text
      .replace(/\u00a0/g, " ")
      .trim()
      .replace(/^[\s"'“”‘’(\[{.,;:!?]+/, "")
      .replace(/[\s"'“”‘’)\]}.,;:!?]+$/, "")
      .replace(/’/g, "'")
      .replace(/\s+/g, " ")
  }

  static handleMouseUp(event: MouseEvent) {
    if (!this.popup) { return }
    if (this.popup.contains(event.target as Node)) { return }
    this.handleSelection()
  }

  static handleSelection() {
    if (!this.data || !this.popup) { return }
    const selection = window.getSelection()
    if (!selection || selection.isCollapsed || selection.rangeCount === 0) {
      this.close()
      return
    }

    const range = selection.getRangeAt(0)
    const reader = document.querySelector(".reader")
    if (!reader || !reader.contains(range.commonAncestorContainer)) { return }

    const word = this.normalize(selection.toString())
    if (!word) { this.close(); return }
    // Long selections are usually whole sentences or paragraphs, not lookups.
    if (word.length > 80 || word.split(" ").length > 6) { this.close(); return }

    this.open(word, range.getBoundingClientRect())
  }

  static open(word: string, rect: DOMRect) {
    if (!this.data || !this.popup || !this.title || !this.actions || !this.result) { return }
    const labels = this.data.labels
    if (word === this.currentWord && !this.popup.hidden) { return }
    this.currentWord = word
    this.requestId++
    const requestId = this.requestId
    this.controller?.abort()
    this.controller = null

    this.title.textContent = labels.heading.replace("{word}", word)
    this.actions.textContent = ""
    this.result.textContent = ""

    const lower = word.toLowerCase()
    const key = this.data.entries[lower] ? lower : (lower.endsWith("'s") && this.data.entries[lower.slice(0, -2)] ? lower.slice(0, -2) : lower)
    const entry = this.data.entries[key]
    if (entry) {
      const [label, url, type] = entry
      const link = document.createElement("a")
      link.className = "lookup-action"
      link.href = url
      const typeLabel = labels[type] || "{name}"
      link.textContent = typeLabel.replace("{name}", label)
      this.actions.appendChild(link)
    }

    this.actions.appendChild(this.wiktionaryLink(word, labels))
    const isEnglishWord = labels.lang === "en" && /^[A-Za-z][A-Za-z'-]*$/.test(word) && word.length > 0
    if (isEnglishWord) {
      this.fetchDefinition(word, labels, requestId)
    }

    const searchLink = document.createElement("a")
    searchLink.className = "lookup-action"
    searchLink.href = `${labels.search_url}?query=${encodeURIComponent(word)}`
    searchLink.textContent = labels.search
    this.actions.appendChild(searchLink)

    this.popup.hidden = false
    this.position(rect)
  }

  static wiktionaryLink(word: string, labels: Record<string, string>) {
    const link = document.createElement("a")
    link.className = "lookup-action"
    link.href = `https://${labels.lang}.wiktionary.org/wiki/${encodeURIComponent(word)}`
    link.target = "_blank"
    link.rel = "noopener"
    link.textContent = labels.wiktionary
    return link
  }

  static async fetchDefinition(word: string, labels: Record<string, string>, requestId: number) {
    if (!this.result) { return }
    this.result.textContent = labels.loading
    try {
      this.controller = new AbortController()
      const response = await fetch(`https://api.dictionaryapi.dev/api/v2/entries/en/${encodeURIComponent(word.toLowerCase())}`, {
        signal: this.controller.signal,
      })
      if (requestId !== this.requestId) { return }
      if (!response.ok) throw new Error("No definition")
      const data = await response.json()
      if (requestId !== this.requestId) { return }
      const meaning = data?.[0]?.meanings?.[0]
      const definition = meaning?.definitions?.[0]
      if (!definition?.definition) throw new Error("No definition")
      this.renderDefinition(word, meaning.partOfSpeech || "", definition)
    } catch (error) {
      if (requestId !== this.requestId) { return }
      if ((error as Error)?.name === "AbortError") { return }
      this.result.textContent = labels.none
    }
  }

  static renderDefinition(word: string, partOfSpeech: string, definition: DefinitionResult) {
    if (!this.result || !this.data) { return }
    this.result.textContent = ""
    const line = document.createElement("p")
    const wordSpan = document.createElement("span")
    wordSpan.className = "lookup-result-word"
    wordSpan.textContent = word
    line.appendChild(wordSpan)
    if (partOfSpeech) { line.appendChild(document.createTextNode(` (${partOfSpeech})`)) }
    line.appendChild(document.createTextNode(`: ${definition.definition}`))
    this.result.appendChild(line)
  }

  static position(rect: DOMRect) {
    if (!this.popup) { return }
    const margin = 8
    const box = this.popup.getBoundingClientRect()
    let left = rect.left + rect.width / 2 - box.width / 2
    left = Math.min(Math.max(left, margin), Math.max(margin, window.innerWidth - box.width - margin))
    let top = rect.bottom + margin
    if (top + box.height > window.innerHeight - margin) {
      top = rect.top - box.height - margin
    }
    top = Math.max(margin, top)
    this.popup.style.left = `${left}px`
    this.popup.style.top = `${top}px`
  }

  static close() {
    if (!this.popup || this.popup.hidden) { return }
    this.popup.hidden = true
    this.currentWord = ""
    this.requestId++
    this.controller?.abort()
    this.controller = null
  }
}
