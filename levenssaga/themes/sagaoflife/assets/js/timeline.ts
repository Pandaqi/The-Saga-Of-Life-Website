// Timeline page. vis-timeline handles the long canvas, zooming, panning and
// row layout. This file supplies the story data, the compressed deep-time
// scale, searching and the site-specific presentation.
declare const vis: any

type ScaleMode = "compressed" | "relative"
type SortMode = "chronology" | "longest" | "cycle"

const MS_YEAR = 365.25 * 24 * 60 * 60 * 1000
const EPOCH_MS = Date.UTC(2000, 0, 1)
function escapeHtml(value: unknown): string
{
  return String(value ?? "").replace(/[&<>"']/g, (char) => {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;" }[char] || char
  })
}

function normalise(value: unknown): string
{
  return String(value ?? "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
}

function readTimelineData(): any
{
  const rawData = document.getElementById("timeline-data")?.textContent || "{}"
  let parsedData = JSON.parse(rawData)
  if (typeof parsedData === "string") { parsedData = JSON.parse(parsedData) }
  return parsedData
}

function formatTimelineYear(data: any, numberFormat: Intl.NumberFormat, year: number): string
{
  const rounded = Math.round(year)
  const abs = Math.abs(rounded)
  const era = rounded < 0 ? data.strings.beforeSoulsaw : ""
  if (abs >= 1000000000) {
    return `${numberFormat.format(abs / 1000000000)}B ${era}`.trim()
  }
  if (abs >= 1000000) {
    return `${numberFormat.format(abs / 1000000)}M ${era}`.trim()
  }
  if (abs >= 10000) {
    return `${numberFormat.format(Math.round(abs / 1000))}k ${era}`.trim()
  }
  return `${numberFormat.format(abs)}${rounded < 0 ? " " + era : ""}`
}

function formatTimelineRange(data: any, numberFormat: Intl.NumberFormat, start: number, end: number): string
{
  if (Number(start) === Number(end)) { return formatTimelineYear(data, numberFormat, start) }
  const first = formatTimelineYear(data, numberFormat, start)
  const second = formatTimelineYear(data, numberFormat, end)
  if (first === second) {
    // A short span can round to the same label twice (20k to 20k). Show the
    // exact years instead, so the reader sees that there is a range at all.
    const exact = (year: number) => {
      const rounded = Math.round(year)
      const era = rounded < 0 ? data.strings.beforeSoulsaw : ""
      return `${numberFormat.format(Math.abs(rounded))} ${era}`.trim()
    }
    return `${exact(start)} – ${exact(end)}`
  }
  return `${first} – ${second}`
}

class SagaTimeline
{
  root: HTMLElement
  data: any
  timeline: any
  canvas: HTMLElement
  status: HTMLElement | null
  loading: HTMLElement | null
  searchInput: HTMLInputElement | null
  searchResults: HTMLElement | null
  axisEl: HTMLElement | null
  axisTrack: HTMLElement | null
  periodRibbon: HTMLElement | null
  axisFrame: number
  scaleButton: HTMLButtonElement | null
  scaleNote: HTMLElement | null
  sortSelect: HTMLSelectElement | null
  periods: any[]
  periodBounds: Record<string, any>
  periodWeights: number[]
  periodStarts: number[]
  periodTotal: number
  cycles: any[]
  stories: any[]
  storyById: Record<string, any>
  itemMap: Map<string, any>
  mode: ScaleMode
  sortMode: SortMode
  minYear: number
  maxYear: number
  displayMin: number
  displayMax: number
  displaySpan: number
  searchEntries: any[]
  cutIds: string[]
  axisStep: number
  numberFormat: Intl.NumberFormat

  constructor(root: HTMLElement)
  {
    this.root = root
    this.data = readTimelineData()
    this.canvas = root.querySelector("[data-timeline-canvas]") as HTMLElement
    this.status = root.querySelector("[data-timeline-status]")
    this.loading = root.querySelector("[data-timeline-loading]")
    this.searchInput = root.querySelector("#timeline-search")
    this.searchResults = root.querySelector("#timeline-search-results")
    this.axisEl = root.querySelector("[data-timeline-axis]")
    this.axisTrack = root.querySelector("[data-timeline-axis-track]")
    this.periodRibbon = root.querySelector("[data-timeline-period-ribbon]")
    this.axisFrame = 0
    this.scaleButton = root.querySelector("[data-timeline-scale]")
    this.scaleNote = root.querySelector("[data-timeline-scale-note]")
    this.sortSelect = root.querySelector("#timeline-sort")
    this.periods = Array.isArray(this.data.periods) ? this.data.periods : []
    this.periodBounds = {}
    this.periodWeights = []
    this.periodStarts = []
    this.periodTotal = 1
    this.cycles = Array.isArray(this.data.cycles) ? this.data.cycles : []
    this.stories = Array.isArray(this.data.stories) ? this.data.stories : []
    this.storyById = {}
    this.itemMap = new Map()
    this.mode = "compressed"
    this.sortMode = "chronology"
    this.searchEntries = []
    this.cutIds = []
    this.axisStep = 0
    this.numberFormat = new Intl.NumberFormat(
      this.data.lang === "nl" ? "nl-NL" : "en-GB",
      { maximumFractionDigits: 2 }
    )

    for (const story of this.stories) { this.storyById[story.id] = story }

    const years: number[] = []
    for (const period of this.periods) {
      const start = Number(period.start)
      const end = Number(period.end)
      if (Number.isFinite(start)) { years.push(start) }
      if (Number.isFinite(end)) { years.push(end) }
    }
    for (const story of this.stories) {
      for (const span of story.spans || []) {
        const start = Number(span.start) || 0
        const end = Number(span.end ?? span.start) || 0
        years.push(start, end)
      }
    }
    this.minYear = years.length ? Math.min(...years) : 0
    this.maxYear = years.length ? Math.max(...years) : 1
    if (this.maxYear === this.minYear) { this.maxYear = this.minYear + 1 }

    this.computePeriodBounds()
    this.computePeriodScale()
    this.updateDisplayRange()
    this.axisStep = this.chooseAxisStep(this.displaySpan)

    this.timeline = new vis.Timeline(this.canvas, [], [], {
      start: this.dateFromDisplay(this.displayMin),
      end: this.dateFromDisplay(this.displayMax),
      orientation: { axis: "top", item: "top" },
      stack: false,
      groupHeightMode: "auto",
      groupOrder: "order",
      showCurrentTime: false,
      showMinorLabels: true,
      showMajorLabels: false,
      timeAxis: { scale: "year", step: this.axisStep },
      zoomable: true,
      moveable: true,
      zoomKey: "",
      horizontalScroll: true,
      verticalScroll: true,
      tooltip: { followMouse: true, overflowMethod: "cap" },
      margin: { axis: 12, item: { horizontal: 4, vertical: 4 } },
      format: {
        majorLabels: (date: Date) => this.formatYear(this.yearFromDate(date)),
        minorLabels: (date: Date) => this.formatYear(this.yearFromDate(date))
      },
      zoomMin: this.zoomMin(),
      zoomMax: this.zoomMax()
    })

    this.timeline.on("click", (props: any) => {
      if (!props.item) { return }
      const item = this.itemMap.get(props.item)
      if (item && item.url) { window.location.href = item.url }
    })
    this.timeline.on("rangechange", () => {
      this.updateAxisStep()
      this.scheduleAxis()
    })

    this.bindControls()
    this.rebuild(true)

    if (this.loading) { this.loading.hidden = true }
    if (typeof ResizeObserver !== "undefined") {
      new ResizeObserver(() => {
        this.timeline.redraw()
        this.scheduleAxis()
      }).observe(this.canvas)
    } else {
      window.addEventListener("resize", () => {
        this.timeline.redraw()
        this.scheduleAxis()
      })
    }
  }

  computePeriodBounds()
  {
    for (const period of this.periods) {
      const own = this.stories.filter((story: any) => story.periodSlug === period.slug)
      let start = Number(period.start)
      let end = Number(period.end)
      if (!Number.isFinite(start) || !Number.isFinite(end) || end <= start) {
        const spans: any[] = []
        for (const story of own) {
          const first = (story.spans || [])[0]
          if (first) { spans.push(first) }
        }
        if (spans.length) {
          start = Math.min(...spans.map((span: any) => Number(span.start)))
          end = Math.max(...spans.map((span: any) => Number(span.end ?? span.start)))
        } else {
          start = 0
          end = 1
        }
      }
      if (end <= start) { end = start + 1 }
      this.periodBounds[period.slug] = { ...period, start, end, count: own.length }
    }
  }

  // Relative mode gives every period a width based on the log of its real
  // duration. Long eras stay visibly longer, but a 13 billion year period and a
  // 300 year period can still share one readable line. A square root is not
  // enough: the oldest period alone would then take three quarters of the row.
  computePeriodScale()
  {
    this.periodWeights = []
    this.periodStarts = []
    let total = 0
    for (const period of this.periods) {
      const bounds = this.periodBounds[period.slug]
      const duration = bounds ? Math.abs(bounds.end - bounds.start) : 1
      const weight = Math.log10(1 + Math.max(1, duration))
      this.periodStarts.push(total)
      this.periodWeights.push(weight)
      total += weight
    }
    this.periodTotal = total || 1
  }

  periodIndexForYear(year: number): number
  {
    for (let index = 0; index < this.periods.length; index += 1) {
      const period = this.periodBounds[this.periods[index].slug]
      if (period && year < period.end) { return index }
    }
    return Math.max(0, this.periods.length - 1)
  }

  toDisplay(year: number): number
  {
    const count = Math.max(1, this.periods.length)
    if (this.mode === "relative") {
      const index = this.periodIndexForYear(year)
      const bounds = this.periodBounds[this.periods[index]?.slug]
      const weight = this.periodWeights[index] || 1
      if (!bounds || bounds.end <= bounds.start) { return this.periodStarts[index] || 0 }
      const fraction = Math.max(0, Math.min(1, (year - bounds.start) / (bounds.end - bounds.start)))
      return (this.periodStarts[index] || 0) + fraction * weight
    }
    const index = this.periodIndexForYear(year)
    const period = this.periodBounds[this.periods[index].slug]
    if (!period || period.end <= period.start) { return index }
    const fraction = (year - period.start) / (period.end - period.start)
    return index + Math.max(0, Math.min(1, fraction))
  }

  yearFromDisplay(displayYear: number): number
  {
    const count = Math.max(1, this.periods.length)
    if (this.mode === "relative") {
      for (let index = 0; index < this.periods.length; index += 1) {
        const start = this.periodStarts[index] || 0
        const weight = this.periodWeights[index] || 1
        if (displayYear <= start + weight || index === this.periods.length - 1) {
          const bounds = this.periodBounds[this.periods[index].slug]
          if (!bounds) { return 0 }
          const fraction = Math.max(0, Math.min(1, (displayYear - start) / weight))
          return bounds.start + fraction * (bounds.end - bounds.start)
        }
      }
      return this.maxYear
    }
    const index = Math.max(0, Math.min(count - 1, Math.floor(displayYear)))
    const period = this.periodBounds[this.periods[index].slug]
    if (!period) { return 0 }
    const fraction = Math.max(0, Math.min(1, displayYear - index))
    return period.start + fraction * (period.end - period.start)
  }

  dateFromDisplay(displayYear: number): Date
  {
    return new Date(EPOCH_MS + displayYear * MS_YEAR)
  }

  yearFromDate(date: Date | number | string): number
  {
    const time = date && typeof (date as Date).getTime === "function"
      ? (date as Date).getTime()
      : new Date(date as any).getTime()
    return this.yearFromDisplay((time - EPOCH_MS) / MS_YEAR)
  }

  updateDisplayRange()
  {
    if (this.mode === "relative") {
      const pad = Math.max(this.periodTotal * 0.002, 0.001)
      this.displayMin = -pad
      this.displayMax = this.periodTotal + pad
    } else {
      const count = Math.max(1, this.periods.length)
      this.displayMin = -0.05
      this.displayMax = count + 0.05
    }
    this.displaySpan = this.displayMax - this.displayMin
  }

  chooseAxisStep(span: number): number
  {
    const target = Math.max(1, span / 6)
    const steps = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000]
    for (const step of steps) {
      if (step >= target) { return step }
    }
    return steps[steps.length - 1]
  }

  updateAxisStep(force = false)
  {
    const window = this.timeline.getWindow()
    const span = (window.end.getTime() - window.start.getTime()) / MS_YEAR
    const step = this.chooseAxisStep(span)
    if (!force && step === this.axisStep) { return }
    this.axisStep = step
    this.timeline.setOptions({ timeAxis: { scale: "year", step } })
  }

  zoomMin(): number
  {
    return this.mode === "compressed" ? MS_YEAR * 0.02 : MS_YEAR * 0.001
  }

  zoomMax(): number
  {
    return Math.max(MS_YEAR, this.displaySpan * MS_YEAR * 4)
  }

  formatYear(year: number): string
  {
    return formatTimelineYear(this.data, this.numberFormat, year)
  }

  formatPoint(year: number): string
  {
    return this.formatYear(year)
  }

  formatRange(start: number, end: number): string
  {
    return formatTimelineRange(this.data, this.numberFormat, start, end)
  }

  storyRange(story: any): string
  {
    const spans = story.spans || []
    if (!spans.length) { return "" }
    return spans.map((span: any) => this.formatRange(span.start, span.end)).join(" · ")
  }

  tooltipStory(story: any): string
  {
    return [
      `<span class="timeline-tooltip-title">${escapeHtml(story.title)}</span>`,
      `<span class="timeline-tooltip-meta">${escapeHtml(story.period)} &middot; ${escapeHtml(story.cycle)}</span>`,
      `<span class="timeline-tooltip-meta">${escapeHtml(this.storyRange(story))}</span>`
    ].join("")
  }

  tooltipPeriod(period: any): string
  {
    return [
      `<span class="timeline-tooltip-title">${escapeHtml(period.name)}</span>`,
      `<span class="timeline-tooltip-meta">${escapeHtml(this.formatRange(period.start, period.end))}</span>`,
      `<span class="timeline-tooltip-meta">${escapeHtml(this.data.strings.storyCount.replace("{count}", String(period.count)))}</span>`
    ].join("")
  }

  storyCard(story: any): string
  {
    const icon = story.icon
      ? `<img src="${escapeHtml(story.icon)}" alt="" loading="lazy" decoding="async" />`
      : `<span class="timeline-story-initial">${escapeHtml((story.title || "?").slice(0, 1))}</span>`
    return `<span class="timeline-story-card">${icon}<span class="timeline-story-title">${escapeHtml(story.title)}</span></span>`
  }

  periodLabel(period: any): string
  {
    const icon = period.icon
      ? `<img src="${escapeHtml(period.icon)}" alt="" loading="lazy" decoding="async" />`
      : ""
    return `<span class="timeline-period-label timeline-scheme-${escapeHtml(period.color)}">${icon}<span class="timeline-period-label-copy"><span class="timeline-period-label-name">${escapeHtml(period.name)}</span><span class="timeline-period-label-dates">${escapeHtml(this.formatRange(period.start, period.end))}</span></span></span>`
  }

  cycleLabel(cycle: any): string
  {
    const icon = cycle.icon
      ? `<img src="${escapeHtml(cycle.icon)}" alt="" loading="lazy" decoding="async" />`
      : ""
    return `<span class="timeline-cycle-label">${icon}<span>${escapeHtml(cycle.name)}</span></span>`
  }

  storyItems(): any[]
  {
    const items: any[] = []
    const minSpan = 0.8
    const indexBySlug: Record<string, number> = {}
    this.periods.forEach((period: any, index: number) => { indexBySlug[period.slug] = index })

    for (const story of this.stories) {
      const span = (story.spans || [])[0] || { start: 0, end: 0 }
      const mainIndex = indexBySlug[story.periodSlug]
      const period = this.periodBounds[story.periodSlug]
      let start: number
      let width = minSpan

      if (mainIndex !== undefined && period && period.end > period.start) {
        const bandStart = this.mode === "relative" ? (this.periodStarts[mainIndex] || 0) : mainIndex
        const bandWidth = this.mode === "relative" ? (this.periodWeights[mainIndex] || 1) : 1
        start = bandStart + 0.08 * bandWidth
        const duration = Math.abs(Number(span.end ?? span.start) - Number(span.start))
        const periodDuration = Math.abs(period.end - period.start)
        if (this.mode === "relative") {
          const minWidth = Math.max(bandWidth * 0.18, this.displaySpan * 0.015)
          width = duration > 0
            ? Math.max(minWidth, Math.min(bandWidth * 0.9, (duration / periodDuration) * bandWidth * 0.85))
            : minWidth
        } else if (duration > 0) {
          width = Math.max(minSpan, Math.min(1.7, (duration / periodDuration) * 0.85))
        }
      } else if (this.mode === "relative") {
        start = this.toDisplay(Number(span.start))
        const trueEnd = this.toDisplay(Number(span.end ?? span.start))
        start = Math.max(0, Math.min(this.periodTotal, start))
        width = Math.max(this.displaySpan * 0.015, Math.min(this.periodTotal - start, trueEnd - start))
      } else {
        start = this.toDisplay(Number(span.start))
        width = Math.max(minSpan, this.toDisplay(Number(span.end ?? span.start)) - start)
      }

      const end = start + width
      const item = {
        id: `${story.id}-0`,
        storyId: story.id,
        kind: "story",
        group: null,
        start: this.dateFromDisplay(start),
        end: this.dateFromDisplay(end),
        type: "range",
        content: this.storyCard(story),
        title: this.tooltipStory(story),
        className: `timeline-story-item timeline-scheme-${story.cycleColor}${span.start === span.end ? " timeline-point-item" : ""}`,
        url: story.url,
        sortStart: start,
        sortEnd: end,
        duration: width
      }
      items.push(item)
    }
    return items
  }

  packRows(items: any[], gap: number): any[][]
  {
    const rows: any[][] = []
    for (const item of items) {
      let placed = false
      for (const row of rows) {
        const last = row[row.length - 1]
        if (last.sortEnd + gap <= item.sortStart) {
          row.push(item)
          placed = true
          break
        }
      }
      if (!placed) { rows.push([item]) }
    }
    return rows
  }

  buildLayout(): { groups: any[], items: any[] }
  {
    const groups: any[] = []
    const items: any[] = []
    const storyItems = this.storyItems()
    const gap = this.displaySpan * 0.003

    for (let index = 0; index < this.periods.length; index += 1) {
      const period = this.periodBounds[this.periods[index].slug]
      if (!period) { continue }
      const start = this.toDisplay(period.start)
      let end = this.toDisplay(period.end)
      if (end <= start) { end = start + this.displaySpan * 0.002 }
      items.push({
        id: `period-band-${period.slug}`,
        kind: "period-band",
        start: this.dateFromDisplay(start),
        end: this.dateFromDisplay(end),
        type: "background",
        content: "",
        className: `timeline-period-band timeline-scheme-${period.color}${index % 2 ? " timeline-period-band--alt" : ""}`,
        selectable: false,
        editable: false
      })
    }

    let storyRowOrder = 1
    const makeRows = (source: any[], classForRow: (index: number) => string) => {
      const rows = this.packRows(source, gap)
      for (let index = 0; index < rows.length; index += 1) {
        const groupId = `row-${storyRowOrder}`
        groups.push({
          id: groupId,
          order: storyRowOrder,
          content: "",
          className: classForRow(index)
        })
        storyRowOrder += 1
        for (const item of rows[index]) {
          item.group = groupId
          items.push(item)
          this.itemMap.set(item.id, item)
        }
      }
    }

    if (this.sortMode === "cycle") {
      const known = new Set(this.cycles.map((cycle: any) => cycle.slug))
      for (const cycle of this.cycles) {
        const cycleItems = storyItems
          .filter((item: any) => this.storyById[item.storyId]?.cycleSlug === cycle.slug)
          .sort((a: any, b: any) => a.sortStart - b.sortStart)
        makeRows(cycleItems, () => `timeline-story-group timeline-scheme-${cycle.color}`)
      }
      const unknown = storyItems
        .filter((item: any) => !known.has(this.storyById[item.storyId]?.cycleSlug))
        .sort((a: any, b: any) => a.sortStart - b.sortStart)
      if (unknown.length) {
        makeRows(unknown, () => "timeline-story-group")
      }
    } else {
      const sorted = [...storyItems].sort((a: any, b: any) => {
        if (this.sortMode === "longest") {
          return (b.duration - a.duration) || (a.sortStart - b.sortStart)
        }
        return a.sortStart - b.sortStart
      })
      makeRows(sorted, () => "timeline-story-group")
    }

    this.itemMap.forEach((value, key) => {
      if (!items.some((item) => item.id === key)) { this.itemMap.delete(key) }
    })
    return { groups, items }
  }

  rebuild(resetWindow = false)
  {
    this.itemMap.clear()
    this.updateDisplayRange()
    const before = this.timeline.getWindow()
    const layout = this.buildLayout()
    this.timeline.setData(layout)
    const maxHeight = window.innerHeight * 0.68
    const neededHeight = Math.max(240, layout.groups.length * 46 + 48)
    this.canvas.style.height = `${Math.min(maxHeight, neededHeight)}px`
    this.timeline.setOptions({ zoomMin: this.zoomMin(), zoomMax: this.zoomMax() })
    this.syncCuts()
    if (resetWindow) {
      this.timeline.setWindow(
        this.dateFromDisplay(this.displayMin),
        this.dateFromDisplay(this.displayMax),
        { animation: false }
      )
    } else {
      this.timeline.setWindow(before.start, before.end, { animation: false })
    }
    this.updateAxisStep(true)
    this.scheduleAxis()
  }

  scheduleAxis()
  {
    if (this.axisFrame) { return }
    this.axisFrame = window.requestAnimationFrame(() => {
      this.axisFrame = 0
      this.renderAxis()
    })
  }

  renderAxis()
  {
    if (!this.axisTrack) { return }
    const labelset = this.canvas.querySelector(".vis-labelset") as HTMLElement | null
    const left = labelset?.getBoundingClientRect().width || 0
    const right = (this.canvas.querySelector(".vis-panel.vis-right") as HTMLElement | null)?.getBoundingClientRect().width || 0
    this.axisTrack.style.left = `${left}px`
    this.axisTrack.style.right = `${right}px`
    if (this.periodRibbon) {
      this.periodRibbon.style.left = `${left}px`
      this.periodRibbon.style.right = `${right}px`
    }
    const width = this.axisTrack.clientWidth
    if (width <= 0) { return }

    const window = this.timeline.getWindow()
    const start = (window.start.getTime() - EPOCH_MS) / MS_YEAR
    const end = (window.end.getTime() - EPOCH_MS) / MS_YEAR
    const span = end - start
    if (span <= 0) { return }

    const candidates: number[] = []
    for (const period of this.periods) {
      const bounds = this.periodBounds[period.slug]
      if (bounds) { candidates.push(bounds.start, bounds.end) }
    }

    const visible = [...new Set(candidates.map((year) => Math.round(year)))]
      .filter((year) => {
        const display = this.toDisplay(year)
        return display >= start && display <= end
      })
      .sort((a, b) => this.toDisplay(a) - this.toDisplay(b))

    const ticks: Array<{ year: number, x: number }> = []
    let lastX = -Infinity
    for (const year of visible) {
      const x = ((this.toDisplay(year) - start) / span) * width
      if (x - lastX < 58 && year !== this.maxYear) { continue }
      ticks.push({ year, x })
      lastX = x
    }

    this.axisTrack.innerHTML = ""
    for (const tick of ticks) {
      const mark = document.createElement("span")
      mark.className = "timeline-axis-tick"
      mark.style.left = `${tick.x}px`
      const label = document.createElement("span")
      label.className = "timeline-axis-label"
      label.textContent = this.formatYear(tick.year)
      label.style.left = `${Math.min(width - 4, Math.max(4, tick.x))}px`
      if (tick.x < 60) {
        label.style.left = `${tick.x + 4}px`
        label.style.transform = "translateX(0)"
      } else if (tick.x > width - 60) {
        label.style.left = `${width - 4}px`
        label.style.transform = "translateX(-100%)"
      }
      this.axisTrack.appendChild(mark)
      this.axisTrack.appendChild(label)
    }
    this.renderPeriodRibbon(window, width)
  }

  renderPeriodRibbon(window: any, width: number)
  {
    if (!this.periodRibbon) { return }
    const start = (window.start.getTime() - EPOCH_MS) / MS_YEAR
    const end = (window.end.getTime() - EPOCH_MS) / MS_YEAR
    const span = end - start
    if (span <= 0) { return }

    const fragment = document.createDocumentFragment()
    for (let index = 0; index < this.periods.length; index += 1) {
      const period = this.periodBounds[this.periods[index].slug]
      if (!period) { continue }
      const x1 = ((this.toDisplay(period.start) - start) / span) * width
      const x2 = ((this.toDisplay(period.end) - start) / span) * width
      const left = Math.max(0, Math.min(width, x1))
      const right = Math.max(0, Math.min(width, x2))
      const segmentWidth = right - left
      if (segmentWidth < 2) { continue }

      const segment = document.createElement("div")
      segment.className = `timeline-period-segment timeline-scheme-${period.color}${index % 2 ? " timeline-period-segment--alt" : ""}`
      segment.style.left = `${left}px`
      segment.style.width = `${segmentWidth}px`
      segment.title = `${period.name} · ${this.formatRange(period.start, period.end)}`
      if (segmentWidth < 96) { segment.classList.add("timeline-period-segment--narrow") }
      if (segmentWidth < 40) { segment.classList.add("timeline-period-segment--tiny") }

      const icon = period.icon
        ? `<img src="${escapeHtml(period.icon)}" alt="" loading="lazy" decoding="async" />`
        : ""
      segment.innerHTML = `${icon}<span class="timeline-period-segment-copy"><span class="timeline-period-segment-name">${escapeHtml(period.name)}</span></span>`
      fragment.appendChild(segment)
    }
    this.periodRibbon.innerHTML = ""
    this.periodRibbon.appendChild(fragment)
  }

  syncCuts()
  {
    for (const id of this.cutIds) {
      try { this.timeline.removeCustomTime(id) } catch (error) { /* already gone */ }
    }
    this.cutIds = []
    for (const period of this.periods) {
      const bounds = this.periodBounds[period.slug]
      if (!bounds) { continue }
      const id = `cut-${period.slug}`
      try {
        this.timeline.addCustomTime(this.dateFromDisplay(this.toDisplay(bounds.start)), id)
        this.timeline.setCustomTimeTitle(this.tooltipPeriod(bounds), id)
        this.cutIds.push(id)
      } catch (error) {
        // A duplicated start line is harmless.
      }
    }
    const lastPeriod = this.periodBounds[this.periods[this.periods.length - 1]?.slug]
    if (lastPeriod) {
      const id = "cut-end"
      try {
        this.timeline.addCustomTime(this.dateFromDisplay(this.toDisplay(lastPeriod.end)), id)
        this.timeline.setCustomTimeTitle(this.tooltipPeriod(lastPeriod), id)
        this.cutIds.push(id)
      } catch (error) {
        // The end of the last period sits at the edge; a duplicate is harmless.
      }
    }
  }

  bindControls()
  {
    this.root.querySelectorAll("[data-timeline-zoom-in]").forEach((button) => {
      button.addEventListener("click", () => this.timeline.zoomIn(0.4, { animation: this.animation() }))
    })
    this.root.querySelectorAll("[data-timeline-zoom-out]").forEach((button) => {
      button.addEventListener("click", () => this.timeline.zoomOut(0.4, { animation: this.animation() }))
    })
    this.root.querySelectorAll("[data-timeline-fit]").forEach((button) => {
      button.addEventListener("click", () => this.fitAll())
    })
    this.root.querySelectorAll("[data-timeline-all]").forEach((button) => {
      button.addEventListener("click", () => this.fitAll())
    })
    this.root.querySelectorAll("[data-period]").forEach((button) => {
      button.addEventListener("click", () => this.zoomToPeriod(button.getAttribute("data-period") || ""))
    })

    this.sortSelect?.addEventListener("change", () => {
      this.sortMode = this.sortSelect.value as SortMode
      this.rebuild(false)
    })

    this.scaleButton?.addEventListener("click", () => {
      this.mode = this.mode === "compressed" ? "exact" : "compressed"
      this.scaleButton!.textContent = this.mode === "compressed"
        ? this.data.strings.compressed
        : this.data.strings.relative
      this.scaleButton!.setAttribute("aria-pressed", String(this.mode === "relative"))
      this.rebuild(true)
      this.setActiveEra("")
    })

    this.searchInput?.addEventListener("input", () => this.updateSearch())
    this.searchInput?.addEventListener("focus", () => {
      if (this.searchInput!.value) { this.updateSearch() }
    })
    this.searchInput?.addEventListener("keydown", (event) => {
      if (event.key === "Escape") { this.hideSearch() }
      if (event.key === "Enter") {
        event.preventDefault()
        const first = this.searchResults?.querySelector<HTMLButtonElement>(".timeline-search-result")
        first?.click()
      }
    })
    document.addEventListener("click", (event) => {
      if (!this.root.querySelector(".timeline-search")?.contains(event.target as Node)) { this.hideSearch() }
    })

  }

  animation()
  {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) { return false }
    return { duration: 320, easingFunction: "easeInOutQuad" }
  }

  fitAll()
  {
    this.timeline.setWindow(
      this.dateFromDisplay(this.displayMin),
      this.dateFromDisplay(this.displayMax),
      { animation: this.animation() }
    )
    this.setActiveEra("")
  }

  zoomToPeriod(slug: string)
  {
    const period = this.periodBounds[slug]
    if (!period) { return }
    const start = this.toDisplay(period.start)
    const end = this.toDisplay(period.end)
    const pad = Math.max((end - start) * 0.08, this.displaySpan * 0.01)
    this.timeline.setWindow(
      this.dateFromDisplay(start - pad),
      this.dateFromDisplay(end + pad),
      { animation: this.animation() }
    )
    this.setActiveEra(slug)
    this.setStatus(`${period.name}: ${this.formatRange(period.start, period.end)}`)
  }

  setActiveEra(slug: string)
  {
    this.root.querySelectorAll("[data-period]").forEach((button) => {
      const active = button.getAttribute("data-period") === slug
      button.setAttribute("aria-pressed", String(active))
    })
    this.root.querySelectorAll("[data-timeline-all]").forEach((button) => {
      button.setAttribute("aria-pressed", String(!slug))
    })
  }

  setStatus(text: string)
  {
    if (this.status) { this.status.textContent = text }
  }

  updateSearch()
  {
    if (!this.searchInput || !this.searchResults) { return }
    const raw = this.searchInput.value.trim()
    const query = normalise(raw)
    this.searchResults.innerHTML = ""
    if (!query) { this.hideSearch(); return }

    const entries: any[] = []
    const numeric = Number(query.replace(/,/g, "").replace(/[^\d.-]/g, ""))
    if (Number.isFinite(numeric) && /\d/.test(query)) {
      const year = /bsw|vzg|bce|bc|v\.?chr/.test(query) ? -Math.abs(numeric) : numeric
      entries.push({ kind: "year", year })
    }

    for (const period of this.periods) {
      if (normalise(period.name).includes(query)) {
        entries.push({ kind: "period", period: this.periodBounds[period.slug] })
      }
    }

    const storyMatches = this.stories
      .map((story: any) => {
        const haystack = normalise([
          story.title,
          story.period,
          story.cycle,
          ...(story.characters || [])
        ].join(" "))
        if (!haystack.includes(query)) { return null }
        const title = normalise(story.title)
        return { story, score: title.startsWith(query) ? 2 : (title.includes(query) ? 1 : 0) }
      })
      .filter(Boolean)
      .sort((a: any, b: any) => b.score - a.score)
      .slice(0, 8)
    for (const match of storyMatches) { entries.push({ kind: "story", story: match.story }) }

    this.searchEntries = entries
    if (!entries.length) {
      const empty = document.createElement("p")
      empty.className = "timeline-search-result-meta"
      empty.textContent = this.data.strings.noResults
      this.searchResults.appendChild(empty)
      this.searchResults.hidden = false
      return
    }

    entries.forEach((entry, index) => {
      const button = document.createElement("button")
      button.type = "button"
      button.className = "timeline-search-result"
      button.dataset.searchIndex = String(index)
      const icon = entry.kind === "story" ? entry.story.icon : entry.kind === "period" ? entry.period.icon : ""
      const iconHtml = icon ? `<img src="${escapeHtml(icon)}" alt="" />` : `<span class="timeline-story-initial">${entry.kind === "year" ? "↔" : "✦"}</span>`
      const title = entry.kind === "year"
        ? this.data.strings.searchYear.replace("{year}", this.formatYear(entry.year))
        : entry.kind === "period"
          ? entry.period.name
          : entry.story.title
      const meta = entry.kind === "year"
        ? this.data.strings.years
        : entry.kind === "period"
          ? this.formatRange(entry.period.start, entry.period.end)
          : `${entry.story.period} · ${this.storyRange(entry.story)}`
      button.innerHTML = `${iconHtml}<span class="timeline-search-result-text"><span class="timeline-search-result-title">${escapeHtml(title)}</span><span class="timeline-search-result-meta">${escapeHtml(meta)}</span></span>`
      button.addEventListener("click", () => {
        this.hideSearch()
        if (entry.kind === "year") { this.goToYear(entry.year) }
        if (entry.kind === "period") { this.zoomToPeriod(entry.period.slug) }
        if (entry.kind === "story") { this.focusStory(entry.story) }
      })
      this.searchResults!.appendChild(button)
    })
    this.searchResults.hidden = false
    this.searchInput?.setAttribute("aria-expanded", "true")
  }

  hideSearch()
  {
    if (this.searchResults) {
      this.searchResults.hidden = true
      this.searchResults.innerHTML = ""
    }
    this.searchInput?.setAttribute("aria-expanded", "false")
  }

  goToYear(year: number)
  {
    const clamped = Math.min(this.maxYear, Math.max(this.minYear, year))
    this.timeline.moveTo(this.dateFromDisplay(this.toDisplay(clamped)), { animation: this.animation() })
    this.setStatus(this.data.strings.statusYear.replace("{year}", this.formatYear(clamped)))
  }

  focusStory(story: any)
  {
    const item = this.itemMap.get(`${story.id}-0`)
    if (!item) { return }
    const start = item.start.getTime()
    const end = item.end.getTime()
    const pad = Math.max(end - start, this.displaySpan * MS_YEAR * 0.01)
    this.timeline.setWindow(new Date(start - pad), new Date(end + pad), { animation: this.animation() })
    this.timeline.setSelection([item.id])
    this.setStatus(this.data.strings.statusStory.replace("{title}", story.title))
    this.setActiveEra(story.periodSlug)
  }
}

