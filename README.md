# Operating Systems (PCC-IT503)

Lecture slides, assignments and a small course website for **Operating Systems**, B.Tech Information Technology, Semester 3.

**Site:** <https://insightlegion.github.io/os-sem3/> (GitHub Pages, served from `docs/`)

| What | Where | Count |
|---|---|---|
| Lecture decks (PowerPoint + PDF) | `docs/slides/unit1..6.pptx` / `.pdf` | 6 units, at most 50 slides each (295 in total) |
| Assignments with worked solutions | `docs/assignments/unit1..6.pdf` | 118 questions, easy → hard |
| Course website with a PDF viewer | `docs/index.html` | 1 page app, no server, no tracking |
| Memes | `docs/memes/` | 280, on a hidden page (find it yourself, or read the last section) |

**Credits.** Course instructor, course content and assignments: **Prof. Sayani Manna**.
Slides and design: Trideep Sasmal (InsightLegion).

---

## Contents

1. [How it was made](#how-it-was-made)
2. [Design: the slides](#design-the-slides)
3. [Design: the assignments](#design-the-assignments)
4. [Design: the website](#design-the-website)
5. [Design: the memes](#design-the-memes)
6. [Repository layout and how to rebuild](#repository-layout-and-how-to-rebuild)
7. [The prompts](#the-prompts)
8. [Licences and sources](#licences-and-sources)

---

## How it was made

Everything in this repository was produced in one long session with **Claude Code** (Anthropic's coding agent, model Claude Opus),
steered by the prompts listed at the end of this file. Nothing was drawn by hand in PowerPoint. Every slide, PDF, page and meme comes
from a script, so any of it can be rebuilt or changed by editing text and running the script again.

The work went in six passes:

1. **Research.** Several sub-agents read the university syllabus, the teacher's material in `material/` and the MIT 6.033
   lecture notes (the design reference). They wrote a topic list per unit and listed the errors in the old material. The slides
   use corrected values; for example, the old FCFS disk-scheduling total of 532 cylinders is really 640.
2. **A slide kit.** `slides/oslides.py` is a small layer over `python-pptx`. It has one function per slide type (bullets, split,
   table, code, Gantt chart, diagram, panels, quiz, summary...). One unit = one Python script that calls the kit.
   All numbers on the slides (waiting times, Banker's tables, page-fault counts) are computed in the script and checked with
   `assert`, so a typo cannot reach a slide.
3. **Compaction.** The first decks were long (80–120 slides). The second request set a hard limit of 50 slides, so the kit got
   `panels` and `region`: two or three old slides side by side on one slide, keeping the pictures, in smaller type for a big screen.
4. **Assignments.** The long question sets moved out of the decks into separate PDFs. `assignments/unitN.py` writes Markdown, and
   `assignments/doc.py` renders it to A4 with Chromium (Playwright). The decks keep only a few short "Test yourself" questions.
5. **The website.** A static site in `docs/` for GitHub Pages: a hash router, a PDF viewer built on a self-hosted copy of PDF.js,
   and fonts and scripts served from the same site (nothing is loaded from other servers). It was tested in Chromium at
   phone, tablet and desktop widths after every change.
6. **Memes.** A second renderer, `memes/make.py`, turns short JSON descriptions into images (26 templates). Eight sub-agents wrote
   the memes in parallel: one per unit, one for student life and one for "larp" memes of the author. Each agent rendered its batch,
   looked at every image and fixed overflow or weak jokes. The lead agent checked the worked numbers and fixed renderer bugs
   the agents reported.

Tools: Python 3.12, `python-pptx`, LibreOffice (headless PPTX → PDF), Playwright + Chromium (assignment PDFs, meme renders,
site tests), PDF.js 4.10, Pillow, `rembg` (photo cut-outs), OpenCV (inpainting), fontTools (WOFF2 fonts).

---

## Design: the slides

**Reference:** the MIT 6.033 *Computer System Engineering* lecture slides (MIT OpenCourseWare): white background, black
sans-serif text, one salmon accent, simple boxes and arrows, no templates or gradients.

| Token | Value | Used for |
|---|---|---|
| Accent | `#F06E6E` (MIT salmon) | key terms, "after this unit you can" headings |
| Pale accent | `#FDE4E4` | "In plain words" boxes |
| Second colour | `#3B6EA8` / pale `#DDE8F4` | diagrams only |
| Neutral | `#D9D9D9` | clouds, neutral boxes |
| Type | Arial; Courier New for code | |
| Page | 13.333 × 7.5 in (16:9) | content starts 1.15 in from the top |

Rules the decks follow:

- **Plain words first, then the term.** Many slides open with an "In plain words" box (for example, an OS is a hotel manager that
  shares rooms, staff and hot water fairly) next to the textbook definition. Technical terms are **bold** or in the accent colour, so a student
  who skims sees exactly the words that will be in the exam.
- **Compact for a projector.** Small type (12–20 pt), two or three panels per slide, the graphic always kept. 50 slides maximum.
- **Every number is worked.** Gantt charts, Banker's tables, page-replacement traces and disk-arm paths are drawn from data that
  the script computes, not typed in.
- **Few questions.** Each deck has a handful of short "Test yourself" questions; the answers are in the speaker notes. Full
  question sets are in the assignments.
- **Soft motion.** Slides fade in, and each item on a slide fades in by itself when presented (written straight into the PPTX timing XML).
- **Credit, quietly.** The instructor and author are named in one small line on the cover and on the last slide, nowhere else.
- **Images** come from Wikimedia Commons; each one is credited on its own slide and in the last slide of the deck.

## Design: the assignments

- A4 PDF, Arial 10.5 pt, the same salmon accent as the decks.
- Each question has a level tag (easy / medium / hard) and a worked solution right under it, in a pale box.
- Part A is short concept questions, Part B is numericals and tracing, Part C is long answers, programs and design. The site's "Skip to Part C" button
  jumps straight there.
- Numbers come from the same kind of scripts as the slides (`assignments/unitN.py`), with checks.

## Design: the website

**Reference:** the course site at [teaching.aman.bh/web2026](https://teaching.aman.bh/web2026/day-1-the-small-web):
an academic page with a sidebar, a condensed serif for headings and two strong accents.

| Token | Value |
|---|---|
| Headings | Libre Caslon Condensed |
| Body | Archivo |
| Labels, numbers | Roboto Condensed |
| Code | Fira Code |
| Handwriting (memes) | Architects Daughter |
| Yellow | `#e8c85a` (primary buttons, highlights) |
| Blue | `#4d80e6` (links, download) |
| Ink | `#2b2b2b`, hard 2 px offset shadows on buttons and cards |

How it behaves:

- **One file of HTML, one of CSS, one of JS.** Hash routes: `#/`, `#/unit-1` … `#/unit-6`, `#/syllabus`, `#/assignments`,
  `#/how-to-use`, `#/references`. Without JavaScript, the page still lists direct links to every PDF and PPTX.
- **The viewer comes first.** On a unit page the PDF preview sits above the text. It has Slides / Assignment tabs, zoom (− / % / +,
  and the keys + − 0), full screen (with a full-window fallback for iPhone Safari), a page scrubber with a percentage, and a
  "Skip to summary" or "Skip to Part C" button. Pages are drawn only near the view and freed when far away, so long decks do
  not run phones out of memory. The download icon in the viewer saves the PDF you are reading; **Slides.pptx** is the button
  for the editable deck.
- **Phones.** The menu becomes a bottom sheet with a scrim; the three buttons become a 2 + 1 grid; there is no sideways scrolling
  at 320 px.
- **Privacy and security.** A strict Content-Security-Policy (`script-src 'self'`, no inline scripts, no third-party hosts),
  `referrer: no-referrer`, self-hosted fonts and PDF.js, no analytics, no cookies.
- **The author's photo** appears only in the home-page meme. On other pages it loads only when someone hovers over or taps the
  author's name in the footer.

## Design: the memes

`memes/make.py` is a small HTML → image renderer. Each meme is one JSON object: an id, a title, an alt text, a template name and
the template's fields. Chromium (Playwright) screenshots the HTML at 1080 px, and Pillow saves it as WebP.

- **26 templates:** photo caption (impact / tweet-band / handwriting styles, with labels and hand-drawn arrows), movie poster,
  trading card, wanted poster, newspaper front page, quote card, sticker, keynote slide, approve/reject (two panels), social post,
  group chat, terminal, a Claude-Code-style "Lecturing…" spinner, handwritten notebook page, hand-drawn chart, typography poster,
  nutrition label, receipt, retro error box, tier list, iceberg, galaxy brain, starter pack, certificate scroll, and two
  cut-and-paste styles (a ransom note of magazine letters, and a zine collage with a torn photo and tape).
- **Hand-drawn look** without hand drawing: seeded random jitter on rectangles and arrows, so a re-render looks the same.
- **Photos.** Three stage photos of the author, used as they are (the stage backdrop and lectern stay), plus cut-outs made with
  `rembg` and square face crops. A copy with the slide text inpainted (OpenCV) lets the "keynote slide" template put any topic
  behind him.
- **Tags.** Every meme is tagged with up to three OS topics found in its text (paging, deadlock, CPU scheduling...), its style
  (group chat, movie poster...) and `trideep` when his photo is in it. The hidden page can filter by group, tag or free text.
- **Every meme has its number in the corner** (for example `#u3-04`), so a meme can be picked for a slide by number.
- **Correctness.** The joke has to be right: Belady's anomaly gives 9 → 10 faults, three `fork()` calls print 8 lines,
  FCFS vs SJF waiting is 17 ms vs 3 ms. These were checked by script or by hand.

The memes live on a hidden page that is not in any menu. Ways in: type `sudo` on any page, or click the orange
"Lecturing… (esc to interrupt)" spark in the meme on the home page. The address is `#/core-dump`.

---

## Repository layout and how to rebuild

```
docs/                 the website (GitHub Pages root)
  index.html site.css site.js fonts.css fonts/ vendor/pdfjs/
  slides/unitN.pdf|.pptx     assignments/unitN.pdf
  memes/<group>/<id>.webp    memes/index.json      img/
slides/               slide kit (oslides.py), one script per unit, downloaded images in assets/
assignments/          one script per unit (writes .md), doc.py renders the PDF
memes/                make.py (renderer), meme.css, sheet.py (contact sheets), specs/*.json, assets/ (photos, fonts)
material/             the teacher's original material (reference only)
syllabus.md           the syllabus with links to every file
```

Python 3.12 with `python-pptx`, `playwright` (+ `playwright install chromium`), `markdown`, `Pillow`; LibreOffice for PPTX → PDF.

```bash
python slides/unit3.py           # writes docs/slides/unit3.pptx and .pdf
python assignments/unit3.py      # writes assignments/unit3.md and docs/assignments/unit3.pdf
python memes/make.py u3-         # renders memes whose id starts with u3- and rewrites docs/memes/index.json
python memes/sheet.py u3- out.png  # contact sheet for a quick look
cd docs && python -m http.server # then open http://localhost:8000
```

---

## The prompts

These are the instructions the author gave the agent, in order and as typed (screenshots that were attached are left out).
They are the whole brief: every design decision above traces back to one of them.

**1. Start**
> make subagents and assign them for research of @syllabus.md and the course materials maybe for reference are in the repo, and
> refer to my git section and personal rules from @personal.md
> its for BTech 3rd sem IT not other not used in context stuff. also make the @syllabus.md .
> your final output should be every ppt on every units, academic design but should contain pics and relevent images,
> you have every right to browse web, scrape using playwright, anything you want to install using skills/browsers/mcps/ doc viewer/ editor/anything thats makes you work easily
> design
> outputs should be unit1.pptx or pdf to unit6.pptx or pdf anything you find easy to view and edit ppt or pdf, its upto you to decide, take all decions yourself, unless absolutely required, work autonomously for hours using sleep timers so you dont die, finish the work, dont ask if small decions.
> inpiration for design of ppt.pdf: @mit-ocw-virtual-mem.pdf or similar like stanford or mic ocw lecture material design
> more here: https://ocw.mit.edu/courses/6-033-computer-system-engineering-spring-2018/pages/resource-index/ for inspiration
> some context on units: *(the unit-wise university syllabus was pasted here; it is in [syllabus.md](syllabus.md))*

**2.**
> You are allowed to do anything with my git account, you take these small decisions. Just do it.

**3. Bigger decks**
> You can do anything, including git, take these decisions for yourself, just do it, make the slides better, include everything in the ppts, make those bigger, big ppts/PDFs anything you wish /design:design-system /ponytail:ponytail-audit /pptx /tweenkit:animated-native-pptx . Spawn any number of subagents for different tasks. Also take small decisions like these git yourself. I merged for now. Keep academic design, add more information into those slides. But keep in laymans terms with special keywords/technical terms highlighted for undergraduate students to understand. Find what you missed. Add them, keep examples and small assignments/questions to test their knowledge in increasing difficulty. Also give credits to me Trideep Sasmal(InsightLegion) and professor Sayani Manna. Don't highlight me as major, be nonchalantly credit about me at end or the 1st slide

**4. 50 slides, separate assignments**
> Target is 50 slides max per unit, don't put too much assignments and all. Make the font much small, it will be presented in big screen, so make them compact, fit 2-3 pages in one (without removing the graphics) if possible. also make another files for assignments only with detailed solutions instead of cramming in one. Just keep small test yourself type introspective questions in main decks and PDFs, very few questions

**5. The website**
> continue with what you were doing.
> finalise and cleanup, fix git, commit in main, delete branches that arent required, instead of readme.md add a html front site with pdf loader (you can get from github, reserch anything, install any tool, any api, any thing, any html plugin/api)/option to download ppt i will host using github pages, so keep a simple folder names/cleanup and give me specific instrucvtions for privacy and security. make the webpage academic like example:
> https://teaching.aman.bh/web2026/day-1-the-small-web
> https://teaching.aman.bh/web2026/readings
> https://teaching.aman.bh/web2026/day-5-the-make-day
> use the same font and colour scheme as them for webpage (screenshot attached)

**6. Mobile, viewer, memes**
> Add my profile pic at end of site as meme or something, also fix the site, bad design recheck the websites, looks absolute trash for mobile, design accordingly, buttons look ugly, fix the menu also add the pdf preview above the yapping and add scrollbar with progress % and skip to summary button at end. Include memes and all. /design-skills:design-elevation /design:design-system use animations maybe

**7. Photo only on the home page; zoom**
> Absolutely remove my face from every other page than the homepage 1 page only, or over hovering my name Trideep Sasmal, revealing the meme only when mouse is over my name showing my portfolio link too beside the meme. Personal website to add with the mene https://trideep.vercel.app/ AND CHANGE THE MEME, just crop my image to mic and stand showing a physical handrawn style stack with claude logo type thinking below goes my personal website link, handrawn style maybe. Do not directly show my image on every page. Also add Zoom in zoom out button on pdf previews +/-. Find bugs, fix errors /design-skills:design-critique /adobe-for-creativity:adobe-product-photo-cutout /adobe-for-creativity:adobe-standardize-headshots use available MCPs/skills /adobe-for-creativity:adobe-batch-edit-photos

**8. The hall of memes**
> Make a memes folder and in webpage too, hall of memes or something random hidden page for surprise. Experiment with different memes and typography, cuttings, be witty, larping memes, sneaky, cheezy maybe, try out all types of memes you can, screenshot attached for handwritten clear font reference. Also claude logo in meme doesn't look like claude.. change font. Be layman maybe but with technical terms. Larp me up.

**9.** *(while it was working)*
> I will select some memes between them to replace the current ones, keep creating 100s of memes till morning or find them from reddit or somewhere, forums maybe, opinions of others, im going to sleep, work till you make many memes per unit and many many memes of mine

**10.** *(while it was working)*
> Why are you clearing the background and AWS thing, it looks cool and looks like larp, must look good and aesthetic

**11.**
> Continue and tell me the hidden location in webpage

**12. Tags, downloads, credits, this README**
> Add the best tags in memes, tag the mmees. After finishing the memes fix the pdf/ppts confusion when clicking the download icon inside it should download the pdf version which it's previewing, also change slides to slides.pdf, also remove assignments from my credit, i only made slides, designs. Others professor, also add readme.md include design parts more and how was this made, reverse engineer basically with summary and design, along with my prompts

---

## Licences and sources

- **Fonts:** Libre Caslon Condensed, Archivo, Roboto Condensed, Fira Code and Architects Daughter on the site (`docs/fonts/OFL.txt`),
  plus Anton inside the meme images only; all under the SIL Open Font License.
- **PDF.js:** Apache License 2.0 (`docs/vendor/pdfjs/LICENSE`).
- **Pictures in the slides and the unit-page memes:** Wikimedia Commons, public domain or Creative Commons; each is credited on
  its slide and on the site's References page. Captioned versions are shared under the same licence.
- **Design references:** MIT OpenCourseWare 6.033 (slides) and teaching.aman.bh (site). Nothing from either is copied; only the look was followed.
- **Meme jokes** are original. Common meme formats (tier list, iceberg, starter pack, galaxy brain...) are redrawn from scratch,
  and no one else's images are used.
- **Course content and assignments:** Prof. Sayani Manna. **Slides and design:** Trideep Sasmal (InsightLegion).
