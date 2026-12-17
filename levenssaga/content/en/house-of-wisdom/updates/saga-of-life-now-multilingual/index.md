---
title: "The Saga of Life: Now Multilingual"
date: 2023-07-05
description: "How I made The Saga of Life multilingual in three days: from Hugo's i18n system and translation keys to dynamic scripts and a language button."
type: wisdom
translationKey: "saga-of-life-now-multilingual"
---

Over the past year I've regularly mentioned that I mostly want to write in English. I also mentioned, however, that I wanted to keep the Saga of Life as my big Dutch project, for all sorts of reasons.

* It already has 150,000 words in Dutch.
* They're also stories for (young) children, and they can't speak English yet.
* The entire website, marketing, devlogs, _everything_ is Dutch.

That intention hasn't changed, then. All stories for it are still written in Dutch first, and that is the "official" version (if you like).

But I kept feeling it was a shame if only one (small) country in the world could enjoy the stories. Especially while I have the skill to write in English _and_ to set up the website (and everything around it) internationally.

So on a wild evening I decided pretty spontaneously to make the whole website multilingual. To at least add _support_ in case I wanted to support other languages (only English for now) in the future.

In this article I'll briefly explain how that works and what I changed!

## Step 1: general structure

My portfolio is already multilingual (Dutch and English). Back then I learned how to set that up with pain and effort. But now that I know how, it's pretty simple, and I could mostly copy the same ideas (or even code) for the Saga of Life. It also helps that I use the **Hugo** system, which has good support for multilingual sites.

Because this is how it works.

* At the very highest level of your website (the first folder with content), you place one folder _per language_. (So in this case I have **"nl"** and **"en"**.)
* Inside it, you build the entire website _for that language_.
* So if I want to offer a story in English as well, for example,
  * I copy the original folder to **"en"**
  * Translate the chapters
  * And update other information, like the title, the genre, and more. (Because that has to be in English too, obviously.)

That's pretty simple. The hard part is obviously the **shared information.** The homepage, for example, is 99% the same per language. The same layout, images, order, etcetera. The only difference is that the bits of text now have to be in English, and that it has to request the _English_ versions of stories.

You do **not** want to remake all of these pages completely for every language :p And every time something changes, have it change flawlessly in _all_ places.

So Hugo is smart enough to understand that the _content_ belongs to a language, but the rest _must be loaded from the same template._