class SagaTimelineVertical
{
  root: HTMLElement
  data: any
  periods: any[]
  stories: any[]
  vertical: HTMLElement | null
  status: HTMLElement | null
  loading: HTMLElement | null
  searchInput: HTMLInputElement | null
  searchResults: HTMLElement | null
  sortSelect: HTMLSelectElement | null
  query: string
  sortMode: SortMode
  numberFormat: Intl.NumberFormat

  constructor(root: HTMLElement)
  {
    this.root = root
    this.data = readTimelineData()
    this.periods = Array.isArray(this.data.periods) ? this.data.periods : []
    this.stories = Array.isArray(this.data.stories) ? this.data.stories : []
    this.vertical = root.querySelector("[data-timeline-vertical]")
    this.status = root.querySelector("[data-timeline-status]")
    this.loading = root.querySelector("[data-timeline-loading]")
    this.searchInput = root.querySelector("#timeline-search")
    this.searchResults = root.querySelector("#timeline-search-results")
    this.sortSelect = root.querySelector("#timeline-sort")
    this.query = ""
    this.sortMode = "chronology"
    this.numberFormat = new Intl.NumberFormat(
      this.data.lang === "nl" ? "nl-NL" : "en-GB",
      { maximumFractionDigits: 2 }
    )

    root.classList.add("timeline-panel--vertical")
    if (this.vertical) { this.vertical.hidden = false }
    if (this.loading) { this.loading.hidden = true }
    if (this.searchResults) { this.searchResults.hidden = true }
    this.bindControls()
    this.render()
  }

