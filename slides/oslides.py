"""Tiny slide kit for the PCC-IT503 decks: MIT 6.033 look (white, big sans titles, one salmon accent).

Text markup inside any string: **bold**, !!accent bold!!, `mono`.
Coordinates for diagrams are inches on a 13.333 x 7.5 slide.
"""
import json, math, re, subprocess, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.oxml.ns import qn

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
OUT = ROOT.parent / "docs" / "slides"

BLACK = RGBColor(0, 0, 0)
ACCENT = RGBColor(0xF0, 0x6E, 0x6E)      # MIT salmon
GREY = RGBColor(0x88, 0x88, 0x88)
LIGHT = RGBColor(0xD9, 0xD9, 0xD9)        # cloud / neutral fill
PALE = RGBColor(0xFD, 0xE4, 0xE4)         # pale accent fill
BLUE = RGBColor(0x3B, 0x6E, 0xA8)         # second colour, diagrams only
PALEBLUE = RGBColor(0xDD, 0xE8, 0xF4)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK2 = RGBColor(0x33, 0x33, 0x33)          # sub-bullets
CODEBG = RGBColor(0xF6, 0xF6, 0xF6)
SHADES = [PALE, PALEBLUE, LIGHT, RGBColor(0xFF, 0xF1, 0xC9), RGBColor(0xE2, 0xF0, 0xD9), RGBColor(0xEA, 0xDD, 0xF3)]
CREDIT = "Course instructor: Prof. Sayani Manna  |  Slides: Trideep Sasmal (InsightLegion)"
FILLS = {"none": None, "white": WHITE, "light": LIGHT, "pale": PALE, "accent": ACCENT,
         "blue": BLUE, "paleblue": PALEBLUE, "black": BLACK, "grey": GREY}
SANS, MONO = "Arial", "Courier New"
W, H = 13.333, 7.5
TOP = 1.15  # content starts under the compact title
_TOKEN = re.compile(r"(\*\*.+?\*\*|!!.+?!!|`.+?`)")


def _color(c):
    return FILLS.get(c, c) if isinstance(c, str) else c


def runs(par, text, size, color=BLACK, bold=False, font=SANS):
    """Fill a paragraph with marked-up text."""
    for part in _TOKEN.split(text):
        if not part:
            continue
        r = par.add_run()
        f = r.font
        f.size, f.name, f.bold, f.color.rgb = Pt(size), font, bold, color
        if part.startswith("**"):
            r.text, f.bold = part[2:-2], True
        elif part.startswith("!!"):
            r.text, f.bold, f.color.rgb = part[2:-2], True, ACCENT
        elif part.startswith("`"):
            r.text, f.name = part[1:-1], MONO
        else:
            r.text = part


def plain(text):
    return _TOKEN.sub(lambda m: m.group(0).strip("*!`"), text)


def fit(lines, width_in, height_in, base, floor=12):
    """Largest size <= base so the wrapped lines fit the box (rough Arial metrics)."""
    size = base
    while size > floor:
        rows = sum(max(1, math.ceil(len(plain(t)) * size * 0.52 / 72 / width_in)) for t in lines)
        if rows * size * 1.45 / 72 <= height_in:
            break
        size -= 1
    else:
        rows = sum(max(1, math.ceil(len(plain(t)) * size * 0.52 / 72 / width_in)) for t in lines)
        if rows * size * 1.45 / 72 > height_in * 1.1:
            print(f"WARNING overflow at {size}pt: {plain(lines[0])[:50]!r}", file=sys.stderr)
    return size


