"""Meme renderer for the PCC-IT503 site.

    python memes/make.py              # render every spec in memes/specs/*.json
    python memes/make.py u3- me-0     # render only ids that start with these prefixes

Each spec file is a JSON list. The file name is the group (unit1 .. unit6, me, general).
Every meme: {"id": "u3-07", "hall": "short title for the hall page", "alt": "what the image shows, for screen readers", "format": "<name>", ...fields}.
Tags for the hall are worked out from the text (CONCEPTS below); add "tags": [..] to a meme to add your own.
Optional on every meme: "size": "sq" (1080x1080, default) | "tall" (1080x1350) | "wide" (1200x675) | "slide" (1200x900).
Text fields take light markup: **bold**, ==highlight==, ~~strike~~, `code`, and "\n" for a line break.

Images ("img" fields) are names from memes/assets without extension:
  stage-9   pointing at something, full stage photo (AWS backdrop + lectern)   1200x1600
  stage-10  shrug / "let me explain" hands, full stage photo                     1200x1600
  stage-6   hand raised flat ("this high"), S3 slide behind                     1448x1086
  stage-6-blank  same photo with the slide text removed (use the "slide" format)
  cut-9, cut-10, cut-6   transparent cutouts (person + lectern), for stickers
  face-9, face-10, face-6   square face crops for avatars

Formats and their fields are listed in FORMATS below (each function's docstring).
Output: docs/memes/<group>/<id>.webp and docs/memes/index.json (read by the site's hidden hall page).
"""
import html, json, math, random, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "docs" / "memes"
BUILD = ROOT / ".build"
SIZES = {"sq": (1080, 1080), "tall": (1080, 1350), "wide": (1200, 675), "slide": (1200, 900)}
FOCUS = {"stage-9": "59% 52%", "stage-10": "47% 52%", "stage-6": "48% 45%", "stage-6-blank": "48% 45%"}
ZOOM = {"stage-9": 1.3, "stage-10": 1.3}  # the stage shots are wide; zoom in so the face reads at phone size


def img(name):
    ext = "png" if name.startswith("cut-") else "jpg"
    p = ROOT / "assets" / f"{name}.{ext}"
    assert p.exists(), f"unknown image {name}"
    return f"../assets/{name}.{ext}"


def rich(s):
    s = html.escape(str(s), quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"==(.+?)==", r"<mark>\1</mark>", s)
    s = re.sub(r"~~(.+?)~~", r"<s>\1</s>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    return s.replace("\n", "<br>")


def photo(name, focus=None, cls="fill", style="", zoom=None):
    pos = focus or FOCUS.get(name, "50% 50%")
    z = ZOOM.get(name, 1) if zoom is None else zoom
    if z != 1: style += f"transform:scale({z});transform-origin:{pos};"
    return f'<img class="{cls}" src="{img(name)}" style="object-position:{pos};{style}" alt="">'


# ---------- hand-drawn helpers (seeded, so a re-render looks the same) ----------
def jit(rng, a):
    return rng.uniform(-a, a)


def rough_rect(x, y, w, h, rng, j=4, passes=2):
    d = ""
    for _ in range(passes):
        pts = [(x + jit(rng, j), y + jit(rng, j)), (x + w + jit(rng, j), y + jit(rng, j)),
               (x + w + jit(rng, j), y + h + jit(rng, j)), (x + jit(rng, j), y + h + jit(rng, j))]
        d += f"M{pts[0][0]:.1f},{pts[0][1]:.1f} " + " ".join(
            f"Q{(a[0] + b[0]) / 2 + jit(rng, j):.1f},{(a[1] + b[1]) / 2 + jit(rng, j):.1f} {b[0]:.1f},{b[1]:.1f}"
            for a, b in zip(pts, pts[1:] + pts[:1])) + " "
    return d


def arrow(x1, y1, x2, y2, rng, bend=0.18):
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    nx, ny = -(y2 - y1), x2 - x1
    cx, cy = mx + nx * bend + jit(rng, 6), my + ny * bend + jit(rng, 6)
    ang = math.atan2(y2 - cy, x2 - cx)
    hl = 26
    h1 = (x2 - hl * math.cos(ang - 0.45), y2 - hl * math.sin(ang - 0.45))
    h2 = (x2 - hl * math.cos(ang + 0.45), y2 - hl * math.sin(ang + 0.45))
    return (f"M{x1:.1f},{y1:.1f} Q{cx:.1f},{cy:.1f} {x2:.1f},{y2:.1f} "
            f"M{h1[0]:.1f},{h1[1]:.1f} L{x2:.1f},{y2:.1f} L{h2[0]:.1f},{h2[1]:.1f}")


def spark(size=40, color="#d97757", seed=7):
    """A Claude-style spark: a dozen rounded rays of uneven length from one centre."""
    rng = random.Random(seed)
    r = size / 2
    rays = []
    for i in range(12):
        a = i * math.pi / 6 + jit(rng, 0.09)
        ln = r * (0.94 if i % 2 == 0 else 0.7) * rng.uniform(0.9, 1.05)
        rays.append(f"M{r:.1f},{r:.1f} L{r + ln * math.cos(a):.1f},{r + ln * math.sin(a):.1f}")
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" aria-hidden="true">'
            f'<path d="{" ".join(rays)}" stroke="{color}" stroke-width="{size * 0.13:.1f}" stroke-linecap="round" fill="none"/></svg>')


def overlays(m, w, h):
    """labels + arrows usable on any format: label {text, x, y (percent; the label is CENTRED on that point), kind, rot, size, w}; arrow [x1,y1,x2,y2] percent."""
    rng = random.Random(m["id"])
    out = ""
    for L in m.get("labels", []):
        st = f"left:{L['x']}%;top:{L['y']}%;--r:{L.get('rot', 0)}deg;"
        if "size" in L: st += f"font-size:{L['size']}px;"
        if "w" in L: st += f"width:{L['w']}px;max-width:none;"
        if "color" in L: st += f"color:{L['color']};"
        out += f'<div class="lbl {L.get("kind", "hand")}" style="{st}">{rich(L["text"])}</div>'
    if m.get("arrows"):
        col = m.get("arrow_color", "#e8c85a")
        paths = "".join(arrow(a[0] * w / 100, a[1] * h / 100, a[2] * w / 100, a[3] * h / 100, rng) for a in m["arrows"])
        out += (f'<svg class="over" viewBox="0 0 {w} {h}"><path d="{paths}" stroke="#000" stroke-width="12" class="hd-stroke" opacity=".55"/>'
                f'<path d="{paths}" stroke="{col}" stroke-width="6" class="hd-stroke"/></svg>')
    if m.get("spinner"):
        sp = m["spinner"]
        out += (f'<div class="abs" style="left:4%;right:4%;bottom:{sp.get("bottom", 5)}%;z-index:40;background:rgba(12,12,16,.88);'
                f'border-radius:14px;padding:16px 22px;"><div class="spin">{spark(34)}<span>{rich(sp["verb"])}…</span>'
                f'<span class="meta">({rich(sp.get("meta", "esc to interrupt"))})</span></div></div>')
    return out


# ---------- formats ----------
def f_stage(m, w, h):
    """Full photo with captions. img, focus?, top?, bottom?, style: impact|band|hand (default impact),
    labels?, arrows?, spinner? {verb, meta, bottom}. band puts `top` in a white strip above the photo (tweet-meme look)."""
    style = m.get("style", "impact")
    if style == "band":
        return (f'<div class="band" style="position:absolute;top:0;left:0;right:0;z-index:5">{rich(m["top"])}</div>'
                f'<div class="abs" style="left:0;right:0;bottom:0;top:{m.get("band_h", 22)}%">{photo(m["img"], m.get("focus"), zoom=m.get("zoom"))}</div>'
                + overlays(m, w, h) + '<div class="wm light"></div>')
    cls = "impact" if style == "impact" else "lbl hand"
    fs = m.get("fs", 74)
    out = photo(m["img"], m.get("focus"), zoom=m.get("zoom"))
    if style == "impact":
        if m.get("top"): out += f'<div class="abs impact" style="top:3%;left:4%;right:4%;font-size:{fs}px;z-index:10">{rich(m["top"])}</div>'
        if m.get("bottom"): out += f'<div class="abs impact" style="bottom:4%;left:4%;right:4%;font-size:{fs}px;z-index:10">{rich(m["bottom"])}</div>'
    else:
        if m.get("top"): out += f'<div class="abs hand" style="top:4%;left:5%;right:5%;font-size:{fs - 18}px;color:#ffe47a;text-shadow:0 3px 0 #000,0 0 14px #000;line-height:1.12;z-index:10">{rich(m["top"])}</div>'
        if m.get("bottom"): out += f'<div class="abs hand" style="bottom:5%;left:5%;right:5%;font-size:{fs - 18}px;color:#ffe47a;text-shadow:0 3px 0 #000,0 0 14px #000;line-height:1.12;z-index:10">{rich(m["bottom"])}</div>'
    return out + overlays(m, w, h)