  formatYear(year: number): string
  {
    return formatTimelineYear(this.data, this.numberFormat, year)
  }

  formatRange(start: number, end: number): string
  {
    return formatTimelineRange(this.data, this.numberFormat, start, end)
  }

  storyRange(story: any): string
  {
    const spans = story.spans || []
    if (!spans.length) { return "" }
    return spans.map((span: any) => this.formatRange(Number(span.start), Number(span.end ?? span.start))).join(" · ")
  }

  storyStart(story: any): number
  {
    const span = (story.spans || [])[0]
    return Number(span?.start) || 0
  }

  storyDuration(story: any): number
  {
    let start = Infinity
    let end = -Infinity
    for (const span of story.spans || []) {
      start = Math.min(start, Number(span.start))
      end = Math.max(end, Number(span.end ?? span.start))
    }
    return Number.isFinite(start) && Number.isFinite(end) ? end - start : 0
  }

  matches(story: any): boolean
  {
    if (!this.query) { return true }
    const haystack = normalise([
      story.title,
      story.period,
      story.cycle,
      ...(story.characters || [])
    ].join(" "))
    return haystack.includes(this.query)
  }

  sortedStories(slug: string): any[]
  {
    const stories = this.stories.filter((story: any) => story.periodSlug === slug && this.matches(story))
    if (this.sortMode === "longest") {
      return stories.sort((a: any, b: any) => this.storyDuration(b) - this.storyDuration(a))
    }
    if (this.sortMode === "cycle") {
      return stories.sort((a: any, b: any) => String(a.cycle).localeCompare(String(b.cycle)) || this.storyStart(a) - this.storyStart(b))
    }
    return stories.sort((a: any, b: any) => this.storyStart(a) - this.storyStart(b))
  }

