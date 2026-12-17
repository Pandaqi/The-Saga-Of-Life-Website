---
title: "Translating Stories with AI"
date: 2023-11-15
description: "An honest account of my experiment translating the Saga of Life to English with AI: what worked, what went wrong, and what I learned."
type: wisdom
translationKey: "translating-stories-with-ai"
---

I've written quite a lot in Dutch by now. But you know what most of the world doesn't speak? Dutch. I'm slowly making the transition to English, because that simply reaches a much bigger audience, and it doesn't take me any more effort to write stories in that language.

But I wanted to see if I could _have_ my Dutch stories translated by AI. At first I did this as a funny experiment, half an hour before going to bed, but it slowly turned into something that was seriously _feasible_.

I have had [The Saga of Life](/en/) online (since last year). Short stories, divided into 10 chapters of 1,000-1,500 words each, written in Dutch but for all target groups/ages. The system behind it has very good support for _multiple languages_.

So this was the idea:

* I give ChatGPT one chapter at a time.
* And ask it to translate from Dutch to English.
* Possibly with an indication of style, or specific wishes, or extra information (for a more natural translation).
* I copy-paste that back into the website, and ta-da, the Saga of Life is now in English too.

{{% update %}}
By now I also have the English domain name that shows the English versions by default: [The Saga of Life](/en/)
{{% /update %}}

## Does that work?

Of course it all starts with a naive first attempt. "Please translate the following text from Dutch to English", with the entire chapter pasted after it. I initially did this with ChatGPT.

This ... was easily 50% of the work.

The translation that follows is _mostly_ readable, accurate, and usable. The biggest problems are:

* There is a (not entirely predictable) limit to the response length, so sometimes it only does half. It's about 500 words, just under half of most chapters.
* It has no sense of style or direction, so it automatically translates things very dryly and literally, as if it has to become a scientific paper.
* At the same time, the AI obviously has a deep knowledge of language, so some sentences are translated _beautifully_ ... while others are grammatically completely wrong.
* I'm still looking for a way to preserve formatting. For example, I regularly use _italicized words_, and the notes have _headings_, and you lose those by default. (Or they ruin the AI's translations because it doesn't understand those Markdown symbols.)

Below is an example of an overly literal translation.

* Dutch: "Zeg, maak eens wat minder herrie, sommige wezens proberen hier te slapen."
* English: "Hey, make a little less noise, some creatures are trying to sleep here."

_Make a little less noise_ ... isn't a translation I like much. Correct, yes, but it doesn't flow and doesn't capture the same tone. I would sooner do something like "keep that noise down" or "do you have to be so loud?"

Another example.

* Dutch: "Als ik het zo voel, worden we zo de zon ingezogen"
* English: "If I feel it like this, we'll be sucked into the sun in a moment"

_If I feel it like this_? Has _anyone_ ever said that? This should be something like "The way I see it" or simply "Feels like we'll be sucked into the sun any moment now."

A last example.

* Dutch: "Dat is niet zo knap, hoor."
* English: "They're not so handsome, hear."

The end is of course laughable ("hoor" to "hear"), but besides that it also changes the meaning of the sentence by misinterpreting what "knap" refers to.

And then I asked ChatGPT to continue (after the output had been cut off too early) ...

## The wonderful world of AI

When I said "please continue your response", something strange happened. It had forgotten that it had to translate. Instead, it started inventing---in Dutch---how the story would continue.

And it was shocking how many things it had picked up about the story.

It used the names and properties correctly. It understood the general idea of the chapter:

* Godchildren have been banished by their father
* And crashed on a barren planet full of lava and flames
* And were changed into the form of animals
* Our main character is desperately searching for his brothers and sisters, while wondering why they were banished.

It had picked up all these facts from the 500 words before (which it had already translated), and then used them accurately in its invented continuation.

The quality of the piece, on the other hand, wasn't all that great. It didn't really flow. It went nowhere: it was more a repetition of moves. (Which makes sense, because the computer knows those moves, but doesn't magically know a direction for the story's next chapter.)

So these elements, like that they have to find the rest and return to Father's Heavenly Palace, were simply _repeated over and over_ in slightly different ways in the dialogue :p And nothing else happened. Except for a cliché discovery of a cave and a monster living inside it.

It is _absolutely_ not as if I can now just ask the computer to write my stories (to completion). But _translating_? That seems promising.

## Next attempt

So we try something new.