def f_notebook(m, w, h):
    """Lined-paper handwriting sheet. title, sub?, rows [[big, label]], hero? {kicker, value, strike?, strike_label?}, foot?"""
    rng = random.Random(m["id"])
    rows = "".join(f'<div style="display:flex;align-items:baseline;gap:22px;min-height:{m.get("row_h", 96)}px">'
                   f'<span style="font:{m.get("big_fs", 76)}px var(--hand);color:var(--pen);min-width:{m.get("big_w", 150 if m.get("hero") else 250)}px;text-align:right">{rich(b)}</span>'
                   f'<span style="font:500 {m.get("label_fs", 29)}px/1.25 var(--sans);color:#3d4250">{rich(l)}</span></div>' for b, l in m["rows"])
    hero = ""
    if m.get("hero"):
        H = m["hero"]
        hero = (f'<div class="abs" style="right:40px;top:{H.get("top", 40)}%;width:360px">'
                f'<div style="font:500 21px var(--mono);letter-spacing:.18em;color:#d9534f;text-transform:uppercase">{rich(H.get("kicker", ""))}</div>'
                f'<div style="font:{H.get("fs", 104)}px/1.1 var(--hand);color:var(--pen);position:relative;display:inline-block;margin-top:6px;isolation:isolate">'
                f'<span style="position:absolute;left:-14px;right:-18px;top:46%;bottom:2%;background:#ffe066;transform:rotate(-1.5deg);z-index:-1;border-radius:4px"></span>{rich(H["value"])}</div>'
                + (f'<div style="margin-top:22px;font:28px var(--sans);color:#555"><span style="font:52px var(--hand);color:var(--pen);text-decoration:line-through;text-decoration-color:#d9534f;text-decoration-thickness:4px">{rich(H["strike"])}</span> {rich(H.get("strike_label", ""))}</div>' if H.get("strike") else "")
                + "</div>")
    lines = "".join(f'<div class="abs" style="left:0;right:0;top:{y}px;height:2px;background:#dfe5f1"></div>' for y in range(64, h, 54))
    return (f'<div class="fill" style="background:#f7f9fd"></div>{lines}'
            f'<div class="abs" style="left:{m.get("margin", 118)}px;top:0;bottom:0;width:3px;background:#f2a7a7;box-shadow:6px 0 0 #f7c9c9"></div>'
            f'<div class="abs" style="left:{m.get("margin", 118) + 42}px;right:60px;top:46px">'
            f'<div style="font:{m.get("title_fs", 92)}px/1.1 var(--hand);color:var(--pen)">{rich(m["title"])}</div>'
            + (f'<div style="font:500 29px var(--sans);color:#5d6270;margin:18px 0 26px">{rich(m["sub"])}</div>' if m.get("sub") else '<div style="height:30px"></div>')
            + f'<div style="margin-left:-40px;max-width:{500 if m.get("hero") else 900}px">{rows}</div></div>{hero}'
            + (f'<div class="abs" style="left:{m.get("margin", 118) + 42}px;bottom:46px;right:60px;font:21px var(--mono);color:#7b8090">{rich(m["foot"])}</div>' if m.get("foot") else "")
            + overlays(m, w, h) + '<div class="wm dark"></div>')


def f_spinner(m, w, h):
    """Claude-Code-style terminal. caption?, prompt (what was asked), lines? (tool-call lines), verb, meta, tip?, img? (cut-* sticker at bottom right)."""
    ls = "".join(f'<div style="color:{"#9ece6a" if l.startswith("⏺") else "#c0c4cc"};margin:6px 0">{rich(l.replace("⏺", "●"))}</div>' for l in m.get("lines", []))
    pic = ""
    if m.get("img"):
        pic = (f'<img src="{img(m["img"])}" class="abs" style="right:-10px;bottom:-8px;height:{m.get("img_h", 52)}%;z-index:30;'
               f'filter:drop-shadow(0 0 0 #fff) drop-shadow(6px 0 0 #fff) drop-shadow(-6px 0 0 #fff) drop-shadow(0 -6px 0 #fff) drop-shadow(0 18px 26px rgba(0,0,0,.5))">')
    cap = f'<div style="font:700 46px/1.15 var(--sans);color:#f4efe6;margin-bottom:34px;letter-spacing:-.01em">{rich(m["caption"])}</div>' if m.get("caption") else ""
    return (f'<div class="fill" style="background:radial-gradient(120% 90% at 20% 0%,#3a2a24,#141416 60%)"></div>'
            f'<div class="abs" style="left:60px;right:60px;top:60px">{cap}'
            f'<div style="background:#1b1b1f;border:1px solid #3a3a42;border-radius:18px;box-shadow:0 30px 60px rgba(0,0,0,.5);overflow:hidden">'
            f'<div style="height:44px;background:#26262c;display:flex;align-items:center;gap:10px;padding:0 18px">'
            + "".join(f'<i style="width:14px;height:14px;border-radius:50%;background:{c};display:block"></i>' for c in ("#ff5f57", "#febc2e", "#28c840"))
            + f'<span style="margin-left:18px;font:20px var(--mono);color:#8b8f98">{rich(m.get("window", "~/os-sem3 — lecture"))}</span></div>'
            f'<div style="padding:28px 32px 34px;font:28px/1.5 var(--mono);color:#e6e6e6">'
            f'<div style="border:1px solid #4a4a55;border-radius:10px;padding:12px 18px;color:#e6e6e6;margin-bottom:22px"><span style="color:#8b8f98">&gt; </span>{rich(m["prompt"])}</div>'
            f'{ls}<div class="spin" style="margin-top:18px">{spark(36)}<span>{rich(m["verb"])}…</span><span class="meta">({rich(m.get("meta", "esc to interrupt"))})</span></div>'
            + (f'<div style="color:#8b8f98;margin-top:8px;font-size:24px">&nbsp;&nbsp;⎿&nbsp; Tip: {rich(m["tip"])}</div>' if m.get("tip") else "")
            + f'</div></div></div>{pic}' + overlays(m, w, h) + '<div class="wm light"></div>')


def f_terminal(m, w, h):
    """Plain shell. caption?, lines: '$ cmd' prompt, '# note' dim, '! error' red, '+ ok' green, else output."""
    def line(l):
        if l.startswith("$ "): return f'<div><span style="color:#7ee787">trideep@lectern</span><span style="color:#8b949e">:</span><span style="color:#79c0ff">~</span><span style="color:#8b949e">$</span> <span style="color:#e6edf3">{rich(l[2:])}</span></div>'
        if l.startswith("# "): return f'<div style="color:#8b949e">{rich(l)}</div>'
        if l.startswith("! "): return f'<div style="color:#ff7b72">{rich(l[2:])}</div>'
        if l.startswith("+ "): return f'<div style="color:#7ee787">{rich(l[2:])}</div>'
        return f'<div style="color:#d0d7de">{rich(l) or "&nbsp;"}</div>'
    cap = f'<div style="font:700 48px/1.15 var(--sans);color:var(--ink);margin-bottom:34px;letter-spacing:-.01em">{rich(m["caption"])}</div>' if m.get("caption") else ""
    return (f'<div class="fill" style="background:{m.get("bg", "#f3efe6")}"></div><div class="abs" style="left:64px;right:64px;top:64px">{cap}'
            f'<div style="background:#0d1117;border-radius:16px;padding:34px 36px;font:{m.get("fs", 30)}px/1.55 var(--mono);box-shadow:12px 12px 0 #1f2328;white-space:pre-wrap">'
            + "".join(line(l) for l in m["lines"]) + "</div></div>" + overlays(m, w, h) + '<div class="wm dark"></div>')


def f_duo(m, w, h):
    """Two (or three) rows: picture left, text right. rows [{img, focus?, text}]. look: 'nah' (red/green side marks) | 'plain'."""
    n = len(m["rows"])
    rh = h / n
    out = ""
    for i, r in enumerate(m["rows"]):
        mark = ""
        if m.get("look", "nah") == "nah":
            ok = i == n - 1
            mark = (f'<div class="abs" style="left:{w * .45 - 34}px;top:{i * rh + rh / 2 - 34}px;width:68px;height:68px;border-radius:50%;background:{"var(--green)" if ok else "var(--red)"};'
                    f'color:#fff;font:800 44px/68px var(--sans);text-align:center;z-index:5;border:4px solid #fff">{"✓" if ok else "✕"}</div>')
        out += (f'<div class="abs" style="left:0;top:{i * rh}px;width:{w * .45}px;height:{rh}px;overflow:hidden">{photo(r["img"], r.get("focus"), zoom=r.get("zoom", 2.8 if r["img"].startswith("stage-") else 1))}</div>'
                f'<div class="abs" style="left:{w * .45}px;right:0;top:{i * rh}px;height:{rh}px;display:flex;align-items:center;padding:0 56px 0 70px;'
                f'background:{"#fff" if i % 2 == 0 else "#f6f3ea"};font:600 {m.get("fs", 46)}px/1.2 var(--sans);letter-spacing:-.01em"><div>{rich(r["text"])}</div></div>{mark}')
    return out + f'<div class="abs" style="left:0;right:0;top:{rh}px;height:4px;background:#111"></div>' + overlays(m, w, h) + '<div class="wm dark"></div>'


