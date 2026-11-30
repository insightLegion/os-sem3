"""Unit 6: I/O, file and disk management. Builds docs/slides/unit6.pptx + .pdf (at most 50 compact slides).
Every number on a slide is computed here. Long worked numericals live in assignments/unit6.py.

Gap check (Nov 2026). Sources: syllabus unit 6, teacher's Unit 6/7 slides and File and I/O L2/L3,
Silberschatz 9e ch. 10-13, Tanenbaum 4e ch. 4-5, Stallings ch. 11-12, lab sheets (Assignment 1: ls -l, chmod, ln, df).
Missing or thin before, and where each is now covered (deck slide or assignment question):
  - plain-language analogies                      -> 4 explain slides + "In plain words" lines on other slides
  - polling vs interrupt vs DMA CPU-cost numerical -> "Three ways to do I/O" (result) + assignment B1 (full working)
  - interrupt details (IRQ, vector, maskable/NMI)  -> "Programmed I/O vs interrupt-driven I/O"
  - blocking / non-blocking / asynchronous I/O     -> "Blocking ... and buffering"
  - buffering, caching, spooling; kernel I/O subsystem; /dev files -> three slides + assignment A3, B2
  - disk capacity, sequential vs random access     -> "Disk access time" (results) + assignment B3, B4
  - SSD vs HDD and why scheduling differs; Linux schedulers -> "Then and now: HDD vs SSD", "Choosing an algorithm"
  - more disk-scheduling numericals (other direction, LOOK/C-LOOK, average, 5000 cylinders) -> "Worked example 2"
    + assignment B5-B7
  - open-file tables, protection (ACL, rwx), links, mounting, sharing and locking -> file slides
  - logical-to-physical mapping, FAT size, inode offset / index blocks, bit-vector numericals -> allocation slides
    (results) + assignment B8-B12
  - RAID capacity, XOR parity, MTTDL; journaling and fsck; FAT32/exFAT/NTFS/ext4; MBR vs GPT, boot -> disk slides
    + assignment B13, C2
  - lab: ls -l bits, chmod and umask, file/disk commands, disk-scheduling simulation -> "From the lab" + assignment B14
"""
import math, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from oslides import *  # noqa: F401,F403
from pptx.util import Pt, Inches
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

d = Deck(6, "I/O, File and Disk Management")


def img(name):
    for _ in range(8):  # Commons rate-limits the shared IP; retry
        try:
            return credit_and_path(d, name)
        except Exception:
            time.sleep(15)
    raise RuntimeError(name)


# ---------------- disk scheduling ----------------
def order(algo, q, head, lo=0, hi=199, up=True):
    """Service order (with the end cylinders the arm visits) for one request queue."""
    q = list(q)
    if algo == "fcfs":
        return q
    if algo == "sstf":
        out, h = [], head
        while q:
            n = min(q, key=lambda c: (abs(c - h), c)); q.remove(n); out.append(n); h = n
        return out
    below = sorted([c for c in q if c < head], reverse=True)
    above = sorted(c for c in q if c >= head)
    if algo == "scan":
        return (above + [hi] + below) if up else (below + [lo] + above)
    if algo == "look":
        return (above + below) if up else (below + above)
    if algo == "cscan":
        return (above + [hi, lo] + sorted(below)) if up else (below + [lo, hi] + sorted(above, reverse=True))
    if algo == "clook":
        return (above + sorted(below)) if up else (below + sorted(above, reverse=True))


def moves(path, head):
    out, h = [], head
    for c in path:
        out.append(abs(c - h)); h = c
    return out


Q, HEAD = [98, 183, 37, 122, 14, 124, 65, 67], 53
ALGOS = [("fcfs", True), ("sstf", True), ("scan", False), ("cscan", True), ("look", False), ("clook", True)]
PATHS = {a: order(a, Q, HEAD, up=u) for a, u in ALGOS}
TOT = {a: sum(moves(p, HEAD)) for a, p in PATHS.items()}
assert (TOT["sstf"], TOT["scan"], TOT["cscan"]) == (236, 236, 382)  # teacher's answers
assert TOT["fcfs"] == 640  # teacher's sheet prints 532: its sum omits the 122 -> 14 move of 108
Q2, H2 = [98, 137, 122, 183, 14, 133, 65, 78], 54
P2 = order("cscan", Q2, H2, up=False)
assert sum(moves(P2, H2)) == 387  # teacher's C-SCAN example
LABEL = {"fcfs": "FCFS", "sstf": "SSTF", "scan": "SCAN", "cscan": "C-SCAN", "look": "LOOK", "clook": "C-LOOK"}


def chart(name, path, head, queue, jumps=(), hi=199):
    """Head-movement chart in the textbook style; jumps = indexes of return sweeps (drawn dashed)."""
    fig, ax = plt.subplots(figsize=(6.5, 3.0), dpi=200)
    pts = [head] + path
    ys = list(range(len(pts)))
    for i in range(len(pts) - 1):
        dash = i + 1 in jumps
        ax.annotate("", xy=(pts[i + 1], ys[i + 1]), xytext=(pts[i], ys[i]),
                    arrowprops=dict(arrowstyle="-|>", lw=1.5 if dash else 2.2, ls="--" if dash else "-",
                                    color="#888888" if dash else "#F06E6E", mutation_scale=12))
    ax.plot(pts, ys, "o", color="black", ms=5)
    ticks = sorted(set([0, hi, head] + list(queue)))
    ax.set_xlim(-hi * 0.02, hi * 1.02); ax.set_ylim(len(pts) - 0.5, -0.6)
    ax.xaxis.tick_top(); ax.set_xticks(ticks)
    labs, prev = [], -99
    for tk in ticks:  # stagger labels of nearby cylinders so they do not overlap
        close = tk - prev < 14 * hi / 199 and not (labs and labs[-1].endswith("\n"))
        labs.append(f"{tk}\n" if close else str(tk)); prev = tk
    ax.set_xticklabels(labs)
    ax.tick_params(axis="x", labelsize=12)
    for lab in ax.get_xticklabels():
        if lab.get_text() == str(head):
            lab.set_fontweight("bold")
    ax.set_yticks([])
    for sp in ("left", "right", "bottom"):
        ax.spines[sp].set_visible(False)
    ax.grid(axis="x", color="#dddddd", lw=0.8)
    fig.tight_layout()
    out = ASSETS / f"unit6_{name}.png"
    fig.savefig(out); plt.close(fig)
    return out


def sum_line(path, head):
    m = moves(path, head)
    return " + ".join(map(str, m)) + f" = !!{sum(m)}!!"


def hb(b):
    for u, k in (("TB", 40), ("GB", 30), ("MB", 20), ("KB", 10)):
        if b >= 2 ** k:
            return f"{b / 2 ** k:g} {u}"
    return f"{b} B"


# ---------------- small drawing helpers ----------------
def cells(dd, s, x, y, w, h, labels, fills=None, size=16, font=SANS, vertical=True):
    for i, lab in enumerate(labels):
        f = fills[i] if fills else "white"
        if vertical:
            dd.box(s, x, y + i * h, w, h, lab, fill=f, size=size, font=font)
        else:
            dd.box(s, x + i * w, y, w, h, lab, fill=f, size=size, font=font)


def grid(dd, s, x0, y0, fills, labels=None, n=32, cols=8, cw=0.62, ch=0.5, size=12):
    """Disk blocks 0..n-1 as a grid; returns centre coordinates per block."""
    centre = {}
    for b in range(n):
        r, c = divmod(b, cols)
        x, y = x0 + c * cw, y0 + r * ch
        dd.box(s, x, y, cw, ch, (labels or {}).get(b, str(b)), fill=fills.get(b, "white"), size=size, lw=0.75)
        centre[b] = (x + cw / 2, y + ch / 2)
    return centre