* We explain that it's for a (youth) fantasy story. => "The text is for a children's fantasy short story."
* If it gets cut off, we ask it to continue. => "Your response was cut off. Please continue your previous response from: "_laatste zin hier_". Please only translate from Dutch to English, do NOT change the story or invent anything new."
* And _after_ generation, we ask ChatGPT to improve and rewrite the text more naturally itself. => "Please rewrite the text above to sound more natural, interesting and beautiful. It should fit in a chapter from an acclaimed fantasy novel."

No matter what I tried, it _did not_ want to remember that it had to translate. Sometimes it stayed good for a few paragraphs (only translating, inventing nothing new), but then it went wrong anyway. I tried at least 20 variations on sentences and prompts, but in the end I had to accept the simple solution: only give pieces that aren't too long and don't get cut off.

The other two additions do make a big (positive) difference.

I'll give an example. The first text is the original, the second is the first translation, the third is the translation after encouragement.

{{% image-gallery %}}
![Screenshot of the original Dutch text](levenssaga-vertalen-part1.webp)

![Screenshot of the first AI translation](levenssaga-vertalen-part2.webp)

![Screenshot of the improved AI translation](levenssaga-vertalen-part3.webp)
{{% /image-gallery %}}

As you can see, the first translation is usually _correct_, but often reads terribly and loses tone or feeling. The second translation is much prettier, more varied, more fitting. But to achieve that, it does change a few (crucial) facts: like that Ardex would supposedly say the last sentence, which is **not true at all**.

Playing with this system gave me surprisingly much insight into my own writing style :p Most sentences that were translated "clunkily" were sentences that maybe sounded better in Dutch ... but still had unnecessary words or an awkward word order.

An AI like that exposes some pitfalls or bad habits, which was very educational.

The ideal result is something between the first and second image.

## Alternatives

Of course there are more providers of translations, most of them by now based on AI.

Most, however, are _not free_. Even if you pay, they often still have stricter restrictions than ChatGPT. The only alternatives that mattered, after a long search, were:

* **Google Translate:** not the best, but good enough as a start. I can simply give the URL to each chapter and it translates the whole page in place.
* **DeepL:** restrictions in the free plan, but generally good translations and slightly easier to work with than ChatGPT.
* **Claude:** a new player that appeared in the time between the start of this article ("hey, maybe I want to translate the stories with AI") and when I actually carried it out and finished it.

For the first few chapters I tried all these services and compared which results I found the most usable.

In the end I chose **Claude.ai**

## Translating with Claude

First of all, this service is ... actually only for people from America or England. Shh, don't tell anyone. But turning on a free VPN and pretending you're from London does wonders ;)

One free account later, I turn off the VPN and have been able to use the service completely.

Why did I choose this?

* This service can take in _way_ more words (or "tokens"). In one chat I could translate five or six chapters before the limit was reached. (Though one chapter at a time, to keep it organized, and to prevent the AI from suddenly stopping halfway or reaching a limit ... and having to start all over again.)
* Fast.
* Simple and clear interface.
* The translations were the best of all.

So what did I eventually do?

* One story per day (so ten days in a row for the entire first cycle)
* I pasted each chapter of a story into it separately, including a prompt to translate it.
* And copied the result back into the chapter each time.

This took about 30-45 minutes per story. (Cutting, pasting, waiting for the translation, copying back, removing any problems.)

### Any problems?

Yes, the AI sometimes suddenly adds something different. Like a sentence at the beginning ("Here is my translation bla bla") or a mysterious code around it (`<filename attachment="nogiets">`).

Well, this is annoying and requires careful attention, but in the end it's relatively little work to search for and cut out everywhere.

Another problem, of course, is that **meaning or formatting gets changed**.

After much trying and tweaking, I eventually arrived at this "prompt".

> You are a professional editor and translator. Please translate and edit the following text from Dutch to English. Keep the style whimsical and fantastical, like a children's folktale, and make the writing more engaging and creative where possible. Do NOT change any facts or meaning. Make sure your sentences use correct grammar. The input is formatted as Markdown; the output should be formatted as valid Markdown as well.

With this prompt, easily 99+% of the content was correct. The only problem was actually that sometimes sentences or parts of sentences were _left out_. Facts were never changed or added.

So the last sentence makes sure that it understands all those extra symbols (like making things italic) and _doesn't remove them_.

Also, if the AI was having a good day, this led to more creative translations.

"If the AI was having a good day?" Yes, the AI also has a degree of randomness. That prevents it from giving the _exact_ same answer every time. It gives it the ability to learn (in chat form) or fix mistakes.

So if you have the same chapter translated twice, the translation will **not** be identical.

On good days, the AI regularly produced beautiful sentences with exactly the right words. I even learned a few new words! But on other days it translated extremely literally without _any_ creativity or literary flair.

