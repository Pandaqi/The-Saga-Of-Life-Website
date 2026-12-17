---
title: "The Future of Print Media"
date: 2023-01-28
description: "Why books should really be websites, and how I turn a website into an epub and pdf."
type: wisdom
translationKey: "the-future-of-print-media"
---

Over the past years I have spent almost non-stop time with my nose in a "publishing" program. (First _Adobe InDesign_, then _Affinity Publisher_.)

Why? Well, I made a rulebook for about 10 of my own (board) games. And released a handful of full books (self-published).

And every time I was busy, struggling to make something look good, tearing my hair out when suddenly all sorts of things had shifted or looked different, shutting down the computer when the program crashed after twenty images, I thought: **why on earth are we still doing this in this way?**

This "publishing software" is still being heavily developed and used. In fact, _Affinity Publisher_ has only existed for two years now. (And the only reason I could use it was because they offered a 100% free _beta_ version to everyone.)

But I do not see the point. It has far too few (easy) options to make things look good. The programs often have an interface from the year zero and a "workflow" that takes you out of the flow more than anything.

And why is that? Because we now live in the _digital age_. People are used to _websites_, interactive things, tighter programs, more possibilities. And as soon as people had discovered how powerful websites were, they quickly left all that paper media behind.

How often do you not come across a website that simply looks beautiful? Nice fonts, nice layout, images around it, animations, etcetera. It looks pleasant, it navigates pleasantly, it _reads_ pleasantly.

I know from experience that this is _easier_ and _faster_ to make than a tight book that only has one fixed design that looks decent, as long as you know a little bit of website code.

By now everyone has, in their pocket, the means to both make and use websites. The programming languages we use for websites are strong enough to create such experiences (fairly easily).

So the conclusion is actually unavoidable: **every book should simply be a website.**

Put the other way around, if you want to share something with the world (a story, a manual, whatever), you should **start by building a website**, and then turn that into a book (if you want).

In this article **I explain how much better it is to start with websites** and **how I eventually applied that myself (and you can too).**

## The big problem

Take this blog as an example. I think it looks quite good. Whichever page you visit, there are loads of general styles and images that come along with you (like the drawn "doodles" in the background, the big red headings, the drawn "box" around everything, etcetera). It took me about a week to design and apply the _theme_ for this website.

Even if you gave me half a year, I could not reconstruct it in such a program. Despite all my experience with the most powerful program we have (_Adobe InDesign_), I do not see how you do this in a _general, efficient way_ that comes out well in a book. For that, the means, the ideas, the _tools_ are simply far too tight and minimal.

This applies on a large scale, but also on a small scale.

This is something you _cannot_ do in InDesign: come up with a general layout for _subheadings_, like my red headings on this blog, and apply it everywhere with one push of a button.

It cannot be done. If you want headings to look beautiful and unique, and you want it to apply to everything, you have to do a combination of the following:

  * Choose the right color, font, and possibly spacing/outline in the _paragraph style_. (You can apply this everywhere immediately. Select a piece of text, select this style, and it becomes such a heading.)
  * Make images for all the graphical elements around it.
  * _And place this group of images manually around every heading_. (With some effort you can "link" them to the heading, so they at least move along when the heading shifts position. But that is also yet another extra step.)

On a website? This happens automatically. With simple rules of code you can apply a certain _style_ and _layout_ to all elements of a certain kind. (It is not even code. It is "markup language", which is still _much_ simpler and understandable for literally everyone.)

The code below gives all the biggest headings (heading 1 = h1) all sorts of properties immediately, and if I want to _change that across the whole website_, I only change a few little lines here.

Another example: I cannot, _however hard I try_, consistently stick a list closer to the text above it, or reduce it in terms of space. I do that by default on all my websites because it reads _much_ more pleasantly and makes it clearer what the list belongs to. But if I want to do it in that software, I have to jump through three hoops and do a lot of manual work.