def f_poster(m, w, h):
    """Movie poster (use size tall). img, focus?, kicker?, title, tagline?, credits?, rating?, tint? (css color)."""
    tint = m.get("tint", "#0b0b14")
    return (photo(m["img"], m.get("focus"), zoom=m.get("zoom")) +
            f'<div class="fill" style="background:linear-gradient(180deg,{tint}ee 0%,{tint}55 26%,transparent 42%,transparent 55%,{tint}dd 76%,{tint} 100%)"></div>'
            + (f'<div class="abs" style="top:48px;left:0;right:0;text-align:center;font:600 26px var(--cond);letter-spacing:.42em;color:#f5e6c8;text-transform:uppercase">{rich(m["kicker"])}</div>' if m.get("kicker") else "")
            + (f'<div class="abs" style="top:98px;left:60px;right:60px;text-align:center;font:italic 400 34px/1.25 var(--serif);color:#fff">{rich(m["tagline"])}</div>' if m.get("tagline") else "")
            + f'<div class="abs" style="bottom:{m.get("title_bottom", 190)}px;left:40px;right:40px;text-align:center;font:{m.get("fs", 150)}px/.9 var(--impact);color:{m.get("title_color", "#ffd36b")};'
            f'text-transform:uppercase;letter-spacing:.01em;text-shadow:0 6px 30px rgba(0,0,0,.6)">{rich(m["title"])}</div>'
            + (f'<div class="abs" style="bottom:70px;left:70px;right:70px;text-align:center;font:500 19px/1.35 var(--cond);color:#d8d2c4;letter-spacing:.08em;text-transform:uppercase">{rich(m["credits"])}</div>' if m.get("credits") else "")
            + (f'<div class="abs" style="bottom:22px;left:0;right:0;text-align:center;font:700 20px var(--cond);color:#fff;letter-spacing:.3em">{rich(m["rating"])}</div>' if m.get("rating") else "")
            + overlays(m, w, h))


def f_label(m, w, h):
    """Nutrition-facts label. name, serving, calories?, rows [[name, value, pct?]] (name starting with '  ' is indented), note, img? (face avatar beside)."""
    rows = ""
    for r in m["rows"]:
        ind = r[0].startswith("  ")
        rows += (f'<div style="display:flex;justify-content:space-between;border-top:2px solid #111;padding:7px 0;font:{"400" if ind else "700"} 27px var(--sans);{"padding-left:30px" if ind else ""}">'
                 f'<span>{rich(r[0].strip())} <span style="font-weight:400">{rich(r[1])}</span></span><b>{rich(r[2]) if len(r) > 2 else ""}</b></div>')
    av = f'<img src="{img(m["img"])}" class="abs" style="right:60px;top:60px;width:230px;height:230px;border-radius:50%;object-fit:cover;border:6px solid #111;transform:rotate(4deg)">' if m.get("img") else ""
    return (f'<div class="fill" style="background:{m.get("bg", "#e9e4d8")}"></div>{av}'
            f'<div class="abs" style="left:{m.get("left", 90)}px;top:60px;width:620px;background:#fff;border:3px solid #111;padding:16px 22px 18px;box-shadow:10px 10px 0 rgba(0,0,0,.18)">'
            f'<div style="font:900 70px/1 var(--sans);letter-spacing:-.03em">Nutrition Facts</div>'
            f'<div style="font:500 26px var(--sans);margin:8px 0 2px">{rich(m["name"])}</div>'
            f'<div style="display:flex;justify-content:space-between;font:800 28px var(--sans);border-bottom:14px solid #111;padding-bottom:8px">'
            f'<span>Serving size</span><span>{rich(m["serving"])}</span></div>'
            + (f'<div style="display:flex;justify-content:space-between;align-items:end;border-bottom:7px solid #111;padding:6px 0"><span style="font:900 44px var(--sans)">Calories</span><span style="font:900 64px/1 var(--sans)">{rich(m["calories"])}</span></div>' if m.get("calories") else "")
            + f'<div style="text-align:right;font:700 22px var(--sans);padding:6px 0">% Daily Value*</div>{rows}'
            f'<div style="border-top:7px solid #111;padding-top:10px;font:400 21px/1.35 var(--sans)">{rich(m["note"])}</div></div>'
            + overlays(m, w, h) + '<div class="wm dark"></div>')


def f_card(m, w, h):
    """Collectible card (size tall). img, focus?, name, kind, hp, moves [[name, dmg, text]], weakness, resist, retreat?, flavor, color?"""
    col = m.get("color", "#f2c94c")
    moves = "".join(f'<div style="display:flex;gap:18px;align-items:baseline;padding:14px 4px;border-bottom:2px solid rgba(0,0,0,.15)">'
                    f'<span style="font:800 32px var(--sans);min-width:0;flex:1">{rich(n)}<div style="font:400 23px/1.3 var(--sans);margin-top:4px">{rich(t)}</div></span>'
                    f'<span style="font:800 40px var(--sans)">{rich(d)}</span></div>' for n, d, t in m["moves"])
    return (f'<div class="fill" style="background:#20232a"></div>'
            f'<div class="abs" style="inset:34px;border-radius:30px;background:linear-gradient(160deg,{col},#fff6d1 45%,{col});padding:24px 30px;box-shadow:0 0 0 10px #e8c85a inset">'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;padding:0 8px"><div><div style="font:600 20px var(--cond);letter-spacing:.2em;text-transform:uppercase">{rich(m["kind"])}</div>'
            f'<div style="font:900 52px/1 var(--sans);letter-spacing:-.02em">{rich(m["name"])}</div></div><div style="font:900 44px var(--sans);color:#c0392b">{rich(m["hp"])} <span style="font-size:22px">HP</span></div></div>'
            f'<div style="height:{m.get("photo_h", 560)}px;margin:14px 0;border:8px solid #c9a227;border-radius:6px;overflow:hidden;position:relative;box-shadow:0 6px 0 rgba(0,0,0,.2)">{photo(m["img"], m.get("focus"), zoom=m.get("zoom"))}</div>'
            f'{moves}<div style="display:flex;justify-content:space-between;font:600 22px var(--sans);margin-top:14px;padding:0 4px">'
            f'<span>weakness: <b>{rich(m["weakness"])}</b></span><span>resistance: <b>{rich(m["resist"])}</b></span>'
            + (f'<span>retreat: <b>{rich(m["retreat"])}</b></span>' if m.get("retreat") else "")
            + f'</div><div style="margin-top:14px;padding:12px 16px;border:2px solid #b38f1d;font:italic 400 24px/1.35 var(--serif);background:rgba(255,255,255,.5)">{rich(m["flavor"])}</div></div>'
            + overlays(m, w, h) + '<div class="wm light"></div>')