class Deck:
    def __init__(self, unit, title, footer=None):
        self.unit, self.title = unit, title
        self.footer = footer or f"PCC-IT503 Operating Systems | Unit {unit} | B.Tech IT, Sem 3"
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(W), Inches(H)
        self.layout = self.prs.slide_layouts[6]
        self.credits = []

    # ---------- low level ----------
    def new(self, notes=None):
        s = self.prs.slides.add_slide(self.layout)
        n = len(self.prs.slides)
        if n > 1:
            self.text(s, str(n), W / 2 - 0.5, H - 0.45, 1, 0.3, size=10, align="c")
            self.text(s, self.footer, W - 7.2, H - 0.42, 7, 0.3, size=11, color=GREY, align="r")
        if notes:
            s.notes_slide.notes_text_frame.text = notes
        return s

    def text(self, s, text, x, y, w, h, size=24, color=BLACK, bold=False, align="l",
             anchor="t", font=SANS, spacing=1.0):
        tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(0.05)
        tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
        for i, line in enumerate(text.split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
            p.line_spacing = spacing
            runs(p, line, size, color, bold, font)
        return tb

    def heading(self, s, title, size=32):
        size = fit([title], 12.3, 0.8, size, floor=22)
        self.text(s, title, 0.5, 0.2, W - 1, 0.85, size=size, align="c", anchor="m")

    def box(self, s, x, y, w, h, text="", fill="white", line="black", size=20, color=None,
            shape="rect", bold=False, font=SANS, lw=1.5, align="c"):
        kind = {"rect": MSO_SHAPE.RECTANGLE, "round": MSO_SHAPE.ROUNDED_RECTANGLE,
                "oval": MSO_SHAPE.OVAL, "cloud": MSO_SHAPE.CLOUD, "can": MSO_SHAPE.CAN,
                "diamond": MSO_SHAPE.DIAMOND, "arrow": MSO_SHAPE.RIGHT_ARROW,
                "chevron": MSO_SHAPE.CHEVRON}[shape]
        sh = s.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
        if shape == "round":
            sh.adjustments[0] = 0.12
        fc = _color(fill)
        if fc is None:
            sh.fill.background()
        else:
            sh.fill.solid(); sh.fill.fore_color.rgb = fc
        if line in (None, "none"):
            sh.line.fill.background()
        else:
            sh.line.color.rgb = _color(line); sh.line.width = Pt(lw)
        sh.shadow.inherit = False
        st = sh._element.find(qn("p:style"))  # theme style adds a soft shadow in some viewers
        if st is not None:
            sh._element.remove(st)
        tf = sh.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(0.05)
        tf.margin_top = tf.margin_bottom = Inches(0.02)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        if color is None:
            color = WHITE if fc in (BLACK, ACCENT, BLUE, GREY) else BLACK
        for i, line_ in enumerate(text.split("\n") if text else []):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
            runs(p, line_, size, color, bold, font)
        return sh

    def arrow(self, s, x1, y1, x2, y2, label="", color="black", width=3, size=16, both=False,
              dash=False, label_dx=0, label_dy=-0.4):
        c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
        c.line.color.rgb = _color(color); c.line.width = Pt(width)
        ln = c.line._get_or_add_ln()
        if dash:
            ln.append(ln.makeelement(qn("a:prstDash"), {"val": "dash"}))
        if both:
            ln.append(ln.makeelement(qn("a:headEnd"), {"type": "triangle"}))
        ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle"}))
        if label:
            mx, my = (x1 + x2) / 2 + label_dx, (y1 + y2) / 2 + label_dy
            self.text(s, label, mx - 1.5, my - 0.05, 3, 0.4, size=size, align="c", color=_color(color))
        return c

    def line(self, s, x1, y1, x2, y2, color="black", width=1.5, dash=False):
        c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
        c.line.color.rgb = _color(color); c.line.width = Pt(width)
        if dash:
            ln = c.line._get_or_add_ln()
            ln.append(ln.makeelement(qn("a:prstDash"), {"val": "dash"}))
        return c

    def picture(self, s, path, x, y, w=None, h=None):
        """Place an image inside the (x, y, w, h) box, keeping aspect ratio, centred."""
        from PIL import Image
        im = Image.open(path)
        iw, ih = im.size
        if max(iw, ih) > 1400 and Path(path).suffix.lower() in (".jpg", ".jpeg", ".png"):
            # shortcut: fixed 1400 px cap keeps decks small; raise it if photos look soft on a 4K screen
            small = ASSETS / ".small" / Path(path).name
            if not small.exists():
                small.parent.mkdir(exist_ok=True)
                k = 1400 / max(iw, ih)
                im.convert("RGB" if small.suffix.lower() in (".jpg", ".jpeg") else "RGBA").resize(
                    (int(iw * k), int(ih * k)), Image.LANCZOS).save(small, quality=85, optimize=True)
            path = small
        if w and h:
            scale = min(w / iw, h / ih)
            pw, ph = iw * scale, ih * scale
            x, y = x + (w - pw) / 2, y + (h - ph) / 2
            return s.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(pw), Inches(ph))
        return s.shapes.add_picture(str(path), Inches(x), Inches(y),
                                    Inches(w) if w else None, Inches(h) if h else None)

    def bullet_block(self, s, items, x, y, w, h, size=18, numbered=False, gap=6):
        """items: str or (str, [sub-items]). Returns the text box."""
        flat = []
        for it in items:
            main, subs = (it, []) if isinstance(it, str) else it
            flat.append(main); flat.extend(subs)
        size = fit(flat, w - 0.6, h, size)
        tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame; tf.word_wrap = True
        first, k = True, 0
        for it in items:
            main, subs = (it, []) if isinstance(it, str) else it
            k += 1
            for lvl, t in [(0, main)] + [(1, u) for u in subs]:
                p = tf.paragraphs[0] if first else tf.add_paragraph()
                first = False
                p.space_before = Pt(gap if lvl == 0 else 2)
                pre = (f"{k}.  " if numbered else "•  ") if lvl == 0 else "–  "
                ind = 0 if lvl == 0 else 0.45
                pPr = p._p.get_or_add_pPr()
                pPr.set("marL", str(Emu(Inches(ind + 0.45)))); pPr.set("indent", str(-Emu(Inches(0.45))))
                runs(p, pre + t, size if lvl == 0 else size - 4, BLACK if lvl == 0 else INK2)
        return tb

    def table_at(self, s, rows, x, y, w, h=None, size=15, header=True, hl=(), col_w=None, mono=False,
                 align="c"):
        """rows: list of lists of str. hl: set of (r, c) cells to fill with the accent;
        (r, None) highlights a whole row."""
        nr, nc = len(rows), len(rows[0])
        rh = h / nr if h else 0.5
        gt = s.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(rh * nr))
        t = gt.table
        tblPr = t._tbl.tblPr
        style = tblPr.find(qn("a:tableStyleId"))
        if style is None:
            style = tblPr.makeelement(qn("a:tableStyleId"), {}); tblPr.append(style)
        style.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"  # "No Style, Table Grid"
        if col_w:
            for i, cw in enumerate(col_w):
                t.columns[i].width = Inches(cw)
        for r, row in enumerate(rows):
            t.rows[r].height = Inches(rh)
            for c, val in enumerate(row):
                cell = t.cell(r, c)
                cell.margin_left = cell.margin_right = Inches(0.06)
                cell.margin_top = cell.margin_bottom = Inches(0.02)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                tf = cell.text_frame; tf.word_wrap = True
                p = tf.paragraphs[0]
                p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER}[align if not (c == 0 and align == "l") else "l"]
                is_h = header and r == 0
                hit = (r, c) in hl or (r, None) in hl
                runs(p, str(val), size, WHITE if is_h else BLACK, bold=is_h,
                     font=MONO if mono and not is_h else SANS)
                cell.fill.solid()
                cell.fill.fore_color.rgb = BLACK if is_h else (PALE if hit else WHITE)
        return gt

    # ---------- slide types ----------
    def cover(self, topics, notes=None):
        s = self.new(notes)
        self.text(s, "Operating Systems", 0.5, 1.2, W - 1, 1.3, size=66, bold=True, align="c", anchor="b")
        self.text(s, f"Unit {self.unit}: {self.title}", 0.5, 2.55, W - 1, 1.0, size=36, align="c")
        self.bullet_block(s, topics, 3.6, 3.75, 7.2, 2.6, size=24, gap=4)
        self.text(s, "PCC-IT503 | B.Tech Information Technology | Semester 3", 0.5, H - 0.95, W - 0.8, 0.35,
                  size=13, color=GREY, align="r")
        self.text(s, CREDIT, 0.5, H - 0.6, W - 0.8, 0.35, size=11, color=GREY, align="r")
        return s

    def statement(self, text, sub=None, notes=None):
        """Big centred question or claim (the MIT 'how does a program use memory?' slide)."""
        s = self.new(notes)
        self.text(s, text, 1, 2.2, W - 2, 2.2, size=fit([text], 10.5, 2, 36), bold=True, align="c", anchor="m")
        if sub:
            self.text(s, sub, 1.5, 4.5, W - 3, 1.6, size=20, align="c", color=GREY)
        return s

    def bullets(self, title, items, numbered=False, size=20, notes=None, takeaway=None):
        s = self.new(notes)
        self.heading(s, title)
        h = 5.0 if takeaway else 5.6
        self.bullet_block(s, items, 0.9, TOP, W - 1.8, h, size=size, numbered=numbered)
        if takeaway:
            self.text(s, takeaway, 0.7, 6.3, W - 1.4, 0.6, size=18, align="c", anchor="m")
        return s

    def image(self, title, path, caption=None, credit=None, notes=None):
        s = self.new(notes)
        self.heading(s, title)
        top, bottom = TOP, (6.3 if caption else 6.85)
        self.picture(s, path, 0.8, top, W - 1.6, bottom - top)
        if caption:
            self.text(s, caption, 1, 6.35, W - 2, 0.5, size=16, align="c")
        self._credit(s, credit)
        return s

    def split(self, title, items, path=None, caption=None, credit=None, right=None, size=18, notes=None,
              ratio=0.52):
        """Bullets on the left; an image (path) or a draw callback right(deck, slide, x, y, w, h) on the right."""
        s = self.new(notes)
        self.heading(s, title)
        lw = (W - 1.4) * ratio
        self.bullet_block(s, items, 0.7, TOP, lw, 5.6, size=size)
        rx, rw = 0.7 + lw + 0.3, W - 0.7 - (0.7 + lw + 0.3)
        if path:
            self.picture(s, path, rx, TOP, rw, 4.95 if caption else 5.6)
            if caption:
                self.text(s, caption, rx, 6.2, rw, 0.5, size=13, align="c", color=GREY)
        if right:
            right(self, s, rx, TOP, rw, 5.6)
        self._credit(s, credit)
        return s

    def table(self, title, rows, hl=(), size=15, col_w=None, note=None, notes=None, mono=False, align="c"):
        s = self.new(notes)
        self.heading(s, title)
        h = min(0.4 * len(rows), 4.9 if note else 5.6)
        w = sum(col_w) if col_w else W - 1.6
        self.table_at(s, rows, (W - w) / 2, TOP, w, h, size=size, hl=hl, col_w=col_w, mono=mono, align=align)
        if note:
            self.text(s, note, 0.8, TOP + 0.1 + h, W - 1.6, 6.85 - (TOP + 0.1 + h), size=17, align="c", anchor="m")
        return s

    def code(self, title, code, side=None, size=15, notes=None, side_size=17):
        """Monospace block (left) and optional bullet notes (right)."""
        s = self.new(notes)
        self.heading(s, title)
        cw = 7.6 if side else W - 1.6
        lines = code.strip("\n").split("\n")
        longest = max(len(l) for l in lines)
        size = min(size, int(5.6 * 72 / 1.25 / max(len(lines), 1)), int((cw - 0.4) * 72 / 0.62 / max(longest, 1)))
        bh = min(5.6, len(lines) * size * 1.22 / 72 + 0.45)
        b = self.box(s, 0.7, TOP, cw, bh, fill=CODEBG, line="light", lw=1)
        b.text_frame.vertical_anchor = MSO_ANCHOR.TOP
        tf = b.text_frame
        tf.margin_left = Inches(0.25); tf.margin_top = Inches(0.15)
        for i, ln in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.LEFT
            r = p.add_run(); r.text = ln or " "
            r.font.name, r.font.size, r.font.color.rgb = MONO, Pt(size), BLACK
            if "!!" in ln:  # highlight a line: put !! anywhere in it
                r.text = ln.replace("!!", ""); r.font.color.rgb = ACCENT; r.font.bold = True
        if side:
            self.bullet_block(s, side, 0.7 + cw + 0.3, TOP, W - cw - 1.7, 5.6, size=side_size, gap=6)
        return s

    def diagram(self, title, draw, caption=None, notes=None, credit=None):
        """draw(deck, slide) places shapes with deck.box / deck.arrow / deck.text."""
        s = self.new(notes)
        if title:
            self.heading(s, title)
        draw(self, s)
        if caption:
            self.text(s, caption, 0.8, 6.3, W - 1.6, 0.6, size=17, align="c", anchor="m")
        self._credit(s, credit)
        return s

    def gantt(self, title, slots, caption=None, unit=None, notes=None, y=2.6, colors=None, label="Gantt chart"):
        """slots: list of (name, start, end); name None or '' = idle."""
        def draw(d, s):
            end = max(e for _, _, e in slots)
            x0, wid = 0.9, W - 1.8
            u = unit or wid / end
            palette = colors or {}
            names = [n for n, _, _ in slots if n]
            order = list(dict.fromkeys(names))
            shades = SHADES
            d.text(s, label, x0, y - 0.6, 4, 0.4, size=16, color=GREY)
            ticks = sorted({t for _, a, b in slots for t in (a, b)})
            for n, a, b in slots:
                fill = palette.get(n) or (shades[order.index(n) % len(shades)] if n else WHITE)
                d.box(s, x0 + a * u, y, (b - a) * u, 0.9, n or "idle", fill=fill, size=18 if (b - a) * u > 0.5 else 12,
                      color=GREY if not n else None)
            for t in ticks:
                d.text(s, str(t), x0 + t * u - 0.4, y + 0.95, 0.8, 0.35, size=14, align="c")
        return self.diagram(title, draw, caption=caption, notes=notes)

    def two_col(self, title, left_head, left, right_head, right, size=17, notes=None, takeaway=None):
        s = self.new(notes)
        self.heading(s, title)
        cw = (W - 1.8) / 2
        h = 4.6 if takeaway else 5.15
        for i, (head, items) in enumerate([(left_head, left), (right_head, right)]):
            x = 0.7 + i * (cw + 0.4)
            self.text(s, head, x, TOP, cw, 0.45, size=20, bold=True, align="c", color=ACCENT if i else BLACK)
            self.line(s, x + 0.3, TOP + 0.5, x + cw - 0.3, TOP + 0.5, color="light", width=1.5)
            self.bullet_block(s, items, x, TOP + 0.55, cw, h, size=size, gap=4)
        if takeaway:
            self.text(s, takeaway, 0.7, 6.35, W - 1.4, 0.55, size=17, align="c", anchor="m")
        return s

    def summary(self, items, notes=None):
        return self.bullets("Summary", items, numbered=True, size=19, notes=notes)

    def _credit(self, s, credit):
        if credit:
            self.text(s, credit, 0.3, H - 0.42, 5.6, 0.32, size=10, color=GREY)

    def references(self, extra=()):
        refs = ["Silberschatz, Galvin, Gagne: Operating System Concepts Essentials, 9th ed., Wiley",
                "Stallings: Operating Systems: Internals and Design Principles, 5th ed., PHI",
                "Tanenbaum, Bos: Modern Operating Systems, 4th ed., Pearson"] + list(extra)
        if self.credits:
            refs.append("Images: " + "; ".join(dict.fromkeys(self.credits)))
        s = self.new()
        self.heading(s, "References and image credits")
        self.bullet_block(s, refs, 0.9, TOP, W - 1.8, 5.2, size=14, gap=4)
        self.text(s, CREDIT, 0.9, 6.55, W - 1.8, 0.35, size=12, color=GREY)
        return s

    # ---------- compact layouts ----------
    from contextlib import contextmanager

    @contextmanager
    def region(self, s, x, y, w, h, src=None):
        """Draw with full-slide coordinates, then scale everything drawn into the box (x, y, w, h).
        src (x, y, w, h) is the part of the full slide to fit; default: the bounding box of what was drawn.
        Lets 2-3 old diagram slides share one slide."""
        n0 = len(s.shapes)
        yield
        new = list(s.shapes)[n0:]
        if not new:
            return
        if src is None:
            E = 914400
            x0 = min(sh.left for sh in new) / E; y0 = min(sh.top for sh in new) / E
            x1 = max(sh.left + sh.width for sh in new) / E; y1 = max(sh.top + sh.height for sh in new) / E
            src = (x0, y0, max(x1 - x0, 0.1), max(y1 - y0, 0.1))
        k = min(w / src[2], h / src[3], 1.0)
        ox, oy = x + (w - src[2] * k) / 2, y + (h - src[3] * k) / 2
        for sh in new:
            sh.left = int(Inches(ox) + (sh.left - Inches(src[0])) * k)
            sh.top = int(Inches(oy) + (sh.top - Inches(src[1])) * k)
            sh.width, sh.height = int(sh.width * k), int(sh.height * k)
            frames = [sh.text_frame] if sh.has_text_frame else []
            if sh.has_table:
                t = sh.table
                for c in t.columns:
                    c.width = int(c.width * k)
                for r in t.rows:
                    r.height = int(r.height * k)
                    frames += [cell.text_frame for cell in r.cells]
            for tf in frames:
                for p in tf.paragraphs:
                    for r in p.runs:
                        if r.font.size:
                            r.font.size = Pt(max(9, round(r.font.size.pt * k)))
            ln = sh._element.find(".//" + qn("a:ln"))
            if ln is not None and ln.get("w"):
                ln.set("w", str(max(6350, int(int(ln.get("w")) * k))))

    def panels(self, title, cols, notes=None, size=15, vh=None):
        """2-3 side-by-side panels, each a dict: head, items (bullets), and one visual:
        draw(d, s) in full-slide coordinates (scaled in; 'src' as in region), or path (image).
        Optional: caption, credit. vh = visual height (default 3.0 with items, else 5.3)."""
        s = self.new(notes)
        self.heading(s, title)
        n = len(cols)
        gap = 0.35
        cw = (W - 1.0 - gap * (n - 1)) / n
        creds = []
        for i, c in enumerate(cols):
            x, y = 0.5 + i * (cw + gap), TOP
            if c.get("head"):
                self.text(s, c["head"], x, y, cw, 0.42, size=17, bold=True, align="c")
                y += 0.48
            h_vis = c.get("vh", vh or (3.0 if c.get("items") else 5.3))
            if c.get("draw"):
                with self.region(s, x, y, cw, h_vis, src=c.get("src")):
                    c["draw"](self, s)
                y += h_vis + 0.08
            elif c.get("path"):
                self.picture(s, c["path"], x, y, cw, h_vis)
                y += h_vis + 0.08
            if c.get("caption"):
                self.text(s, c["caption"], x, y, cw, 0.35, size=12, color=GREY, align="c")
                y += 0.38
            if c.get("items"):
                self.bullet_block(s, c["items"], x, y, cw, 6.85 - y, size=size, gap=3)
            if c.get("credit"):
                creds.append(c["credit"].replace("Image: ", ""))
        if creds:
            self._credit(s, "Images: " + "; ".join(creds))
        return s

    # ---------- learning aids ----------
    def explain(self, title, plain_words, terms, path=None, credit=None, notes=None):
        """Left: an everyday analogy ('In plain words'). Right: key terms as '!!term!!: meaning' lines,
        or an image when path is given (terms then go under the analogy)."""
        s = self.new(notes)
        self.heading(s, title)
        lw = 6.0
        room = 2.6 if path else 5.4
        sz = fit([plain_words], lw - 0.7, room - 0.9, 18)
        rows = sum(max(1, math.ceil(len(plain(t)) * sz * 0.52 / 72 / (lw - 0.7))) for t in plain_words.split("\n"))
        bh = min(room, 0.9 + rows * sz * 1.5 / 72)
        b = self.box(s, 0.7, TOP, lw, bh, fill="pale", line="none", shape="round")
        b.text_frame.vertical_anchor = MSO_ANCHOR.TOP
        tf = b.text_frame; tf.margin_left = tf.margin_right = Inches(0.3); tf.margin_top = Inches(0.2)
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
        runs(p, "In plain words", 15, ACCENT, bold=True)
        for line_ in plain_words.split("\n"):
            q = tf.add_paragraph(); q.alignment = PP_ALIGN.LEFT; q.space_before = Pt(6)
            runs(q, line_, sz)
        if path:
            self.bullet_block(s, terms, 0.7, TOP + bh + 0.2, lw, 6.85 - (TOP + bh + 0.2), size=16, gap=4)
            self.picture(s, path, 7.1, TOP, W - 7.6, 5.6)
        else:
            self.text(s, "Key terms", 7.1, TOP, W - 7.8, 0.4, size=16, bold=True, color=GREY)
            self.bullet_block(s, terms, 7.0, TOP + 0.45, W - 7.6, 5.1, size=17, gap=6)
        self._credit(s, credit)
        return s

    def quiz(self, title, items, notes=None):
        """Graded questions. items: (level, question) with level 1 easy, 2 medium, 3 hard.
        Put the answers in notes."""
        s = self.new(notes)
        self.heading(s, title)
        tag = {1: ("Easy", "light"), 2: ("Medium", "paleblue"), 3: ("Hard", "accent")}
        n = len(items)
        rh = min(0.75, 5.5 / n)
        size = fit([q for _, q in items], W - 3.6, rh * n * 0.95, 18, floor=13)
        for i, (lvl, q) in enumerate(items):
            y = TOP + 0.1 + i * rh
            label, fill = tag[lvl]
            self.box(s, 0.7, y + rh / 2 - 0.17, 1.2, 0.34, label, fill=fill, line="none", size=12, bold=True,
                     shape="round")
            self.text(s, f"{i + 1}.  {q}", 2.2, y, W - 2.9, rh, size=size, anchor="m")
        return s


    # ---------- output ----------
    def _animate(self):
        """Fade transition on every slide; content (after title/footer) fades in by itself, top to bottom.
        Shapes on one slide start within 1.2 s so a lecture never waits on animation."""
        from lxml import etree
        NS = 'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
        for k, sl in enumerate(self.prs.slides):
            el = sl._element
            for old in el.findall(qn("p:transition")) + el.findall(qn("p:timing")):
                el.remove(old)
            el.append(etree.fromstring(f'<p:transition {NS} spd="med"><p:fade/></p:transition>'))
            skip = 0 if k == 0 else 3  # page number, footer, title
            shapes = sorted(list(sl.shapes)[skip:], key=lambda sh: (sh.top or 0, sh.left or 0))
            if not shapes:
                continue
            n = [4]
            def nid():
                n[0] += 1
                return n[0]
            pars = []
            step = min(250, 1200 // len(shapes))
            for i, sh in enumerate(shapes):
                t = f'<p:tgtEl><p:spTgt spid="{sh.shape_id}"/></p:tgtEl>'
                pars.append(
                    f'<p:par><p:cTn id="{nid()}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" '
                    f'nodeType="{"afterEffect" if i == 0 else "withEffect"}"><p:stCondLst><p:cond delay="{i * step}"/>'
                    f'</p:stCondLst><p:childTnLst><p:set><p:cBhvr><p:cTn id="{nid()}" dur="1" fill="hold"><p:stCondLst>'
                    f'<p:cond delay="0"/></p:stCondLst></p:cTn>{t}<p:attrNameLst><p:attrName>style.visibility'
                    f'</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'
                    f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{nid()}" dur="400"/>{t}'
                    f'</p:cBhvr></p:animEffect></p:childTnLst></p:cTn></p:par>')
            el.append(etree.fromstring(
                f'<p:timing {NS}><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">'
                f'<p:childTnLst><p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq">'
                f'<p:childTnLst><p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/>'
                f'<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst><p:par>'
                f'<p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                f'{"".join(pars)}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst>'
                f'</p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>'
                f'</p:prevCondLst><p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl>'
                f'</p:cond></p:nextCondLst></p:seq></p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>'))

    def save(self, pdf=True):
        OUT.mkdir(exist_ok=True)
        self._animate()
        cp = self.prs.core_properties  # replace python-pptx's template author
        cp.title = f"Operating Systems, Unit {self.unit}: {self.title}"
        cp.author = cp.last_modified_by = "Trideep Sasmal (InsightLegion)"
        cp.subject = "PCC-IT503, B.Tech IT, Semester 3"
        p = OUT / f"unit{self.unit}.pptx"
        self.prs.save(p)
        if pdf:
            # own profile per unit: parallel soffice runs on one profile fail silently
            prof = f"-env:UserInstallation=file:///tmp/claude-1001/lo-unit{self.unit}"
            subprocess.run(["soffice", prof, "--headless", "--convert-to", "pdf", "--outdir", str(OUT), str(p)],
                           check=True, capture_output=True)
        print(f"{p.name}: {len(self.prs.slides)} slides")
        return p


# ---------- images ----------
def _get(url, timeout=60):
    """GET with backoff: Commons answers 429 when several builds share the box's IP."""
    import time
    for wait in (0, 5, 20, 60):
        time.sleep(wait)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "os-course-slides/1.0 (education)"})
            return urllib.request.urlopen(req, timeout=timeout).read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503):
                raise
    raise RuntimeError(f"Commons kept refusing (rate limit): {url}")


