"""Tiny slide kit for the PCC-IT503 decks: MIT 6.033 look (white, big sans titles, one salmon accent).

Text markup inside any string: **bold**, !!accent bold!!, `mono`.
Coordinates for diagrams are inches on a 13.333 x 7.5 slide.
"""
import json, math, re, subprocess, sys, urllib.parse, urllib.request
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.oxml.ns import qn

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
OUT = ROOT.parent / "decks"

BLACK = RGBColor(0, 0, 0)
ACCENT = RGBColor(0xF0, 0x6E, 0x6E)      # MIT salmon
GREY = RGBColor(0x88, 0x88, 0x88)
LIGHT = RGBColor(0xD9, 0xD9, 0xD9)        # cloud / neutral fill
PALE = RGBColor(0xFD, 0xE4, 0xE4)         # pale accent fill
BLUE = RGBColor(0x3B, 0x6E, 0xA8)         # second colour, diagrams only
PALEBLUE = RGBColor(0xDD, 0xE8, 0xF4)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FILLS = {"none": None, "white": WHITE, "light": LIGHT, "pale": PALE, "accent": ACCENT,
         "blue": BLUE, "paleblue": PALEBLUE, "black": BLACK, "grey": GREY}
SANS, MONO = "Arial", "Courier New"
W, H = 13.333, 7.5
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