One time the AI said "I've also changed the parts that were offensive or hateful." I write absolutely no extreme or hateful texts, and a quick review revealed nothing it had removed or changed either. So I don't know what that meant.

But that is the risk. The AI does whatever it feels like. It can remove parts, it can change things if they don't align with "the opinion it has been whisper-fed by its makers", it doesn't have to be a faithful translator.

The more I studied these translations, the more certain I was that I would still have to check and edit the entire translation myself anyway.

### Copying?

Unfortunately I couldn't select and copy it directly. The browser then only copies the _result_, so any formatting or paragraphs get lost. I had to copy the original HTML. (So right-click, inspect, select the element containing the translation, and copy the content _of that_.)

So this automatically included all HTML formatting. For example, an italicized piece of text is then `<em>TEKST</em>`.

When all the translations were done, I still had to "clean them up". Fortunately I know _Regular Expressions_: a way to match patterns in text files and replace them with other patterns.

For example, I can do a "Find-and-Replace" action with ...

* Find = `<em>(.+?)</em>`
* Replace = `_$1_`

And ta-da, all the italicized things have been converted to the correct Markdown for that. After about 15-20 minutes of such commands (partly because my laptop is old and slow with the replacements), everything was neatly back to Markdown.

### Speed of translation?

Yes, this is a frustration of mine. The AI really does this translation in _a few seconds_. The whole chapter done!

How do I know that? Well, it gives the chat a _title_ that summarizes the translation. After I pressed ENTER, a _correct_ summary of what happens in the chapter appeared within five seconds.

But it's a "chat", so that answer is typed word by word. So most of the time was wasted waiting ... waiting ... waiting ... until it finally had the entire translation on the screen.

That would be a reason to request paid access to a certain AI after all. Then you can use their API to request and receive results _directly_. (Also, you then of course don't have the limits of a free account or fewer words per chat.)

But since this was only an experiment and I don't have the money, we stayed with free services.

### Quality of the translations?

The quality is ... fine. As said, it's mostly inconsistent. Sometimes something beautiful and poetic, sometimes literal or simply incorrect.

This may also have to do with my writing style. I write more efficiently and practically, instead of figuratively and poetically. (Besides, I have now learned that I write _much_ more poetically in English, because I simply find it a nicer language in which many things are easier to express.)

On the one hand, it's really a few steps above Google Translate. Most sentences are correct and flow fine. Even special constructions, where I play with colloquial style or narrative style, it often understands. It even translates my invented words (like the Ancient Turtles or the Shadowshifters) without batting an eye into something in English that fits just as well.

On the other hand, there are too many errors to accept it like this, or to publish it after a "quick glance".

It struggles with word order.

* In Dutch, for example, you quickly say something like: "Verdrietig keek ze naar het water."
* But the AI naturally translates that to "Sadly she looked at the water." But this means more like "Unfortunately she looked at the water" => More natural is "She looked sadly at the water", or rather something like "She studied the water with sad eyes"

More examples of that ...

{{% example %}}
AI: Already around the Sunset River the green forest landscape changed into barren brown plains.

BETTER: Around the Sunset River, the green forest landscape already changed into barren brown plains.
{{% /example %}}

{{% example %}}
AI: The turtle now spoke almost at the same speed as other creatures, a sign he had to be _very_ irritated.

BETTER: The turtle now spoke at nearly the same speed as other creatures, a sign of _extreme_ irritation.
{{% /example %}}

{{% example %}}
AI: She flapped her wings desperately.

BETTER: She desperately flapped her wings.
{{% /example %}}

It struggles with Dutch words that have double meanings or depend on context---usually the AI ignores that completely and translates literally.

Two hilarious (recurring) translations were, for example:

{{% example %}}
ORIGINAL: "Hij begreep er niets van."

AI: "He understood nothing."
{{% /example %}}

{{% example %}}
ORIGINAL: "Hij zag maar één optie." (of uitweg, of weg, oid)

AI: "He saw one thing."
{{% /example %}}

It uses _multiple_ translations for the same thing. (Again that little randomness of the AI!) In the same _chapter_, Ancient Turtles are ...

* Ancient Turtles
* Proto Turtles
* Proto-Turtles
* Old Turtles
* Turtles
* Oldshield Turtles

But above all, many sentences simply don't flow nicely. It translates literally and therefore misses the rhythm. It repeats the same word four times or uses a complicated construction instead of the exact verb we were looking for.

So ... in the end, I still had to read through and edit all the stories completely myself.

## My own edit

I did two stories per day. That means I would be completely done after five days, and that was a week before my self-imposed deadline.

Per story, the edit took about 2.5 hours on average.

What does that involve?

* I read the story back from start to finish.
* Everywhere I think it can be prettier, or better, or more poetic, I rewrite it myself.
* And I check that no crucial information was suddenly left out (by looking at the Dutch story alongside it)

Reading back a story like that takes at most 45 minutes, especially since I wrote it myself. All that extra time (almost two hours) ... is therefore due to the **many adjustments I have to make**.

As I just said,

* Using one word consistently for my invented places, names, concepts.
* Tracking down and changing wrong translations.
* Making sentences flow much better, both on their own and in context.
* While I have to read everything back, because I don't know what exactly the AI did.

By the way, my Saga of Life also stores some statistics, like the number of words in the story and the readability.

The English translations are consistently 500 to 1,000 words shorter. (Even when I _add_ extra things or make an effort to use more beautiful language.) On these short stories, that means about 10% fewer words. Over the whole cycle, I save about 10,000 words, without changing the content!

English is a more compact language than Dutch. Maybe that's why it has my preference.

## Why don't you just write in English?

Maybe this will change in the future. Maybe then the Saga of Life stories will appear in _English_ first, and possibly be translated to Dutch later.

But for now, it's a great learning process to do it in two languages. The translations show me errors and points for improvement in the original work, because _translating_ is a different kind of work than _editing_. So I find those specific problems less quickly in a second or third version.

{{% example %}}
Every story had 2 or 3 moments where a transition was _completely_ unclear. It came out of nowhere. Or it was unclear which earlier piece it referred to. In Dutch it was slightly clearer, but the subtly different way you would say the same sentence in English painfully exposed this vagueness.

In the same way, the other language makes me read some scenes or statements in a different light, which also shows me that they can be worded or explained better in the Dutch version.
{{% /example %}}

Also, of course, you write _different_ kinds of stories in different languages. Because your head makes different connections with that language. For example, I have _read_ different books in English than in Dutch.

Although all my other fiction will be English from now on, I want to keep this project in Dutch first. To preserve that diversity in language, ideas, writing style, etcetera, and to keep developing it.

As said, this can change. Maybe in five years it will seem insane to do Dutch first. We'll see---first the English translations still have to catch up with the Dutch stories (even now they're ten stories behind).