This is the only thing you need to place a list more beautifully on a website:

So despite my love for books, my love for _physical_ things to make/sell/hold, 99% of my work is online on my (many) websites. Because there I can put it up with my eyes closed, make it beautiful, maintain it, you name it. Achieving the same graphical level with software is much more laborious, if not impossible.

## How do you turn a website into a book?

_But Tiamo, you cannot just make a book from a website, right? They are completely different media?_

Yes, you can. Easy peasy, lemon cheesy.

Well, yes, of course there are obstacles and things you have to learn.

But I managed within an hour to turn the first version of a test website into a **.epub** file that was valid. (This is the universal format for ereaders.)

And then you can turn that file into a **.pdf** again if you want. (With the free software Calibre, for example.)

And to make it even better: your book is already a website, so if you want you can put it online and offer it digitally like that! (Or you only put the first five chapters online, for example, as marketing.)

So I actually see zero reason to still use this software or follow the "traditional" model. If your book is really _very_ simple (just a slab of text, simple headings, like a bare novel), you can just use Word and it is fine too. Anything above that is simply _much_ (and then also _much_) easier through the pattern of website => book.

_But why are websites so easy to turn into an epub format?_

Because ... and this may come as a shock ... this universal ebook format _is already a website_!

Wow. What. My life is a lie.

I will explain it.

## Ebooks are already websites

Grab an ebook. I don't know, maybe you still have a file lying around somewhere. Or find one you can download for free.

Add it to that program _Calibre_. (Again, it is free and the gold standard for everything with books.) Click on edit/open/edit. So not that you are going to read the book, but that you want to see the contents of the file.

What do you see? A whole list of _website files_.

  * Every chapter in your book is a separate file with the extension ".xhtml" => web pages are written in HTML, also known as HyperText Markup Language
  * The layout is determined by a file called "stylesheet.css" => web pages are styled with CSS, also known as Cascading Style Sheets
  * And so on.

An ebook is nothing other than a _website_, made according to _certain specifications_, that is bundled into one file.

I can make it even better. An ebook is a **zip** file. So you do not need Calibre at all. You can change the extension of your book (from **.epub** to **.zip**) and then simply unpack it like you normally unpack a ZIP. Ta da, all those website files again, which you can simply open and read.

So no, this is not a revolutionary idea of mine. I got this idea from a few other programmers who offered books in this way: as a website and as an ebook/PDF.

When ebooks became popular, people already foresaw the advantages of websites, and the disadvantages of the old system with fixed files.

That is how ereaders come in all shapes and sizes. Websites _adapt themselves_ to fit your screen as well as possible, so they are much better suited for ebooks than a piece of text with a fixed width.