def f_dialog(m, w, h):
    """Retro desktop error box. title, message, icon: error|warn|info|question, buttons [..], caption?, bg?, img? (photo fills the background)."""
    ic = {"error": ("#d63031", "✕"), "warn": ("#f0b429", "!"), "info": ("#2d6cdf", "i"), "question": ("#2d6cdf", "?")}[m.get("icon", "error")]
    bg = photo(m["img"], m.get("focus"), zoom=m.get("zoom")) + '<div class="fill" style="background:rgba(0,0,0,.25)"></div>' if m.get("img") else f'<div class="fill" style="background:{m.get("bg", "#008080")}"></div>'
    btns = "".join(f'<span style="display:inline-block;min-width:150px;padding:10px 20px;margin-left:16px;background:#c0c0c0;font:400 27px var(--sans);text-align:center;'
                   f'box-shadow:inset -3px -3px #0a0a0a,inset 3px 3px #fff,inset -6px -6px #808080,inset 6px 6px #dfdfdf;{"outline:2px dotted #000;outline-offset:-10px" if i == 0 else ""}">{rich(b)}</span>'
                   for i, b in enumerate(m.get("buttons", ["OK"])))
    cap = f'<div class="abs impact" style="top:46px;left:50px;right:50px;font-size:62px;z-index:3">{rich(m["caption"])}</div>' if m.get("caption") else ""
    return (bg + cap +
            f'<div class="abs" style="left:50%;top:{m.get("top", 55)}%;transform:translate(-50%,-50%);width:{m.get("box_w", 860)}px;background:#c0c0c0;padding:5px;'
            f'box-shadow:inset -3px -3px #0a0a0a,inset 3px 3px #dfdfdf,inset -6px -6px #808080,inset 6px 6px #fff,14px 14px 0 rgba(0,0,0,.35);z-index:4">'
            f'<div style="background:linear-gradient(90deg,#000080,#1084d0);color:#fff;font:700 27px var(--sans);padding:8px 12px;display:flex;justify-content:space-between">'
            f'<span>{rich(m["title"])}</span><span style="background:#c0c0c0;color:#000;width:34px;text-align:center;box-shadow:inset -2px -2px #0a0a0a,inset 2px 2px #fff">×</span></div>'
            f'<div style="display:flex;gap:30px;padding:34px 34px 20px;align-items:flex-start"><div style="flex:none;width:80px;height:80px;border-radius:50%;background:{ic[0]};color:#fff;'
            f'font:900 52px/80px var(--sans);text-align:center;box-shadow:3px 3px 0 #555">{ic[1]}</div>'
            f'<div style="font:400 31px/1.4 var(--sans);color:#000">{rich(m["message"])}</div></div>'
            f'<div style="text-align:right;padding:6px 24px 26px">{btns}</div></div>' + overlays(m, w, h) + '<div class="wm light"></div>')


def f_post(m, w, h):
    """Social post card (larp announcement). img (avatar, usually face-*), name, handle, text, media? (photo name), media_focus?, stats?, badge? (e.g. '#OpenToWork')."""
    media = f'<div style="margin-top:24px;height:{m.get("media_h", 430)}px;border-radius:18px;overflow:hidden;position:relative">{photo(m["media"], m.get("media_focus"))}</div>' if m.get("media") else ""
    badge = f'<span style="margin-left:12px;background:#e7f3ea;color:#1d7a46;font:700 20px var(--sans);padding:4px 12px;border-radius:30px">{rich(m["badge"])}</span>' if m.get("badge") else ""
    return (f'<div class="fill" style="background:{m.get("bg", "#e9edf3")}"></div>'
            f'<div class="abs" style="left:60px;right:60px;top:{m.get("top", 60)}px;background:#fff;border-radius:24px;padding:36px 40px;box-shadow:0 20px 50px rgba(20,30,60,.16)">'
            f'<div style="display:flex;gap:20px;align-items:center"><img src="{img(m["img"])}" style="width:96px;height:96px;border-radius:50%;object-fit:cover">'
            f'<div><div style="font:800 32px var(--sans)">{rich(m["name"])}<span style="color:#2d6cdf"> ✔</span>{badge}</div>'
            f'<div style="font:400 24px var(--sans);color:#687082">{rich(m["handle"])}</div></div></div>'
            f'<div style="font:400 {m.get("fs", 33)}px/1.42 var(--sans);margin-top:24px;white-space:normal">{rich(m["text"])}</div>{media}'
            f'<div style="display:flex;gap:44px;margin-top:22px;font:500 24px var(--sans);color:#687082">{rich(m.get("stats", "👍 4.2k   💬 312   🔁 88"))}</div></div>'
            + overlays(m, w, h) + '<div class="wm dark"></div>')


def f_scroll(m, w, h):
    """Hand-drawn scroll on terracotta (certificate / decree). title, body, sign?, seal? (short text)."""
    rng = random.Random(m["id"])
    dashes = "".join(f'<path d="M{x:.0f},{y:.0f} q{rng.uniform(20, 50):.0f},{jit(rng, 12):.0f} {rng.uniform(60, 140):.0f},{jit(rng, 10):.0f}" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round" opacity=".85"/>'
                     for x, y in [(rng.uniform(40, w - 200), rng.choice([rng.uniform(30, 120), rng.uniform(h - 120, h - 40)])) for _ in range(9)])
    roller = lambda x: (f'<rect x="{x}" y="150" width="92" height="{h - 300}" rx="30" fill="#f8f5ef" stroke="#141414" stroke-width="7"/>'
                        f'<path d="M{x},230 h92 M{x},{h - 230} h92" stroke="#141414" stroke-width="6"/>'
                        f'<circle cx="{x + 46}" cy="124" r="22" fill="#f8f5ef" stroke="#141414" stroke-width="7"/><circle cx="{x + 46}" cy="{h - 124}" r="22" fill="#f8f5ef" stroke="#141414" stroke-width="7"/>')
    return (f'<div class="fill" style="background:#e07f55"></div><svg class="over" style="z-index:1" viewBox="0 0 {w} {h}">{dashes}'
            f'<path d="{rough_rect(150, 190, w - 300, h - 380, rng, 3)}" fill="#f8f5ef" stroke="#141414" stroke-width="7"/>'
            f'<path d="{rough_rect(190, 230, w - 380, h - 460, rng, 2, 1)}" fill="none" stroke="#141414" stroke-width="3"/>{roller(110)}{roller(w - 202)}'
            + (f'<circle cx="270" cy="{h - 300}" r="48" fill="#e07f55" stroke="#141414" stroke-width="5"/>' if m.get("seal") else "")
            + f'</svg><div class="abs" style="left:230px;right:230px;top:260px;bottom:260px;z-index:3;display:flex;flex-direction:column;justify-content:center;text-align:center;color:#141414">'
            f'<div style="font:{m.get("fs", 84)}px/1.05 var(--hand)">{rich(m["title"])}</div>'
            f'<div style="font:{m.get("body_fs", 32)}px/1.35 var(--hand);margin-top:26px">{rich(m["body"])}</div>'
            + (f'<div style="font:30px var(--hand);margin-top:28px;align-self:flex-end;border-top:3px solid #141414;padding-top:6px">{rich(m["sign"])}</div>' if m.get("sign") else "")
            + "</div>" + (f'<div class="abs" style="left:222px;top:{h - 300}px;transform:translateY(-50%) rotate(-12deg);width:96px;text-align:center;z-index:4;font:800 17px/1.05 var(--sans);color:#fff">{rich(m["seal"])}</div>' if m.get("seal") else "")
            + overlays(m, w, h) + '<div class="wm light"></div>')


def f_brain(m, w, h):
    """Escalating levels (galaxy-brain style without the brains). rows [text] from dumbest to most 'enlightened'."""
    n = len(m["rows"]); rh = h / n
    out = ""
    for i, t in enumerate(m["rows"]):
        k = i / max(1, n - 1)
        glow = f"radial-gradient(circle at 50% 50%, hsl({50 - 40 * k} 100% {60 + 30 * k}%) 0%, hsl({260 - 60 * k} 90% {30 + 30 * k}%) {30 + 20 * k}%, #05050c 75%)"
        out += (f'<div class="abs" style="left:0;top:{i * rh}px;width:52%;height:{rh}px;display:flex;align-items:center;padding:0 40px;background:#fff;'
                f'border-bottom:3px solid #111;font:600 {m.get("fs", 40)}px/1.2 var(--sans)"><div>{rich(t)}</div></div>'
                f'<div class="abs" style="left:52%;right:0;top:{i * rh}px;height:{rh}px;background:{glow};border-bottom:3px solid #111;overflow:hidden">'
                f'<div style="position:absolute;inset:0;background:repeating-conic-gradient(from 0deg,rgba(255,255,255,{.05 + .12 * k}) 0 6deg,transparent 6deg 18deg);mix-blend-mode:screen"></div></div>')
    return out + f'<div class="abs" style="left:52%;top:0;bottom:0;width:3px;background:#111"></div>' + overlays(m, w, h) + '<div class="wm light"></div>'


