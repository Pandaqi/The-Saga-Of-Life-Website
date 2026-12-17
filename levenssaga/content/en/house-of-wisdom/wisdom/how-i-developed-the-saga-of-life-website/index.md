---
title: "How I Developed the Saga of Life Website"
date: 2023-01-22
description: "How I built the Saga of Life website from the ground up: from Hugo and Markdown to fonts, icons, colours and search."
type: wisdom
translationKey: "how-i-developed-the-saga-of-life-website"
---

The Saga of Life is a very experimental project. It is a frame story of short stories. It tries to cover the entire history of the earth in a sort of "fantasy" way. I wrote the first story when I was thirteen.

But in this article I will explain how the most striking thing came about: **the Saga of Life _is_ a website_._**

The project is not accidentally available digitally. The project _is_ a website. Purely developed to make everything as easy as possible to find and read, and without distractions.

You can visit and read this project here: [The Saga of Life][1]!

How did this come about? Why did I choose this? Which problems did I run into?

## Step 1: why a website?

**First reason:** the world is changing. It's a cliché, I know, but it's the truth.

The number of people who read from their phone, computer, or e-reader is growing. I know that many children would hugely enjoy certain books _if you can convince them to give it a chance._

But videos and screens distract. Physical books are no longer bought as quickly by parents. Especially thick books feel intimidating.

So I thought: can I come up with a writing project that can be offered entirely digitally?

But ...

  * Setting up a new website for every new book is expensive and pointless. Before you know it, you have twenty different domain names, with their own systems, all of which you have to maintain and pay for.
  * All books on one website is just as impractical. You can't give each book its own look or spot, you don't have a clear landing page for specific projects, that one website becomes _gigantic_.

And then I found an old project back. Something that was practically finished and that I actually wanted to publish right away: _The Saga of Life_.

And it fit perfectly. It is a collection of short stories in a frame story. So each story stands on its own, but _together_ they tell a gigantic coherent story. The project was set up to always be able to grow, to always be able to change.

The project is also about _the origin of life_. And in that, evolution naturally plays the leading role: the species that adapts best to circumstances will survive. So this project is also made to change along with the times.

**Second reason:** websites are _ideal_! If you set it up smartly, you can adjust everything with one push of a button. You can also export such a website to a format that you can physically print. After a few days of struggling, I learned how to convert that website into an .epub (for e-readers) or a .pdf (for printing).

Something that would cost many hours of manual work in another program is easy to solve this way if you have a website.

{{% example %}}
If I decide that all headings of all chapters need to be different, I can do that with one line of code. In Word or InDesign this would have been a disaster at the very least. Some things that websites do with ease, those programs _cannot do at all_.
{{% /example %}}

The downside is, of course, that you have to _know very well how websites work_. But I know that, so then I only see advantages.

## Step 2: how do we enter the stories?

### Systems

I did not have to think long about this. I chose the **Hugo** system in which you write pages in **Markdown**.

**Hugo** is a "static site generator". That means you can build and design the entire website (offline) on your computer with thousands of super handy tools. As soon as you are satisfied, you _export_ it as a "static website": folders and files, nothing more and nothing less. You can simply upload this to your server and you are done.

_Why is this handy?_ It is _very fast_. Because the server no longer has to calculate anything or ask a database. Your website is a collection of small text files that a computer from 1980 can still load quickly.

In addition, you have very powerful ways to adjust the website. For example, I only have to write one line of code to make Hugo show things like "categories". It then automatically creates overview pages for each category. (And of course it can do more things, like calculate how many items are in such a category, or create links. For example, the website has a page with all characters from all stories that you can click on.)

**Markdown** is a universal markup language that was made to get in the way as little as possible while you write. So 99% of the time I type as if I am working in Word. But if I want something in italics, for example, I put asterisks around it: _\*this is italic\*_. (Instead of using the keyboard shortcut or clicking the icon in a program.)

_Why is this handy?_ It is fast and flexible. You can open and edit these files in _any imaginable program_. I can apply gigantic operations to all files of the entire Saga of Life within a minute if I want to.

