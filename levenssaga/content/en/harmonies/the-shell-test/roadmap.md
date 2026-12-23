---
title: "Roadmap"
build:
  render: never
  list: never
sitemap:
  disable: true
---

# Roadmap — The Shell Test

## Status
- Draft complete: first draft in English (December 2026), four chapters.
- `reviewed: false`, `draft: true` in `_index.md`. Ready for the author's review and the editor pass.
- Language: English only. No Dutch version yet.

## Form
- Harmony, from `writing/stories/harmonies/ideas.md` (Random/Any), idea **"De Schaaltest"**.
- One bright idea: sea turtle hatchlings must walk to the sea on their own. The walk gives them the map home and the strength for their first swim. Only the strongest make it, and the survivors become the old, wise turtles of ocean and land.
- Cast: Tilla (hatchling), Old Cobble (old turtle), Lop (rabbit), Nib (Lop's granddaughter).
- Weight: 2 on the harmony list (after The Moths and the Morelight).
- No `timeperiod`: the idea had none, and harmonies can stand outside the timeline.

## Story question and reason
- **One sentence:** A late-hatching baby turtle must walk a hundred steps to the sea before dawn, while a soft-hearted rabbit who wants to carry her learns that letting her walk is the kindest thing he can do.
- **Emotional target:** worry and tenderness at the start; grief and guilt at Old Cobble's confession; pride, relief and warmth at the end.
- **Hook and promise:** The first line says Old Cobble has never carried a baby turtle to the sea. The promise: why not, and will she break that rule tonight? Payoff: Old Cobble walking beside Tilla, and Tilla coming back.
- **Main rule or fact:** the crawl imprints the home beach and strengthens the hatchling for the first swim. Planted in chapter 1 (the rule), explained in chapter 2 (Old Cobble and the narrator aside), tested in chapter 3 (Lop's paw, Old Cobble's shell roof), paid off in chapter 4 (Tilla returns; Tilla tells Nib to let one walk).

## Stop test by chapter
- **Chapter 1:** ends with the last nest moving. Question: what happens to the late egg?
- **Chapter 2:** ends with a gull opening one eye on the driftwood. Question: will it get Tilla?
- **Chapter 3:** ends with "Ask me in thirty years." Question: does she come back?
- **Chapter 4:** answers the question and ends on Tilla swimming home: "that was the way it should be."

## Outline (final)
1. **The First Rule of the Beach.** Hatching night. Old Cobble keeps the Shell Test; Lop the rabbit wants to carry the slow ones and is refused. The last nest, near the driftwood, finally moves.
2. **The One She Carried.** The late hatchling is born; most nests are done. Old Cobble explains the map in a turtle's bones and the narrator tells the reader not to carry a hatchling. Old Cobble confesses the one turtle she carried, who never came back. The last hatchling stands up. A gull opens one eye.
3. **A Hundred Steps.** Tilla's walk: one grain of sand at a time. A crab comes; Lop blocks it with his paw but does not carry her. Dawn comes, a gull dives, and Old Cobble plants her shell like a roof. Tilla reaches the water and swims. "Ask me in thirty years."
4. **The Walk Back.** Thirty summers later. Tilla climbs the beach and digs her nest near the same driftwood. A late hatchling stops; Nib wants to carry it, as Lop once did. Tilla says: "Leave her. She is learning the way." The hatchling reaches the sea. Tilla and Old Cobble swap the "hundred steps" joke, and Tilla swims home.

## Changes from the idea file
- The idea says rescued hatchlings get eaten soon anyway. The story gives two reasons: a carried turtle arrives tired (no strength for the first swim) and without its map. Closer to the real science.
- Old Cobble, Lop, Nib, the confession of the turtle she carried, and the "walking beside her does not break the rule" turn are all mine.
- The idea's "strongest and wisest beasts of the ocean and the land" appears as "we live a long time and we forget nothing" and Old Cobble's age. I left the Saga's Ancient Turtles lore as a nod for readers who know it, not as a stated fact.
- Lop living thirty summers is a fairy-tale exception. The narrator owns it with a "dear reader" aside so the story does not cheat quietly.

## Continuity check
- Time: hatching night in chapters 1-2; dawn in chapter 3; thirty summers later in chapter 4 ("Ask me in thirty years" pays off).
- Old Cobble: on the dune in chapters 1-3; by the driftwood in chapter 4. Same beach, same driftwood as the last nest in chapter 1.
- Tilla's mark: the pale chip in her shell is a detail of her age in chapter 4, not a mark from hatching. Old Cobble recognizes her by her walk ("By the walk"), not by the chip.
- The rule: nobody carries a hatchling. Lop's paw blocks the crab; Old Cobble walks beside Tilla. Both stay inside the rule.
- Names: Old Cobble, Lop, Nib, Tilla. Species lowercase: sea turtle, rabbit, crab, gull.
- No parentheses, no semicolons, no Unicode em dash, one speaker per dialogue paragraph.

## Open questions for the author
- Does the "rabbits do not usually get thirty summers" aside work for you, or should Lop be replaced by a descendant?
- Is "The Shell Test" the title you want for the Dutch "De Schaaltest"?
- Do you want a `timeperiod` on this one? It is omitted for now.
- Should a Dutch version follow?

## Checks
- **Spelling (passed, 0 hits after fixes):** `bash scripts/check-text.sh --story the-shell-test --lang en --no-grammar` checked 5 files (4 chapters and `_index.md`). The first run flagged 3 words (9 hits): `hatchling`, `softest-hearted`, `tideline`. They are rewritten in plain words: baby turtle, kindest, water's edge. Notes and roadmap are not checked by this script.
- **Grammar:** not run. LanguageTool is not installed on this machine.
- **Forbidden phrases (passed, 0 hits):** `python scripts/forbidden_phrases.py website/levenssaga/content/en/harmonies/the-shell-test`: `OK: no forbidden phrases in 5 file(s).`
- **Format scan (clean):** no parentheses, semicolons, Unicode em dashes, bold or curly quotes in `_index.md` or the chapters. One speaker per dialogue paragraph.
- **Hugo build (passed):** `bash scripts/build.sh --story the-shell-test --lang en --draft --out <temp>` exited 0 (233 pages). The harmony page lists all 4 chapters and shows the blurb, poem, characters, genres and teaches. The notes page renders. The harmony overview lists The Shell Test. The roadmap is hidden: no roadmap page and no roadmap text in the output. The other harmony was skipped by the `--story` filter, so the prev/next navigation between the two harmonies was not checked in this build.
- **Length:** 2,606 words in the 4 chapters (ch1 487, ch2 684, ch3 725, ch4 710, front matter included).

## Discarded
- None yet.
