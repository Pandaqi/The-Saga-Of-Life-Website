import Data from "./data"

const DEFAULT_CHAPTER_COUNT = 10

export default {
  initialize()
  {
    this.setupStoryButtons();
    this.setupChapterButtons();
    this.setupScrollListener();
    this.updateSummaries();
  },

  getMetaChapterCount(): number
  {
    const meta = Data.getMetaAttributes();
    const total = parseInt(meta.chapterCount || "", 10);
    return Number.isFinite(total) && total > 0 ? total : DEFAULT_CHAPTER_COUNT;
  },

  setupStoryButtons()
  {
    const startReadBtn = document.getElementById('start-read-btn');
    const continueReadBtn = document.getElementById('continue-read-btn');
    if(!startReadBtn || !continueReadBtn) { return; }
  
    startReadBtn.addEventListener("click", (ev) => {
      Data.resetStoryData(Data.getCurrentBook());
      const link = Data.getMetaAttributes()["linkChapter-1"];
      window.location.href = link;
    });
  
    let lastChapter = Data.readStoryData(Data.getCurrentBook(), "num");
    const totalChapters = this.getMetaChapterCount();
    const nonChapterPage = lastChapter < 0 || lastChapter >= totalChapters
    if(nonChapterPage) { continueReadBtn.style.display = 'none'; }
  
    continueReadBtn.addEventListener("click", (ev) => {
      const link = Data.getMetaAttributes()["linkChapter-" + lastChapter];
      window.location.href = link;
    });
  },

  setupChapterButtons()
  {
    const nextChapterBtn = document.getElementById('next-chapter');

    if(nextChapterBtn)
    {
      nextChapterBtn.addEventListener("click", (ev) => {
        this.saveChapterComplete(Data.getCurrentBook(), Data.getCurrentChapter());
      });
    }
  },

  saveChapterComplete(story: string, chapter: number)
  {
    if(!story || chapter <= 0) { return; }
    const total = this.getMetaChapterCount();
    Data.saveStoryData(story, "num", chapter);
    const percent = Math.min(100, Math.round((chapter / total) * 100));
    Data.saveStoryData(story, "percent", percent);
  },

  setupScrollListener()
  {
    const readerContainer = document.getElementsByClassName("reader")[0];
    if(!readerContainer) { return; }

    window.addEventListener('scroll', (ev) => {
        const rect = readerContainer.getBoundingClientRect();

        const curBook = Data.getCurrentBook();
        const curChapter = Data.getCurrentChapter();
        if(!curBook || curChapter <= 0) { return; }

        // Fine-grained progress: how much of this chapter has been on screen,
        // combined with the chapters already completed.
        const totalChapters = this.getMetaChapterCount();
        const readerHeight = Math.max(1, rect.height);
        const seen = Math.min(readerHeight, Math.max(0, window.innerHeight - rect.top));
        const fraction = seen / readerHeight;
        const overall = Math.min(100, Math.max(0, Math.round(((curChapter - 1) + fraction) / totalChapters * 100)));
        if(overall > (Data.readStoryData(curBook, "percent") || 0))
        {
          Data.saveStoryData(curBook, "percent", overall);
        }

        // not "completely", it's like 95%, just to be sure
        let completelyScrolledThroughStory = fraction >= 0.95;
        if (!completelyScrolledThroughStory) { return; }

        // to prevent calling this hundreds of times per second
        if(Data.readStoryData(curBook, "num") >= curChapter) { return; } 
        
        this.saveChapterComplete(curBook, curChapter);
        console.log("PROGRESS SAVER: Saved chapter as read!");
    });
  },

  getPercent(story: string, num: number, total: number): number
  {
    if(num < 0) { return 0; }
    const totalChapters = total > 0 ? total : DEFAULT_CHAPTER_COUNT;
    let percent = Data.readStoryData(story, "percent");
    if(typeof percent !== "number" || Number.isNaN(percent)) { percent = 0; }
    if(num >= totalChapters) { percent = 100; }
    else if(num > 0) { percent = Math.max(percent, Math.round((num / totalChapters) * 100)); }
    return Math.max(0, Math.min(100, percent));
  },

  updateSummaries()
  {
    const meta = Data.getMetaAttributes();
    const defaultTotal = this.getMetaChapterCount();
    const percentTemplate = meta.translationPercent || "{{ . }}% read";
    const dynamicDataElems = Array.from(document.getElementsByClassName('dynamic-read-data'));
    for(const elem of dynamicDataElems)
    {
      const story = elem.getAttribute("story-id") || "";
      if(!story) { continue; }
      const chapter = elem.getAttribute("chapter-num") || -1;
      const total = parseInt(elem.getAttribute("data-chapter-count") || "", 10) || defaultTotal;
  
      const isStory = (chapter == -1);
      const data = Data.readStoryData(story, "num");
      const percent = isStory ? this.getPercent(story, data, total) : 0;
      let text = isStory ? this.humanReadableStoryNum(data, total, percent, percentTemplate) : this.humanReadableChapterNum(chapter, data)
      elem.innerHTML = text.toUpperCase();

      const summary = elem.closest(".summary");
      if(summary && isStory)
      {
        const bar = summary.querySelector(".summary-progress");
        const fill = summary.querySelector(".summary-progress-fill") as HTMLElement | null;
        if(bar) { bar.classList.toggle("is-visible", percent > 0); }
        if(fill) { fill.style.transform = `scaleX(${percent / 100})`; }
      }
    }
  },

  // for loading data on how far you've read stuff
  humanReadableStoryNum(num: number, total: number = DEFAULT_CHAPTER_COUNT, percent: number = 0, percentTemplate: string = "{{ . }}% read")
  {
    const meta = Data.getMetaAttributes();
    if(num < 0) { return meta.translationUnread; }
    if(num >= total) { return meta.translationRead; }
    if(num > 0) { return meta.translationProgress + num + " (" + percent + "%)"; }
    if(percent > 0) { return percentTemplate.replace("{{ . }}", String(percent)); }
    return meta.translationReading;
  },

  humanReadableChapterNum(myNum, savedNum)
  {
    const meta = Data.getMetaAttributes();
    if(myNum > savedNum) { return meta.translationUnread; }
    return meta.translationRead;
  }
}