In addition, you can add "frontmatter". So I can easily give every story or every chapter extra information, like those "categories" or notes.

Transferring the old stories was quite a job, though. I started this project almost 15 years ago, and in that time I used all sorts of different programs. So all the old stories had _another_ file format again :p But that was fine, because I had to edit those stories heavily anyway to raise the quality.

### Structure

The old stories were all about 15,000 words in about 5 chapters.

This was too long. When I entered this, I saw that pages became a wall of text.

The downside of a website is that it is not divided into physical pages. A chapter is really _the entire chapter below each other in one go._ So digital stories must, in my eyes, be chopped into more pieces.

So the stories had to be between 10,000-15,000 words and divided into 10 chapters. Then it is about 1,000 words per chapter, which would be 4-5 pages in a book.

So for each story I create a new folder (with the title of the story):

  * Each chapter has its own file.
  * There is an _outline_ file with a summary of the story.
  * There is a _notes_ file with all the notes and remarks that I have.
  * There is an "_index.md" file which is a kind of "main page". That is where I put all information about the story, and that is what you see when you click on a story.

Remember: the website _is_ the Saga of Life. There is no secret other folder on my computer. What is online is what I have written and used myself. That is why my _outline_ and _notes_ are also available.

(Initially this was not the case. But I noticed that it was much handier to keep everything together, even if it meant that I had to be careful not to accidentally give spoilers in my notes. This is _again_ an experimental part of the project :p)

### Specific design