def f_chart(m, w, h):
    """Hand-drawn chart. title, xlabel, ylabel, points [[x,y] 0..1], notes [{x,y,text}] (0..1 in chart space), bars? [[label, value 0..1]] instead of points (bar labels: one short line)."""
    rng = random.Random(m["id"])
    L, T, R, B = 150, 200, w - 70, h - 150
    X = lambda x: L + x * (R - L); Y = lambda y: B - y * (B - T)
    svg = f'<path d="M{L},{T - 30} L{L + jit(rng, 3)},{B} L{R + 20},{B + jit(rng, 3)}" stroke="#141414" stroke-width="5" class="hd-stroke"/>'
    if m.get("bars"):
        bw = (R - L) / len(m["bars"])
        for i, (lab, v) in enumerate(m["bars"]):
            x = L + i * bw + bw * .18
            svg += f'<path d="{rough_rect(x, Y(v), bw * .64, B - Y(v), rng, 3)}" fill="{["#e8c85a", "#4d80e6", "#d97757", "#2f9e66", "#9b59b6"][i % 5]}" stroke="#141414" stroke-width="4"/>'
            svg += f'<text x="{x + bw * .32}" y="{B + 44}" text-anchor="middle" style="font:30px var(--hand);fill:#141414">{html.escape(lab)}</text>'
    else:
        pts = [(X(x) + jit(rng, 2), Y(y) + jit(rng, 2)) for x, y in m["points"]]
        d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f} " + " ".join(f"L{x:.1f},{y:.1f}" for x, y in pts[1:])
        svg += f'<path d="{d}" stroke="#d64541" stroke-width="7" class="hd-stroke"/>'
    for nt in m.get("notes", []):
        svg += (f'<circle cx="{X(nt["x"])}" cy="{Y(nt["y"])}" r="10" fill="#141414"/>'
                f'<foreignObject x="{X(nt["x"]) + nt.get("dx", 16)}" y="{Y(nt["y"]) + nt.get("dy", -70)}" width="{nt.get("w", 330)}" height="160">'
                f'<div xmlns="http://www.w3.org/1999/xhtml" style="font:32px/1.1 var(--hand);color:var(--pen)">{rich(nt["text"])}</div></foreignObject>')
    return (f'<div class="fill" style="background:#fffdf6"></div>'
            f'<div class="abs" style="left:60px;right:60px;top:44px;font:{m.get("title_fs", 56)}px/1.1 var(--hand);color:#141414">{rich(m["title"])}</div>'
            f'<svg class="over" viewBox="0 0 {w} {h}">{svg}</svg>'
            f'<div class="abs" style="left:{L}px;right:70px;bottom:{70 if not m.get("bars") else 30}px;text-align:center;font:34px var(--hand)">{rich(m.get("xlabel", ""))}</div>'
            f'<div class="abs" style="left:46px;top:{(T + B) / 2}px;transform:translate(-50%,-50%) rotate(-90deg) translateY(36px);white-space:nowrap;font:34px var(--hand)">{rich(m.get("ylabel", ""))}</div>'
            + overlays(m, w, h) + '<div class="wm dark"></div>')


def f_headline(m, w, h):
    """Newspaper front page (size tall). paper, date, headline, sub, img, focus?, body? (two short columns of text), caption? (photo caption)."""
    body = m.get("body", "")
    return (f'<div class="fill" style="background:#f2ede1"></div><div class="abs" style="inset:40px 50px">'
            f'<div style="text-align:center;font:700 96px/1 var(--serif);letter-spacing:-.01em;border-bottom:3px double #222;padding-bottom:10px">{rich(m["paper"])}</div>'
            f'<div style="display:flex;justify-content:space-between;font:500 20px var(--cond);text-transform:uppercase;letter-spacing:.14em;border-bottom:2px solid #222;padding:8px 0">'
            f'<span>{rich(m["date"])}</span><span>Late edition · ₹5</span></div>'
            f'<div style="font:{m.get("fs", 84)}px/.98 var(--impact);text-transform:uppercase;margin:22px 0 12px;letter-spacing:.005em">{rich(m["headline"])}</div>'
            f'<div style="font:italic 400 32px/1.25 var(--serif);margin-bottom:20px;color:#333">{rich(m["sub"])}</div>'
            f'<div style="position:relative;overflow:hidden;height:{m.get("img_h", 520)}px;filter:grayscale(1) contrast(1.15) sepia(.15)">{photo(m["img"], m.get("focus"), zoom=m.get("zoom"))}</div>'
            + (f'<div style="font:italic 19px var(--serif);color:#444;margin-top:6px">{rich(m["caption"])}</div>' if m.get("caption") else "")
            + (f'<div style="columns:2;column-gap:36px;column-rule:1px solid #999;font:400 23px/1.4 var(--serif);text-align:justify;margin-top:16px;color:#222">{rich(body)}</div>' if body else "")
            + "</div>" + overlays(m, w, h) + '<div class="wm dark"></div>')


def f_quote(m, w, h):
    """Big inspirational quote with a photo. img, focus?, quote, by, look: dark|light."""
    dark = m.get("look", "dark") == "dark"
    return (photo(m["img"], m.get("focus"), style="filter:grayscale(.35) brightness(.55)" if dark else "")
            + f'<div class="fill" style="background:linear-gradient(90deg,{"rgba(5,5,10,.92)" if dark else "rgba(255,253,246,.96)"} 0%,{"rgba(5,5,10,.6)" if dark else "rgba(255,253,246,.75)"} 55%,transparent 80%)"></div>'
            f'<div class="abs" style="left:70px;width:{m.get("qw", 640)}px;top:50%;transform:translateY(-50%);color:{"#fff" if dark else "#111"}">'
            f'<div style="font:400 180px/.6 var(--serif);color:var(--yellow);height:70px">“</div>'
            f'<div style="font:italic 400 {m.get("fs", 58)}px/1.16 var(--serif)">{rich(m["quote"])}</div>'
            f'<div style="font:600 26px var(--cond);letter-spacing:.22em;text-transform:uppercase;margin-top:34px;color:{"#e8c85a" if dark else "#7a5b00"}">— {rich(m["by"])}</div></div>'
            + overlays(m, w, h) + f'<div class="wm {"light" if dark else "dark"}"></div>')


def f_chat(m, w, h):
    """Group chat. title (group name), messages [[who, text]] — who 'me' is right-aligned; 'sys' is a centered system line. caption?"""
    av = {"me": "face-10"}
    rows = ""
    for who, text in m["messages"]:
        if who == "sys":
            rows += f'<div style="text-align:center;margin:12px 0"><span style="background:#e2ddd0;color:#555;font:500 21px var(--sans);padding:6px 16px;border-radius:12px">{rich(text)}</span></div>'
            continue
        me = who == "me"
        rows += (f'<div style="display:flex;justify-content:{"flex-end" if me else "flex-start"};margin:12px 0">'
                 f'<div style="max-width:76%;background:{"#d9fdd3" if me else "#fff"};border-radius:18px;padding:12px 18px 14px;box-shadow:0 1px 1px rgba(0,0,0,.15);font:400 29px/1.32 var(--sans)">'
                 + ("" if me else f'<div style="font:700 22px var(--sans);color:{["#c0392b", "#2d6cdf", "#8e44ad", "#16a085", "#d35400"][sum(map(ord, who)) % 5]};margin-bottom:2px">{rich(who)}</div>')
                 + f'{rich(text)}</div></div>')
    cap = f'<div style="background:#fff;padding:26px 40px;font:700 40px/1.2 var(--sans)">{rich(m["caption"])}</div>' if m.get("caption") else ""
    return (f'<div class="fill" style="background:#efe7dd"></div><div class="abs" style="inset:0;display:flex;flex-direction:column">{cap}'
            f'<div style="background:#1f6f5c;color:#fff;padding:20px 30px;display:flex;align-items:center;gap:18px">'
            f'<div style="width:60px;height:60px;border-radius:50%;background:#e8c85a;color:#1f2328;font:800 26px/60px var(--sans);text-align:center">OS</div>'
            f'<div><div style="font:700 30px var(--sans)">{rich(m["title"])}</div><div style="font:400 20px var(--sans);opacity:.8">{rich(m.get("members", "CR, Trideep, +61 others"))}</div></div></div>'
            f'<div style="padding:18px 34px;flex:1">{rows}</div></div>' + overlays(m, w, h) + '<div class="wm dark"></div>')


def f_tierlist(m, w, h):
    """Tier list. title, tiers [[tier, [items]]] (items are short text chips)."""
    cols = {"S": "#ff7f7f", "A": "#ffbf7f", "B": "#ffdf7f", "C": "#bfff7f", "D": "#7fbfff", "F": "#c39bd3"}
    n = len(m["tiers"]); top = 120; rh = (h - top - 30) / n
    out = f'<div class="fill" style="background:#1a1a1d"></div><div class="abs" style="left:30px;right:30px;top:24px;font:800 52px var(--sans);color:#fff">{rich(m["title"])}</div>'
    for i, (t, items) in enumerate(m["tiers"]):
        chips = "".join(f'<span style="background:#f3f3f3;color:#111;font:600 26px/1.15 var(--sans);padding:10px 14px;border-radius:6px;margin:6px">{rich(x)}</span>' for x in items)
        out += (f'<div class="abs" style="left:30px;right:30px;top:{top + i * rh}px;height:{rh - 6}px;display:flex;background:#2b2b31">'
                f'<div style="width:130px;flex:none;background:{cols.get(t, "#ddd")};font:800 54px var(--sans);display:flex;align-items:center;justify-content:center">{rich(t)}</div>'
                f'<div style="display:flex;flex-wrap:wrap;align-items:center;align-content:center;padding:6px 10px">{chips}</div></div>')
    return out + overlays(m, w, h) + '<div class="wm light"></div>'