  render()
  {
    if (!this.vertical) { return }
    this.vertical.innerHTML = ""
    let total = 0

    for (let index = 0; index < this.periods.length; index += 1) {
      const period = this.periods[index]
      const stories = this.sortedStories(period.slug)
      if (this.query && !stories.length) { continue }
      total += stories.length

      const section = document.createElement("section")
      section.className = `timeline-vertical-period timeline-scheme-${period.color}${index % 2 ? " timeline-vertical-period--alt" : ""}`
      section.dataset.verticalPeriod = period.slug

      const icon = period.icon
        ? `<img src="${escapeHtml(period.icon)}" alt="" loading="lazy" decoding="async" />`
        : ""
      section.innerHTML = `<header class="timeline-vertical-period-header">${icon}<span class="timeline-vertical-period-copy"><span class="timeline-vertical-period-name">${escapeHtml(period.name)}</span><span class="timeline-vertical-period-dates">${escapeHtml(this.formatRange(Number(period.start), Number(period.end)))}</span></span><span class="timeline-vertical-period-count">${stories.length}</span></header>`

      const list = document.createElement("div")
      list.className = "timeline-vertical-stories"
      if (!stories.length) {
        const empty = document.createElement("p")
        empty.className = "timeline-vertical-empty"
        empty.textContent = this.data.strings.noResults
        list.appendChild(empty)
      }

      for (const story of stories) {
        const link = document.createElement("a")
        link.className = `timeline-vertical-story timeline-scheme-${story.cycleColor}`
        link.href = story.url
        const storyIcon = story.icon
          ? `<img src="${escapeHtml(story.icon)}" alt="" loading="lazy" decoding="async" />`
          : `<span class="timeline-story-initial">${escapeHtml((story.title || "?").slice(0, 1))}</span>`
        link.innerHTML = `${storyIcon}<span class="timeline-vertical-story-copy"><span class="timeline-vertical-story-title">${escapeHtml(story.title)}</span><span class="timeline-vertical-story-meta">${escapeHtml(story.cycle)} &middot; ${escapeHtml(this.storyRange(story))}</span></span>`
        list.appendChild(link)
      }

      section.appendChild(list)
      this.vertical.appendChild(section)
    }

    if (!total) {
      const empty = document.createElement("p")
      empty.className = "timeline-vertical-empty"
      empty.textContent = this.data.strings.noResults
      this.vertical.appendChild(empty)
    }

    if (this.status) {
      this.status.textContent = this.data.strings.storyCount.replace("{count}", String(total))
    }
  }