(So if I'm on the English version, and I ask "hey, give me the last 10 stories", it understands that it should only take those from the English side. But when I show the homepage, it asks the exact same code, regardless of language.)

## Step 2: i18n

But how do we translate those little bits of text? For that you use the **i18n** system (short for "Internationalization").

Per language you create a file in the **i18n** folder. In it you put a list of translations in the form: "ID: TRANSLATION"

Then you can _across the entire website_ easily request the right bit of text for your current language by typing: "i18n ID"

For example,

* On the front page the heading used to say "Search for a specific story"
* I save it under a name that seems handy to me => "homepage-search"
* Then I replace this bit of text, in the code, with "i18n homepage-search"

Do this across the whole website, and ta da, all those shared templates show the right bits of text.

At this point I'd been working on it for about two hours on a Sunday evening.

## Step 3: connecting stories

How does the system know that two stories belong together? That they're translations of each other?

After all, they both have a different name (one Dutch, the other English), different content, etcetera. In other words, the system _doesn't know automatically_. You have to make this clear.

{{% remark %}}
If two files have the same name, but simply sit in different languages, the system does understand this automatically, of course. But I couldn't do that on my website, because translating titles and extra information is important. More on that later.
{{% /remark %}}

How? By giving both stories the same "translation key". That is, again, a kind of _id_ that you get to make up yourself. All files that have exactly the same key are stored as translations of each other.

This is handy because ...

* I can then add a button to switch directly from one language to another.
* Search engines (Google, Bing, ...) understand the website much better
* I myself lose track of the overview less quickly.

So I had to go through all the stories for a bit to give them the same translationKey.

It doesn't end there, however.

The whole idea of the website is that it's also a kind of Wikipedia. Something that helps find stories, search information, save everything about the current world of the Saga of Life.

So you have all sorts of extra pages (per cycle, per time period, per genre) of which I _also_ had to save that they were translations of each other. That made me doubt this system for a moment. Can't I make it automatic after all? Give everything the same English names behind the scenes, but with some tricks only translate the _visible_ information?

But in the end it's fifteen minutes of creating files and thinking up keys, so I just did it that way. Besides, it costs hardly any extra work once more stories are added: only when I start the next cycle do I now have to link new files.

And then came the traditional Tiamo moment: **"oh no, this is not fifteen minutes of changing names at all"**

Why not? All the _chapters_ have to be connected to each other too, of course. That's ten chapters per book (+ two files with outline and notes). So for every story, I'd have to manually link twelve things together again.

Yeah, right. So we do it the other way after all.

Behind the scenes the folder structure is exactly the same. (So both the Dutch and English version of a story have the same path to it. I chose to name everything in English by default behind the scenes. Because the code is already in English and it actually happened automatically.)

Because of that, the system _automatically_ sees that all these things are translations of each other. The only problem? The URL to Dutch books is now completely English. Is this a problem? Meh, most people will never see it. Does the perfectionist artist Tiamo think it's a problem? YES.

Luckily this is _reasonably_ easy to solve. Per _story_ (so only ten times) I manually set what the Dutch URL to it is. I don't think this is ideal, because it means I have to not forget to do this, or to adjust it if the structure of the website ever changes _again_.

But it is what it is. My projects are always weird and no system seems (neatly) able to handle them :p For now it costs minimal effort to connect all translations perfectly on the website.

{{% remark %}}
Incidentally, the original website already had a weird mix of English and Dutch in the URLs. The names of books and categories were Dutch ... but chapters were all called "chapter-1", "chapter-2", etcetera. So through these changes I accidentally made the URLs much more consistent than before. (So I accidentally solved more mistakes through these changes.)
{{% /remark %}}

## Step 4: the annoying details (icons)

Some parts were still language-dependent now.

For example, the files get their own theme (in terms of color and sometimes layout) based on the time period they're in. The desert time period is yellowish, the space time period is (deep) dark blue, the war time period is red, etcetera.

How does this happen? The code reads the time period and gives this as a (visual) "class" to the page. Somewhere else I saved which class gets which layout.

See the problem? Now stories have multiple names for time periods: one Dutch, one English, maybe even more languages in the future. As mentioned earlier, it's not handy to keep duplicate lists and information everywhere.

The same applied to other information. For the icons it shows with every story: those are now saved under the _Dutch_ title of the book. I don't want to save all icons three times under different names.

How do we solve this?

Well, luckily I just gave all the files _the same name_ (regardless of language) behind the scenes! So we can request that name and use _that_ to find the right image or the right class.

**Then alarm bells went off in my head.** I've been programming long enough now to know that this seems fun, but isn't. You're now mixing two systems (one for translations, the other for finding images) through one and the same property that you set. What if the systems change later? What if a story comes along that doesn't fit this, for whatever reason?

It would be hell to separate them again and do it "right" this time. So let's do it right in one go. Let's _explicitly_ set what we want for each system.

The result is that every story has _two_ properties set.

* translationKey => purely for translating, where needed
* uniqueID => purely for linking to the same image or the same bit of information

Those properties are now _exactly the same_ for every page, but I actually think such ambiguity is fine in this case. Because each property does only one thing, exactly what it says, and if the website changes in the future that's no problem.

## Step 5: the annoying details (dynamic things)

Now came the really annoying part. The website has three important _scripts._ Those aren't built by my system, but run on the spot for every visitor. (Because they depend on _you_, on information saved in _your browser._ Or information that _you enter_, like with the search function.)

* One that keeps track of which stories you've already read or not.
* One that _shows_ your bookshelf
* One to _search_ across the website.

This code was, of course, completely set up for Dutch. But because it runs on the spot, I can't translate it in advance (with that nice system) ... right?

Right?

Well, when I looked at this problem last year, I only saw a complicated solution. Now I had more experience and saw that this was actually very simple, if you did it in a smarter way.

* At the bottom of every page an invisible little element is placed with a unique name.
* An "element" on websites can have as many properties as you want. (By simply typing `name="value"` into it.)
* So all the translations I need, all the dynamic information, I save in that one little element.
* When I need it in the code, I just say: "hey, grab that element with that name, and give me property X"

This works great for everything. Whole chunks of code could go, whole files could go, and now all the code for this sits in one place (and is pretty simple). And your bookshelf now actually gets translated!

{{% remark %}}
The complicated way from before came down to every separate page (like the bookshelf or search function) having to load a separate template that tried to _directly_ change certain variables in the code. You never actually want that: you want to keep information and execution separate. The information isn't alive and just sits somewhere; the executing code requests it and does something with it.
{{% /remark %}}

All the code for all dynamic systems is now 9 kB in size :p I don't think it can get much faster and smaller than that.

In the end I did switch to a completely different system for the search function, by a different maker. That system is _much_ smarter and loads results in chunks. (You can also easily filter on things, like category or time period.) So I no longer have to be afraid that my website gets too big and searching takes half a minute once there are 500,000 words. This system is not even 50 kB for most searches.

(The previous search index, which contains all the stories to search through, was 500 kB that you had to load in its entirety at once. That's not so bad now, but if you're five years further, that thing is suddenly 5 MB, and you really don't want to load that for everyone every time.)

## Step 6: switching

How do I let the user know that multiple languages are available? How can you switch easily?

The _footer_ of the website (at the bottom) was actually exactly as full as I wanted. All the buttons you need, no more, no less. So I didn't want to add another whole section.

Then but in the _header_ (at the top), with the other three buttons. I didn't think this was ideal either, because how often do you really want to switch languages? Once, right, when you notice you're on the wrong language?

But then where should it go? If you put it at the bottom of articles, or too hidden, then people don't _know_ it's possible. So people leave, instead of choosing the right language.

In the end it became the header then. It got exactly the same kind of button (and interface) as the system with which you can choose your own _font_. You press it, you click your new language, and the page goes to that version of your current page. (And if the translation doesn't exist, which can happen, the button simply doesn't appear.)

## Step 7: the content

Finally I still had to translate the _Over_ page. (By now of course the _About page_.) On it are many links to articles on this blog that tell about the Saga of Life. All of these could _go_, because yeah, that's completely Dutch.

And then ... the content of the stories. So I didn't know _how_ or _what_ yet. I mostly wanted to move the website over for the future, so that I had that option. Not a single story is translated yet and I don't even know if I'm going to do it. I'll probably look into whether I can enlist the help of AI: it can do the first version, which I then go through once more to remove mistakes or make sentences prettier.

Until then the Saga of Life is still nicely completely Dutch, and the upcoming stories will also be Dutch only.

## Conclusion

In the end I sat working on this for about 3-4 hours a day for three days in a row. I think that's actually little time for making an entire website multilingual (and setting up the systems neatly so I can keep updating them very easily in the future). Will I make use of it? We'll have to see.

A big disadvantage is that now all URLs have changed. (There's a piece in front that indicates which language you're in, so for example "books/title/chapter-1" is now "nl/books/title/chapter-1". Well, it'll take a while again before the site is easy to find on Google and such, once they understand what changed.)

Ah well, that's also why the project is still in a "test phase", to figure out this kind of thing before I really definitively lock things down.

Besides this conversion I made lots of other small changes to the Saga of Life. Not enough for separate articles, so here's a quick list.

* A new system came out for _searching_ on Hugo websites. Unbelievably easy to build in, _much_ faster and more precise than my previous system. So I switched to it. (A bit of a shame that last year I spent days making and refining my own search function, but okay.)
* Pages with lots of content are no longer all shown in one go, but neatly in chunks, with buttons to go to the previous/next page. (This "pagination" already existed for the most important parts---chapters and books---but I had completely forgotten it for the rest.)
* Every _cycle_, _time period_ and _bundle_ now has its own page (with icon, short explanation, and URL to buy the bundle when the time comes). This also turned out crucial for easily linking the translations of those.
* All sorts of little mistakes that annoyed me, or that I ran into while making the site multilingual.

With all those things out of the way, I can finally focus again on what's really important: the content. It was time to write the next cycle! (By the time this article appears, it's already done, if all is well.)