def f_starter(m, w, h):
    """Starter pack. title, items [[emoji, label]] (6 or 8 work best), img? (cut-* sticker placed in the grid as the last item)."""
    items = m["items"]
    cells = "".join(f'<div style="background:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:14px;text-align:center">'
                    f'<div style="font-size:{m.get("emoji_fs", 110)}px;line-height:1.1">{e}</div><div style="font:30px/1.15 var(--hand);margin-top:10px">{rich(l)}</div></div>' for e, l in items)
    if m.get("img"):
        cells += f'<div style="background:#fff;position:relative;overflow:hidden"><img src="{img(m["img"])}" style="position:absolute;bottom:-4px;left:50%;transform:translateX(-50%);height:104%"></div>'
    n = len(items) + (1 if m.get("img") else 0)
    cols = 3 if n in (6, 9) else 4 if n in (8, 12) else 3
    return (f'<div class="fill" style="background:#111"></div><div class="abs" style="left:0;right:0;top:0;height:130px;display:flex;align-items:center;justify-content:center;font:800 56px var(--sans);color:#fff;text-align:center;padding:0 30px">{rich(m["title"])}</div>'
            f'<div class="abs" style="left:6px;right:6px;top:130px;bottom:6px;display:grid;grid-template-columns:repeat({cols},1fr);gap:6px">{cells}</div>'
            + overlays(m, w, h) + '<div class="wm dark"></div>')


def f_slide(m, w, h):
    """Trideep presenting your slide (size slide). title, bullets? [..], kicker?, img default stage-6-blank, plus labels/arrows/spinner.
    The empty slide area is the left third of the photo."""
    bl = "".join(f'<li style="margin:6px 0">{rich(b)}</li>' for b in m.get("bullets", []))
    return (photo(m.get("img", "stage-6-blank"), "50% 50%") +
            f'<div class="abs" style="left:5.2%;top:{m.get("top", 19)}%;width:{m.get("tw", 34)}%;color:#151527;z-index:5">'
            + (f'<div style="font:600 22px var(--mono);letter-spacing:.06em;color:#24245a;margin-bottom:10px">{rich(m["kicker"])}</div>' if m.get("kicker") else "")
            + f'<div style="font:600 {m.get("fs", 64)}px/1.06 var(--sans);letter-spacing:-.01em">{rich(m["title"])}</div>'
            + (f'<ul style="font:500 {m.get("bfs", 28)}px/1.3 var(--sans);margin:22px 0 0 30px">{bl}</ul>' if bl else "")
            + "</div>" + overlays(m, w, h) + '<div class="wm light"></div>')


def f_iceberg(m, w, h):
    """Iceberg chart (size tall). title, levels [[label, [items]]] from surface to abyss (4-5 levels)."""
    n = len(m["levels"]); top = 250; lh = (h - top) / n
    out = (f'<div class="fill" style="background:linear-gradient(180deg,#bfe6ff 0,#bfe6ff {top}px,#3f8fc9 {top}px,#0b2a4a 70%,#02060d 100%)"></div>'
           f'<div class="abs" style="left:0;right:0;top:30px;text-align:center;font:800 54px/1.1 var(--sans);color:#0b2a4a;padding:0 40px">{rich(m["title"])}</div>'
           f'<svg class="over" style="z-index:1" viewBox="0 0 {w} {h}"><path d="M{w / 2 - 120},{top} L{w / 2 - 40},{top - 110} L{w / 2 + 30},{top - 70} L{w / 2 + 70},{top - 130} L{w / 2 + 150},{top} Z" fill="#fff" stroke="#9cc" stroke-width="3"/>'
           f'<path d="M{w / 2 - 120},{top} L{w * .12},{top + lh * 1.3} L{w * .06},{h * .72} L{w * .3},{h - 40} L{w * .7},{h - 30} L{w * .93},{h * .7} L{w * .86},{top + lh} L{w / 2 + 150},{top} Z" fill="rgba(255,255,255,.18)"/></svg>')
    for i, (lab, items) in enumerate(m["levels"]):
        y = top + i * lh
        light = i < n / 2
        out += (f'<div class="abs" style="left:0;right:0;top:{y}px;height:{lh}px;border-top:2px dashed rgba(255,255,255,.35);z-index:2;padding:14px 40px">'
                f'<div style="font:600 18px var(--mono);letter-spacing:.2em;text-transform:uppercase;color:{"#e9f6ff" if light else "#7fa8c9"}">{rich(lab)}</div>'
                f'<div style="display:flex;flex-wrap:wrap;gap:8px 26px;justify-content:center;margin-top:8px;font:600 {m.get("fs", 30)}px/1.2 var(--sans);color:#fff;text-shadow:0 2px 6px rgba(0,0,0,.4)">'
                + "".join(f"<span>{rich(x)}</span>" for x in items) + "</div></div>")
    return out + overlays(m, w, h) + '<div class="wm light"></div>'


def f_wanted(m, w, h):
    """Wild-west WANTED poster (size tall). img (face-*), name, crime, reward, sub? """
    return (f'<div class="fill" style="background:#3b2a1c"></div>'
            f'<div class="abs" style="inset:44px;background:radial-gradient(circle at 50% 40%,#f4e2b8,#e2c48a 70%,#c9a465);box-shadow:inset 0 0 80px rgba(80,40,0,.55);padding:40px 60px;text-align:center;color:#2b1b0e">'
            f'<div style="font:400 160px/1 var(--serif);font-weight:700;letter-spacing:.04em">WANTED</div>'
            f'<div style="font:600 34px var(--cond);letter-spacing:.3em;text-transform:uppercase;margin:6px 0 24px">{rich(m.get("sub", "dead or alive (preferably zombie)"))}</div>'
            f'<div style="margin:0 auto;width:540px;height:540px;border:8px solid #2b1b0e;overflow:hidden;filter:sepia(.85) contrast(1.15)"><img src="{img(m["img"])}" style="width:100%;height:100%;object-fit:cover"></div>'
            f'<div style="font:700 70px/1.05 var(--serif);margin-top:26px">{rich(m["name"])}</div>'
            f'<div style="font:400 30px/1.3 var(--serif);margin-top:12px">{rich(m["crime"])}</div>'
            f'<div style="font:700 50px var(--impact);letter-spacing:.04em;margin-top:22px">REWARD: {rich(m["reward"])}</div></div>'
            + overlays(m, w, h) + '<div class="wm light"></div>')


def f_receipt(m, w, h):
    """Thermal receipt. shop, items [[name, price]], total, foot?, caption?"""
    rows = "".join(f'<div style="display:flex;justify-content:space-between;gap:20px"><span>{rich(a)}</span><span style="white-space:nowrap">{rich(b)}</span></div>' for a, b in m["items"])
    return (f'<div class="fill" style="background:{m.get("bg", "#2d3436")}"></div>'
            + (f'<div class="abs impact" style="top:34px;left:40px;right:40px;font-size:58px">{rich(m["caption"])}</div>' if m.get("caption") else "")
            + f'<div class="abs" style="left:50%;transform:translateX(-50%) rotate(-2deg);top:{m.get("top", 150)}px;width:600px;background:#fbfbf7;padding:40px 40px 50px;'
            f'font:25px/1.55 var(--mono);color:#222;box-shadow:0 24px 40px rgba(0,0,0,.45);'
            f'-webkit-mask:linear-gradient(#000,#000) top/100% calc(100% - 14px) no-repeat,conic-gradient(from -45deg at bottom,#0000,#000 1deg 89deg,#0000 90deg) bottom/28px 14px repeat-x">'
            f'<div style="text-align:center;font-weight:700;font-size:30px">{rich(m["shop"])}</div><div style="text-align:center;color:#777;margin-bottom:16px">{rich(m.get("sub", "PID 1, Kernel Road, Ring 0"))}</div>'
            f'<div style="border-top:2px dashed #999;border-bottom:2px dashed #999;padding:14px 0">{rows}</div>'
            f'<div style="display:flex;justify-content:space-between;font-weight:700;font-size:32px;margin-top:12px"><span>TOTAL</span><span>{rich(m["total"])}</span></div>'
            + (f'<div style="text-align:center;margin-top:20px;color:#555">{rich(m["foot"])}</div>' if m.get("foot") else "")
            + '<div style="margin-top:20px;height:60px;background:repeating-linear-gradient(90deg,#222 0 3px,transparent 3px 6px,#222 6px 7px,transparent 7px 11px)"></div></div>'
            + overlays(m, w, h) + '<div class="wm light"></div>')