## Conclusion

The AI translations are a kind of "base", but it is far from good enough, and I wouldn't even call it a "springboard".

After a few stories I started to doubt whether I had actually saved time with this.

* The translation of each story now took about 4 hours in total.
* That means about 3,500 words translated per hour.
* I guess that I still had to rewrite or change at least 50% of the text myself in _some_ way.

Would it have been faster if I had translated it entirely myself? I think **about as fast**.

* I can read and type 3,500 words in an hour, though it's on the tight side.
* Many sentences are fairly quick and natural to translate. I don't have to get stuck on them for long.
* If I do it entirely myself, I naturally have no errors or omitted parts.

At the same time ...

* The AI provided new ideas and words. It translated things in a way that I _myself_ would never have thought of. Having such a base feels safer and easier than an empty page staring at you.
* It also prevents a very literal translation (which I, on autopilot, would quickly do). What is one sentence in Dutch, for example, the AI suddenly turns into two separate sentences.
* Part of the work is a lot more relaxed ("cutting, pasting, waiting, pasting back") than if I had had to translate those four hours at full speed myself.
* In the future this will get better. (Hopefully I can paste the _whole_ story. Hopefully there's some service somewhere that gives the response _immediately_. Hopefully the translations are more flawless.)

For the next cycle I will probably translate entirely myself. (That won't be until a year from now, maybe a little less.) I want to do at least two or three stories that way, to see if it really saves time and energy, or produces better results.

At the same time, it's all very promising. That whole AI thing is "promising". It's still in its infancy, but with specific improvements here and there, you can see that it can be a serious tool.

But for now? It's all a bit inconsistent and clumsy. There are teething problems. Certainly something like translating _fiction_ is difficult, because you're dealing with context, writing style, implied meaning, etcetera.

When I asked the AI to translate my notes (which I always include at the end of the story), that actually went completely flawlessly. That's a dry, non-fiction, somewhat formal piece of text. Something the AI loves and has a lot of experience with.

I barely had to edit those files, so I'll keep doing those with AI. (There's no "human" or "creative" touch here either. They're literally all the dry notes I used before, during, and after the story.)

That's it for this experiment on **translating with AI**.

Hopefully it was interesting or educational to read. In any case, you can view the results on the Saga of Life website (you can switch languages for each story). Compare the English with the Dutch and let me know if it was a successful project!