  bindControls()
  {
    this.searchInput?.addEventListener("input", () => {
      this.query = normalise(this.searchInput!.value)
      this.render()
      this.searchInput!.setAttribute("aria-expanded", "false")
    })

    this.sortSelect?.addEventListener("change", () => {
      this.sortMode = this.sortSelect.value as SortMode
      this.render()
    })

    this.root.querySelectorAll("[data-period]").forEach((button) => {
      button.addEventListener("click", () => {
        const slug = button.getAttribute("data-period") || ""
        if (this.query) {
          this.query = ""
          if (this.searchInput) {
            this.searchInput.value = ""
            this.searchInput.setAttribute("aria-expanded", "false")
          }
          this.render()
        }
        const section = this.vertical?.querySelector(`[data-vertical-period="${slug}"]`)
        section?.scrollIntoView({ behavior: "smooth", block: "start" })
        this.setActiveEra(slug)
      })
    })

    this.root.querySelectorAll("[data-timeline-all]").forEach((button) => {
      button.addEventListener("click", () => {
        if (this.query) {
          this.query = ""
          if (this.searchInput) {
            this.searchInput.value = ""
            this.searchInput.setAttribute("aria-expanded", "false")
          }
          this.render()
        }
        this.vertical?.querySelector(".timeline-vertical-period")?.scrollIntoView({ behavior: "smooth", block: "start" })
        this.setActiveEra("")
      })
    })
  }