def f_big(m, w, h):
    """Pure typography poster. text, kicker?, foot?, theme: yellow|blue|dark|claude|paper, fs?, font: sans|serif|impact|hand|mono."""
    th = {"yellow": ("#e8c85a", "#1f2328"), "blue": ("#4d80e6", "#fff"), "dark": ("#141416", "#f4efe6"), "claude": ("#d97757", "#fff8f0"), "paper": ("#f4efe6", "#1f2328")}[m.get("theme", "yellow")]
    fam = {"sans": "800 {}px/1.0 var(--sans)", "serif": "italic 400 {}px/1.02 var(--serif)", "impact": "{}px/0.95 var(--impact)", "hand": "{}px/1.1 var(--hand)", "mono": "{}px/1.25 var(--mono)"}[m.get("font", "sans")]
    return (f'<div class="fill" style="background:{th[0]}"></div><div class="abs" style="inset:80px;display:flex;flex-direction:column;justify-content:center;color:{th[1]}">'
            + (f'<div style="font:600 26px var(--mono);letter-spacing:.14em;text-transform:uppercase;opacity:.8;margin-bottom:30px">{rich(m["kicker"])}</div>' if m.get("kicker") else "")
            + f'<div style="font:{fam.format(m.get("fs", 110))};letter-spacing:-.02em">{rich(m["text"])}</div>'
            + (f'<div style="font:500 30px/1.3 var(--sans);margin-top:40px;opacity:.85">{rich(m["foot"])}</div>' if m.get("foot") else "")
            + "</div>" + overlays(m, w, h) + f'<div class="wm {"light" if th[1] != "#1f2328" else "dark"}"></div>')


def f_sticker(m, w, h):
    """Cutout sticker on a coloured or drawn background. img (cut-*), top?, bottom?, bg? (css), side: left|right|center, labels/arrows (use a label with kind "bubble" for speech)."""
    side = m.get("side", "center")
    pos = {"left": "left:-30px", "right": "right:-30px", "center": "left:50%;transform:translateX(-50%)"}[side]
    sticker = (f'<img src="{img(m["img"])}" class="abs" style="{pos};bottom:-10px;height:{m.get("img_h", 74)}%;z-index:5;'
               f'filter:drop-shadow(7px 0 0 #fff) drop-shadow(-7px 0 0 #fff) drop-shadow(0 -7px 0 #fff) drop-shadow(0 7px 0 #fff) drop-shadow(0 20px 30px rgba(0,0,0,.45))">')
    out = f'<div class="fill" style="background:{m.get("bg", "radial-gradient(circle at 50% 70%,#ffe07a,#e8a83a)")}"></div>'
    if m.get("rays", True):
        out += '<div class="fill" style="background:repeating-conic-gradient(from 0deg at 50% 78%,rgba(255,255,255,.18) 0 8deg,transparent 8deg 20deg)"></div>'
    out += sticker
    if m.get("top"): out += f'<div class="abs" style="top:40px;left:50px;right:50px;font:800 {m.get("fs", 62)}px/1.08 var(--sans);color:{m.get("color", "#1f2328")};z-index:6;letter-spacing:-.02em;text-align:{m.get("align", "left")}">{rich(m["top"])}</div>'
    if m.get("bottom"): out += f'<div class="abs impact" style="bottom:36px;left:40px;right:40px;font-size:{m.get("fs", 62)}px;z-index:6">{rich(m["bottom"])}</div>'
    return out + overlays(m, w, h) + '<div class="wm dark"></div>'


def ransom_text(text, rng, fs=72):
    """Each letter cut from a different magazine: random font, paper, tilt."""
    fonts = ["900 {s}px var(--sans)", "{s}px var(--impact)", "700 {s}px var(--serif)", "italic 400 {s}px var(--serif)",
             "500 {s}px var(--mono)", "{s}px var(--hand)", "800 {s}px var(--cond)"]
    papers = [("#fff", "#111"), ("#f6e27a", "#111"), ("#111", "#fff"), ("#e9e2cf", "#222"), ("#d64541", "#fff"),
              ("#4d80e6", "#fff"), ("#fdf6e3", "#a33"), ("#2f9e66", "#fff"), ("#ffd1dc", "#222")]
    out = []
    for word in str(text).split(" "):
        letters = ""
        for ch in word:
            if ch == "\n":
                continue
            f = rng.choice(fonts).format(s=int(fs * rng.uniform(.82, 1.12)))
            bg, fg = rng.choice(papers)
            letters += (f'<span style="display:inline-block;font:{f};background:{bg};color:{fg};padding:.04em .12em;margin:0 2px;'
                        f'transform:rotate({rng.uniform(-7, 7):.1f}deg) translateY({rng.uniform(-5, 5):.0f}px);box-shadow:2px 3px 0 rgba(0,0,0,.28);line-height:1.05;'
                        f'text-transform:{rng.choice(["none", "uppercase", "none"])}">{html.escape(ch)}</span>')
        out.append(f'<span style="display:inline-block;white-space:nowrap;margin:0 {int(fs * .42)}px {int(fs * .14)}px 0">{letters}</span>')
    return "".join(out)


def f_ransom(m, w, h):
    """Ransom note made of cut-out magazine letters. lines [text] (one per line, keep each short), sub? (typed note under it),
    img? (cut-* or face-* taped on), img_side: left|right, bg?: cork|dark|paper, fs? (letter size, default 92)."""
    rng = random.Random(m["id"])
    bg = {"cork": "radial-gradient(circle at 30% 20%,#d9a86c,#b98547)", "dark": "#1c1c20", "paper": "#efe9dc"}[m.get("bg", "cork")]
    lines = "".join(f'<div style="margin:10px 0">{ransom_text(l, rng, m.get("fs", 92))}</div>' for l in m["lines"])
    pic = ""
    if m.get("img"):
        side = m.get("img_side", "right")
        pic = (f'<div class="abs" style="{side}:60px;bottom:70px;width:{m.get("img_w", 300)}px;transform:rotate({rng.uniform(-6, 6):.1f}deg);z-index:3;'
               f'background:#fff;padding:14px 14px 40px;box-shadow:0 14px 24px rgba(0,0,0,.35)"><img src="{img(m["img"])}" style="width:100%;display:block">'
               f'<div style="position:absolute;top:-18px;left:50%;width:140px;height:38px;transform:translateX(-50%) rotate(-4deg);background:rgba(240,230,180,.75)"></div></div>')
    sub = (f'<div style="display:inline-block;margin-top:34px;background:#fff;font:400 27px/1.4 var(--mono);color:#222;padding:14px 20px;'
           f'transform:rotate(-1deg);box-shadow:3px 4px 0 rgba(0,0,0,.25)">{rich(m["sub"])}</div>') if m.get("sub") else ""
    grain = '<div class="fill" style="background:repeating-radial-gradient(circle at 20% 30%,rgba(0,0,0,.04) 0 2px,transparent 2px 5px)"></div>' if m.get("bg", "cork") == "cork" else ""
    return (f'<div class="fill" style="background:{bg}"></div>{grain}'
            f'<div class="abs" style="left:60px;right:60px;top:{m.get("top", 70)}px;z-index:2">{lines}{sub}</div>{pic}'
            + overlays(m, w, h) + f'<div class="wm {"light" if m.get("bg") == "dark" else "dark"}"></div>')


def torn(rng, n=28, amp=2.2):
    """clip-path polygon with ragged edges (percent units)."""
    pts = []
    for i in range(n): pts.append((i * 100 / n, rng.uniform(0, amp)))
    for i in range(n): pts.append((100 - rng.uniform(0, amp), i * 100 / n))
    for i in range(n): pts.append((100 - i * 100 / n, 100 - rng.uniform(0, amp)))
    for i in range(n): pts.append((rng.uniform(0, amp), 100 - i * 100 / n))
    return "polygon(" + ",".join(f"{x:.1f}% {y:.1f}%" for x, y in pts) + ")"