def commons(filename, width=1600):
    """Download a Wikimedia Commons file once into assets/; return (path, credit)."""
    ASSETS.mkdir(exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", filename)
    meta_f = ASSETS / (safe + ".json")
    api = ("https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=imageinfo"
           "&iiprop=url|extmetadata&iiurlwidth=%d&titles=File:%s" % (width, urllib.parse.quote(filename)))
    if meta_f.exists():
        meta = json.loads(meta_f.read_text())
    else:
        page = next(iter(json.loads(_get(api))["query"]["pages"].values()))
        ii = page["imageinfo"][0]
        em = ii.get("extmetadata", {})
        strip = lambda v: re.sub(r"<[^>]+>", "", (em.get(v, {}) or {}).get("value", "")).strip()
        meta = {"url": ii.get("thumburl") or ii["url"], "artist": strip("Artist")[:60] or "unknown",
                "license": strip("LicenseShortName") or "see Commons"}
        meta_f.write_text(json.dumps(meta))
    ext = Path(urllib.parse.urlparse(meta["url"]).path).suffix.lower()
    path = ASSETS / (Path(safe).stem + (".png" if ext == ".svg" else ext))
    if not path.exists():
        path.write_bytes(_get(meta["url"], timeout=120))
    return path, f"{filename.rsplit('.', 1)[0]}: {meta['artist']}, {meta['license']}, Wikimedia Commons"


def credit_and_path(deck, filename, width=1600):
    """commons() plus registering the credit on the deck's reference slide."""
    path, cr = commons(filename, width)
    deck.credits.append(cr)
    return path, "Image: " + cr


def sheet(unit, dpi=40, cols=4, per=16):
    """Render docs/slides/unitN.pdf to contact sheets (16 slides each) for a visual check; returns the PNG paths."""
    import glob, tempfile
    from PIL import Image
    tmp = Path(tempfile.mkdtemp(prefix=f"sheet{unit}-", dir="/tmp/claude-1001"))
    subprocess.run(["pdftoppm", "-r", str(dpi), "-png", str(OUT / f"unit{unit}.pdf"), str(tmp / "p")], check=True)
    fs = sorted(glob.glob(str(tmp / "p-*.png")))
    outs = []
    for k in range(0, len(fs), per):
        ims = [Image.open(f) for f in fs[k:k + per]]
        w, h = ims[0].size
        rows = (len(ims) + cols - 1) // cols
        m = Image.new("RGB", (w * cols + 6 * (cols - 1), h * rows + 6 * (rows - 1)), "#666")
        for i, im in enumerate(ims):
            m.paste(im, ((i % cols) * (w + 6), (i // cols) * (h + 6)))
        o = tmp / f"sheet-{k // per + 1}.png"
        m.save(o); outs.append(str(o))
    return outs


if __name__ == "__main__" and len(sys.argv) > 1:  # python oslides.py N -> print contact-sheet paths
    print("\n".join(sheet(int(sys.argv[1]))))