I learned all these things when I published my first book as an ebook. (That was a young adult novel called [Als Dit Huis Straks Overstroomt](https://tiamopastoor.com/books/als-dit-huis-straks-overstroomt/).) I wrote the book in Word, then opened it in Calibre, and then manually fixed all the errors with some website code. (Every chapter starts with an image, but Word gives images a _fixed size_, so I had to change it so images _fill the whole width_, whatever that width is.)

In short: the whole world is already ready to move to this new way of producing books. I propose that we join in.

## The big disadvantage

When I applied these techniques in practice to release a book professionally, the following was by far the biggest disadvantage.

Okay, so _websites_ translate very easily and precisely into _ebooks_. No problems there. It is rare that I have to do extra work because my ebook does not immediately work 100%.

But what if you also want to release a _physical_ version? Then you usually have to supply a PDF to print.

Turning an ebook into a PDF is again simple ... but then you discover that you are missing some information. Like _page numbers_. An ebook does not have them, because it has no pages, and those numbers are redundant. But a physical book really does need them.

The same goes for _headers/footers_: the bits of text or images that appear above and below _every_ page of a book. For decoration (so a nice drawing, for example) or for structure (a text that indicates which chapter you are currently in).

I have (yet) not found a good method to arrange this through that website structure. The options I found most convenient were:

  * Use Calibre to convert EPUB to PDF. In the settings you have somewhere a bit of "header template" and "footer template" where you can put something in HTML that then appears on every page.
  * Convert your EPUB to WORD and make your final adjustments in there. (Add page numbers, add something in the header/footer, etcetera.) Export that to PDF.

It is not ideal. Ideally you would stay entirely within the website and generate everything neatly with one button.

But it is not very annoying either. Once your book is definitively finished, it will take at most 30 minutes to arrange the complete EPUB and PDF situation.

(As I will explain a little later, there are plenty of _tools_ that convert websites into PDF. So you can try such a tool on your website and hope the result is good. If the website has a clear and logical structure, the result is often decent. But that is the problem: **hoping**. You would prefer it to be consistent, that you have full _control_ over the process. That is why I no longer use those tools, after years of wrestling with them.)

## Important caveats

**Ebooks do not support _everything_ from websites.** They only support a part of the things you can do. On the one hand because it is a different medium with a different goal, so many functions of websites _are not needed/relevant._ On the other hand because ebooks are already quite old and people back then could not predict where the world was heading either, so you are often stuck with junk until people find the strength to make a new version :p

**What if I do not know website code? What if I do not understand websites?** Yeah, then this story becomes a little more difficult. Then I propose that you first learn the basics of HTML and CSS, and set up a small (text) website for yourself. I am not going to teach that in this article, but I do think it is a skill you will benefit from, regardless of your job or hobby, certainly for the future.

But as you saw at the beginning: website code is _easy_. It was made to be readable, made for people who do not have deep knowledge of computers. Otherwise the internet would never have become so big!

**But can you just convert any website into a book?** No. You have to know in advance that you want this, so that you can _design the website with "books in mind"_. I will say more about that at the end of the article.

**Are websites really better in every way?** No. Of course exceptions exist.

{{% remark %}}
There will be many companies that have been laying out everything with InDesign for years and do not want to switch and learn something new. That costs money and time at that moment. They lose a lot of plugins/tools/knowledge that they have built up over all those years.
{{% /remark %}}

You can of course _adjust_ the content for the printed version, or perhaps add extra things to the book (as a reason for people to buy the _physical_ version).

And I still lay out my rulebooks in _Affinity Publisher_, because those booklets are often only 2-4 pages, with more example drawings than text. Then it is much faster to just do it in this way, than to set up an entire website for it.

## How I did it

I have been using a "static site generator" for my websites for a long time, called [Hugo][1].

It works as follows:

  * You work on your website in separate Markdown files.
  * Markdown is a way of typing that allows you to write very quickly and easily, just like in Word for example.
      * You want something in italics? You type it between underscores: "\_this should be in italics\_".
      * You want a subheading? You type a hash: "# This is a subheading"
      * While you are happily typing away, you can already give your text structure very easily.
  * Behind the scenes you tell Hugo how you want the structure of the website, how you want to present this text. Everything can be adjusted.
  * Done? You ask Hugo to _convert_ all this work into a website (by typing the word "hugo" in the _command line_). Even gigantic websites are ready within half a second.

If you are not familiar with this, you will need at least a week to fully understand this system and adjust it to your wishes. Both Hugo and Markdown. But if you plan to do a lot with websites/books, I would call that time well invested.

A system like Hugo always uses a _theme_ to lay things out. The theme determines how everything looks, how the structure is, automates things.

Someone beat me to it and made a theme (for Hugo) that turns your website into an epub! It is this one: [Epub Theme][2].

Once you "generate" your website, it places all files exactly as an ebook wants them. The only thing you have to do is put the output (in the _public_ folder) into a ZIP file, and change the extension to ".epub".

(The theme has a number of German names, is somewhat messily described and was missing functionality that I wanted. I myself made all the names English and cleaned things up. But I do not know if I can publish my version, because it is 99% the work of that other person. I should look into that.)

That is it. I can now make this website. Happily type my stories, images, headings, links, add everything like a website would. And when I am done, I turn it into an epub that is guaranteed to work.

**Important caveat: you need a second theme.** Such websites have a theme _for making the epub_ and another theme _for making a website_. After all, they are different media with completely different needs.

So I installed a standard Hugo theme alongside it. While I am working on a book, I turn that one ON, so I can see what I am doing. Only when I export the book do I turn that _other_ theme ON.

**Want to see this in action?** I used this system (for the first time) for my [Saga of Life books](/en/books/). All the short stories are in the same website. Every book is a bundle of _two stories_. So once these are finished, I tell the code exactly which two stories I want. I switch to my EPUB Theme, build the website, and I am done! After five minutes of extra work I have the PDF too.

## The alternative way

This method is less convenient than the above in almost all ways. But it requires less prior knowledge: you only need to have a website with the content of your book _in some way or another_.

Then you use a small program to convert this into a PDF or EPUB.

You have [wkhtmltopdf][3]. That is a "command line program". You install it, open the command line of your computer, and with one line of code you can request a website and convert it. I have used it successfully, even on fairly complicated websites, but sometimes it also fails completely.

You have [paged.js][4]. A website with which you convert a website with one push of a button.

You have **[Sigil][5].** With this you can manually convert a bunch of HTML files into an epub.

You can simply do **CTRL+P** (as if you want to print) in a modern browser and see if the PDF it produces looks like you want.

You have a whole lot of websites/plugins meant to _extract_ "web novels" or "fan fiction" from a website. Those often work fine. But the list changes constantly---new/better ones keep appearing, and older ones suddenly disappear---so I do not dare link anything. Search on these terms, usually Reddit knows what to do with them.

Finally, you have many online websites that convert it into EPUB. But that is often paid, or they place a watermark, or it is generally _not_ convenient for professional work.

So no, this option is not ideal. But it _is_ possible to convert any website.

## How do I design websites for books?

There is of course a lot of creative freedom here. But in general these are things to pay attention to:

  * Good structure of paragraphs and headings. Every separate page becomes a separate _chapter_ in the book.
  * Images scale to the full width, but never become too _tall/high_, because then they no longer fit on one screen.
  * Pleasant distances between the text and the edges of the screen, as well as pleasant distances between text and headings/images.
  * Paragraphs fill the entire width and are "justified".
  * Do not pull off overly strange antics. People read your book for the content: so make sure it is readable, looks modern and solid, and for that you do not need strange fonts, colors and effects.

Books are generally in _portrait_ mode ( = taller than they are wide). While websites are originally _landscape_ mode, because screens were traditionally wider than tall.

So design your website to look good in that mode. Use fonts and images that scale along automatically, but never become too big or too small. Ensure a good structure of headings and paragraphs, so they can easily be broken up into pages.

In general: if your website reads pleasantly (and _distraction free_) on your small mobile screen, it will probably automatically be converted into a good book.

## Conclusion

So that is the future of print media in my eyes: a derivative of websites.

It requires some knowledge of websites, of computers, of code language. But that knowledge is minimal. And _if_ you have to learn something, that is the simplest and most logical thing to start with.

It is an investment in the future. Because you can _always adjust_ such a website, easily and quickly. You can put it online, years after your book was released as a paperback/ebook version. The world will only go _more_ in this direction.

By now more than 20% of sold books are _ebooks_. Just like streaming did not mean the death of television, physical books will always be sold. But this percentage will rise and rise until it is so high that you had better make your _ebook_ first and derive the physical version from it.

For me it is all new too. I have certainly explained things poorly or not at all. So if you have questions, just ask.

[1]: https://gohugo.io
[2]: https://github.com/weitblick/epub
[3]: https://wkhtmltopdf.org/
[4]: https://pagedjs.org/
[5]: https://sigil-ebook.com/