def f_zine(m, w, h):
    """Zine collage: torn photo on kraft paper with tape, a cut-out title and handwritten notes.
    img, focus?, zoom?, title (ransom letters), notes [{text, x, y, rot}] (handwriting, percent), stamp? (red rubber-stamp text, top right of the photo; stamp_top/stamp_right in percent move it),
    photo_box? [left, top, width, height] in percent (default 8, 26, 84, 56)."""
    rng = random.Random(m["id"])
    L, T, W, H = m.get("photo_box", [8, 26, 84, 56])
    tape = lambda x, y, r: f'<div class="abs" style="left:{x}%;top:{y}%;width:150px;height:42px;background:rgba(244,236,200,.82);transform:translate(-50%,-50%) rotate({r}deg);z-index:4;box-shadow:0 1px 2px rgba(0,0,0,.2)"></div>'
    notes = "".join(f'<div class="abs" style="left:{n["x"]}%;top:{n["y"]}%;transform:translate(-50%,-50%) rotate({n.get("rot", 0)}deg);z-index:5;'
                    f'font:{n.get("size", 40)}px/1.1 var(--hand);color:{n.get("color", "#1d2b8f")};text-align:center;max-width:{n.get("w", 420)}px">{rich(n["text"])}</div>' for n in m.get("notes", []))
    stamp = (f'<div class="abs" style="right:{m.get("stamp_right", 9)}%;top:{m.get("stamp_top", T + 4)}%;z-index:6;transform:rotate(-12deg);background:rgba(255,250,240,.55);border:6px solid rgba(200,30,30,.8);color:rgba(200,30,30,.85);'
             f'font:40px/1 var(--impact);letter-spacing:.08em;padding:12px 20px;text-transform:uppercase;border-radius:8px">{rich(m["stamp"])}</div>') if m.get("stamp") else ""
    return (f'<div class="fill" style="background:linear-gradient(135deg,#c9a77c,#b58e60)"></div>'
            f'<div class="fill" style="background:repeating-linear-gradient(45deg,rgba(255,255,255,.04) 0 3px,transparent 3px 9px)"></div>'
            f'<div class="abs" style="left:{L}%;top:{T}%;width:{W}%;height:{H}%;clip-path:{torn(rng)};z-index:2;background:#fff;padding:14px;'
            f'transform:rotate({rng.uniform(-2.5, 2.5):.1f}deg)"><div style="position:relative;width:100%;height:100%;overflow:hidden">{photo(m["img"], m.get("focus"), zoom=m.get("zoom"))}</div></div>'
            + tape(L + 4, T + 1, -35) + tape(L + W - 4, T + 1, 32)
            + f'<div class="abs" style="left:50px;right:50px;top:{m.get("title_top", 40)}px;z-index:3;text-align:center">{ransom_text(m["title"], rng, m.get("fs", 60))}</div>'
            + notes + stamp + overlays(m, w, h) + '<div class="wm dark"></div>')


FORMATS = {k[2:]: v for k, v in globals().items() if k.startswith("f_")}


def page(m):
    w, h = SIZES[m.get("size", "sq")]
    inner = FORMATS[m["format"]](m, w, h)
    inner = inner.replace('<div class="wm light"></div>', f'<div class="wm light">#{m["id"]}</div>').replace(
        '<div class="wm dark"></div>', f'<div class="wm dark">#{m["id"]}</div>')
    return (f'<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="../meme.css"></head>'
            f'<body><div class="meme" style="width:{w}px;height:{h}px">{inner}</div></body></html>'), w, h


# Tags for the hall page: OS concepts found in the meme text, plus a style tag and "trideep" when his photo is in it.
CONCEPTS = [
    ("system calls", r"syscall|system call|\btrap|strace|mode bit|kernel mode|user mode|ring 0|privileged"),
    ("kernel design", r"monolithic|microkernel|layered|hybrid|loadable module"),
    ("security", r"security|authenticat|proxy|permission|password"),
    ("virtual machines", r"hypervisor|virtual machine|\bvms?\b|guest os"),
    ("types of OS", r"\bbatch\b|time-sharing|real-time|embedded|generation|mobile os|distributed"),
    ("processes", r"kill|stopped responding|process state|\bpcb\b|context switch|fork|zombie|orphan|exec|\bpid\b|ready queue"),
    ("threads", r"thread"),
    ("CPU scheduling", r"schedul|migration|load balanc|processor affinity|fcfs|\bsjf\b|srtf|round robin|quantum|convoy|aging|starv|\bedf\b|rate monotonic|gantt|mlfq|multilevel|turnaround|response time|time slice"),
    ("race conditions", r"race condition|count\+\+|critical section|atomic|lost update"),
    ("locks & semaphores", r"semaphore|mutex|\blocks?\b|test-and-set|peterson|spinlock|busy.wait|\bmonitor|condition variable|wait\(\)|signal\(\)"),
    ("classic sync problems", r"producer|consumer|bounded buffer|readers|writers|philosopher|barber"),
    ("message passing", r"message passing|mailbox|send\(|receive|\bpipe|\bipc\b"),
    ("deadlock", r"deadlock|beautiful cycle|coffman|circular wait|hold and wait|banker|safe state|unsafe|wait-for|livelock|ostrich"),
    ("memory", r"address|segmentation fault|null pointer|stack overflow|cache miss|cold cache|\bmmu\b|limit register|base register|fragmentation|compaction|first.fit|best.fit|worst.fit|heap|stack grows|out of memory|oom"),
    ("paging", r"\bpages?\b|page fault|page table|\btlb\b|\bframes?\b|virtual memory|thrash|working set|dirty|belady|\blru\b|\bfifo\b|second chance|\bnru\b|swap|copy-on-write|demand paging"),
    ("I/O", r"interrupt|polling|\bdma\b|driver|spool|i/o"),
    ("disks", r"\bdisk|seek|sstf|\bscan\b|c-scan|c-look|look algorithm|cylinder|raid|bad block|boot block|sector"),
    ("file systems", r"access method|sequential access|direct access|\bfiles?\b|inode|director|\bfat\b|hard link|soft link|symlink|bit vector|allocation|/dev"),
]
STYLE = {"stage": "photo caption", "poster": "movie poster", "card": "trading card", "wanted": "wanted poster", "headline": "newspaper",
         "quote": "quote", "sticker": "sticker", "slide": "keynote", "duo": "nah / yeah", "post": "social post", "zine": "cut & paste",
         "ransom": "cut & paste", "chat": "group chat", "terminal": "terminal", "spinner": "terminal", "notebook": "handwritten",
         "scroll": "handwritten", "chart": "graph", "big": "typography", "label": "parody", "receipt": "parody", "dialog": "error box",
         "tierlist": "tier list", "iceberg": "iceberg", "brain": "galaxy brain", "starter": "starter pack"}


def tags_for(m):
    text = json.dumps({k: v for k, v in m.items() if k not in ("id", "format", "group", "img", "media", "_wh")}, ensure_ascii=False).lower()
    hits = sorted(((len(re.findall(rx, text)), t) for t, rx in CONCEPTS), reverse=True)
    out = [t for n, t in hits if n][:3]
    out += m.get("tags", [])  # a spec may add its own
    out.append(STYLE.get(m["format"], m["format"]))
    if re.search(r'"(stage|cut|face)-', json.dumps(m)): out.append("trideep")
    return list(dict.fromkeys(out))


def main(prefixes):
    from playwright.sync_api import sync_playwright
    from PIL import Image
    import io
    specs = []
    for f in sorted((ROOT / "specs").glob("*.json")):
        for m in json.loads(f.read_text()):
            m["group"] = f.stem
            specs.append(m)
    ids = [m["id"] for m in specs]
    dup = {i for i in ids if ids.count(i) > 1}
    assert not dup, f"duplicate ids: {dup}"
    todo = [m for m in specs if not prefixes or any(m["id"].startswith(p) for p in prefixes)]
    BUILD.mkdir(exist_ok=True)
    bad = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        for m in todo:
            try:
                doc, w, h = page(m)
            except Exception as e:  # a broken spec should not stop the batch
                bad.append((m["id"], repr(e))); continue
            f = BUILD / f'{m["id"]}.html'
            f.write_text(doc)
            pg.set_viewport_size({"width": w, "height": h})
            pg.goto(f.as_uri())
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(60)
            over = pg.evaluate("""() => [...document.querySelectorAll('.meme *')].filter(e => {
                const r = e.getBoundingClientRect(); return e.children.length === 0 && e.textContent.trim() &&
                (e.scrollWidth > e.clientWidth + 2 || e.scrollHeight > e.clientHeight + 2) && getComputedStyle(e).overflow === 'hidden'}).length""")
            png = pg.locator(".meme").screenshot()
            d = OUT / m["group"]
            d.mkdir(parents=True, exist_ok=True)
            Image.open(io.BytesIO(png)).convert("RGB").save(d / f'{m["id"]}.webp', quality=80, method=6)
            m["_wh"] = (w, h)
            print(m["id"], "ok" + (f" (overflow {over})" if over else ""))
        b.close()
    # index of everything that has an image on disk
    index = []
    for m in specs:
        f = OUT / m["group"] / f'{m["id"]}.webp'
        if f.exists():
            w, h = SIZES[m.get("size", "sq")]
            index.append({"id": m["id"], "group": m["group"], "title": m["hall"], "alt": m.get("alt", m["hall"]),
                          "src": f"memes/{m['group']}/{m['id']}.webp", "w": w, "h": h, "format": m["format"], "tags": tags_for(m)})
    (OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")))
    print(f"{len(todo) - len(bad)} rendered, {len(index)} in index")
    for i, e in bad: print("FAILED", i, e)


if __name__ == "__main__":
    main(sys.argv[1:])