def fit(lines, width_in, height_in, base, floor=14):
    """Largest size <= base so the wrapped lines fit the box (rough Arial metrics)."""
    size = base
    while size > floor:
        rows = sum(max(1, math.ceil(len(plain(t)) * size * 0.52 / 72 / width_in)) for t in lines)
        if rows * size * 1.45 / 72 <= height_in:
            break
        size -= 1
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

    def heading(self, s, title, size=40):
        size = fit([title], 12.3, 1.25, size, floor=28)
        self.text(s, title, 0.5, 0.3, W - 1, 1.3, size=size, align="c", anchor="m")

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
        iw, ih = Image.open(path).size
        if w and h:
            scale = min(w / iw, h / ih)
            pw, ph = iw * scale, ih * scale
            x, y = x + (w - pw) / 2, y + (h - ph) / 2
            return s.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(pw), Inches(ph))
        return s.shapes.add_picture(str(path), Inches(x), Inches(y),
                                    Inches(w) if w else None, Inches(h) if h else None)

    def bullet_block(self, s, items, x, y, w, h, size=26, numbered=False, gap=10):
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
                runs(p, pre + t, size if lvl == 0 else size - 4, BLACK if lvl == 0 else RGBColor(0x33, 0x33, 0x33))
        return tb

    def table_at(self, s, rows, x, y, w, h=None, size=18, header=True, hl=(), col_w=None, mono=False,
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
        self.text(s, "PCC-IT503 | B.Tech Information Technology | Semester 3", 0.5, H - 0.6, W - 0.8, 0.35,
                  size=13, color=GREY, align="r")
        return s

    def statement(self, text, sub=None, notes=None):
        """Big centred question or claim (the MIT 'how does a program use memory?' slide)."""
        s = self.new(notes)
        self.text(s, text, 1, 2.2, W - 2, 2.2, size=fit([text], 10.5, 2, 48), bold=True, align="c", anchor="m")
        if sub:
            self.text(s, sub, 1.5, 4.5, W - 3, 1.6, size=26, align="c", color=GREY)
        return s

    def bullets(self, title, items, numbered=False, size=28, notes=None, takeaway=None):
        s = self.new(notes)
        self.heading(s, title)
        h = 4.6 if takeaway else 5.4
        self.bullet_block(s, items, 0.9, 1.65, W - 1.8, h, size=size, numbered=numbered)
        if takeaway:
            self.text(s, takeaway, 0.7, 6.2, W - 1.4, 0.75, size=24, align="c", anchor="m")
        return s

    def image(self, title, path, caption=None, credit=None, notes=None):
        s = self.new(notes)
        self.heading(s, title)
        top, bottom = 1.7, (5.95 if caption else 6.55)
        self.picture(s, path, 0.8, top, W - 1.6, bottom - top)
        if caption:
            self.text(s, caption, 1, 6.05, W - 2, 0.6, size=20, align="c")
        self._credit(s, credit)
        return s

    def split(self, title, items, path=None, caption=None, credit=None, right=None, size=26, notes=None,
              ratio=0.52):
        """Bullets on the left; an image (path) or a draw callback right(deck, slide, x, y, w, h) on the right."""
        s = self.new(notes)
        self.heading(s, title)
        lw = (W - 1.4) * ratio
        self.bullet_block(s, items, 0.7, 1.7, lw, 5.0, size=size)
        rx, rw = 0.7 + lw + 0.3, W - 0.7 - (0.7 + lw + 0.3)
        if path:
            self.picture(s, path, rx, 1.8, rw, 4.3 if caption else 4.8)
            if caption:
                self.text(s, caption, rx, 6.15, rw, 0.5, size=16, align="c", color=GREY)
        if right:
            right(self, s, rx, 1.8, rw, 4.9)
        self._credit(s, credit)
        return s

    def table(self, title, rows, hl=(), size=20, col_w=None, note=None, notes=None, mono=False, align="c"):
        s = self.new(notes)
        self.heading(s, title)
        h = min(0.55 * len(rows), 4.9 if note else 5.4)
        w = sum(col_w) if col_w else W - 1.6
        self.table_at(s, rows, (W - w) / 2, 1.75, w, h, size=size, hl=hl, col_w=col_w, mono=mono, align=align)
        if note:
            self.text(s, note, 0.8, 1.85 + h, W - 1.6, 6.85 - (1.85 + h), size=22, align="c", anchor="m")
        return s

    def code(self, title, code, side=None, size=20, notes=None, side_size=22):
        """Monospace block (left) and optional bullet notes (right)."""
        s = self.new(notes)
        self.heading(s, title)
        cw = 7.6 if side else W - 1.6
        lines = code.strip("\n").split("\n")
        longest = max(len(l) for l in lines)
        size = min(size, int(5.0 * 72 / 1.25 / max(len(lines), 1)), int((cw - 0.4) * 72 / 0.62 / max(longest, 1)))
        bh = min(5.0, len(lines) * size * 1.22 / 72 + 0.45)
        b = self.box(s, 0.7, 1.7, cw, bh, fill=RGBColor(0xF6, 0xF6, 0xF6), line="light", lw=1)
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
            self.bullet_block(s, side, 0.7 + cw + 0.3, 1.7, W - cw - 1.7, 5.0, size=side_size, gap=8)
        return s

    def diagram(self, title, draw, caption=None, notes=None, credit=None):
        """draw(deck, slide) places shapes with deck.box / deck.arrow / deck.text."""
        s = self.new(notes)
        if title:
            self.heading(s, title)
        draw(self, s)
        if caption:
            self.text(s, caption, 0.8, 6.15, W - 1.6, 0.7, size=22, align="c", anchor="m")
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
            shades = [PALE, PALEBLUE, LIGHT, RGBColor(0xFF, 0xF1, 0xC9), RGBColor(0xE2, 0xF0, 0xD9),
                      RGBColor(0xEA, 0xDD, 0xF3)]
            d.text(s, label, x0, y - 0.6, 4, 0.4, size=16, color=GREY)
            ticks = sorted({t for _, a, b in slots for t in (a, b)})
            for n, a, b in slots:
                fill = palette.get(n) or (shades[order.index(n) % len(shades)] if n else WHITE)
                d.box(s, x0 + a * u, y, (b - a) * u, 0.9, n or "idle", fill=fill, size=18 if (b - a) * u > 0.5 else 12,
                      color=GREY if not n else None)
            for t in ticks:
                d.text(s, str(t), x0 + t * u - 0.4, y + 0.95, 0.8, 0.35, size=14, align="c")
        return self.diagram(title, draw, caption=caption, notes=notes)

    def two_col(self, title, left_head, left, right_head, right, size=24, notes=None, takeaway=None):
        s = self.new(notes)
        self.heading(s, title)
        cw = (W - 1.8) / 2
        h = 4.1 if takeaway else 4.7
        for i, (head, items) in enumerate([(left_head, left), (right_head, right)]):
            x = 0.7 + i * (cw + 0.4)
            self.text(s, head, x, 1.65, cw, 0.6, size=28, bold=True, align="c", color=ACCENT if i else BLACK)
            self.line(s, x + 0.3, 2.28, x + cw - 0.3, 2.28, color="light", width=1.5)
            self.bullet_block(s, items, x, 2.35, cw, h, size=size, gap=6)
        if takeaway:
            self.text(s, takeaway, 0.7, 6.35, W - 1.4, 0.6, size=22, align="c", anchor="m")
        return s

    def summary(self, items, notes=None):
        return self.bullets("Summary", items, numbered=True, size=26, notes=notes)

    def _credit(self, s, credit):
        if credit:
            self.text(s, credit, 0.3, H - 0.42, 5.6, 0.32, size=9, color=GREY)

    def references(self, extra=()):
        refs = ["Silberschatz, Galvin, Gagne: Operating System Concepts Essentials, 9th ed., Wiley",
                "Stallings: Operating Systems: Internals and Design Principles, 5th ed., PHI",
                "Tanenbaum, Bos: Modern Operating Systems, 4th ed., Pearson"] + list(extra)
        if self.credits:
            refs.append("Images: " + "; ".join(dict.fromkeys(self.credits)))
        s = self.new()
        self.heading(s, "References and image credits")
        self.bullet_block(s, refs, 0.9, 1.65, W - 1.8, 5.2, size=20, gap=6)
        return s

    # ---------- output ----------
    def save(self, pdf=True):
        OUT.mkdir(exist_ok=True)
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
        req = urllib.request.Request(api, headers={"User-Agent": "os-course-slides/1.0 (education)"})
        page = next(iter(json.load(urllib.request.urlopen(req, timeout=60))["query"]["pages"].values()))
        ii = page["imageinfo"][0]
        em = ii.get("extmetadata", {})
        strip = lambda v: re.sub(r"<[^>]+>", "", (em.get(v, {}) or {}).get("value", "")).strip()
        meta = {"url": ii.get("thumburl") or ii["url"], "artist": strip("Artist")[:60] or "unknown",
                "license": strip("LicenseShortName") or "see Commons"}
        meta_f.write_text(json.dumps(meta))
    ext = Path(urllib.parse.urlparse(meta["url"]).path).suffix.lower()
    path = ASSETS / (Path(safe).stem + (".png" if ext == ".svg" else ext))
    if not path.exists():
        req = urllib.request.Request(meta["url"], headers={"User-Agent": "os-course-slides/1.0 (education)"})
        path.write_bytes(urllib.request.urlopen(req, timeout=120).read())
    return path, f"{filename.rsplit('.', 1)[0]}: {meta['artist']}, {meta['license']}, Wikimedia Commons"


def credit_and_path(deck, filename, width=1600):
    """commons() plus registering the credit on the deck's reference slide."""
    path, cr = commons(filename, width)
    deck.credits.append(cr)
    return path, "Image: " + cr


def sheet(unit, dpi=40, cols=4, per=16):
    """Render decks/unitN.pdf to contact sheets (16 slides each) for a visual check; returns the PNG paths."""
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