The presentation/design of the stories also changes if it is a website. I learned this quickly when I entered the stories:

  * Use double quotation marks for dialogue ("blah blah"). Single quotation marks (or other methods) are too invisible on many screens.
  * Make sure your font has its own _italic variant_. The browser sometimes fools you by simply slanting the letters of a font that does not support this, which is always ugly.
  * A horizontal dash, also called an _em dash_, you do with _three dashes_ (&#8212;). Not with _two_ (---).
  * Also leave no space around it, because in my eyes that is less clear and gives your browser a chance to break sentences in very weird places.
      * Awkward: "He was right – a rare event."
      * Better: "He was right---a rare event."
  * Three dots (...) are automatically converted by markdown into the ellipsis character, as it should be.
  * Use _shorter paragraphs_ and _larger font sizes_ than you would in a book. This is again something that simply reads better on screens, which have a lower resolution than printed books.

Phew, now I could finally start designing the website.

## Step 3: the most important goal

What has the highest priority on this website?

  * Easily find the story you want
  * Easily start the first chapter
  * Easily read through the story
  * And then easily go to the _next_ story

### Finding the story you want

At first I wanted to start the home page immediately with the first story. But that was confusing and impractical.

Then I wanted to show the stories ascending (so first story at the top, second story below it, etcetera). But that was impractical again. Because then readers can never quickly find the newest/latest stories, while over time people will mainly look for _those_.

That is why I say "easily find the _desired_ story". This is with great probability the _first_ or the _last_ story.

So the home page sorts the stories descending (newest first). But above it there is a little text of two lines (because people really don't read more than that).

> "Welcome to _The Saga of Life_ <u>(?)</u> Start with the <u>first story</u>, or read one of the latest stories below, or <u>search for a specific story</u>."

You know where you are and what everything means. You have links to the page about the Saga of Life, the first story, the last few stories, and a way to search more specifically.

This "specific search method" is simply a list of categories (bundle, genre, time period, ...) that you can click on. At the bottom of the page there is a general search bar, but that is not a great way to search such a website. (More on that soon.)

### The first chapter

This only came _late_ in the development. In the first version, if you clicked on a book, you got the list of all chapters that you could click on.

So you actually needed _two_ steps: click the story, click the first chapter. (Where you probably accidentally see how other chapters begin ...)

Now there is a button at the top with "Start reading!" that solves this problem.

### Reading on easily

This is fairly simple. At the bottom of each chapter there are two large buttons to go to the previous or next chapter.

They are not at the top. I want to put as _few_ things above the text as possible, because you would have to _scroll past them every time_ if you want to read. In addition, the chance is small that at the very _start_ of a chapter you realize that you want to go to another one.

### To the next story

This also came late in the development. It simply did not occur to me until I had filled the website with stories and tested it myself as if I were a reader.

At first the story ended and it said "No next chapter :(" and that was it.

I did not want to _replace_ that, because that would become confusing and inconsistent. (The left button goes to the previous _chapter_, but the right button goes to the next _story_.)

So below that there is a large button to go directly to the next story.

## Step 4: the essential text

The second priority is that the text of the stories is presented as clearly and legibly as possible.

(_Is this not the first priority?_ No, because if nobody can find the story at all, it does not matter how readable it is. It seems stupid, and I denied it for a long time, but that is what I have learned. Marketing and getting over that first "threshold" is more important than the content of your product.)

Most websites that I really enjoy reading do the following:

  * The text is a fairly _narrow column_. (Sentences are about 45-80 characters wide. The Saga of Life is on the high side of that, because you can also make it _too_ short.)
  * The text is left-aligned. (Please, never center your text.)
  * The _column_ is not centered, but sits more to the left. (I think we find this more pleasant because we read from left to right.)
  * The only heading is the one with the title of the chapter, and it is significantly larger/bolder than the text.
  * Fairly high line height, so lots of white space between lines.
  * Fairly large font size.
  * And of course a nice, stable, readable font.

I did not want any images between the text, or other frills that would distract. The distinction between _title_ and _content_ must be crystal clear.

Again, the website _is_ the Saga of Life and 100% intended to be read as pleasantly as possible.

### Fonts

And then the most important choice is the **font.**

Until just before launch I used the standard font **Georgia**. There is nothing wrong with this. Every device has it. It was specifically developed as an elegant "book font" for the web (by making it thicker).

But it is not really beautiful or unique. After doubting for a long time, I suddenly realized: _why would I make a choice? Why don't I let visitors choose their own favorite font?_ _Everyone has their own preferences, screens, settings._

So I collected about 15 fonts with completely different styles, which are available for free and which I consider "always nicely readable". And I made a button that opens this overview and lets you choose a new one.

_How do I find such fonts?_ Google Fonts is great. But it mainly comes down to experience and a lot of searching. I studied typography extensively a long time ago and unconsciously focus on all sorts of properties that tell me whether something is "nicely readable" or not. (They often call these "workhorse fonts": perfectly readable at any size, in any composition, in any text.) Even then, I can easily search the internet for half an hour and find nothing that fits.

_How do you build dynamic content in a static website? (Or: how did you make this?)_ With JavaScript. If you click a font, it stores the name in your _local storage_. At the top of every page there is a piece of code that reads this information and then looks up the link where this font is located.

In the _stylesheet_ there are lots of _classes_ with those same names. These classes therefore load that specific font, and possibly other adjustments. (Some fonts turn out _much_ larger than others, so those have to be shrunk a bit to remain consistent.)

In the end, JavaScript puts the _link_ to the font in the header (so that it is loaded) and puts the right _class_ on the body (the whole document).

You can freely view all this code by visiting the website and pressing F12.

## Step 5: how do we show "a story"?

A link? A button with text? An image?

Images are not ideal. They make the website slower and would mean that I have to draw a unique image for every story. (Because I am _not_ going to pluck unrelated _stock images_ from the internet :p)

But small links or buttons are easy to miss. And the website then quickly looks "empty", certainly if there are only 5-10 stories.

So I really like nice big buttons. "Chunky" I often call it in the code. It also prevents Google from sending you emails about "clickable elements that are too small on mobile!!!!"

So a story is displayed as a large square (with rounded corners for a softer look). In it is the title and a manually written "blurb": a couple of sentences of marketing that must explain the story and make it interesting.

### Icons

But a website with _nothing but text_ I did not find ideal either. Images, and especially icons, help enormously with quickly understanding what something means, and would bring nice variation.

So I decided to make an icon for every story after all. It is at the top of this square, and is also visible in all other places where you see the title of a story.

The icons are simple. They are often displayed fairly small, so I redid the first icons several times because I used too much detail and too thin lines.

But it really adds a lot. I regularly navigate purely based on the icons myself. But then again I know them well, because I drew them :p

### The double title

_Why is the title shown twice everywhere?_ First small and in capitals, then the super large striking variant.

Well, I don't know either, but I find this _beautiful_ and _pleasant_.

On most pages only the top title is clickable (and takes you back to the main page). I find that more elegant than making that gigantic thick title clickable, for example by putting a line under it.

In addition, the small icon looks nicer next to a _small_ title.

But apart from those reasons, I made it this way because it simply looked professional. I saw it on many other websites.

### Colours

The icons reminded me that other ways (than text) to bring hierarchy are always desirable.

So I gave each time period its own colour. And stories from that time period are wrapped in those tints, both the summary (that square) and the pages with the story itself.

It is always a balance between "contrasting, clear colours" and "it must not become an unreadable rainbow".

In addition, the colours explain what each time period is about. The two "conflicts" have the aggressive colours orange and red. The "first steps" is of course green. The "founding of Floria", which is mainly about the desert area Floria, is yellowish. The space voyage has _inverted_ colours, because it is the only time period in the future, and is deep dark blue.

In other words, with minimal means, you now have a website where:

  * Every story is nice and large and clickable
  * (The same for all other links, which are a derivative of this main "class".)
  * Icons help recognise stories and break up the text.
  * Colour helps with variation and immediately knowing where a story belongs

## Step 6: the header

As I said earlier: I want _as little as possible at the top of a website_.

It is noise. It is junk that someone has to look at or scroll past _every time_.

But the text on a page in a book also does not start at the absolute beginning of the page. In fact, quite a few _physical_ books have headers in which you see which chapter you are in, or in which there is some decoration.

So I wanted a minimal header with the most important navigation:

  * Logo + text of the Saga of Life (so that you know where you are)
  * Clickable name of your current book (if applicable)
  * Name of your current chapter (if applicable)
  * The button to adjust your font/layout.
  * A button with a large arrow down, because the rest is in the _footer_ :p

You see this technique on _all_ my websites. Because it works wonderfully. You have no junk at the top of your page that people have to pass. You do not "shrink" the visible part of your website. At the same time you miss nothing and you can put more than enough at the bottom.

(But without a large button with a large arrow, visitors will sometimes not notice this, and of course you save scrolling work.)

I doubted whether the "about" button should still be included here. But that is a page that _some_ readers might visit _once_, so no.

### Extra decoration

These stories are certainly also for children/young people. And then such a blocky website with a thin square header is a bit meagre.

So for the _homepage_ I decided to make a variant in which the logo goes to the middle and there is more decoration.

Decoration must not get in the way of the _stories_. But with the header/footer, and the home page, I can use it best.

In the end I looked up many images of fairy-tale books, of those symbols/fonts/visual jokes that you would find in such a yellowed magical Disney book, and copied some of them.

## Step 7: the footer

So most of the navigation and information had to go to the footer. You only get there at the end of a story/book page or if you specifically look for it.

What is the most important thing then?

  * Buttons to each **time period**: this is the _best_ division there is. The stories will always be evenly distributed across the time periods and there will never be more or fewer of them.
  * Buttons to the **latest stories**. After all, you only find these on the front page, but it would be nice if you could also find them from all other places. (And I find this more useful than giving the _first stories_. And certainly more useful than a list of _random stories_.)
  * Standard **navigation:** home page, back to top, about this project, general search bar.
  * Buttons that help **me**: visit my portfolio, donate/support this project

You should not underestimate that last one. I forgot about it for years. But if you never _ask_ anyone to support you, if you never explain that the whole thing is completely free and you do not earn any money from it, then you will never get it either.

I also always add a "random" button. Some people feel adventurous, or don't know what they want, and then this is a great way to let the computer decide something for you :p You should not underestimate this one either.

And at the very bottom I write the small print. The start date of the website. Who made it, with which system, other remarks. Like you write a signature, or copyright text in the colophon at the beginning of your physical book.

Again, it is something that technically means little (it's not that such a sentence is going to be decisive in copyright cases), but it makes the website complete and looks/feels professional.

_Why don't you use a "sidebar"? Or something other than this whole simple structure?_ Well, because it makes things a lot less simple, while you practically get nothing in return. I don't see what someone would want to do that only costs 1-3 logical clicks.

Adding a bar on the side produces _lots_ of visual noise again. On top of that, the internet is now mainly viewed via mobile, where such a bar always has to be removed.

(Sidebars mainly became popular when people realized they could put loads of advertisements in them. I said a long time ago that I would never use advertisements, or pop-ups, or anything like that. I keep to that. And then websites suddenly become very ... simple.)

## Step 8: the main page of stories

This is what I tinkered with the most.

In the original idea for the Saga of Life, every story began with a front page including a short poem. I wanted to keep this! But ... how do you show this clearly? It actually has to be at the top, above the chapters. But that pushes the chapters themselves too far down again.

And do I want to show the icon even larger? Do I want to draw a separate cover, something that I will have to do anyway if I want to publish the stories as _physical books_? Should I show that next to it, or in the background?

_Under_ the book I wanted to show extra information. The outline, the notes, the time period, the characters in the book, etcetera. But those are gigantic spoilers. Shouldn't this be a separate page, or more difficult to find?

Questions, questions, questions.

In the end I chose the following.

The **short poem** is called "front page". In this way you stay with the original thought behind it and it is (hopefully) clear that it is _the front page of the story_. Not the story itself.

It is displayed in italics, in not too large letters, and centered. But if I start drawing covers, they will come _next to it_: image on the left, poem on the right.

By putting the large button "Start reading right away!" below this, it all feels logical. You read the poem, you know roughly what the story is about---start reading!

Because of this, the chapter overview is pushed down and presented as an extra tool for if you don't want to start at the beginning.

The **extra information** I put on the same page, open and bare. That was the clearest and most beautiful, also for me. (I do put a big _spoilers!_ with it.)

Also, the amount has grown considerably over time. I kept tracking more and more per story. Because, I'll say it one last time, the website _is_ the Saga of Life :p

By writing everything down neatly and creating its own (clickable) category, the website immediately becomes a kind of _Wikipedia_ of itself. Suppose I write a story about the Sand King, then I click on that name and immediately see everything in which this character appears! Suppose a _reader_ really likes the Sand King, then that person just as easily finds all stories about it.

Here you see the power of Hugo, of a public web version of a story, and of neatly keeping "metadata" of what you write.

## Step 9: details, details

### About buttons

I find buttons/links clearest when they _switch contrast_. So if it is first dark text on a light background, I want this to _reverse_ when you move the mouse over it: light text on a dark background.

You can easily do this in CSS by simply using "filter: invert();". But sometimes I do it manually, if that works better.

(The "story blocks" do not do this, because they are _so large_ that this would be a rather drastic effect. They simply become a lot lighter, via "filter: brightness(30%);")

### About descriptions

Those large "story blocks" have a title and below it a description/summary. For stories I enter this manually. I try to explain the story in 1-2 sentences and attract interest.

But for chapters I do not do this. There it simply takes the first few sentences.

That was a problem. Hugo cuts off this "summary" _at the end of the sentence_, once you have passed X number of characters. The result is that some chapters had a super long description (because they happened to start with some long sentences), and others a super short one.

In addition, this gave the impression that these summaries were also written by hand. People were surprised when they read the chapter and read the same opening sentences again.

So I wrote my own function. It cuts off the first few sentences after X number of _words_, and always adds an ellipsis (...) to make clear: "this is the beginning of the story, after this it continues"

Small details, I think, make a lot of difference.

### Subtle decoration

Initially I had made a fairly simple logo, but in colour.

But ... all other icons were black and white. And it was impossible to make these colours match all the _other_ colours (of the time periods) on the website.

So I made a black-and-white (transparent) version of the logo, which you now see at the top left.

I also made a variant the other way around: more detailed, full colour, which I wanted to show _large_ on the front page. I tested dozens of decorations before I arrived at these curls on the side and the text written through them. (The rest was too unclear at small size, didn't match the style, was too dominant, etcetera.)

Because the more I looked at the website, the more I felt that the front page had to be more beautiful and impressive than one sentence and below it the list of stories.

So I placed an extra coloured block, with the large (detailed) logo on the left and the opening text on the right.

I divided that text into little sentences. (Simply by replacing the comma with a period.) I had the idea that children would be able to read that better.

There was also a question mark that you could click. It took you to the "about" page. But this was hard to see, because a question mark is not exactly an attention-grabbing symbol. So I decided to write out this link as "what is this?".

These improvements were great, but still something was missing. They were now just coloured blocks. The whole website was coloured blocks!

So I wanted to do two more things: break up the blocks a little, and make some kind of large _header_ for the front page.

**Breaking up blocks:** for this I ended up with my old friend "border-image". You can enter an image and the website then cuts it into pieces and places it around the edge of your element. After some fiddling with the settings, I got those waves from the logo neatly around the story blocks. (By doing it this way, they automatically grow along with different screen sizes. That is not possible if I had simply made one image and laid it over the story blocks.)

I always use Mozilla's [border-image tool][2] to play with this.

**Header:** this was the hardest. Because the Saga of Life is about something so general ... how do you represent that in an image? Something that looks beautiful, but also simple and abstract? Something that would appeal to children, but would not scare away adults because it looks childish? Something that does not clash with the many other colours on the website?

In the end I kept coming back to two ideas: _tree of life_ and _timeline_. I had to think of things like the [Kurtzgesagt poster of evolution][3]. A combination between a timeline and simple icons/figures of important parts of it. Those figures can then be silhouettes, the timeline can run from left to right across the screen.

So then I tried to make something like that and integrate it behind/around the front page. This is something I doubted the most and got stuck on the most. So this will probably change over time. (I will see if I can write a more in-depth article about this whole process.)

### About the structure

Initially there was one folder ("books") in which all stories were located.

The URL to stories was then "delevenssaga.nl/books/BOOKTITLE"

But even with ~15 stories I found this folder becoming very full and I already wanted a better structure. So then I rewrote everything to first divide everything by _cycle_.

The URL to stories then automatically became "delevenssaga.nl/books/cyclename/BOOKTITLE"

And every folder would never get a ridiculous amount of content.

Something like this is _more work than you think_. Because all the code had long since been set up for the old structure. But I knew from experience that this was essential. I would later thank myself warmly for a much better and especially _more specific_ structure.

### About tools

When I started the website, it was mainly intended for _myself_. So the layout was very bare and I only needed to be able to click the chapters. But it grew, I decided that it would become public, that it would become _the_ Saga of Life.

And so all sorts of extra tools came in a late stage. (Just like choosing your own font.) I only realized these when I wanted to use and read back the finished website myself.

The biggest is **keeping track of what someone has read.** This happens automatically. I did not want extra buttons so that readers had to indicate _themselves_ whether they were done with something, partly because 99% of people _will forget_ that.

So it is a combination of guessing and simply keeping track of things. For each story the website keeps a _number_. This number indicates what _the last chapter is that you have read_.

  * If you click a story, or the large button "start reading", the number goes to 0.
  * If you read a chapter and _scroll to the end_, the number goes to this chapter.
  * If you click the button to the next chapter yourself, the number also goes to this chapter.
  * Once you have read the whole book, the number should be at 10.

If you have started a story, a second large button appears: "continue reading"

The number never goes _down_. It always chooses the highest chapter that you read. It _resets_ if you press the "start reading" button again. (So that you can read stories _again_, and it still neatly keeps track of your progress!)

For the user I change this into something that is clearer.

  * Number does not exist? "Unread"
  * Number = 0? "Started"
  * Number = 10? "Finished"
  * Other number? "Last read chapter: &lt;number&gt;"

Another tool is for myself: the **readability score.** This is a script that counts some things (syllables, words, sentences) and calculates the Flesch-Kincaid score based on the Dutch coefficients. This is of course not a perfect formula, but it gives an _indication_ of how difficult the story is to read. And if this is very high, I have to scratch behind my ears and see where it went wrong.

## Step 10: form versus function

If you have read this far, you will have noticed that the _content_ and the _form_ influence each other quite a bit.

I divided the stories into 10 chapters because this read better and looked more beautiful _on a website_. So the content was adjusted purely because of the form.

Conversely, I changed the website based on the content. For example, I regularly use italicized words/sentences in these stories, to add emphasis or when you are in someone's thoughts. So I needed fonts that had a very beautiful variant for this.

Perhaps the best example is the "drop caps". That is what you call it when the first letter of a text is much larger and more ornate, as you often see in old works. Why? Because it helped with finding the beginning (or your current spot) in a piece of text. Because it is a more attractive/beautiful introduction than simply ... starting the slab of text.

On the other hand, you can use very ornate letters for this, which many already associate with "fairy tales" or "legends".

So I absolutely wanted beautiful traditional drop caps.

But ... some chapters began with _dialogue_. So they began with double quotation marks. That is of course incredibly ugly in this way! (I could not find an example in which I began with something even crazier, but that would have been ugly anyway.)

So in the end I had to _change_ the beginning of about 10 chapters, purely because of the _form_ in which the stories are presented.

(There are always discussions about whether you should start a scene/chapter with dialogue. And although I don't think it is a mortal sin, like some other writers, it is indeed something that I used to do but would now almost never do.)

Also, sometimes I go to two different scenes _within a chapter_. I used to do that by simply placing a blank line and a hash (#).

But _drop caps_ are actually ideal to indicate: "hey, this is a completely new scene/section!" So I replaced all those hashes with a "horizontal rule". (That is an HTML element that, well, makes a horizontal line, intended as a way to separate things from each other.) That way I can easily indicate when a new scene begins, because in Markdown you only have to type "\___" for such an HR.

Then the website automatically places a new drop cap on the first letter _after_ an HR.

By playing with the form, the content has changed. And become more efficient.

In my eyes it is never "form _versus_ content", but simply that form and content should constantly influence each other.

## Step 11: the search function

Because it is a static website, this is also something that needs a different approach.

Normally your website constantly reads information from a _database_. A search query is nothing more than asking the database "hey give me all articles in which this word appears" and showing that result.

But this website does _not_ have a database and never sends requests.

What then? Then we have to use a JavaScript solution again.

I chose the fairly well-known **LunrJS**. It works as follows:

  * On the search page I let Hugo print a large object with _all_ articles, their content, and their metadata (like title and time period).
  * Then you can convert that into a "Lunr Index" (with some lines of standard code).
  * Then you can ask this index questions in the form of search terms: idx.search("searchterm")
  * That returns results. I _loop_ through them and show them all.

The problem here is that this has to be calculated _on the spot every time_. It can easily take 2-5 seconds, because it has to build _and_ query that whole large index.

First, however, I had to solve some smaller problems:

  * It now only searches for exact terms. If you search for "doggy", it doesn't find "dog". You solve this by placing "~&lt;number&gt;" after the search term. That number indicates how many characters a match may differ from it. (I myself call this _search fuzziness_.)
  * Lunr sorts by relevance itself, so that is nice. But I thought it would be handy to also tell the user how strong the match was. Even better, I can tell which words you matched exactly!
  * Very general search queries return _everything_ as a result. That is overwhelming to display. So I only display everything with a score that is high enough.
  * (Some browsers have a function that lets you put "#:~:text=&lt;something&gt;" behind your URL. When the page loads, it scrolls directly to the first match with &lt;something&gt;, and highlights it. That is how I put the search term behind the URL. Costs me five seconds, yields quite a lot in some browsers.)

### Faster and better

Okay, how do we prevent the "search index" from having to be rebuilt over and over again? Well, by building it once, then saving it in a JSON file, and loading _that_.

If you are smart, you can probably automate this. But I did it like this:

  * When I adjust the website on my computer ("localhost"), it builds the index over and over again.
  * Every once in a while I copy that variable and paste it into that JSON file. (As soon as I have added one or two stories again that are now missing from the search results.)
  * If I am _not_ on localhost (so it is the online website), it reads that JSON file, instead of building the index itself.

Note that there are actually _two_ things this system needs: a list with the _content of the website_, and an _index to search quickly_. The index is derived on the spot from the content. But I need both.

I could also save that index. It would save even more time. But that file would currently be _4 mB_, which is much too large and loads too slowly.

That is the downside of this project. Even with 10 stories we already have 100 chapters and about 120,000 words. That is _a lot_ to search through.

So storing the _content_ is already 800 kB at this point. That leaves us with the last challenge: _how do we make this file many times smaller?_

For that we have to think more deeply about what a search function is used for. Nobody searches for punctuation marks, or standard words like "the" and "a". They search for specific, unique things that a story might have.

So I wrote a piece of code to strip _everything_ that I thought could go. I started with punctuation marks and articles: the file became 650 kB.

Then I noticed that many punctuation marks were missed because they were in HTML form. (A left double quotation mark is ", but can also be written in HTML as &ldquo;) Those also went away. I raised the standard words to things like _he, she, I, it, to_ ..

The file became exactly 600 kB.

But we can go further. Common verbs like _said, thought, walked_. Prepositions like _to, at, behind_. Conjunctions like _because, but, and_.

### Even faster and better

Then I learned a lot about _regular expressions_. (That is a way to manipulate a text in very specific ways with a short piece of code. Like thus removing a whole list of specific words, _provided_ they are surrounded by whitespace. Because you don't want to remove "er" if it is the beginning of "ervaren", for example.

And then I discovered that Go (the language in which Hugo works) made a backwards choice. They do not support something called "look ahead assertions". So as soon as multiple of those words stood next to each other, it would only replace the _first_ (and ignore the rest).

Why? Well, it sees "hey, a space, that word, and a space again => I replace that whole thing with one space". But then it is already at the next word. It has already passed that space, so the word after it will never satisfy the rule "space-word-space".

The solution was simple and stupid: double all spaces. And at the end turn all double spaces back into one :p

After all that effort the file is back to 500 kB.

Fortunately the server I use can make something like that even smaller. It uses Brotli compression, which brings the file to 150 kB. (GZip compression, which was the standard for years, yields 180 kB.) Yes, that makes an enormous difference! My file is therefore also _very easy to compress_, because it consists of long blocks of natural text. It contains many patterns and reused characters.

It is still not ideal. Especially if you consider that this will only keep growing. Suppose we are at 10 cycles, then this file is 1.5 mB to load, the first time you try to search for something on the website.

But for now it is acceptable and works fine. By the time we are at 10 cycles, the internet will probably have changed significantly again.

(A bonus of this system is that you get all sorts of advanced ways of searching for free. I explain these characters/codes that you can use at the bottom of the search page. It is fairly simple, but often works better than just giving a few words.)

## Conclusion: a special project

The website has a very simple layout. It is really completely designed for easy writing (behind the scenes) and easy reading, fast loading, and fast navigation.

It was worth it anyway to undertake this experiment. I also think it succeeded well and hope that this website may delight many people for many more years. And may grow into something big.

Hopefully this article was educational. Hopefully it explained enough about _how_ or _why_ I did or did not do things.

And of course the website will change further in the future. As I get more feedback, come up with new tools, maybe want to have an image for everything after all.

Hopefully someone finds this project, gets inspired, and builds an even better "website writing project". Because this idea is so special that I had to figure out most things myself. And time will tell whether I made the right choices.

Enjoy the Saga of Life. Until the next experimental project!

[1]: /en/
[2]: https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_Backgrounds_and_Borders/Border-image_generator
[3]: https://shop-eu.kurzgesagt.org/products/evolution-poster?variant=37879773757629