def codebox(s, code, x, y, w, h, size=13):
    """Monospace block; a line containing !! is highlighted."""
    b = d.box(s, x, y, w, h, fill=CODEBG, line="light", lw=1)
    tf = b.text_frame
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = Inches(0.15); tf.margin_top = Inches(0.08)
    for i, ln in enumerate(code.strip("\n").split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run(); r.text = ln.replace("!!", "") or " "
        r.font.name, r.font.size, r.font.color.rgb = MONO, Pt(size), BLACK
        if "!!" in ln:
            r.font.color.rgb = ACCENT; r.font.bold = True
    return b


def bump(s, floor=12):
    """Scaled diagrams may shrink labels; keep every label at the floor size (credits excepted)."""
    for sh in list(s.shapes)[3:]:
        frames = [sh.text_frame] if sh.has_text_frame else []
        if sh.has_table:
            frames += [c.text_frame for r in sh.table.rows for c in r.cells]
        for tf in frames:
            if tf.text.startswith(("Image", "Images")):
                continue
            for p in tf.paragraphs:
                for r in p.runs:
                    if r.font.size and r.font.size.pt < floor:
                        r.font.size = Pt(floor)


def compose(title, parts, notes=None, credit=None, floor=12):
    """One slide from parts: (kind, x, y, w, h, payload[, options]).
    kinds: draw (full-slide drawing scaled into the box), img, items, head, text, table, code."""
    s = d.new(notes)
    d.heading(s, title)
    for p in parts:
        kind, x, y, w, h, a = p[:6]
        o = p[6] if len(p) > 6 else {}
        if kind == "draw":
            with d.region(s, x, y, w, h, src=o.get("src")):
                a(d, s)
        elif kind == "img":
            d.picture(s, a, x, y, w, h)
        elif kind == "items":
            d.bullet_block(s, a, x, y, w, h, size=o.get("size", 16), gap=o.get("gap", 3), numbered=o.get("numbered", False))
        elif kind == "head":
            d.text(s, a, x, y, w, h, size=o.get("size", 17), bold=True, align="c", color=o.get("color", BLACK))
        elif kind == "text":
            d.text(s, a, x, y, w, h, size=o.get("size", 15), align=o.get("align", "c"), color=o.get("color", BLACK),
                   anchor=o.get("anchor", "t"))
        elif kind == "table":
            d.table_at(s, a, x, y, w, h, size=o.get("size", 14), col_w=o.get("col_w"), hl=o.get("hl", ()),
                       align=o.get("align", "c"), mono=o.get("mono", False))
        elif kind == "code":
            codebox(s, a, x, y, w, h, size=o.get("size", 13))
    if credit:
        d.text(s, credit, 0.3, H - 0.42, 5.6, 0.32, size=10, color=GREY)
    bump(s, floor)
    return s


def credits(*crs):
    return "Images: " + "; ".join(c.replace("Image: ", "") for c in crs)


# ---------------- data used by the drawings ----------------
CONTIG = [("count", 0, 2), ("tr", 14, 3), ("mail", 19, 6), ("list", 28, 4), ("f", 6, 2)]
LINK = [9, 16, 1, 10, 25]
FAT = [217, 618, 339]
IDX, IDXB = [9, 16, 1, 10, 25], 19
BS, PS_ = 4096, 4
FREE = [2, 3, 4, 5, 8, 9, 10, 11, 12, 13, 17, 18, 25, 26, 27]
bits = "".join("1" if b in FREE else "0" for b in range(32))
runs_ = []
for b in FREE:
    if runs_ and runs_[-1][0] + runs_[-1][1] == b:
        runs_[-1][1] += 1
    else:
        runs_.append([b, 1])


# ======================= drawings (full-slide coordinates; compose() scales them) =======================
def bus(dd, s):
    devs = ["Monitor", "Keyboard", "USB drive", "Disk"]
    ctrls = ["Video\ncontroller", "Keyboard\ncontroller", "USB\ncontroller", "Disk\ncontroller"]
    dd.box(s, 0.8, 3.4, 1.6, 1.0, "CPU", fill="black", size=22)
    dd.box(s, 2.8, 3.4, 1.6, 1.0, "Memory", fill="light", size=20)
    for i, (dv, ct) in enumerate(zip(devs, ctrls)):
        x = 4.9 + i * 2.05
        dd.box(s, x, 3.4, 1.8, 1.0, ct, fill="pale", size=16)
        dd.box(s, x, 1.85, 1.8, 0.8, dv, size=17, shape="round")
        dd.arrow(s, x + 0.9, 3.4, x + 0.9, 2.65, width=2, both=True)
    dd.box(s, 0.8, 5.0, 12.0, 0.35, "system bus", fill="grey", size=14)
    for x in [1.6, 3.6] + [5.8 + i * 2.05 for i in range(4)]:
        dd.arrow(s, x, 4.4, x, 5.0, width=2, both=True)


def mmio(dd, s):
    dd.text(s, "separate I/O space", 0.8, 1.65, 5.5, 0.4, size=22, bold=True, align="c")
    dd.box(s, 1.3, 2.2, 2.0, 3.6, "memory\naddresses", fill="light", size=18)
    dd.box(s, 3.9, 2.2, 1.9, 1.4, "I/O ports\n0 … FFFF", fill="pale", size=18)
    dd.text(s, "IN / OUT", 3.9, 3.7, 1.9, 0.4, size=16, align="c", font=MONO)
    dd.text(s, "memory-mapped I/O", 7.0, 1.65, 5.5, 0.4, size=22, bold=True, align="c")
    dd.box(s, 8.75, 2.2, 2.0, 2.6, "memory\naddresses", fill="light", size=18)
    dd.box(s, 8.75, 4.8, 2.0, 1.0, "device\nregisters", fill="pale", size=18)
    dd.text(s, "one address space:\nload / store", 10.9, 4.8, 2.3, 1.0, size=15)


def irq(dd, s):
    dd.box(s, 1.0, 1.8, 3.6, 0.7, "CPU", fill="black", size=20)
    dd.box(s, 8.7, 1.8, 3.6, 0.7, "I/O controller", fill="pale", size=20)
    dd.line(s, 2.8, 2.5, 2.8, 6.0, color="grey", dash=True)
    dd.line(s, 10.5, 2.5, 10.5, 6.0, color="grey", dash=True)
    steps = [(2.9, "1  driver starts I/O (writes command)", True),
             (3.6, "2  CPU runs another process", None),
             (4.3, "3  device done: controller raises an interrupt", False),
             (5.0, "4  CPU saves state, runs the interrupt handler", None),
             (5.7, "5  handler moves data, wakes the process; CPU resumes", None)]
    for y, lab, to_dev in steps:
        if to_dev is True:
            dd.arrow(s, 2.8, y, 10.5, y, width=2)
        elif to_dev is False:
            dd.arrow(s, 10.5, y, 2.8, y, width=2, color="accent")
        dd.text(s, lab, 3.1, y - 0.45, 7.2, 0.4, size=17, align="c")


def dma(dd, s):
    dd.box(s, 0.6, 1.8, 1.8, 1.0, "CPU", fill="black", size=22)
    dd.box(s, 10.0, 1.7, 2.8, 1.9, "", fill="light")
    dd.text(s, "memory", 10.0, 1.72, 2.8, 0.4, size=16, align="c")
    dd.box(s, 10.3, 2.3, 2.2, 0.6, "buffer X", fill="pale", size=16)
    dd.box(s, 0.6, 3.75, 12.2, 0.3, "", fill="grey")
    dd.text(s, "memory bus", 5.4, 3.37, 2.4, 0.4, size=14, color=GREY, align="c")
    dd.box(s, 4.6, 4.6, 3.2, 1.0, "DMA controller", fill="paleblue", size=18)
    dd.box(s, 9.2, 4.6, 2.6, 1.0, "disk controller", fill="pale", size=17)
    dd.box(s, 9.6, 5.85, 0.8, 0.55, "", shape="can", fill="light")
    dd.box(s, 10.6, 5.85, 0.8, 0.55, "", shape="can", fill="light")
    dd.arrow(s, 1.5, 2.8, 1.5, 3.75, width=2)
    dd.text(s, "1, 2", 1.6, 3.0, 0.8, 0.4, size=18, bold=True, color=ACCENT)
    dd.arrow(s, 9.2, 5.1, 7.8, 5.1, width=2)
    dd.text(s, "3, 4", 8.1, 4.65, 0.8, 0.4, size=18, bold=True, color=ACCENT)
    dd.arrow(s, 6.2, 4.6, 11.4, 3.0, width=2, color="accent")
    dd.text(s, "5", 8.9, 3.85, 0.5, 0.4, size=18, bold=True, color=ACCENT)
    dd.arrow(s, 4.6, 5.1, 2.0, 2.8, width=2, dash=True)
    dd.text(s, "6 interrupt", 2.2, 4.6, 1.8, 0.4, size=17, bold=True, color=ACCENT)


def layers(dd, s):
    rows = [("User-level I/O software", "library calls, spooling", "white"),
            ("Device-independent OS software", "naming, protection, buffering, block size", "pale"),
            ("Device drivers", "set up device registers, check status", "pale"),
            ("Interrupt handlers", "wake the driver when I/O completes", "pale"),
            ("Hardware", "controllers and devices", "light")]
    for i, (name, job, fill) in enumerate(rows):
        y = 1.75 + i * 0.85
        dd.box(s, 2.0, y, 4.6, 0.72, name, fill=fill, size=19, bold=i == 0)
        dd.text(s, job, 7.0, y + 0.13, 6.0, 0.5, size=18, color=GREY)
    dd.arrow(s, 1.4, 1.85, 1.4, 5.8, width=3)
    dd.text(s, "I/O\nrequest", 0.0, 3.4, 1.4, 0.8, size=16, align="c")
    dd.arrow(s, 6.75, 5.8, 6.75, 1.85, width=3, color="accent")
    dd.text(s, "reply", 6.0, 6.0, 1.5, 0.4, size=15, align="c", color=ACCENT)


def blocking(dd, s):
    rows = [("blocking", [("call", 0.0, 0.6, "pale"), ("process waits", 0.6, 4.4, "light"), ("use data", 5.0, 1.6, "pale")],
             "`read()` returns only when the data is there"),
            ("non-blocking", [("call", 0.0, 0.6, "pale"), ("other work", 0.6, 1.6, "paleblue"), ("call", 2.2, 0.6, "pale"),
                              ("other work", 2.8, 1.6, "paleblue"), ("call: data", 4.4, 1.2, "pale")],
             "returns **at once** with what is ready (maybe 0 bytes)"),
            ("asynchronous", [("call", 0.0, 0.6, "pale"), ("other work, no checking", 0.6, 4.4, "paleblue"),
                              ("signal", 5.0, 1.0, "accent")],
             "returns at once; the OS **tells** the process when done")]
    for i, (name, parts, note) in enumerate(rows):
        y = 1.85 + i * 1.45
        dd.text(s, name, 0.4, y + 0.1, 2.2, 0.5, size=20, bold=True, align="r")
        for lab, a, w, f in parts:
            dd.box(s, 2.8 + a * 1.0, y, w * 1.0, 0.65, lab, fill=f, size=14)
        dd.text(s, note, 2.8, y + 0.68, 9.8, 0.45, size=17, color=GREY)
    dd.arrow(s, 2.8, 6.05, 9.8, 6.05, "time", width=1.5, size=14, label_dy=-0.05, label_dx=4.1)


def buffers(dd, s):
    def strip(y, title, bufs):
        dd.text(s, title, 0.5, y + 0.15, 2.6, 0.5, size=19, bold=True, align="r")
        dd.box(s, 3.3, y, 1.6, 0.8, "device", shape="can", fill="light", size=15)
        x = 5.6
        for lab, f in bufs:
            dd.box(s, x, y + 0.05, 1.4, 0.7, lab, fill=f, size=14)
            x += 1.55
        dd.arrow(s, 4.9, y + 0.4, 5.6, y + 0.4, width=2)
        dd.arrow(s, x - 0.15, y + 0.4, x + 0.75, y + 0.4, width=2)
        dd.box(s, x + 0.75, y, 1.9, 0.8, "user process", fill="paleblue", size=15)
    strip(1.75, "single", [("buffer", "pale")])
    strip(2.95, "double", [("A: filling", "pale"), ("B: in use", "accent")])
    strip(4.15, "circular", [("1", "accent"), ("2", "pale"), ("3", "pale"), ("4", "white")])


def disk(dd, s):
    cx, cy = 3.2, 3.9
    for r, fill in ((2.1, "light"), (1.7, None), (1.3, None), (0.9, None)):
        dd.box(s, cx - r, cy - r * 0.9, 2 * r, 1.8 * r, "", shape="oval", fill=fill or "none", line="grey", lw=1)
    dd.box(s, cx - 1.5, cy - 1.35, 3.0, 2.7, "", shape="oval", fill="none", line="accent", lw=4)
    dd.line(s, cx, cy, cx + 2.1, cy - 0.5, color="black", width=1.5)
    dd.line(s, cx, cy, cx + 2.1, cy + 0.4, color="black", width=1.5)
    dd.box(s, cx - 0.18, cy - 0.18, 0.36, 0.36, "", shape="oval", fill="black")
    dd.text(s, "track", cx - 2.4, cy - 2.25, 1.6, 0.4, size=18, color=ACCENT, bold=True)
    dd.text(s, "sector", cx + 2.2, cy - 0.3, 1.2, 0.4, size=18, bold=True)
    dd.text(s, "top view of one surface", cx - 2.1, 6.0, 4.2, 0.4, size=15, color=GREY, align="c")
    x0 = 7.6
    dd.line(s, x0 + 1.6, 1.8, x0 + 1.6, 5.9, width=4)
    for i in range(3):
        y = 2.4 + i * 1.2
        dd.box(s, x0, y, 3.2, 0.5, "", shape="oval", fill="light", line="grey", lw=1)
        dd.box(s, x0 + 3.3, y - 0.13, 1.3, 0.12, "", fill="black", line=None)
        dd.box(s, x0 + 3.3, y + 0.5, 1.3, 0.12, "", fill="black", line=None)
    dd.box(s, x0 + 4.55, 2.15, 0.25, 3.15, "", fill="black", line=None)
    dd.box(s, x0 + 0.6, 2.2, 2.0, 3.0, "", fill="none", line="accent", lw=2.5)
    dd.text(s, "cylinder", x0 + 0.6, 5.3, 2.0, 0.4, size=18, color=ACCENT, bold=True, align="c")
    dd.text(s, "arm + heads", x0 + 3.2, 5.35, 2.0, 0.4, size=15, align="c")
    dd.text(s, "spindle", x0 + 1.0, 5.9, 1.2, 0.4, size=15, align="c")


def access(dd, s):
    parts = [("seek time", 4.6, "pale"), ("rotational latency", 4.0, "paleblue"), ("transfer", 1.6, "light")]
    x = 1.2
    for lab, w, f in parts:
        dd.box(s, x, 2.3, w, 0.9, lab, fill=f, size=20)
        x += w
    dd.line(s, 1.2, 3.5, 11.4, 3.5, width=2)
    dd.text(s, "access time = seek + rotational latency", 1.2, 3.6, 8.6, 0.4, size=18, align="c")
    for y, t in [(4.4, "**Seek time**: move the arm to the right **track** (cylinder)"),
                 (4.95, "**Rotational latency**: wait for the **sector** to come under the head"),
                 (5.5, "**Transfer time**: read the bits as the sector passes")]:
        dd.text(s, t, 1.2, y, 11.0, 0.5, size=21)




def oft(dd, s):
    dd.text(s, "per-process tables", 0.5, 1.65, 3.8, 0.4, size=17, bold=True, align="c")
    dd.text(s, "system-wide open-file table", 4.9, 1.65, 4.0, 0.4, size=17, bold=True, align="c")
    dd.text(s, "on disk", 9.6, 1.65, 3.2, 0.4, size=17, bold=True, align="c")
    for i, (pn, fds) in enumerate([("process A", ["0 stdin", "1 stdout", "3 notes.txt"]),
                                   ("process B", ["0 stdin", "1 stdout", "4 notes.txt"])]):
        y = 2.2 + i * 2.1
        dd.text(s, pn, 0.6, y, 3.6, 0.35, size=15, color=GREY, align="c")
        cells(dd, s, 1.2, y + 0.4, 2.4, 0.45, fds, size=15, fills=["white", "white", "pale"])
    dd.box(s, 5.2, 2.7, 3.4, 1.0, "notes.txt (A)\noffset 120, mode r", fill="pale", size=15)
    dd.box(s, 5.2, 4.3, 3.4, 1.0, "notes.txt (B)\noffset 0, mode rw", fill="pale", size=15)
    dd.box(s, 9.9, 3.2, 2.6, 1.5, "inode / FCB\nopen count = 2\nblocks …", fill="paleblue", size=15)
    dd.arrow(s, 3.6, 3.5, 5.2, 3.2, width=2)
    dd.arrow(s, 3.6, 5.6, 5.2, 4.8, width=2)
    dd.arrow(s, 8.6, 3.2, 9.9, 3.7, width=2, color="accent")
    dd.arrow(s, 8.6, 4.8, 9.9, 4.2, width=2, color="accent")


def seq_direct(dd, s):
    dd.text(s, "sequential access", 0.8, 1.65, 6, 0.4, size=22, bold=True)
    cells(dd, s, 1.0, 2.25, 0.85, 0.7, [f"R{i}" for i in range(10)], size=15, vertical=False,
          fills=["light"] * 4 + ["pale"] + ["white"] * 5)
    dd.text(s, "beginning", 0.8, 3.0, 1.4, 0.4, size=14, color=GREY)
    dd.text(s, "end", 8.9, 3.0, 0.8, 0.4, size=14, color=GREY)
    dd.arrow(s, 4.82, 3.6, 4.82, 2.95, "current position", size=15, label_dy=0.5)
    dd.text(s, "read next, write next, rewind\n(tape model)", 9.8, 2.25, 3.4, 0.8, size=17)
    dd.text(s, "direct (relative) access", 0.8, 4.3, 6, 0.4, size=22, bold=True)
    cells(dd, s, 1.0, 4.9, 0.85, 0.7, [str(i) for i in range(10)], size=15, vertical=False,
          fills=["white"] * 2 + ["pale"] + ["white"] * 4 + ["pale"] + ["white"] * 2)
    dd.text(s, "read n, write n: any block,\nany order (disk model)", 9.8, 4.9, 3.4, 0.8, size=17)


def indexed(dd, s):
    dd.text(s, "index file", 1.0, 1.7, 3.0, 0.4, size=18, bold=True, align="c")
    keys = ["Adams", "Arthur", "Asher", "…", "Smith"]
    for i, k in enumerate(keys):
        dd.box(s, 1.0, 2.2 + i * 0.6, 1.8, 0.6, k, size=16)
        dd.box(s, 2.8, 2.2 + i * 0.6, 1.0, 0.6, "→", size=16)
    dd.text(s, "relative file", 7.5, 1.7, 3.5, 0.4, size=18, bold=True, align="c")
    for i in range(7):
        rec = "Smith, John …" if i == 4 else ""
        dd.box(s, 7.5, 2.1 + i * 0.55, 3.5, 0.55, rec, fill="pale" if i == 4 else "white", size=13)
    dd.arrow(s, 3.8, 2.2 + 4 * 0.6 + 0.3, 7.5, 2.1 + 4 * 0.55 + 0.27, width=2, color="accent")
    dd.text(s, "1. search the **index** for the key\n2. follow the pointer to the **record**", 1.0, 5.4, 6.0, 0.8,
            size=18)


def single(dd, s):
    files = ["cat", "bo", "a", "test", "data", "mail", "cont", "hex", "records"]
    dd.text(s, "directory", 0.6, 2.3, 1.6, 0.4, size=16, color=GREY)
    for i, f in enumerate(files):
        x = 2.3 + i * 1.15
        dd.box(s, x, 2.1, 1.15, 0.75, f, fill="pale", size=16)
        dd.box(s, x + 0.25, 4.1, 0.65, 0.65, "", shape="oval", fill="light")
        dd.line(s, x + 0.575, 2.85, x + 0.575, 4.1)
    dd.text(s, "files", 0.6, 4.2, 1.6, 0.4, size=16, color=GREY)


def two_level(dd, s):
    users = ["user 1", "user 2", "user 3", "user 4"]
    ufd = [["cat", "bo", "a"], ["a", "data"], ["a", "test", "x"], ["hex"]]
    dd.text(s, "master file\ndirectory", 0.3, 1.8, 1.8, 0.8, size=14, color=GREY)
    for i, u in enumerate(users):
        dd.box(s, 2.6 + i * 2.6, 1.8, 2.0, 0.7, u, fill="black", size=17)
    dd.text(s, "user file\ndirectories", 0.3, 3.2, 1.8, 0.8, size=14, color=GREY)
    for i, fs in enumerate(ufd):
        x0 = 2.6 + i * 2.6
        dd.line(s, x0 + 1.0, 2.5, x0 + 1.0, 3.2)
        for j, f in enumerate(fs):
            w = 2.0 / len(fs)
            dd.box(s, x0 + j * w, 3.2, w, 0.7, f, fill="pale", size=15)
            dd.box(s, x0 + j * w + w / 2 - 0.25, 4.7, 0.5, 0.5, "", shape="oval", fill="light")
            dd.line(s, x0 + j * w + w / 2, 3.9, x0 + j * w + w / 2, 4.7)


def tree(dd, s):
    def node(x, y, lab, fill="pale", w=1.3):
        dd.box(s, x - w / 2, y, w, 0.55, lab, fill=fill, size=15)
    node(6.66, 1.75, "/ (root)", "black", 1.8)
    lvl1 = [(2.5, "bin"), (6.66, "home"), (10.8, "etc")]
    for x, lab in lvl1:
        dd.line(s, 6.66, 2.3, x, 2.9); node(x, 2.9, lab)
    for x, lab in [(1.7, "ls"), (3.3, "cp")]:
        dd.line(s, 2.5, 3.45, x, 4.1); node(x, 4.1, lab, "light", 1.0)
    for x, lab in [(5.3, "asha"), (8.0, "ravi")]:
        dd.line(s, 6.66, 3.45, x, 4.1); node(x, 4.1, lab)
    for x, lab in [(4.6, "os"), (6.0, "notes.txt")]:
        dd.line(s, 5.3, 4.65, x, 5.3); node(x, 5.3, lab, "pale" if lab == "os" else "light", 1.3)
    dd.line(s, 10.8, 3.45, 10.8, 4.1); node(10.8, 4.1, "passwd", "light")
    dd.text(s, "absolute path:  `/home/asha/notes.txt`\nrelative (from /home/asha):  `notes.txt`", 8.4, 5.0, 4.8,
            0.9, size=15)


def acyclic(dd, s):
    dd.box(s, 5.9, 1.75, 1.5, 0.55, "root", fill="black", size=15)
    for x, lab in [(2.6, "dict"), (10.0, "spell")]:
        dd.line(s, 6.65, 2.3, x + 0.65, 2.9); dd.box(s, x, 2.9, 1.3, 0.55, lab, fill="pale", size=15)
    for x, lab in [(1.4, "all"), (3.4, "w")]:
        dd.line(s, 3.25, 3.45, x + 0.5, 4.1); dd.box(s, x, 4.1, 1.0, 0.55, lab, fill="light", size=15)
    dd.line(s, 10.65, 3.45, 10.5, 4.1); dd.box(s, 10.0, 4.1, 1.0, 0.55, "words", fill="light", size=15)
    dd.box(s, 6.0, 5.0, 1.3, 0.55, "list", fill="accent", size=15)
    dd.line(s, 3.25, 3.45, 6.4, 5.0)
    dd.line(s, 10.65, 3.45, 6.9, 5.0, color="accent", width=2.5, dash=True)
    dd.text(s, "link", 8.9, 4.2, 0.8, 0.4, size=15, color=ACCENT)
    dd.text(s, "one file, **two names**: `/dict/list` and `/spell/list`", 2.5, 5.75, 8.3, 0.4, size=17, align="c")


def general(dd, s):
    dd.box(s, 5.9, 1.75, 1.5, 0.55, "root", fill="black", size=15)
    dd.line(s, 6.65, 2.3, 3.3, 3.0); dd.box(s, 2.6, 3.0, 1.4, 0.55, "avi", fill="pale", size=15)
    dd.line(s, 6.65, 2.3, 10.0, 3.0); dd.box(s, 9.3, 3.0, 1.4, 0.55, "jim", fill="pale", size=15)
    dd.line(s, 3.3, 3.55, 3.3, 4.3); dd.box(s, 2.6, 4.3, 1.4, 0.55, "book", fill="pale", size=15)
    dd.line(s, 10.0, 3.55, 10.0, 4.3); dd.box(s, 9.3, 4.3, 1.4, 0.55, "text", fill="light", size=15)
    dd.arrow(s, 4.0, 4.55, 6.3, 2.3, color="accent", width=2.5, dash=True)
    dd.text(s, "link back to root:\na **cycle**", 5.3, 3.55, 2.4, 0.8, size=15, color=ACCENT)


def mount(dd, s):
    def node(x, y, lab, fill="pale", w=1.4):
        dd.box(s, x - w / 2, y, w, 0.55, lab, fill=fill, size=15)
    dd.text(s, "root file system (SSD)", 0.6, 1.65, 5.6, 0.4, size=16, color=GREY, align="c")
    node(3.4, 2.15, "/", "black", 1.2)
    for x, lab in [(1.6, "home"), (3.4, "etc"), (5.2, "mnt")]:
        dd.line(s, 3.4, 2.7, x, 3.3); node(x, 3.3, lab)
    dd.line(s, 5.2, 3.85, 5.2, 4.5); node(5.2, 4.5, "usb", "accent")
    dd.text(s, "mount point", 4.4, 5.1, 1.6, 0.35, size=14, color=ACCENT, align="c")
    dd.text(s, "USB stick: its own tree", 8.0, 1.65, 4.8, 0.4, size=16, color=GREY, align="c")
    dd.box(s, 8.0, 2.1, 4.8, 2.6, "", fill="none", line="grey", lw=1, shape="round")
    node(10.4, 2.3, "/ of USB", "accent", 1.6)
    for x, lab in [(9.2, "photos"), (11.6, "notes.pdf")]:
        dd.line(s, 10.4, 2.85, x, 3.5); node(x, 3.5, lab, "light" if "." in lab else "pale", 1.6)
    dd.arrow(s, 8.0, 3.0, 5.95, 4.6, color="accent", width=2.5, dash=True)
    dd.text(s, "`sudo mount /dev/sdb1 /mnt/usb`  →  file now at `/mnt/usb/notes.pdf`", 0.8, 5.55, 11.8, 0.45,
            size=18, align="c")


def fs_layers(dd, s):
    rows = [("application programs", "open(\"notes.txt\")", "white"),
            ("logical file system", "directories, FCB / inode, protection", "pale"),
            ("file-organization module", "logical block → physical block; free space", "pale"),
            ("basic file system", "read / write physical blocks; buffer cache", "pale"),
            ("I/O control", "device drivers, interrupt handlers", "pale"),
            ("devices", "disk, SSD", "light")]
    for i, (name, job, f) in enumerate(rows):
        y = 1.7 + i * 0.75
        dd.box(s, 1.6, y, 4.2, 0.6, name, fill=f, size=18)
        dd.text(s, job, 6.2, y + 0.1, 6.8, 0.45, size=17, color=GREY)
        if i < 5:
            dd.arrow(s, 3.7, y + 0.6, 3.7, y + 0.75, width=1.5)


def contiguous(dd, s):
    fills, labels = {}, {}
    for name, st, ln in CONTIG:
        for b in range(st, st + ln):
            fills[b] = SHADES[CONTIG.index((name, st, ln)) % 6]; labels[b] = name if b == st else str(b)
    grid(dd, s, 0.7, 1.9, fills, labels, cw=0.78, ch=0.62, size=11)
    d.table_at(s, [["file", "start", "length"]] + [[n, str(st), str(ln)] for n, st, ln in CONTIG],
               8.0, 1.9, 4.6, 3.3, size=17)


def linked(dd, s):
    fills = {b: "pale" for b in LINK}
    c = grid(dd, s, 0.7, 1.9, fills, cw=0.78, ch=0.62, size=12)
    for a, b in zip(LINK, LINK[1:]):
        dd.arrow(s, *c[a], *c[b], color="accent", width=2)
    d.table_at(s, [["file", "start", "end"], ["jeep", str(LINK[0]), str(LINK[-1])]], 8.0, 1.9, 4.6, 1.1, size=17)


def fat(dd, s):
    d.table_at(s, [["name", "…", "start"], ["test", "…", str(FAT[0])]], 0.8, 2.2, 3.6, 1.0, size=17)
    dd.text(s, "directory entry", 0.8, 1.75, 3.6, 0.4, size=16, color=GREY, align="c")
    rows = [(0, ""), (FAT[0], str(FAT[1])), (FAT[2], "EOF"), (FAT[1], str(FAT[2])), ("N − 1", "")]
    ys = {}
    dd.text(s, "FAT (one entry per block)", 6.0, 1.75, 4.2, 0.4, size=16, color=GREY, align="c")
    for i, (blk, val) in enumerate(rows):
        y = 2.2 + i * 0.75
        dd.text(s, str(blk), 6.0, y + 0.12, 1.0, 0.45, size=16, align="r", color=GREY)
        dd.box(s, 7.1, y, 2.4, 0.75, val, fill="pale" if val else "white", size=18, font=MONO)
        ys[blk] = y + 0.37
    dd.arrow(s, 4.4, 2.92, 7.1, ys[FAT[0]], width=2, color="accent")
    for a, b in zip(FAT, FAT[1:]):
        dd.line(s, 9.5, ys[a], 10.1, ys[a], color="accent", width=2)
        dd.line(s, 10.1, ys[a], 10.1, ys[b], color="accent", width=2)
        dd.arrow(s, 10.1, ys[b], 9.5, ys[b], color="accent", width=2)
    dd.text(s, "chain: " + " → ".join(map(str, FAT)) + " → EOF", 6.3, 6.0, 5.5, 0.4, size=17, align="c")


def indexed_alloc(dd, s):
    fills = {b: "pale" for b in IDX}
    fills[IDXB] = "accent"
    grid(dd, s, 0.7, 1.9, fills, cw=0.78, ch=0.62, size=12)
    d.table_at(s, [["file", "index block"], ["jeep", str(IDXB)]], 7.9, 1.9, 4.8, 1.1, size=17)
    dd.text(s, f"index block {IDXB}", 7.9, 3.3, 4.8, 0.4, size=16, color=ACCENT, align="c", bold=True)
    cells(dd, s, 9.7, 3.75, 1.2, 0.42, [str(b) for b in IDX] + ["−1", "−1"], size=13, font=MONO)


def inode(dd, s):
    fields = ["mode", "owners", "timestamps", "size", "block count"]
    for i, f in enumerate(fields):
        dd.box(s, 0.8, 1.75 + i * 0.35, 2.6, 0.35, f, size=12)
    y = 1.75 + len(fields) * 0.35
    dd.box(s, 0.8, y, 2.6, 1.0, "12 direct\nblocks", fill="pale", size=14)
    labels = ["single indirect", "double indirect", "triple indirect"]
    for i, lab in enumerate(labels):
        dd.box(s, 0.8, y + 1.0 + i * 0.38, 2.6, 0.38, lab, fill="paleblue", size=12)
    dd.text(s, "inode", 0.8, y + 2.16, 2.6, 0.35, size=15, bold=True, align="c")
    for k in range(3):
        dd.box(s, 5.3 + k * 0.7, 1.8, 0.6, 0.45, "data", fill="light", size=10)
        dd.arrow(s, 3.4, y + 0.5, 5.3 + k * 0.7 + 0.3, 2.25, width=1, color="grey")
    yy = [y + 1.19, y + 1.57, y + 1.95]
    dd.box(s, 4.5, 3.2, 1.0, 0.5, "index", fill="paleblue", size=12)
    dd.arrow(s, 3.4, yy[0], 4.5, 3.45, width=1.5)
    dd.box(s, 6.1, 3.2, 0.6, 0.45, "data", fill="light", size=10); dd.arrow(s, 5.5, 3.45, 6.1, 3.42, width=1)
    dd.box(s, 4.5, 4.2, 1.0, 0.5, "index", fill="paleblue", size=12); dd.arrow(s, 3.4, yy[1], 4.5, 4.45, width=1.5)
    dd.box(s, 6.1, 4.2, 1.0, 0.5, "index", fill="paleblue", size=12); dd.arrow(s, 5.5, 4.45, 6.1, 4.45, width=1)
    dd.box(s, 7.3, 4.22, 0.6, 0.45, "data", fill="light", size=10); dd.arrow(s, 7.1, 4.45, 7.3, 4.45, width=1)
    dd.box(s, 4.5, 5.2, 1.0, 0.5, "index", fill="paleblue", size=12); dd.arrow(s, 3.4, yy[2], 4.5, 5.45, width=1.5)
    dd.box(s, 6.1, 5.2, 1.0, 0.5, "index", fill="paleblue", size=12); dd.arrow(s, 5.5, 5.45, 6.1, 5.45, width=1)
    dd.box(s, 7.7, 5.2, 1.0, 0.5, "index", fill="paleblue", size=12); dd.arrow(s, 7.1, 5.45, 7.7, 5.45, width=1)
    dd.box(s, 9.3, 5.22, 0.6, 0.45, "data", fill="light", size=10); dd.arrow(s, 8.7, 5.45, 9.3, 5.45, width=1)


def bitvec(dd, s):
    dd.text(s, "free blocks: " + ", ".join(map(str, FREE)), 0.8, 1.7, 11.8, 0.4, size=18, align="c")
    for b in range(32):
        x = 0.8 + b * 0.37
        dd.box(s, x, 2.4, 0.37, 0.6, bits[b], fill="pale" if bits[b] == "1" else "white", size=15, font=MONO, lw=0.75)
        if b % 4 == 0:
            dd.text(s, str(b), x - 0.1, 3.05, 0.6, 0.3, size=11, color=GREY)
    disk_b = 2 ** 40
    nb = disk_b // BS


def freelist(dd, s):
    fills = {b: "pale" for b in FREE[:6]}
    c = grid(dd, s, 0.7, 1.9, fills, cw=0.78, ch=0.62, size=12)
    for a, b in zip(FREE[:6], FREE[1:6]):
        dd.arrow(s, *c[a], *c[b], color="accent", width=2)
    dd.box(s, 7.9, 2.0, 2.6, 0.7, f"free-list head → {FREE[0]}", fill="black", size=16)


def raid(dd, s):
    def disk_(x, blocks, fills):
        dd.box(s, x, 2.1, 1.25, 3.3, "", shape="can", fill="light")
        for i, (b, f) in enumerate(zip(blocks, fills)):
            dd.box(s, x + 0.15, 2.75 + i * 0.6, 0.95, 0.5, b, fill=f, size=13)
    dd.text(s, "RAID 0: striping", 0.4, 1.6, 3.2, 0.4, size=18, bold=True, align="c")
    disk_(0.5, ["A1", "A3", "A5", "A7"], ["white"] * 4)
    disk_(2.0, ["A2", "A4", "A6", "A8"], ["white"] * 4)
    dd.text(s, "RAID 1: mirroring", 3.9, 1.6, 3.2, 0.4, size=18, bold=True, align="c")
    disk_(4.0, ["A1", "A2", "A3", "A4"], ["white"] * 4)
    disk_(5.5, ["A1", "A2", "A3", "A4"], ["paleblue"] * 4)
    dd.text(s, "RAID 5: block striping + distributed parity", 7.3, 1.6, 5.8, 0.4, size=18, bold=True, align="c")
    par = [["A1", "B1", "C1", "Dp"], ["A2", "B2", "Cp", "D1"], ["A3", "Bp", "C2", "D2"], ["Ap", "B3", "C3", "D3"]]
    for k in range(4):
        disk_(7.6 + k * 1.4, par[k], ["accent" if p.endswith("p") else "white" for p in par[k]])
    dd.text(s, "speed, no redundancy", 0.4, 5.5, 3.2, 0.4, size=15, align="c", color=GREY)
    dd.text(s, "survives 1 disk failure, 2× disks", 3.9, 5.5, 3.2, 0.4, size=15, align="c", color=GREY)
    dd.text(s, "survives 1 failure; parity costs 1 disk", 7.3, 5.5, 5.8, 0.4, size=15, align="c", color=GREY)


def fmt(dd, s):
    dd.box(s, 1.0, 1.9, 2.3, 0.9, "header", fill="paleblue", size=18)
    dd.box(s, 3.3, 1.9, 6.4, 0.9, "data area (usually 512 B or 4 KB)", fill="white", size=18)
    dd.box(s, 9.7, 1.9, 2.6, 0.9, "trailer: ECC", fill="pale", size=18)
    dd.text(s, "one sector after low-level formatting", 1.0, 2.85, 11.3, 0.4, size=15, color=GREY, align="c")


def boot(dd, s):
    steps = [("ROM\nbootstrap", "light"), ("boot block\n(MBR, sector 0)", "pale"), ("boot loader\nin boot partition", "pale"),
             ("OS kernel\nloaded", "black")]
    for i, (lab, f) in enumerate(steps):
        x = 0.7 + i * 3.2
        dd.box(s, x, 2.0, 2.6, 1.1, lab, fill=f, size=17)
        if i < 3:
            dd.arrow(s, x + 2.6, 2.55, x + 3.2, 2.55, width=2.5)
    dd.text(s, "disk", 0.7, 3.65, 1.2, 0.4, size=16, color=GREY)
    cells(dd, s, 1.8, 3.6, 1.2, 0.6, ["MBR", "part 1", "part 2", "part 3"], size=14, vertical=False,
          fills=["accent", "pale", "white", "white"])
    dd.text(s, "boot partition", 3.0, 4.25, 1.2, 0.4, size=12, color=ACCENT, align="c")


def bad(dd, s):
    dd.text(s, "sector sparing", 0.8, 1.7, 5.5, 0.4, size=20, bold=True)
    cells(dd, s, 0.8, 2.3, 0.75, 0.6, ["15", "16", "17", "18", "19"], size=15, vertical=False,
          fills=["white", "white", "accent", "white", "white"])
    dd.box(s, 5.0, 2.3, 1.0, 0.6, "spare", fill="pale", size=14)
    dd.line(s, 2.67, 2.9, 2.67, 3.15, color="accent", width=2); dd.line(s, 2.67, 3.15, 5.5, 3.15, color="accent", width=2)
    dd.arrow(s, 5.5, 3.15, 5.5, 2.9, color="accent", width=2)
    dd.text(s, "controller remaps bad 17 to a spare", 0.8, 3.25, 5.5, 0.4, size=15, color=GREY)
    dd.text(s, "sector slipping", 7.0, 1.7, 5.5, 0.4, size=20, bold=True)
    cells(dd, s, 7.0, 2.3, 0.85, 0.6, ["17", "18", "…", "202", "spare"], size=15, vertical=False,
          fills=["accent", "white", "white", "white", "pale"])
    dd.text(s, "every sector from 18 to 202 moves down one slot;\nspare after 202 is used", 7.0, 3.0, 6.0, 0.8, size=15,
            color=GREY)


def flow(dd, s, steps, y=1.8, h=1.25, size=13):
    """Row of numbered round boxes joined by arrows."""
    n = len(steps)
    w = (12.3 - 0.25 * (n - 1)) / n
    for i, t in enumerate(steps):
        x = 0.5 + i * (w + 0.25)
        dd.box(s, x, y, w, h, t, fill="pale" if i % 2 == 0 else "paleblue", line="none", shape="round", size=size)
        if i < n - 1:
            dd.arrow(s, x + w, y + h / 2, x + w + 0.25, y + h / 2, width=2)


# ======================= numbers =======================
CPU_HZ, POLL_CYC = 500e6, 400
poll_pc = 100 * (4e6 / 16) * POLL_CYC / CPU_HZ
IRQ_CYC, DMA_SET, DMA_END, DMA_BLK = 500, 1000, 500, 8e3
irq_pc = 100 * (4e6 / 16) * IRQ_CYC / CPU_HZ
dma_pc = 100 * (4e6 / DMA_BLK) * (DMA_SET + DMA_END) / CPU_HZ
assert (poll_pc, irq_pc, round(dma_pc, 2)) == (20.0, 25.0, 0.15)

BT, BC, BM, NB = 10, 6, 1, 100
nobuf, single_, double_ = NB * (BT + BC), NB * (max(BT, BC) + BM), NB * max(BT, BC)
assert (nobuf, single_, double_) == (1600, 1100, 1000)

ts, rpm, spt, sect = 4, 7500, 500, 512
rev = 60000 / rpm
lat = rev / 2
xfer1 = rev / spt
seq_ms = (ts + lat + rev) + 4 * (lat + rev)
rnd_ms = 2500 * (ts + lat + xfer1)
assert (rev, lat, seq_ms, round(rnd_ms)) == (8, 4, 64, 20040)

PQ, PH = [82, 170, 43, 140, 24, 16, 190], 50
PP = {a: order(a, PQ, PH, up=True) for a, _ in ALGOS}
PT = {a: sum(moves(p, PH)) for a, p in PP.items()}
assert PT == {"fcfs": 642, "sstf": 208, "scan": 332, "cscan": 391, "look": 314, "clook": 341}

ppb = BS // PS_
sizes = [12 * BS, ppb * BS, ppb ** 2 * BS, ppb ** 3 * BS]
total = sum(sizes)
assert ppb == 1024 and round(total / 2 ** 40, 2) == 4.0

LA, BLK = 2000, 512
lq, lr = divmod(LA, BLK)
kq, kr = divmod(LA, BLK - 4)
assert (lq, lr, kq, kr, LINK[kq], IDX[lq]) == (3, 464, 3, 476, 10, 10)

fat32_entries = 32 * 2 ** 30 // 4096
assert fat32_entries * 4 == 32 * 2 ** 20 and 2 ** 16 * 32 * 1024 == 2 * 2 ** 30
nb_1tb = 2 ** 40 // BS
assert nb_1tb // 8 == 32 * 2 ** 20

RAIDN, RAIDT = 6, 4
cap_r = {"0": RAIDN * RAIDT, "1 (2 disks)": RAIDT, "5": (RAIDN - 1) * RAIDT, "6": (RAIDN - 2) * RAIDT, "10": RAIDN * RAIDT // 2}
assert cap_r == {"0": 24, "1 (2 disks)": 4, "5": 20, "6": 16, "10": 12}
D1, D2, D3 = 0b10110010, 0b01101100, 0b11100001
PAR = D1 ^ D2 ^ D3
assert D1 ^ D3 ^ PAR == D2
MTTF, MTTR = 100_000, 10
mttdl_h = MTTF ** 2 / (2 * MTTR)
assert mttdl_h == 5e8 and round(mttdl_h / 8760) == 57078


def octal(perm):
    return "".join(str(sum(v for ch, v in zip(perm[i:i + 3], (4, 2, 1)) if ch != "-")) for i in (0, 3, 6))


PERMS = ["rwxr-xr-x", "rw-r--r--", "rwx------", "rw-r-----", "rwxrwxr-x"]
assert [octal(p) for p in PERMS] == ["755", "644", "700", "640", "775"]
assert (0o666 & ~0o022, 0o777 & ~0o022) == (0o644, 0o755)

SIM = '''def total(q, head, algo="fcfs"):
    q, moved = list(q), 0
    while q:
        nxt = q[0] if algo == "fcfs" else \\
              min(q, key=lambda c: abs(c - head))
        moved += abs(nxt - head)
        head = nxt
        q.remove(nxt)
    return moved

q = [98, 183, 37, 122, 14, 124, 65, 67]
print(total(q, 53), total(q, 53, "sstf"))'''
_ns = {}
exec(SIM.replace("print(", "_out = ("), _ns)
assert _ns["_out"] == (TOT["fcfs"], TOT["sstf"])

# ======================= slides =======================
d.cover(["I/O hardware, DMA and I/O software layers", "Disk structure, access time, disk scheduling",
         "Files, directories, protection, file-system structure", "Allocation, free space, directory implementation",
         "RAID, journaling, formatting, boot block, bad blocks"],
        notes="Unit 6 of PCC-IT503. Course outcome CO6: illustrate I/O and file management with disk scheduling.")

compose("Agenda and learning outcomes", [
    ("head", 0.6, 1.2, 5.9, 0.4, "Agenda"),
    ("items", 0.6, 1.7, 5.9, 5.1, ["I/O hardware: devices, controllers, polling, interrupts, DMA",
                                   "I/O software: layers, drivers, buffering, caching, spooling",
                                   "Disk structure and access time; HDD vs SSD",
                                   "Disk scheduling: FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK",
                                   "Files: attributes, operations, access methods, directories, protection",
                                   "Allocation, free space, directory implementation",
                                   "Disk management: RAID, journaling, formatting, boot, bad blocks"],
     {"size": 18, "numbered": True, "gap": 6}),
    ("head", 6.9, 1.2, 5.9, 0.4, "After this unit you can", {"color": ACCENT}),
    ("items", 6.9, 1.7, 5.9, 5.1, ["**Explain** controllers, programmed I/O, interrupts and DMA",
                                   "**Describe** the layers of I/O software",
                                   "**Compute** disk access time and total head movement",
                                   "**Apply** the six disk-scheduling algorithms to a queue",
                                   "**Compare** directory structures and allocation methods",
                                   "**Compute** inode, FAT, bitmap and RAID sizes",
                                   "**Use** `ls -l` and `chmod` to read and set protection"], {"size": 18, "gap": 6}),
], notes="Maps to CO6 (Apply, L3). Long numericals with full solutions are in the Unit 6 assignment PDF.")

d.statement("how does one OS talk to so many different devices?",
            "Keyboards, disks, printers, networks: each speaks its own !!language!!. The answer: layers of hardware and software.",
            notes="Open with the variety of devices; the answer is layers of hardware and software.")

kb, kb_cr = img("Wireless computer keyboard with mouse an USB receiver.jpg")
compose("I/O devices: block and character", [
    ("img", 0.5, 1.2, 3.7, 2.5, kb),
    ("text", 0.5, 3.72, 3.7, 0.3, "keyboard, mouse and USB receiver", {"size": 12, "color": GREY}),
    ("items", 0.5, 4.1, 3.7, 2.8, [("**Human-readable**", ["keyboard, mouse, display, printer"]),
                                   ("**Machine-readable**", ["disk, SSD, USB drive, sensors"]),
                                   ("**Communication**", ["network card, modem"]),
                                   "They differ in **data rate**, unit of transfer, errors"], {"size": 15}),
    ("head", 4.5, 1.2, 4.05, 0.4, "!!Block!! devices"),
    ("items", 4.5, 1.65, 4.05, 2.3, ["Data in **fixed-size blocks** (512 B to 4 KB)", "Each block has an **address**: seek to it",
                                     "Hard disk, SSD, USB stick"], {"size": 15}),
    ("head", 8.75, 1.2, 4.05, 0.4, "!!Character!! devices"),
    ("items", 8.75, 1.65, 4.05, 2.3, ["A **stream of bytes**, no addresses, no seek", "Keyboard, mouse, serial port, printer",
                                      "Network: a third kind (sockets)"], {"size": 15}),
    ("code", 4.5, 4.05, 8.3, 1.15, "$ ls -l /dev/sda /dev/tty1\n!!brw-rw---- 1 root disk 8, 0 Nov 30 09:12 /dev/sda\n"
                                   "crw--w---- 1 root tty  4, 1 Nov 30 09:12 /dev/tty1", {"size": 14}),
    ("items", 4.5, 5.6, 8.3, 1.3, ["Linux: first letter **b** = block, **c** = character; **8, 0** = **major** (driver), **minor** (unit)",
                                   "!!In plain words!!: a block device is a book (open any page); a character device is a radio"],
     {"size": 15}),
], credit=kb_cr, notes="Teacher's definition: the driver sends whole blocks to a block device and single bytes to a "
                       "character device. Teacher's list: mouse, keyboard, touch pad, disks, display adapters, USB, printers, network.")

nic, nic_cr = img("Intel PRO-1000 GT PCI NIC.jpg")
compose("Device controllers share the system bus", [
    ("draw", 0.5, 1.2, 8.4, 3.1, bus),
    ("items", 0.5, 4.45, 8.4, 2.45, ["!!Device controller!!: the electronic part of a device (adapter card or chip)",
                                     "Interface between the **device** and the **device driver**; has **registers** "
                                     "(status, command, data) and a **buffer**",
                                     "Turns the serial **bit stream** into **blocks of bytes**; does **error correction** (ECC)",
                                     "One controller may handle **several devices**; the CPU talks to controllers, never to the mechanics"],
     {"size": 15}),
    ("img", 9.2, 1.2, 3.6, 2.9, nic),
    ("text", 9.2, 4.12, 3.6, 0.3, "a network card: the chips are its controller", {"size": 12, "color": GREY}),
    ("items", 9.2, 4.5, 3.6, 2.4, ["!!Driver!!: kernel software, one per device type",
                                   "!!In plain words!!: the controller is the site supervisor; the driver is the interpreter "
                                   "who gives it orders"], {"size": 15}),
], credit=nic_cr, notes="Teacher's slides 4 and 5: there is a controller and a driver for each device; CPU, memory and "
                        "controllers share a common bus.")

compose("How the CPU talks to a controller", [
    ("draw", 0.5, 1.2, 12.3, 3.2, mmio),
    ("head", 0.5, 4.55, 4.0, 0.4, "1. Special I/O instructions"),
    ("items", 0.5, 5.0, 4.0, 1.9, ["Separate **I/O port** space", "x86: `IN`, `OUT`; privileged"], {"size": 15}),
    ("head", 4.65, 4.55, 4.0, 0.4, "2. !!Memory-mapped I/O!!"),
    ("items", 4.65, 5.0, 4.0, 1.9, ["Device registers have **memory addresses**", "Ordinary load / store reach them; "
                                    "page bits protect them"], {"size": 15}),
    ("head", 8.8, 4.55, 4.0, 0.4, "3. Direct memory access"),
    ("items", 8.8, 5.0, 4.0, 1.9, ["A **DMA controller** copies whole blocks", "CPU only starts and finishes the job"],
     {"size": 15}),
], notes="Teacher's 'communication to I/O devices' slide lists exactly these three approaches. Memory-mapped I/O uses "
         "address space but needs no special instructions.")

compose("Programmed I/O (polling) vs interrupt-driven I/O", [
    ("head", 0.5, 1.2, 4.7, 0.4, "Polling: the CPU busy-waits"),
    ("code", 0.5, 1.65, 4.7, 1.4, "for (i = 0; i < n; i++) {\n!!  while (*status != READY) ;\n  *data = p[i];\n}", {"size": 14}),
    ("items", 0.5, 3.2, 4.7, 3.7, ["CPU **polls** the **status register** in a loop and moves every byte",
                                   "Simple; fine for fast or simple devices", "Wastes CPU time while waiting",
                                   "Linux: `cat /proc/interrupts` counts IRQs per CPU"], {"size": 15}),
    ("head", 5.5, 1.2, 7.3, 0.4, "Interrupt-driven: the CPU does other work"),
    ("draw", 5.5, 1.65, 7.3, 3.2, irq),
    ("items", 5.5, 5.0, 7.3, 1.9, ["Each source has an **IRQ** number; the **interrupt vector** holds the ISR addresses",
                                   "**Maskable** interrupts can wait; an **NMI** (non-maskable interrupt) cannot",
                                   "Still one interrupt **per byte or word**: DMA removes that cost"], {"size": 15}),
], notes="Tanenbaum's printer example on the left. ISR = Interrupt Service Routine. Silberschatz 13.2.2 for vectors and priorities.")

d.explain("Polling, interrupts and DMA in plain words",
          "**Polling**: you open the front door every minute to check for the courier. You do nothing else.\n"
          "**Interrupt**: you install a doorbell. You read a book; the bell rings for every single parcel.\n"
          "**DMA**: the courier has a key, puts all parcels in the store room and rings once at the end.",
          ["!!Polling!!: CPU reads the **status register** in a loop",
           "!!Interrupt!!: a signal from the controller that stops the CPU's current work",
           "!!ISR!! (Interrupt Service Routine): the code that handles it",
           "!!DMA!! (Direct Memory Access): block copy without the CPU",
           "The CPU cost falls from left to right"],
          notes="Same story as the comparison table, in everyday words.")

compose("Direct memory access (DMA)", [
    ("draw", 0.5, 1.2, 8.0, 3.6, dma),
    ("items", 8.8, 1.2, 4.0, 3.6, ["!!DMA!!: data moves between device and memory **without the CPU**",
                                   "CPU sets up **address**, byte **count**, direction; then runs other work",
                                   "One **interrupt** at the **end** of the block"], {"size": 15}),
    ("head", 0.5, 4.9, 12.3, 0.35, "The six steps (numbers match the diagram)", {"size": 15}),
    ("items", 0.5, 5.25, 6.1, 1.65, ["1  Driver is told: disk data to **buffer at address X**",
                                     "2  Driver tells the disk controller: **C bytes** to X",
                                     "3  Disk controller starts the **DMA transfer**"], {"size": 14, "gap": 1}),
    ("items", 6.7, 5.25, 6.1, 1.65, ["4  Disk controller sends each byte to the DMA controller",
                                     "5  DMA writes to X, **address + 1**, **C − 1**, until C = 0",
                                     "6  C = 0: DMA **interrupts** the CPU: transfer complete"], {"size": 14, "gap": 1}),
], notes="Teacher's six steps, Silberschatz figure 13.5. A favourite 5-mark answer.")

chip, chip_cr = img("Siemens SAB8237A5P.jpg")
compose("A DMA controller chip; pros and cons of DMA", [
    ("img", 0.5, 1.2, 4.2, 3.0, chip),
    ("text", 0.5, 4.22, 4.2, 0.3, "Siemens SAB 8237A (an Intel 8237 second source)", {"size": 12, "color": GREY}),
    ("items", 0.5, 4.6, 4.2, 2.3, ["Intel **8237**: 4 DMA **channels**, IBM PC", "Per channel: **address** + **count** registers",
                                   "**Cycle stealing**: one word, then the bus goes back; **burst**: whole block"], {"size": 15}),
    ("head", 5.0, 1.2, 3.8, 0.4, "Advantages"),
    ("items", 5.0, 1.65, 3.8, 3.0, ["**Frees the CPU** during the transfer", "**High transfer rates**",
                                    "Fewer CPU cycles per transfer"], {"size": 16}),
    ("head", 9.0, 1.2, 3.8, 0.4, "Disadvantages", {"color": ACCENT}),
    ("items", 9.0, 1.65, 3.8, 3.0, ["Needs a DMA controller: **more cost**", "Competes with the CPU for the **bus**",
                                    "**Cache coherence**: memory may change under the CPU's cache"], {"size": 16}),
    ("items", 5.0, 4.8, 7.8, 2.0, ["Handshake: device **DREQ** → controller **HRQ** → CPU **HLDA** → device **DACK**",
                                   "Modern PCs: every PCIe device is a **bus master** with its own DMA engine"], {"size": 15}),
], credit=chip_cr, notes="Teacher: synchronization mechanisms must be provided to avoid accessing non-updated information.")


def cost_chart():
    fig, ax = plt.subplots(figsize=(5.2, 4.0), dpi=150)
    labs, vals = ["polling", "interrupt\nper 16 B", "DMA\nper 8 KB"], [poll_pc, irq_pc, dma_pc]
    bars = ax.bar(labs, vals, color=["#BBBBBB", "#BBBBBB", "#F06E6E"])
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.6, f"{v:g} %", ha="center", fontsize=14)
    ax.set_ylabel("CPU time used by a busy 4 MB/s disk", fontsize=12); ax.set_ylim(0, 30)
    ax.tick_params(labelsize=13)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    out = ASSETS / "unit6_iocost.png"
    fig.savefig(out); plt.close(fig)
    return out


compose("Three ways to do I/O", [
    ("table", 0.5, 1.25, 7.6, 2.6, [["", "Programmed I/O", "Interrupt-driven", "DMA"],
                                    ["Who moves data", "CPU", "CPU", "DMA controller"],
                                    ["CPU waits?", "yes, busy-waits", "no", "no"],
                                    ["Interrupts", "none", "one per word", "one per block"],
                                    ["Best for", "simple devices", "slow devices", "disks, network"]],
     {"col_w": [1.9, 1.9, 1.9, 1.9], "size": 15, "hl": {(0, 3), (3, 3)}}),
    ("items", 0.5, 4.05, 7.6, 2.85, [f"Example: CPU **{CPU_HZ / 1e6:.0f} MHz**, disk **4 MB/s**",
                                     f"Polling, 16 B per poll, {POLL_CYC} cycles each: 250 000 × {POLL_CYC} = 100 M → **{poll_pc:g} %**",
                                     f"Interrupt per 16 B, {IRQ_CYC} cycles: → **{irq_pc:g} %**",
                                     f"DMA per 8 KB: 500 × ({DMA_SET} + {DMA_END}) = 0.75 M → !!{dma_pc:g} %!!",
                                     "Full working: assignment question B1"], {"size": 15}),
    ("img", 8.4, 1.2, 4.4, 5.6, cost_chart()),
], notes="Hennessy and Patterson's classic example with decimal KB and MB. Interrupts are worse than polling for an "
         "always-busy disk but cost nothing when it is idle.")

compose("I/O software: goals and layers", [
    ("draw", 0.5, 1.2, 8.2, 3.6, layers),
    ("head", 8.9, 1.2, 3.9, 0.4, "Goals"),
    ("items", 8.9, 1.65, 3.9, 3.3, ["**Device independence**: one program for disk, USB or DVD",
                                    "**Uniform naming**: `/dev/sda1`, `/mnt/usb/a.txt`",
                                    "**Error handling** near the hardware", "**Synchronous** calls over async hardware",
                                    "**Buffering**; **shared** vs **dedicated** devices"], {"size": 14}),
    ("head", 0.5, 4.95, 12.3, 0.4, "The kernel I/O subsystem provides", {"size": 15}),
    ("items", 0.5, 5.35, 6.1, 1.55, ["**I/O scheduling** (disk queue), **buffering**, **caching**",
                                     "**Spooling** and device **reservation**",
                                     "**Error handling**: retry, then return an error code"], {"size": 15, "gap": 1}),
    ("items", 6.7, 5.35, 6.1, 1.55, ["**I/O protection**: I/O instructions are **privileged**",
                                     "**Kernel data structures**: open-file and device tables",
                                     "**Power management** of idle devices"], {"size": 15, "gap": 1}),
], notes="Tanenbaum 5.2.1 (goals), figure 5-17 (layers), Silberschatz 13.4 (kernel I/O subsystem).")

compose("Interrupt handlers, drivers and device-independent software", [
    ("head", 0.5, 1.2, 3.95, 0.4, "Interrupt handlers"),
    ("items", 0.5, 1.65, 3.95, 2.75, ["Hide interrupts deep in the OS", "Driver starts I/O and **blocks**",
                                      "Handler saves registers, acknowledges the controller, **unblocks** the driver"],
     {"size": 15}),
    ("head", 4.67, 1.2, 3.95, 0.4, "!!Device drivers!!"),
    ("items", 4.67, 1.65, 3.95, 2.75, ["**Device-specific** kernel code, written by the maker",
                                       "Turn abstract read / write into **controller commands**",
                                       "Two standard kinds: **block** and **character** drivers"], {"size": 15}),
    ("head", 8.85, 1.2, 3.95, 0.4, "Device-independent + user"),
    ("items", 8.85, 1.65, 3.95, 2.75, ["**Uniform interface**, buffering, error reporting, block size",
                                       "Allocate **dedicated** devices", "User space: `printf`, `scanf`, **spooling** daemons"],
     {"size": 15}),
    ("head", 0.5, 3.75, 12.3, 0.4, "One `read()` through the layers", {"size": 16}),
    ("draw", 0.5, 4.2, 12.3, 1.6, lambda dd, s: flow(dd, s, [
        "1 `read(fd, buf, n)` traps into the kernel", "2 check rights; look in the **buffer cache**",
        "3 miss: call the **disk driver**; process **blocks**", "4 driver programs the controller; **DMA** fills a buffer",
        "5 **interrupt**: the handler wakes the driver", "6 data copied to `buf`; process **ready**; returns n"], h=1.6, size=14)),
    ("text", 0.5, 6.0, 12.3, 0.5, "!!In plain words!!: you write only the address on a parcel; the post office picks the "
                                   "route and the van; the doorbell tells you it arrived", {"size": 15}),
], notes="The teacher: device drivers are software modules plugged into the OS to handle a particular device.")

prn, prn_cr = img("EPSON DOT MATRIX PRINTER LQ-90KP.jpg")
compose("Blocking, non-blocking and asynchronous I/O", [
    ("draw", 0.5, 1.2, 12.3, 3.5, blocking),
    ("head", 0.5, 4.8, 4.0, 0.4, "Blocking"),
    ("items", 0.5, 5.2, 4.0, 1.7, ["Process **sleeps** until data is there", "Default `read()`; easy to program"], {"size": 15}),
    ("head", 4.65, 4.8, 4.0, 0.4, "Non-blocking"),
    ("items", 4.65, 5.2, 4.0, 1.7, ["Returns **at once** with what is ready", "`O_NONBLOCK`, `select()` / `poll()`"],
     {"size": 15}),
    ("head", 8.8, 4.8, 4.0, 0.4, "Asynchronous", {"color": ACCENT}),
    ("items", 8.8, 5.2, 4.0, 1.7, ["Returns at once; the OS **signals** when done", "Linux `io_uring`, POSIX `aio`"],
     {"size": 15}),
], notes="Silberschatz 13.3.4. In plain words: blocking = wait at the counter for your coffee; non-blocking = ask "
         "'ready?' now and then; asynchronous = take a buzzer and sit down.")

compose("Buffering, caching and spooling", [
    ("draw", 0.5, 1.2, 8.0, 2.9, buffers),
    ("items", 8.7, 1.2, 4.1, 2.9, ["!!Buffer!!: memory that holds data between a device and a process",
                                   "**Double**: the device fills one buffer while the process empties the other",
                                   "**Circular**: more than two, used as a ring"], {"size": 15}),
    ("table", 0.5, 4.3, 6.6, 2.55, [["", "Buffer", "Cache", "Spool"],
                                    ["Holds", "data in transit", "a copy", "whole jobs"],
                                    ["Where", "memory", "memory", "disk"],
                                    ["Why", "speed / size mismatch", "fast repeat access", "share a printer"],
                                    ["Example", "keyboard line", "page cache", "print queue"]],
     {"col_w": [1.2, 1.9, 1.85, 1.65], "size": 14}),
    ("img", 7.3, 4.3, 2.1, 2.0, prn),
    ("text", 7.3, 6.32, 2.1, 0.55, "a printer: a dedicated device", {"size": 12, "color": GREY}),
    ("items", 9.6, 4.25, 3.2, 2.65, ["!!Spooling!!: jobs wait in a **spool directory**; a **daemon** prints them (CUPS)",
                                     f"{NB} blocks, T = {BT}, C = {BC}, M = {BM} ms: {nobuf} / {single_} / !!{double_} ms!! "
                                     "(none / single / double)"], {"size": 14}),
], credit=prn_cr, notes="Why buffer: speed mismatch, size mismatch (network packets), copy semantics for write(). "
                        "Stallings 11.4: no buffer T + C, single max(T, C) + M, double max(T, C) per block (assignment B2).")

hdd, hdd_cr = img("Laptop-hard-drive-exposed.jpg")
chs, chs_cr = img("Cylinder Head Sector.svg")
compose("Secondary storage: disk structure", [
    ("draw", 0.5, 1.2, 7.4, 3.4, disk),
    ("img", 8.1, 1.2, 4.7, 3.3, hdd),
    ("text", 8.1, 4.52, 4.7, 0.3, "laptop hard disk: platter, spindle, arm with head", {"size": 12, "color": GREY}),
    ("items", 0.5, 4.75, 8.6, 2.15, ["**Platter**: magnetic disk, both surfaces used; **track**: one ring; "
                                     "**sector**: part of a track, 512 B or 4 KB",
                                     "!!Cylinder!!: the same track on all surfaces; one **head** per surface, all on one **arm**",
                                     "OS sees an array of **logical blocks** (LBA 0, 1, 2 …) mapped from the outermost cylinder in",
                                     "Secondary storage: **non-volatile**, large, cheap, slower than RAM"], {"size": 15}),
    ("img", 9.4, 4.85, 3.4, 2.05, chs),
], credit=credits(hdd_cr, chs_cr), notes="Teacher's slides 12 to 14. Logical blocks are mapped sequentially from sector 0 "
                                         "of the outermost cylinder.")

act, act_cr = img("Actuator arm assembly of a hard disk drive.jpg")
compose("Disk access time", [
    ("draw", 0.5, 1.2, 7.6, 2.75, access),
    ("img", 8.3, 1.2, 4.5, 2.75, act),
    ("head", 0.5, 4.05, 6.0, 0.4, "Formulas (Stallings, teacher's L2)", {"size": 15}),
    ("items", 0.5, 4.45, 6.0, 2.45, ["Seek: **Ts = m × n + s** (n tracks, m per track, s start-up)",
                                     "Average latency = **1 / (2r)**; transfer **T = b / (r N)**",
                                     "!!Ta = Ts + 1/(2r) + b/(rN)!!",
                                     f"3600 rpm → {60000 / 3600:.1f} ms per turn, latency {60000 / 3600 / 2:.1f} ms"],
     {"size": 15}),
    ("head", 6.8, 4.05, 6.0, 0.4, f"Example: {ts} ms seek, {rpm} rpm, {spt} sectors/track", {"size": 15}),
    ("items", 6.8, 4.45, 6.0, 2.45, [f"Turn = 60000 / {rpm} = **{rev:g} ms**; latency **{lat:g} ms**; one sector **{xfer1:.3f} ms**",
                                     f"Random sector: {ts} + {lat:g} + {xfer1:.3f} = !!{ts + lat + xfer1:.3f} ms!!",
                                     f"File of 2500 sectors: sequential **{seq_ms:g} ms**, random **{rnd_ms / 1000:.2f} s**",
                                     "!!In plain words!!: a record player: move the arm, wait for the song, play"],
     {"size": 15}),
], credit=act_cr, notes="Seek time dominates, so disk scheduling cuts seek. Sequential vs random: Stallings 11.5, "
                        "assignment B3 has the full working.")

ram, ram_cr = img("IBM 350 RAMAC.jpg")
ssd, ssd_cr = img("SAMSUNG SATA SSD 870 QVO 1TB FRONT.jpg")
compose("Then and now: HDD vs SSD", [
    ("img", 0.5, 1.2, 3.5, 2.4, ram),
    ("text", 0.5, 3.62, 3.5, 0.5, "**1956** IBM 350 RAMAC: fifty 24-inch platters, about 5 million characters", {"size": 12}),
    ("img", 0.5, 4.25, 3.5, 2.1, ssd),
    ("text", 0.5, 6.37, 3.5, 0.4, "**today**: SSD, flash, no moving parts", {"size": 12}),
    ("table", 4.3, 1.25, 8.5, 3.3, [["", "Hard disk (HDD)", "Solid-state drive (SSD)"],
                                    ["Storage", "magnetic platters", "NAND flash chips"],
                                    ["Moving parts", "spindle, arm", "none"],
                                    ["Random read", "≈ 5 to 10 ms", "≈ 0.02 to 0.1 ms"],
                                    ["Access time", "depends on head position", "about the same for every block"],
                                    ["Write", "overwrite in place", "erase a whole block first; limited cycles"],
                                    ["Best scheduler", "SCAN / LOOK family", "FCFS (Linux: none)"]],
     {"col_w": [1.9, 2.9, 3.7], "size": 14, "hl": {(6, None)}}),
    ("items", 4.3, 4.75, 8.5, 2.15, ["**FTL** (Flash Translation Layer) maps logical blocks to flash pages",
                                     "**Wear levelling** spreads writes; **TRIM** tells the SSD which blocks are free",
                                     "**NVMe**: many deep queues over PCIe; magnetic **tape** still holds backups and archives"],
     {"size": 15}),
], credit=credits(ram_cr, ssd_cr), notes="Order-of-magnitude numbers. On an SSD reordering requests by cylinder brings "
                                         "nothing: there is no arm.")

d.statement("many requests wait for the disk arm. which one first?",
            "Order the requests to make the !!total head movement!! small, and serve everybody.")

lift, lift_cr = img("Elevator buttons 2015-07 1436030703.JPG")
d.explain("Disk scheduling in plain words",
          "A lift in a tall building does not go to floors in the order people pressed the buttons. "
          "It goes **up**, stopping at every pressed floor, then comes **down**. Fewer metres travelled, "
          "and nobody waits for ever.",
          ["Floors = !!cylinders!!; lift = disk **arm**", "!!SCAN!! is the **elevator algorithm**",
           "!!Starvation!!: a request that is never served (SSTF risk)",
           f"Running example (teacher's): cylinders **0 to 199**, head at **{HEAD}**, queue `{', '.join(map(str, Q))}`"],
          path=lift, credit=lift_cr, notes="This is the teacher's question (and Silberschatz's). Every algorithm uses this queue.")

names = {"fcfs": "FCFS: first come, first served", "sstf": "SSTF: shortest seek time first",
         "scan": "SCAN (elevator), toward 0 first", "cscan": "C-SCAN (circular SCAN)", "look": "LOOK, toward 0 first",
         "clook": "C-LOOK"}
rules = {"fcfs": ["Serve in **arrival order**: fair, but the arm swings wildly"],
         "sstf": ["Serve the **closest** request next", "Like SJF: good total, far requests may **starve**"],
         "scan": ["Sweep to **one end** serving requests, then **reverse**"],
         "cscan": ["Sweep toward 199; at the end **jump back to 0** without serving", "More **uniform wait**"],
         "look": ["Like SCAN, but turn at the **last request**, not the disk end"],
         "clook": ["Like C-SCAN, but only to the **last request**, then jump to the **lowest request**"]}
jumps = {"cscan": (PATHS["cscan"].index(0) + 1,), "clook": (PATHS["clook"].index(min(Q)) + 1,)}
for pair, title in [(("fcfs", "sstf"), "FCFS and SSTF"), (("scan", "cscan"), "SCAN and C-SCAN"),
                    (("look", "clook"), "LOOK and C-LOOK")]:
    parts, extra = [], ""
    for i, a in enumerate(pair):
        x = 0.5 + i * 6.3
        png = chart(a, PATHS[a], HEAD, Q, jumps.get(a, ()))
        parts += [("head", x, 1.2, 6.0, 0.4, names[a]),
                  ("img", x, 1.65, 6.0, 2.75, png),
                  ("items", x, 4.5, 6.0, 2.4, rules[a] + [f"Order: {HEAD} → " + " → ".join(map(str, PATHS[a])),
                                                          "Total = " + sum_line(PATHS[a], HEAD)], {"size": 15})]
        if a == "fcfs":
            extra += " FCFS: some notes print 532; that sum leaves out the 122 to 14 move of 108 cylinders."
        if a in jumps:
            ret = moves(PATHS[a], HEAD)[jumps[a][0] - 1]
            extra += f" {LABEL[a]}: the dashed return is {ret} cylinders; without it the total is {TOT[a] - ret}."
    compose(f"Disk scheduling: {title}", parts, notes="Queue 98, 183, 37, 122, 14, 124, 65, 67; head 53." + extra)

png = chart("cscan_left", P2, H2, Q2, (P2.index(199) + 1,))
compose("Comparing the algorithms; C-SCAN moving left", [
    ("table", 0.5, 1.25, 6.1, 3.3, [["Algorithm", "Total", "Note"]] +
     [[LABEL[a], str(TOT[a]), n] for (a, _), n in zip(ALGOS, ["fair, slow", "may starve", "toward 0 first",
                                                              "with 199 → 0 return", "toward 0 first", "with 183 → 14 return"])],
     {"col_w": [1.6, 1.2, 3.3], "size": 14, "hl": {(i + 1, 1) for i, (a, _) in enumerate(ALGOS) if TOT[a] == min(TOT.values())}}),
    ("items", 0.5, 4.75, 6.1, 2.15, ["SSTF and SCAN are good defaults; LOOK / C-LOOK are what real systems use",
                                     "Totals depend on the **direction** and on whether the **return sweep** counts: "
                                     "state both in the exam"], {"size": 15}),
    ("head", 6.9, 1.2, 5.9, 0.4, "Teacher's example: C-SCAN moving toward 0"),
    ("img", 6.9, 1.65, 5.9, 2.7, png),
    ("items", 6.9, 4.45, 5.9, 2.45, [f"Queue `{', '.join(map(str, Q2))}`; head **{H2}**, moving toward 0",
                                   f"Order: {H2} → " + " → ".join(map(str, P2)),
                                   "Total = " + sum_line(P2, H2)], {"size": 15}),
], notes="From the teacher's unit 6 slide 28 (it says '100 tracks', but the cylinders run to 199).")

png = chart("p_clook", PP["clook"], PH, PQ, (PP["clook"].index(min(PQ)) + 1,))
compose("Worked example 2: head at 50, moving toward 199", [
    ("table", 0.5, 1.25, 12.3, 2.95, [["Algorithm", "Order of service (from 50)", "Total", "Average"]] +
     [[LABEL[a], " → ".join(map(str, PP[a])), str(PT[a]), f"{PT[a] / len(PQ):.1f}"] for a, _ in ALGOS],
     {"col_w": [1.8, 7.7, 1.3, 1.5], "size": 14, "hl": {(2, None)}}),
    ("img", 0.5, 4.35, 6.6, 2.4, png),
    ("items", 7.3, 4.35, 5.5, 2.55, [f"Queue `{', '.join(map(str, PQ))}`, cylinders 0 to 199",
                                     "**Average** seek = total / 7 requests",
                                     "199 and 0 in an order are the disk ends, not requests",
                                     "Chart: **C-LOOK**; the dashed jump 190 → 16 is counted",
                                     "More: assignment B6 and B7 (5000 cylinders)"], {"size": 15}),
], notes="SSTF wins here (208). C-SCAN and C-LOOK totals include the return sweep. SSTF ties go to the lower cylinder in this code.")

def totals_chart():
    fig, ax = plt.subplots(figsize=(8.2, 2.6), dpi=170)
    labs = [LABEL[a] for a, _ in ALGOS]
    vals = [TOT[a] for a, _ in ALGOS]
    bars = ax.barh(labs, vals, color=["#F06E6E" if v == min(vals) else "#BBBBBB" for v in vals])
    for b, v in zip(bars, vals):
        ax.text(v + 6, b.get_y() + b.get_height() / 2, str(v), va="center", fontsize=12)
    ax.invert_yaxis(); ax.set_xlim(0, 720); ax.tick_params(labelsize=12)
    ax.set_title("total head movement, teacher's queue (head 53)", fontsize=12)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    out = ASSETS / "unit6_totals.png"
    fig.savefig(out); plt.close(fig)
    return out


compose("Choosing an algorithm; exam traps", [
    ("head", 0.5, 1.2, 4.0, 0.4, "Which one when"),
    ("img", 0.5, 4.3, 8.2, 2.6, totals_chart()),
    ("items", 0.5, 1.65, 4.0, 2.6, ["**Light load**: all give the same result", "**Heavy load**: SCAN / C-SCAN family, no starvation",
                                    "**SSTF**: good average, unfair to far cylinders", "**C-SCAN / C-LOOK**: most **uniform** wait",
                                    "**SSD**: FCFS; there is no arm"], {"size": 15}),
    ("head", 4.7, 1.2, 4.0, 0.4, "Traps", {"color": ACCENT}),
    ("items", 4.7, 1.65, 4.0, 2.6, ["Read the **direction**: given, or from the previous request",
                                    "SCAN goes to the **disk end**; LOOK does not", "C-SCAN return: state if you **count** it",
                                    "Count **moves**, not cylinders served", "SSTF ties: state your rule"], {"size": 15}),
    ("head", 8.9, 1.2, 3.9, 0.4, "Linux I/O schedulers"),
    ("code", 8.9, 1.65, 3.9, 1.35, "$ cat /sys/block/sda/\\\n      queue/scheduler\n!![mq-deadline] kyber bfq none",
     {"size": 12}),
    ("items", 8.9, 3.1, 3.9, 3.8, ["**mq-deadline**: sorted by sector + a deadline per request (no starvation)",
                                   "**BFQ**: fair share per process", "**none**: FCFS, for NVMe SSDs"], {"size": 15}),
], notes="The direction and the return-sweep rule change the answer; examiners accept either if stated. "
         "Modern Linux uses blk-mq; the deadline idea fixes SSTF's starvation.")

d.quiz("Test yourself: I/O and disks", [
    (1, "Which needs fewer CPU cycles for a 1 MB disk read: interrupt-driven I/O or DMA? Why?"),
    (2, "Why does SCAN never starve a request, while SSTF can?"),
    (3, "Your laptop has an NVMe SSD. Which disk-scheduling algorithm would you pick, and why?"),
], notes="1 DMA: one interrupt per block instead of one per word. 2 SCAN sweeps over every cylinder in each pass, so "
         "a request waits at most two sweeps; SSTF keeps serving new near requests. 3 FCFS (Linux 'none'): no arm, "
         "access time is about the same for every block, so reordering only adds CPU work.")

d.statement("what is a file?", "The OS's !!logical!! view of stored data: a named collection on secondary storage.")

cab, cab_cr = img("Card Filing Cabinet.jpg")
d.explain("Files and directories in plain words",
          "An office keeps papers in labelled **folders** inside **drawers** of a cabinet. You ask for "
          "\"drawer Accounts, folder 2025, sheet 3\". You never ask where the paper is in the building. "
          "The OS does the same with blocks on a disk.",
          ["!!File!!: named data; the smallest unit a user can allocate", "!!Directory!!: a folder that maps names to files",
           "!!Path name!!: the list of folders down to the file", "**File management**: create, locate, organise, change, delete"],
          path=cab, credit=cab_cr, notes="Teacher: file management means manipulating files: creating, modifying, deleting, locating.")

compose("File attributes and operations", [
    ("table", 0.5, 1.25, 6.0, 3.6, [["Attribute", "Meaning"], ["Name", "human-readable name"],
                                    ["Identifier", "unique number in the file system"], ["Type", "where supported"],
                                    ["Location", "device and block addresses"], ["Size", "bytes or blocks"],
                                    ["Protection", "who may read, write, run"], ["Time, user", "created, changed, used; owner"]],
     {"col_w": [1.8, 4.2], "size": 14, "align": "l"}),
    ("table", 6.8, 1.25, 6.0, 3.6, [["Operation", "What the OS does"], ["create", "find space, add a directory entry"],
                                    ["open", "search directory, copy entry to open-file table"],
                                    ["read / write", "at the current-position pointer"], ["seek", "set the file pointer"],
                                    ["delete", "free space, remove the entry"], ["truncate", "keep attributes, length 0"],
                                    ["close", "remove from the open-file table"]],
     {"col_w": [1.6, 4.4], "size": 14, "align": "l"}),
    ("items", 0.5, 5.05, 12.3, 1.85, ["Attributes live in the directory entry or the **FCB** (File Control Block; UNIX: **inode**)",
                                      "The **open-file table** keeps file pointer, open count, disk location, access rights",
                                      "File types: executable (exe, none), object (o), source (c, py), script (sh), "
                                      "library (so, dll), archive (zip), media (mp4); UNIX does not enforce extensions"],
     {"size": 15}),
], notes="Teacher's slides 20 to 23: attributes, operations, access permissions, file systems; types table.")

compose("Open files: two levels of tables", [
    ("draw", 0.5, 1.2, 8.6, 4.6, oft),
    ("items", 9.3, 1.2, 3.5, 5.7, ["`open()` returns a **file descriptor**: an index into the process's own table",
                                   "Each open keeps its **own offset**", "The file's data, inode and **open count** are shared",
                                   "Count reaches 0 → entry leaves memory", "Windows calls the index a **handle**"],
     {"size": 15}),
    ("text", 0.5, 5.95, 8.6, 0.9, "!!In plain words!!: two readers of one library book each keep their own bookmark; "
                                 "the book itself is one", {"size": 15}),
], notes="Silberschatz 11.1.2.")

catl, catl_cr = img("Card catalog at the Indiana State Library - interior view of catalog cards.jpg")
compose("Access methods: sequential, direct, indexed", [
    ("draw", 0.5, 1.2, 12.3, 2.75, seq_direct),
    ("draw", 0.5, 4.05, 6.0, 2.85, indexed),
    ("img", 6.7, 4.05, 2.1, 2.85, catl),
    ("items", 9.0, 4.0, 3.8, 2.9, ["**Sequential**: a cassette tape", "**Direct**: a music app, any song",
                                   "**Indexed**: a library card drawer, then the shelf",
                                   "Direct uses **relative** block numbers"], {"size": 15}),
], credit=catl_cr, notes="Teacher's slide 22: sequential, direct/relative, indexed sequential. IBM ISAM uses a master index "
                         "and a secondary index.")

compose("Directory structure: single-level and two-level", [
    ("items", 0.5, 1.2, 4.1, 5.7, ["!!Directory!!: a table of the files on a device, with their attributes",
                                   ("Operations", ["search, create, delete, rename", "list, traverse"]),
                                   ("Goals", ["**efficiency**: find fast", "**naming**: convenient names",
                                              "**grouping**: by user, project, type"]),
                                   "**Single-level**: names must be unique for everybody",
                                   "**Two-level**: a **UFD** (user file directory) per user; path = user + file"],
     {"size": 15}),
    ("draw", 4.8, 1.2, 8.0, 2.55, single),
    ("draw", 4.8, 3.95, 8.0, 2.95, two_level),
], notes="Teacher's slides 24, 25: listing of related files; operations create, search, delete, rename, traverse, list.")

compose("Tree-structured directories and mounting", [
    ("draw", 0.5, 1.2, 8.6, 2.75, tree),
    ("items", 9.3, 1.2, 3.5, 2.75, ["**Current directory**", "**Absolute** path from `/`; **relative** from the current one",
                                    "Delete a full directory: refuse or `rm -r`"], {"size": 15}),
    ("draw", 0.5, 4.1, 8.6, 2.8, mount),
    ("items", 9.3, 4.1, 3.5, 2.8, ["!!Mount!!: attach another file system's root at a directory",
                                   "One tree for the user; Windows uses drive letters", "`umount` detaches it"], {"size": 15}),
], notes="Silberschatz 11.3 and 11.4.")

compose("Acyclic and general graphs; hard and symbolic links", [
    ("draw", 0.5, 1.2, 6.0, 2.85, acyclic),
    ("draw", 6.8, 1.2, 6.0, 2.85, general),
    ("head", 0.5, 4.2, 6.0, 0.4, "Hard link: `ln a b`"),
    ("items", 0.5, 4.65, 6.0, 2.25, ["Second **directory entry** for the **same inode**; link count 1 → 2",
                                     "Data stays until count = 0; not across file systems",
                                     "Acyclic graph: sharing with **reference counts**"], {"size": 15}),
    ("head", 6.8, 4.2, 6.0, 0.4, "Symbolic link: `ln -s a b`", {"color": ACCENT}),
    ("items", 6.8, 4.65, 6.0, 2.25, ["A small file holding a **path name**; type `l`",
                                     "Target deleted → **dangling** link", "General graph: cycles → searches may loop; "
                                     "needs **garbage collection**"], {"size": 15}),
], notes="Most systems allow hard links only to files and do not follow symbolic links during traversal.")

compose("File-system structure and directory implementation", [
    ("draw", 0.5, 1.2, 7.6, 3.6, fs_layers),
    ("text", 0.5, 4.85, 7.6, 0.7, "each layer uses the one below; lower layers are **shared** by many file systems "
                                  "(ext4, FAT, NTFS)", {"size": 15}),
    ("head", 8.3, 1.2, 4.5, 0.4, "Linear list"),
    ("items", 8.3, 1.6, 4.5, 2.1, ["(name, pointer) pairs; simple", "Search is **linear**: slow",
                                   "Sorted list / tree: faster search"], {"size": 15}),
    ("head", 8.3, 3.75, 4.5, 0.4, "Hash table", {"color": ACCENT}),
    ("items", 8.3, 4.15, 4.5, 2.75, ["Hash the name → table slot", "Search time **greatly reduced**",
                                     "**Collisions**: chain entries", "Fixed size: growing means rehashing"], {"size": 15}),
    ("items", 0.5, 5.6, 7.6, 1.3, ["Real systems: ext4 uses hashed **HTree** directories; NTFS uses a **B+ tree**"], {"size": 15}),
], notes="Silberschatz figure 12.1 (teacher's slide 26) and section 12.3.")


def lsl(dd, s):
    dd.text(s, "$ ls -l report.sh", 0.5, 1.2, 6, 0.4, size=16, font=MONO)
    parts = [("-", "pale", "type"), ("rwx", "accent", "owner"), ("r-x", "paleblue", "group"), ("---", "light", "others"),
             ("2", "white", "links"), ("asha staff", "white", "owner, group"), ("4096", "white", "size"),
             ("report.sh", "white", "name")]
    x = 0.5
    for t, f, lab in parts:
        w = 0.25 + 0.17 * len(t)
        dd.box(s, x, 1.7, w, 0.5, t, fill=f, size=16, font=MONO, lw=0.75)
        dd.text(s, lab, x - 0.2, 2.22, w + 0.4, 0.35, size=12, align="c", color=GREY)
        x += w + 0.08


compose("File protection and sharing", [
    ("items", 0.5, 1.2, 6.0, 5.7, [("**Access types**: read, write, execute, append, delete, list", []),
                                   ("!!ACL!! (access-control list): per file, (user, rights) pairs",
                                    ["exact, but long; NTFS and Linux `setfacl`"]),
                                   ("**UNIX**: owner, group, others × **r w x** = 9 bits", ["`rwxr-x---`: owner all, group read + run"]),
                                   ("**Sharing**: owner and group IDs; remote via **NFS**, **SMB**", []),
                                   ("**Locks**: **shared** (readers) vs **exclusive** (writer)",
                                    ["**mandatory** (Windows) vs **advisory** (UNIX `flock`)"])], {"size": 15}),
    ("draw", 6.8, 1.2, 6.0, 1.4, lsl),
    ("table", 6.8, 2.85, 6.0, 2.6, [["Bits", "4 + 2 + 1", "Octal"]] + [[p[i:i + 3], " + ".join(str(v if ch != "-" else 0) for ch, v in zip(p[i:i + 3], (4, 2, 1))),
                                         octal(p)[i // 3]] for p in ["rwxr-x---"] for i in (0, 3, 6)]
     + [["all", "rwxr-x---", f"!!{octal('rwxr-x---')}!!"]], {"col_w": [1.5, 2.5, 2.0], "size": 14, "mono": True}),
    ("items", 6.8, 5.55, 6.0, 1.35, ["r = 4, w = 2, x = 1; add per class", "Test yourself: what is `rw-r--r--` in octal?"],
     {"size": 15}),
], notes=f"Silberschatz 11.5 and 11.6. Answer: rw-r--r-- = {octal('rw-r--r--')}. More chmod numericals in the lab slide "
         "and assignment B14.")

d.explain("Allocation in plain words",
          "**Contiguous**: a family books seats side by side in a cinema. Easy to find; hard if one more person comes.\n"
          "**Linked**: a treasure hunt. Each clue says where the next one is. You must follow every clue.\n"
          "**Indexed**: a book's table of contents. One page lists where every chapter starts.",
          ["!!Contiguous!!: start + length", "!!Linked!!: each block points to the next; **FAT** keeps the links in one table",
           "!!Indexed!!: one **index block** holds all pointers; UNIX **inode**",
           "!!Free-space management!!: which blocks are still empty"],
          notes="Three answers to: how are a file's blocks placed on the disk?")

compose("Contiguous and linked allocation", [
    ("draw", 0.5, 1.2, 8.4, 2.7, contiguous),
    ("draw", 0.5, 4.1, 8.4, 2.8, linked),
    ("head", 9.1, 1.2, 3.7, 0.4, "Contiguous"),
    ("items", 9.1, 1.6, 3.7, 2.4, ["Fast sequential and direct access", "**External fragmentation**; growth is hard",
                                   f"Byte {LA}, {BLK}-B blocks: block start + **{lq}**, offset **{lr}**"], {"size": 14}),
    ("head", 9.1, 4.05, 3.7, 0.4, "Linked", {"color": ACCENT}),
    ("items", 9.1, 4.45, 3.7, 2.45, ["No fragmentation; files grow", "Only **sequential** access is fast; a broken link loses the rest",
                                     f"4-B pointer: {LA} / {BLK - 4} = **{kq}** rem {kr} → 4th block (**{LINK[kq]}**)"],
     {"size": 14}),
], notes="Silberschatz figures 12.5 and 12.6. Linked chain 9 → 16 → 1 → 10 → 25. Mapping: Silberschatz 12.4; assignment B10.")

compose("FAT and indexed allocation", [
    ("draw", 0.5, 1.2, 5.9, 3.9, fat),
    ("draw", 6.7, 1.2, 6.1, 3.9, indexed_alloc),
    ("items", 0.5, 5.2, 5.9, 1.7, ["**FAT**: the chain lives in **one table**; cache it in memory",
                                   f"FAT32, 32 GB, 4 KB clusters: 2^23 entries × 4 B = **{fat32_entries * 4 // 2 ** 20} MB**"],
     {"size": 14}),
    ("items", 6.7, 5.2, 6.1, 1.7, ["**Index block** (19) holds every pointer: direct access, no fragmentation",
                                   f"Byte {LA}: entry {lq} → block **{IDX[lq]}**, offset {lr}"], {"size": 14}),
], notes="Silberschatz figures 12.7 and 12.8. FAT16: 2^16 clusters × 32 KB = 2 GB maximum volume (assignment B11).")

compose("The UNIX inode: combined scheme", [
    ("draw", 0.5, 1.2, 7.4, 5.0, inode),
    ("head", 8.1, 1.2, 4.7, 0.4, f"Largest file: {BS // 1024} KB blocks, {PS_}-B pointers", {"size": 15}),
    ("items", 8.1, 1.65, 4.7, 5.25, [f"{BS} / {PS_} = **{ppb} pointers** per index block",
                                     f"12 direct: **{hb(sizes[0])}**", f"Single indirect: {ppb} × 4 KB = **{hb(sizes[1])}**",
                                     f"Double: {ppb}² × 4 KB = **{hb(sizes[2])}**", f"Triple: {ppb}³ × 4 KB = **{hb(sizes[3])}**",
                                     f"Total ≈ !!{total / 2 ** 40:.2f} TB!!",
                                     "**Small files** use direct pointers only: fast"], {"size": 15}),
], notes="Silberschatz figure 12.9 (UFS); ext2/ext3 use the same 12 + 3 layout. Byte-offset and index-count numericals: B9.")

compose("Comparing allocation; efficiency and performance", [
    ("table", 0.5, 1.25, 7.2, 2.9, [["", "Contiguous", "Linked / FAT", "Indexed"],
                                    ["Sequential access", "fast", "fast", "fast"],
                                    ["Direct access", "fast", "slow (FAT: better)", "fast"],
                                    ["External fragmentation", "yes", "no", "no"],
                                    ["File growth", "hard", "easy", "easy"],
                                    ["Space overhead", "none", "pointer per block", "index blocks"]],
     {"col_w": [2.2, 1.5, 2.0, 1.5], "size": 14, "hl": {(3, 1)}}),
    ("items", 0.5, 4.35, 7.2, 2.55, ["Many systems mix them: ext4 **extents** (start + length runs) in an indexed tree",
                                     "NTFS keeps small files **inside** the MFT record itself"], {"size": 15}),
    ("head", 8.0, 1.2, 4.8, 0.4, "Efficiency depends on"),
    ("items", 8.0, 1.6, 4.8, 1.9, ["allocation and directory algorithms", "what the inode stores (last access time)",
                                   "pointer size (32 vs 64 bit)"], {"size": 15}),
    ("head", 8.0, 3.55, 4.8, 0.4, "Performance tricks", {"color": ACCENT}),
    ("items", 8.0, 3.95, 4.8, 2.95, ["**Buffer / page cache** in memory", "**Read-ahead**, **free-behind** for sequential files",
                                     "**Asynchronous** writes; synchronous only for metadata",
                                     "Inodes spread over the disk, near their data"], {"size": 15}),
], notes="Silberschatz 12.6. A unified buffer cache avoids double caching of file data.")

compose("Free-space management", [
    ("draw", 0.5, 1.2, 12.3, 1.55, bitvec),
    ("items", 0.5, 2.85, 12.3, 0.9, [f"!!Bit vector!!: 1 bit per block (1 = free). 1 TB disk, 4 KB blocks → 2^28 bits = "
                                     f"**{nb_1tb // 8 // 2 ** 20} MB**; first free block = 32 × (zero words) + offset of first 1"],
     {"size": 15}),
    ("draw", 0.5, 3.85, 6.2, 2.4, freelist),
    ("text", 0.5, 6.3, 6.2, 0.6, "!!Linked list!!: each free block stores the next one; no extra space, slow to walk",
     {"size": 14}),
    ("head", 6.9, 3.85, 5.9, 0.4, "Grouping and counting"),
    ("items", 6.9, 4.25, 5.9, 2.65, ["**Grouping**: first free block holds n addresses; the n-th holds the next group",
                                     "**Counting**: (first block, count) per run: " + ", ".join(f"({a}, {n})" for a, n in runs_),
                                     "Test yourself: when is a free list smaller than a bitmap?"], {"size": 14}),
], notes="Silberschatz 12.5. Bitmap vs list: a list of 32-bit numbers is smaller when fewer than 1/32 of the blocks are "
         "free (assignment B12).")

r6, r6_cr = img("RAID 6.svg")
compose("RAID: redundant array of independent disks", [
    ("draw", 0.5, 1.2, 8.3, 3.2, raid),
    ("img", 9.0, 1.2, 3.8, 2.7, r6),
    ("text", 9.0, 3.95, 3.8, 0.4, "RAID 6: two parity blocks (p, q) per stripe", {"size": 12, "color": GREY}),
    ("table", 0.5, 4.55, 7.6, 2.35, [["Level", "Idea", "Survives", f"{RAIDN} × {RAIDT} TB"],
                                     ["0", "striping, no redundancy", "none", f"{cap_r['0']} TB"],
                                     ["1", "mirroring", "1 disk", f"{cap_r['1 (2 disks)']} TB (2 disks)"],
                                     ["5", "parity spread over all disks", "1 disk", f"{cap_r['5']} TB"],
                                     ["6", "two parities (P + Q)", "2 disks", f"{cap_r['6']} TB"],
                                     ["1+0", "stripe over mirrored pairs", "1 per pair", f"{cap_r['10']} TB"]],
     {"col_w": [0.8, 3.3, 1.4, 2.1], "size": 13, "hl": {(3, None)}}),
    ("items", 8.3, 4.45, 4.5, 2.45, ["Parity = **XOR** of the data blocks; any one lost block = XOR of the rest",
                                     f"`{D1:08b}` ⊕ `{D2:08b}` ⊕ `{D3:08b}` = `{PAR:08b}`",
                                     "!!In plain words!!: keep photocopies, or a checksum page"], {"size": 14}),
], credit=r6_cr, notes="Teacher: disks fail because of moving parts and tight tolerances. RAID levels 2, 3, 4 (bit/byte "
                       "striping, one parity disk) are rare today. Full working: assignment B13.")


def journal(dd, s):
    flow(dd, s, ["1 write the change to the **journal**", "2 write a **commit** record", "3 write in place (**checkpoint**)",
                 "4 free the journal entry"], y=1.8, h=1.0, size=15)


compose("Reliability, journaling and real file systems", [
    ("items", 0.5, 1.2, 4.3, 3.2, ["Disk **MTTF** (mean time to failure) ≈ 100 000 h; with 100 disks one fails every 1000 h",
                                   f"Mirrored pair, 10 h repair: MTTF² / (2 × MTTR) = **{mttdl_h / 1e6:.0f} million h** ≈ "
                                   f"{mttdl_h / 8760:,.0f} years",
                                   "Plus **backups**: RAID does not undo `rm`"], {"size": 14}),
    ("draw", 5.0, 1.2, 7.8, 1.25, journal),
    ("items", 5.0, 2.55, 7.8, 1.9, ["Crash in the middle of creating a file: inode, bitmap and directory disagree",
                                    "**fsck** checks the whole disk at boot: hours on large disks",
                                    "!!Journaling!!: on reboot, **replay** committed entries, drop the rest: seconds"],
     {"size": 14}),
    ("table", 0.5, 4.55, 12.3, 2.35, [["File system", "Used by", "Journal", "Max file", "Note"],
                                      ["FAT32", "USB sticks, SD cards", "no", "4 GB − 1 B", "simple, everywhere"],
                                      ["exFAT", "large flash cards", "no", "very large", "no 4 GB limit"],
                                      ["NTFS", "Windows", "yes (metadata)", "very large", "ACLs, compression, MFT"],
                                      ["ext4", "Linux, Android", "yes", "16 TB (4 KB blocks)", "extents, HTree directories"]],
     {"col_w": [1.7, 2.7, 1.9, 2.4, 3.6], "size": 13}),
], notes="Silberschatz 10.7 (MTTDL example) and 12.7 (log-structured / journaling file systems). ext4 journal modes: "
         "journal, ordered (default), writeback.")

compose("Disk formatting, boot block and bad blocks", [
    ("draw", 0.5, 1.2, 7.9, 1.0, fmt),
    ("draw", 0.5, 2.4, 7.9, 1.9, boot),
    ("draw", 0.5, 4.5, 7.9, 1.6, bad),
    ("items", 8.6, 1.2, 4.2, 5.7, [("**Low-level formatting**", ["sectors with header, data, trailer (**ECC**); at the factory"]),
                                   ("**Logical formatting**", ["**partition**, then make a file system: free map, root directory"]),
                                   ("**Boot block**", ["ROM bootstrap reads the boot block; **MBR** = boot code + partition table"]),
                                   ("**Bad blocks**", ["controller keeps a **bad-block list**", "**sparing**: remap to a spare",
                                                       "**slipping**: shift sectors down one"])], {"size": 14}),
    ("text", 0.5, 6.25, 7.9, 0.6, "**soft** error: ECC recovers the data; **hard** error: data lost, restore from backup",
     {"size": 15}),
], notes="Teacher's slides 29 and 30: physical formatting; sector sparing (forwarding).")

gpt, gpt_cr = img("GUID Partition Table Scheme.svg")
compose("MBR vs GPT and the boot process", [
    ("table", 0.5, 1.25, 8.0, 2.8, [["", "MBR", "GPT"],
                                    ["Where", "sector 0 (512 B)", "LBA 1 + backup at the disk end"],
                                    ["Partitions", "4 primary", "128 (default)"],
                                    ["Block address", "32-bit → 2^32 × 512 B = 2 TB", "64-bit → about 9.4 ZB"],
                                    ["Firmware", "BIOS", "UEFI (EFI System Partition)"],
                                    ["Safety", "one copy", "two copies + CRC32 checksum"]],
     {"col_w": [1.8, 3.0, 3.2], "size": 14}),
    ("draw", 0.5, 4.25, 8.0, 1.15, lambda dd, s: flow(dd, s, ["firmware: **POST**", "**MBR** code or **ESP** file",
                                                             "boot loader (**GRUB**, Windows Boot Manager)",
                                                             "**kernel** + initramfs", "**init** (systemd, PID 1)"],
                                                     size=15)),
    ("items", 0.5, 5.5, 8.0, 1.4, ["A disk with a boot partition is a **boot disk**", "Test yourself: why can a 4 TB disk "
                                   "not be used fully with MBR?"], {"size": 15}),
    ("img", 8.8, 1.2, 4.0, 5.7, gpt),
], credit=gpt_cr, notes=f"2^32 × 512 B = {2 ** 32 * 512 // 2 ** 40} TiB. Answer: MBR addresses only 2^32 sectors of 512 B.")
assert 2 ** 32 * 512 == 2 * 2 ** 40

compose("From the lab: permissions, commands, a scheduling simulator", [
    ("table", 0.5, 1.25, 5.6, 2.65, [["ls -l bits", "sum", "chmod"]] +
     [[p, " ".join(str(sum(v for ch, v in zip(p[i:i + 3], (4, 2, 1)) if ch != "-")) for i in (0, 3, 6)), octal(p)]
      for p in PERMS], {"col_w": [2.2, 1.9, 1.5], "size": 14, "mono": True}),
    ("items", 0.5, 4.05, 5.6, 2.85, ["`umask 022`: new files 666 − 022 → **644**, directories 777 − 022 → **755**",
                                     "`chmod u+x run.sh`, `chmod 640 notes.txt`, `chown asha:staff f`",
                                     "`ln -s target link`, `ls -i` (inode number), `stat f`",
                                     "`df -h` (free space), `du -sh dir`, `lsblk`, `mount`"], {"size": 15}),
    ("code", 6.4, 1.2, 6.4, 3.55, SIM, {"size": 13}),
    ("text", 6.4, 4.9, 6.4, 1.2, f"output: `{TOT['fcfs']} {TOT['sstf']}`: FCFS and SSTF for the teacher's queue. "
                                  "Extend it with SCAN and C-SCAN for the lab record", {"size": 15}),
], notes="Lab Assignment 1 (Linux basic commands): ls -l, chmod, chown, ln -s, df -h, find. The simulator code runs "
         "inside the slide builder, so the printed output is checked.")

d.summary(["**DMA** moves blocks without the CPU; one interrupt per block",
           "I/O software layers: **user → device-independent → driver → interrupt handler**; buffering, caching, spooling",
           "Disk access = **seek + rotational latency + transfer**; scheduling cuts seek (not needed on SSDs)",
           "FCFS, **SSTF**, **SCAN**, C-SCAN, LOOK, C-LOOK: compare total head movement; state the direction",
           "Files: attributes, access methods, **directories**, protection (**rwx**, ACL), links, mounting",
           "Allocation: contiguous / linked (**FAT**) / **indexed** (inode); free space: **bitmap**, list, grouping, counting",
           "**RAID**, **journaling**, formatting, **MBR / GPT** boot, bad-block sparing"],
          notes="Practice: the Unit 6 assignment PDF (assignments/unit6.pdf) has 20 questions with full solutions.")

d.references(["Course teacher's notes: Unit 6/7 I/O hardware and disk management; File and I/O management L2, L3",
              "Hennessy, Patterson: Computer Organization and Design (polling / DMA cost example)",
              "MIT OpenCourseWare 6.033 Computer System Engineering, Spring 2018: design reference"])

if __name__ == "__main__":
    print("totals", TOT, "example2", PT)
    d.save()