  setActiveEra(slug: string)
  {
    this.root.querySelectorAll("[data-period]").forEach((button) => {
      button.setAttribute("aria-pressed", String(button.getAttribute("data-period") === slug))
    })
    this.root.querySelectorAll("[data-timeline-all]").forEach((button) => {
      button.setAttribute("aria-pressed", String(!slug))
    })
  }
}

function showTimelineError(root: HTMLElement, error: unknown)
{
  console.error("Timeline failed to start", error)
  const loading = root.querySelector("[data-timeline-loading]")
  if (loading) { loading.hidden = true }
  const status = root.querySelector("[data-timeline-status]")
  if (status) { status.textContent = "The timeline could not load." }
  const canvas = root.querySelector("[data-timeline-canvas]")
  if (canvas) { canvas.textContent = "The timeline could not load." }
}

function bindTimelineHelp(root: HTMLElement)
{
  const button = root.querySelector<HTMLButtonElement>("[data-timeline-help]")
  const panel = root.querySelector<HTMLElement>("[data-timeline-help-panel]")
  if (!button || !panel) { return }
  const setOpen = (open: boolean) => {
    panel.hidden = !open
    button.setAttribute("aria-expanded", String(open))
  }
  button.addEventListener("click", () => setOpen(panel.hidden))
  button.addEventListener("keydown", (event) => {
    if (event.key === "Escape") { setOpen(false) }
  })
}

function boot()
{
  const root = document.querySelector<HTMLElement>("[data-timeline-app]")
  if (!root) { return }
  bindTimelineHelp(root)
  const verticalEnabled = root.dataset.timelineVerticalEnabled === "true"
  if (verticalEnabled) {
    const media = window.matchMedia("(max-width: 760px)")
    media.addEventListener("change", () => window.location.reload())
    if (media.matches) {
      try {
        new SagaTimelineVertical(root)
      } catch (error) {
        showTimelineError(root, error)
      }
      return
    }
  }
  try {
    new SagaTimeline(root)
  } catch (error) {
    showTimelineError(root, error)
  }
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", boot)
} else {
  boot()
}
