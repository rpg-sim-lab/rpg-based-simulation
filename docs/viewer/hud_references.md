---
status: active
layer: architecture
authority: P2
audience: developer
date: 2027-01-02
tags: [hud, design-system]
---

# HUD reading list

Good references for the viewer's HUD, kept for reading and for later design work. New finds are added here. "Read": we read the page (or its main part). "Seen": only a search summary, the page was not opened or refused our reader, so check before relying on it.

## Start with these four
| What | Why it is worth your time | Length | State |
|---|---|---|---|
| [Into the Breach on UI](https://gamedeveloper.com/design/-i-into-the-breach-i-dev-on-ui-design-sacrifice-cool-ideas-for-the-sake-of-clarity-every-time-) | Ideas that could not be shown clearly were cut; a tiny moving picture explained a weapon better than text | 2 min | Read |
| [Design axioms for game UIs, part 1: data](https://www.gamedeveloper.com/design/design-axioms-for-game-ui-s-part-i-data) | Find the most important data and let it stand out; if everything is important, nothing is; design with real data early | 8 min | Read |
| [Beastieball: a clear visual language](https://gamedeveloper.com/art/deep-dive-developing-a-clear-and-consistent-visual-language-in-the-ui-of-beastieball) | One small set of colours and shapes used everywhere; what you show and do not show is the player's world | 9 min | Read |
| [Victoria 3 diary 74](https://www.paradoxinteractive.com/games/victoria-3/news/dev-diary-74-ux-improvements) | How a big simulation cut its messages by about half: filters, and per message whether it pauses | 10 min | Read |

## Few words, much shown
- [Tufte on sparklines](https://www.edwardtufte.com/notebook/sparkline-theory-and-practice-edward-tufte/): word-sized lines that show a whole history where a number would stand; drop frames and decoration, not data. Long; the first part is enough. Read (first part).
- [NN/g: icon usability](https://www.nngroup.com/articles/icon-usability/): few pictures are understood by everyone; keep a label visible. Seen.
- [UserTesting: icons](https://www.usertesting.com/blog/user-friendly-ui-icons/): in their test people guessed an icon's use right 88 percent of the time with a label, 60 percent without. Apps, not games. Seen.
- [Overwatch kill feed](https://dotesports.com/overwatch/news/overwatch-kill-feed-14576): a row read at a glance, big moments stand out. Seen.
- [Kill feed in general](https://giantbomb.com/wiki/Concepts/Kill_Feed): killer, picture of the means, victim. Seen.
- [Against the Storm interface update](https://eremitegames.com/interface-update/): ornate panels replaced by calm dark ones with exact values. Part of long patch notes. Read.

## How much, and how to get deeper
- [NN/g: progressive disclosure](https://www.nngroup.com/articles/progressive-disclosure/): a few things first, more on request; more than two levels usually fails. Read.
- [Shneiderman, The Eyes Have It](https://www.cs.umd.edu/users/ben/papers/Shneiderman1997next.pdf): overview first, zoom and filter, then details on demand. Seen.
- [Victoria 3 diary 29](https://admin-forum.paradoxplaza.com/forum/developer-diary/victoria-3-dev-diary-29-user-experience.1506484): hints inside hints instead of one huge text. Seen (page was down).
- [Spectator interfaces, Chalmers thesis](https://publications.lib.chalmers.se/records/fulltext/224247/224247.pdf): chapter 8.2, pages 88-92: show little always, tell in time, keep the tension, state clear at a glance. Read (that chapter).

## Navigation map and priority
- [Object-oriented UX](https://alistapart.com/article/object-oriented-ux/): list the things, nest them in each other, and those links are the navigation; then force everything into one ranking. Read.
- [Actions on objects](https://alistapart.com/article/ooux-a-foundation-for-interaction-design/): for each thing, what can one do with it, why, and how important. Read.
- [Priority guides](https://alistapart.com/article/priority-guides-a-content-first-alternative-to-wireframes/): rank real content by the user's goal before any layout. Read.
- [NN/g: tree testing](https://www.nngroup.com/articles/tree-testing/): test whether people find the way, with tasks that do not name the button. Read.

## Building it so that it can change (Godot manual)
- [Scene organization](https://docs.godotengine.org/en/stable/tutorials/best_practices/scene_organization.html): parts without dependencies, siblings do not know each other. Read.
- [Resources](https://docs.godotengine.org/en/stable/tutorials/scripting/resources.html): keep data apart from the nodes that show it. Read.
- [Theme](https://docs.godotengine.org/en/stable/tutorials/ui/gui_skinning.html): the whole look in one place. Read.
- [Containers](https://docs.godotengine.org/en/stable/tutorials/ui/gui_containers.html): nested boxes instead of fixed positions. Read.

## Watching a world
- [WorldBox changelog](https://superworldbox.com/changelog): back through what you looked at, favourites, world history. Read (top part).
- [Dota 2 watching guide](https://teamsmurf.com/how-to-spectate-ti-games-dota-2-client/): time bar with "live" and "where I am", one click back. Third-party blog. Read.
- [Dwarf Fortress announcements](https://dwarffortresswiki.org/index.php/v0.31:Announcement): per kind of event: list, alert, pause, jump. Old version. Seen.

## Readable for everyone
- [Xbox guideline 101, text](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/101): on a PC at least 18 px high at 1080p, up to 200 percent. Read.
- [Xbox guideline 103, not by colour alone](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/103): always a shape, picture or word too. Read.

## Pictures to browse
- [Game UI Database](https://www.gameuidatabase.com/): tens of thousands of screenshots, filter by kind of screen and HUD part. Seen (refuses our reader, opens in a browser).

Older study of map icons in 15 games: `docs/assets/icon_research/`.
