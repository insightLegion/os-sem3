"""Unit 5: Memory management. Builds docs/slides/unit5.pptx + .pdf. Every number on a slide is computed here."""
# Gap check (Nov 2026) against the syllabus, the teacher's notes (Unit 5, L1, L2, L4, Unit 3, numericals),
# Lab 5 sheets, Silberschatz ch. 8-9, Tanenbaum ch. 3, Stallings ch. 7-8 and MIT 6.033 L3. Missing or thin before:
#  1. Next fit (teacher's Unit 3 notes)                    -> placement slide + worked example on Lab 5 data
#  2. Lab 5 first/best/worst fit with shrinking holes      -> solution table + best-fit step table
#  3. Fixed vs variable partitions side by side; the "dynamic partitions have internal fragmentation" trap
#  4. Fragmentation numbers: last-page waste, 50-percent rule; free-space tracking (bitmap vs linked list)
#  5. Garbage collection approaches (teacher's L2): reference counting, mark and sweep, generational
#  6. Buddy system (worked, computed) and slab allocation (Linux)
#  7. Address-split exercises, MIT hex translation, Lab 5 page-translation data (incl. invalid page)
#  8. TLB numericals easy -> medium -> hard (required hit ratio, two-level + TLB), EAT chart, TLB reach
#  9. Hierarchical paging: two-level 10/10/12 split numerical, "how many levels", x86-64 four-level, 5-level
# 10. Hashed page tables; inverted page table size numerical; comparison of table structures; page-size trade-offs
# 11. Segmentation hardware and a segment-table numerical
# 12. Copy-on-write (fork; MIT fork demo), memory-mapped files, minor vs major faults
# 13. Demand-paging EAT with dirty victims (hard numerical); frame allocation (equal vs proportional),
#     global vs local replacement; page-fault frequency; thrashing analogy
# 14. More replacement examples (4 frames FIFO/LRU/OPT/SC traces), faults-vs-frames chart, aging (additional
#     reference bits), enhanced second chance, LFU and MFU traces, replacement in Linux / Windows
# 15. Real systems: /proc/meminfo, swap, Android / iOS low-memory killers; Intel 80386, Atlas (history)
# 16. Plain-words slides, test-yourself questions, exam traps
# Brief v2: the deck is capped at 50 compact slides (old slides merged with d.panels / d.region). The teacher's
# numericals, the Lab 5 data and the longer gap-list numericals are solved in full in assignments/unit5.py.
import math, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from oslides import *  # noqa: F401,F403

d = Deck(5, "Memory Management")


def img(name):
    for _ in range(8):  # Commons rate-limits the shared IP; retry
        try:
            return credit_and_path(d, name)
        except Exception:
            time.sleep(15)
    raise RuntimeError(name)


# ---------------- computations ----------------
def simulate(ref, n, algo):
    """Frame slots after each reference. Returns (states, faults, rbits); rbits only meaningful for 'sc'."""
    slots, states, faults, rstates = [None] * n, [], [], []
    last, order, R, ptr, cnt = {}, [], [0] * n, 0, {}
    for t, p in enumerate(ref):
        if p in slots:
            faults.append(False)
            cnt[p] += 1
            if algo == "sc":
                R[slots.index(p)] = 1
        else:
            faults.append(True)
            if None in slots and algo != "sc":
                i = slots.index(None)
            elif algo == "fifo":
                i = order.pop(0)
            elif algo == "lru":
                i = min(range(n), key=lambda k: last[slots[k]])
            elif algo in ("lfu", "mfu"):  # count since load; ties go to the oldest page (FIFO order)
                pick = min if algo == "lfu" else max
                i = pick(order, key=lambda k: cnt[slots[k]]); order.remove(i)
            elif algo == "opt":
                def nxt(k):
                    try:
                        return ref.index(slots[k], t + 1)
                    except ValueError:
                        return 10 ** 9 - order.index(k)  # never used again: the oldest such page goes
                i = max(range(n), key=nxt); order.remove(i)
            else:  # second chance (clock): new page gets R = 0, a hit sets R = 1
                while slots[ptr] is not None and R[ptr]:
                    R[ptr] = 0; ptr = (ptr + 1) % n
                i = ptr; R[i] = 0; ptr = (ptr + 1) % n
            slots[i] = p
            cnt[p] = 1
            if algo in ("fifo", "opt", "lfu", "mfu"):
                order.append(i)
        last[p] = t
        states.append(list(slots)); rstates.append(list(R))
    return states, faults, rstates


REF = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
BEL = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
TREF = [4, 7, 6, 1, 7, 6, 1, 2, 7, 2]  # teacher's numericals 10-12
nf = {a: sum(simulate(REF, 3, a)[1]) for a in ("fifo", "opt", "lru", "sc")}
assert (nf["fifo"], nf["opt"], nf["lru"]) == (15, 9, 12)  # textbook values
bel3, bel4 = sum(simulate(BEL, 3, "fifo")[1]), sum(simulate(BEL, 4, "fifo")[1])
assert bel4 > bel3
tf = {a: sum(simulate(TREF, 3, a)[1]) for a in ("fifo", "lru", "opt")}
assert (tf["fifo"], tf["lru"], tf["opt"]) == (6, 6, 5)  # teacher's answers


def sc_queue(ref, n):
    """Second chance as a FIFO queue (independent check of the clock version above)."""
    q, faults = [], 0
    for p in ref:
        hit = next((e for e in q if e[0] == p), None)
        if hit:
            hit[1] = 1; continue
        faults += 1
        if len(q) == n:
            while q[0][1]:
                e = q.pop(0); e[1] = 0; q.append(e)
            q.pop(0)
        q.append([p, 0])
    return faults


assert sc_queue(REF, 3) == nf["sc"] and sc_queue(TREF, 3) == sum(simulate(TREF, 3, "sc")[1])


def frame_rows(ref, n, algo, mark_r=False):
    states, faults, rb = simulate(ref, n, algo)
    rows = [["Ref"] + [str(p) for p in ref]]
    hl = set()
    for f in range(n):
        row = [f"F{f + 1}"]
        for t, st in enumerate(states):
            v = "" if st[f] is None else str(st[f]) + ("*" if mark_r and rb[t][f] else "")
            row.append(v)
            if faults[t] and st[f] == ref[t] and (t == 0 or states[t - 1][f] != ref[t]):
                hl.add((f + 1, t + 1))
        rows.append(row)
    rows.append(["Fault"] + ["F" if x else "" for x in faults])
    hl |= {(n + 1, t + 1) for t, x in enumerate(faults) if x}
    return rows, hl, sum(faults)


def fits(parts, procs, rule):
    free, out = list(parts), []
    for p in procs:
        ok = [i for i, s in enumerate(free) if s is not None and s >= p]
        if not ok:
            out.append(None); continue
        i = ok[0] if rule == "first" else (min(ok, key=lambda i: free[i]) if rule == "best" else
                                           max(ok, key=lambda i: free[i]))
        out.append(i); free[i] = None  # fixed partitions: one process per partition
    return out


PARTS, PROCS = [200, 400, 600, 500, 300, 250], [357, 210, 468, 491]
FIT = {r: fits(PARTS, PROCS, r) for r in ("first", "best", "worst")}
assert FIT["first"][3] is None and None not in FIT["best"] and FIT["worst"][2:] == [None, None]

# ---------------- small drawing helpers ----------------
def column(dd, s, x, y, w, segs, total, height, size=16, labels_right=None):
    """Vertical memory column. segs: (label, size, fill). Returns list of (y_top, h)."""
    yy, pos = y, []
    for lab, sz, fill in segs:
        h = height * sz / total
        dd.box(s, x, yy, w, h, lab, fill=fill, size=size if h > 0.32 else 12)
        pos.append((yy, h)); yy += h
    return pos


def cells(dd, s, x, y, w, h, labels, fills=None, size=16, font=SANS, vertical=True):
    for i, lab in enumerate(labels):
        f = fills[i] if fills else "white"
        if vertical:
            dd.box(s, x, y + i * h, w, h, lab, fill=f, size=size, font=font)
        else:
            dd.box(s, x + i * w, y, w, h, lab, fill=f, size=size, font=font)




# ---------------- draw functions kept from the long deck ----------------
def hier(dd, s):
    levels = [("Registers", 3.0, "pale"), ("Cache", 4.6, "pale"), ("Main memory (RAM)", 6.2, "accent"),
              ("Secondary storage (disk, SSD)", 7.8, "light")]
    for i, (lab, w, f) in enumerate(levels):
        dd.box(s, (W - w) / 2, 1.9 + i * 1.05, w, 0.85, lab, fill=f, size=22, bold=i == 2)
    dd.arrow(s, 1.6, 5.9, 1.6, 2.0, width=2.5)
    dd.text(s, "faster,\ncostlier\nper byte", 0.3, 3.2, 1.2, 1.2, size=16, align="c")
    dd.arrow(s, 11.7, 2.0, 11.7, 5.9, width=2.5)
    dd.text(s, "larger,\ncheaper,\nslower", 11.85, 3.2, 1.3, 1.2, size=16, align="c")


def layout(dd, s):
    segs = [("stack  ↓", 1.0, "paleblue"), ("free", 1.6, "white"), ("heap  ↑", 0.9, "pale"),
            ("data (globals)", 0.7, "light"), ("text (code)", 0.8, "light")]
    y = 1.75
    for lab, h, f in segs:
        dd.box(s, 1.2, y, 3.2, h, lab, fill=f, size=18)
        y += h
    dd.text(s, "high address", 1.2, 1.35, 3.2, 0.4, size=14, color=GREY, align="c")
    dd.text(s, "address 0", 1.2, y + 0.02, 3.2, 0.4, size=14, color=GREY, align="c")
    d.bullet_block(s, ["`int g = 5;` (global) → **data**", "`p = malloc(100);` → **heap**, grows up",
                       "local variables, return addresses → **stack**, grows down",
                       "machine instructions → **text** (read-only, shareable)",
                       "Linux: `cat /proc/self/maps` lists these regions"], 5.0, 1.8, 7.9, 4.4, size=22, gap=10)


def binding(dd, s):
    names = ["Source\nprogram", "Object\nmodule", "Load\nmodule", "Binary image\nin memory"]
    tools = ["compiler", "linker", "loader"]
    for i, n in enumerate(names):
        dd.box(s, 0.6 + i * 3.25, 2.1, 2.3, 1.2, n, fill="light" if i < 3 else "pale", size=20)
        if i < 3:
            dd.arrow(s, 2.9 + i * 3.25, 2.7, 3.85 + i * 3.25, 2.7, tools[i], size=16)
    for x, lab, sub in [(0.6, "compile time", "location known in advance:\n**absolute code**"),
                        (5.0, "load time", "compiler emits **relocatable code**;\nloader fixes addresses"),
                        (9.4, "execution time", "process can **move** while running;\nneeds the **MMU**")]:
        dd.box(s, x, 4.0, 3.4, 0.6, lab, fill="accent", size=20, bold=True)
        dd.text(s, sub, x - 0.1, 4.75, 3.6, 1.1, size=17, align="c")


def mmu(dd, s):
    dd.box(s, 0.6, 3.0, 1.7, 1.1, "CPU", size=28)
    dd.box(s, 4.3, 1.75, 3.6, 3.25, "", fill="none", line="grey", lw=1.5)
    dd.text(s, "MMU", 4.4, 4.55, 1.2, 0.4, size=16, color=GREY)
    dd.box(s, 4.85, 1.95, 2.5, 0.9, "relocation register\n**14000**", fill="pale", size=18)
    dd.box(s, 5.65, 3.2, 0.9, 0.75, "+", shape="oval", size=32)
    dd.arrow(s, 6.1, 2.85, 6.1, 3.2, width=2)
    dd.arrow(s, 2.3, 3.57, 5.65, 3.57, "logical address\n**346**", size=18, label_dy=-0.85)
    dd.box(s, 10.2, 2.0, 2.4, 3.4, "memory", fill="light", size=24)
    dd.arrow(s, 6.55, 3.57, 10.2, 3.57, "physical address\n**14346**", size=18, label_dy=-0.85)


def baselimit(dd, s):
    dd.box(s, 0.4, 3.0, 1.4, 1.0, "CPU", size=26)
    dd.box(s, 2.5, 2.8, 2.6, 1.4, "address\n≥ base?", shape="diamond", size=17)
    dd.box(s, 6.2, 2.8, 2.9, 1.4, "address <\nbase + limit?", shape="diamond", size=17)
    dd.box(s, 10.4, 2.6, 2.4, 1.8, "memory", fill="light", size=24)
    dd.arrow(s, 1.8, 3.5, 2.5, 3.5, width=2)
    dd.arrow(s, 5.1, 3.5, 6.2, 3.5, "yes", size=16)
    dd.arrow(s, 9.1, 3.5, 10.4, 3.5, "yes", size=16)
    dd.box(s, 3.9, 5.2, 4.0, 0.8, "trap to OS: addressing error", fill="accent", size=18)
    dd.arrow(s, 3.8, 4.2, 4.6, 5.2, "no", size=16, label_dx=-0.5, label_dy=-0.2)
    dd.arrow(s, 7.65, 4.2, 7.0, 5.2, "no", size=16, label_dx=0.5, label_dy=-0.2)
    dd.text(s, "base and limit registers: loaded by the OS (privileged instructions) at each context switch",
            0.6, 1.8, W - 1.2, 0.5, size=18, align="c", color=GREY)


def tree(dd, s):
    dd.box(s, 4.9, 1.75, 3.5, 0.7, "Memory management", fill="black", size=20)
    dd.box(s, 1.6, 2.95, 3.0, 0.65, "Contiguous", fill="pale", size=20)
    dd.box(s, 8.4, 2.95, 3.2, 0.65, "Non-contiguous", fill="paleblue", size=20)
    for x in (3.1, 10.0):
        dd.line(s, 6.65, 2.45, x, 2.95)
    left = [("Fixed partition\n(static)", 0.6), ("Variable partition\n(dynamic)", 3.0)]
    right = [("Paging", 6.0), ("Multilevel\npaging", 7.45), ("Inverted\npaging", 8.9), ("Segment-\nation", 10.35),
             ("Segment\n+ paging", 11.8)]
    for lab, x in left:
        dd.box(s, x, 4.2, 2.2, 0.95, lab, size=16)
        dd.line(s, 3.1, 3.6, x + 1.1, 4.2)
    for lab, x in right:
        dd.box(s, x - 0.05, 4.2, 1.35, 0.95, lab, size=13)
        dd.line(s, 10.0, 3.6, x + 0.62, 4.2)


def swap(dd, s):
    column(dd, s, 1.5, 1.9, 2.6, [("operating\nsystem", 1, "light"), ("user\nspace", 3, "white")], 4, 4.0, size=18)
    dd.box(s, 8.4, 1.9, 3.6, 4.0, "", shape="can", fill="light")
    dd.text(s, "backing store", 8.4, 5.95, 3.6, 0.4, size=18, align="c")
    dd.box(s, 9.2, 2.9, 1.6, 0.7, "P1", fill="pale", size=20)
    dd.box(s, 9.2, 4.5, 1.6, 0.7, "P2", fill="paleblue", size=20)
    dd.text(s, "main memory", 1.5, 5.95, 2.6, 0.4, size=18, align="c")
    dd.arrow(s, 4.1, 3.25, 9.2, 3.25, "1  swap out", size=18)
    dd.arrow(s, 9.2, 4.85, 4.1, 4.85, "2  swap in", size=18)


def fixed(dd, s):
    tot, hgt, x, y = 32, 4.6, 4.2, 1.75
    parts = [("OS", 4, None), ("P1", 4, 3), ("P2", 8, 5), ("P3", 8, 7), ("P4", 8, 2)]
    yy = y
    for name, sz, used in parts:
        h = hgt * sz / tot
        if used is None:
            dd.box(s, x, yy, 3.2, h, "operating system", fill="light", size=16)
        else:
            dd.box(s, x, yy, 3.2, h, "", fill="pale")
            dd.box(s, x, yy, 3.2, h * used / sz, f"{name} ({used} MB)", fill="white", size=15)
            dd.text(s, f"{sz} MB partition", x - 2.6, yy + h / 2 - 0.2, 2.5, 0.4, size=16, align="r")
            dd.text(s, f"{sz - used} MB unused", x + 3.3, yy + h * used / sz + (h - h * used / sz) / 2 - 0.2,
                    2.4, 0.4, size=15, color=ACCENT)
        yy += h
    dd.text(s, "pink =\n**internal fragmentation**", 9.6, 4.6, 3.4, 0.9, size=20)


def variable(dd, s):
    tot, hgt = 64, 3.8
    snaps = [("start", [("OS", 8, "light"), ("P1 20", 20, "white"), ("P2 14", 14, "white"), ("P3 18", 18, "white"),
                        ("4", 4, "pale")]),
             ("P2 ends", [("OS", 8, "light"), ("P1 20", 20, "white"), ("hole 14", 14, "pale"), ("P3 18", 18, "white"),
                          ("4", 4, "pale")]),
             ("P4 (8) arrives", [("OS", 8, "light"), ("P1 20", 20, "white"), ("P4 8", 8, "white"), ("hole 6", 6, "pale"),
                                 ("P3 18", 18, "white"), ("4", 4, "pale")]),
             ("P1 ends", [("OS", 8, "light"), ("hole 20", 20, "pale"), ("P4 8", 8, "white"), ("hole 6", 6, "pale"),
                          ("P3 18", 18, "white"), ("4", 4, "pale")])]
    for i, (lab, segs) in enumerate(snaps):
        x = 0.9 + i * 3.1
        dd.text(s, lab, x - 0.3, 1.65, 2.6, 0.4, size=18, bold=True, align="c")
        column(dd, s, x, 2.1, 2.0, segs, tot, hgt, size=15)
        if i < 3:
            dd.arrow(s, x + 2.1, 4.15, x + 3.0, 4.15, width=2)


def fit_problem(dd, s):
    dd.text(s, "Partitions (in memory order)", 0.8, 1.8, 6, 0.4, size=20, bold=True)
    for i, p in enumerate(PARTS):
        dd.box(s, 0.8 + i * 1.95, 2.35, 1.8, 0.9, f"M{i + 1}\n{p} KB", fill="light", size=18)
    dd.text(s, "Processes (arrive in this order)", 0.8, 3.75, 6, 0.4, size=20, bold=True)
    for i, p in enumerate(PROCS):
        dd.box(s, 0.8 + i * 2.6, 4.3, 2.3, 0.9, f"P{i + 1} = {p} KB", fill="pale", size=20)


def frag(dd, s):
    dd.text(s, "Internal", 1.0, 1.7, 5, 0.5, size=26, bold=True, align="c")
    dd.box(s, 2.3, 2.3, 2.4, 3.4, "", fill="pale")
    dd.box(s, 2.3, 2.3, 2.4, 2.4, "process\n13 KB", fill="white", size=20)
    dd.text(s, "partition 16 KB", 2.3, 5.75, 2.4, 0.4, size=16, align="c")
    dd.text(s, "3 KB wasted\n**inside** the block", 4.8, 4.75, 2.0, 0.9, size=16, color=ACCENT)
    dd.text(s, "External", 7.0, 1.7, 5.5, 0.5, size=26, bold=True, align="c")
    segs = [("P1", 3, "white"), ("8 KB", 2, "pale"), ("P2", 3, "white"), ("8 KB", 2, "pale"), ("P3", 3, "white"),
            ("9 KB", 2, "pale")]
    column(dd, s, 8.5, 2.3, 2.4, segs, 15, 3.4, size=16)
    dd.box(s, 11.3, 3.4, 1.6, 0.9, "P4\n20 KB", fill="accent", size=18)
    dd.text(s, "25 KB free,\nbut **no hole**\nfits 20 KB", 11.05, 4.45, 2.1, 1.2, size=16, color=ACCENT)


def compaction(dd, s):
    before = [("OS", 8, "light"), ("P1", 10, "white"), ("8", 8, "pale"), ("P2", 12, "white"), ("6", 6, "pale"),
              ("P3", 10, "white"), ("10", 10, "pale")]
    after = [("OS", 8, "light"), ("P1", 10, "white"), ("P2", 12, "white"), ("P3", 10, "white"),
             ("free 24", 24, "pale")]
    dd.text(s, "before", 2.3, 1.65, 2.6, 0.4, size=20, bold=True, align="c")
    dd.text(s, "after", 8.4, 1.65, 2.6, 0.4, size=20, bold=True, align="c")
    column(dd, s, 2.3, 2.1, 2.6, before, 64, 4.0, size=16)
    column(dd, s, 8.4, 2.1, 2.6, after, 64, 4.0, size=16)
    dd.arrow(s, 5.3, 4.1, 8.0, 4.1, "move processes\ntogether", size=18, label_dy=-0.95)


def paging_model(dd, s):
    pt = [1, 4, 3, 7]
    dd.text(s, "logical memory", 0.6, 1.65, 2.4, 0.4, size=18, align="c", bold=True)
    cells(dd, s, 0.9, 2.15, 1.8, 0.85, [f"page {i}" for i in range(4)], size=18)
    dd.text(s, "page table", 4.3, 1.65, 2.4, 0.4, size=18, align="c", bold=True)
    for i, f in enumerate(pt):
        dd.text(s, str(i), 4.3, 2.3 + i * 0.85, 0.5, 0.5, size=16, color=GREY, align="r")
        dd.box(s, 4.9, 2.15 + i * 0.85, 1.2, 0.85, str(f), size=22, font=MONO)
        dd.arrow(s, 2.7, 2.57 + i * 0.85, 4.9, 2.57 + i * 0.85, width=1.5, color="grey")
    dd.text(s, "physical memory", 8.6, 1.65, 3.0, 0.4, size=18, align="c", bold=True)
    inv = {f: p for p, f in enumerate(pt)}
    for f in range(8):
        lab = f"page {inv[f]}" if f in inv else ""
        dd.box(s, 9.2, 2.1 + f * 0.53, 1.9, 0.53, lab, fill="pale" if f in inv else "white", size=15)
        dd.text(s, f"frame {f}", 11.2, 2.15 + f * 0.53, 1.4, 0.45, size=14, color=GREY)
    for i, f in enumerate(pt):
        dd.arrow(s, 6.1, 2.57 + i * 0.85, 9.2, 2.1 + f * 0.53 + 0.26, width=1.5, color="accent")


def addr_split(dd, s):
    dd.box(s, 2.6, 2.2, 4.8, 1.0, "page number  **p**", fill="pale", size=24)
    dd.box(s, 7.4, 2.2, 3.4, 1.0, "page offset  **d**", fill="paleblue", size=24)
    dd.text(s, "m − n bits", 2.6, 3.3, 4.8, 0.4, size=18, align="c", color=GREY)
    dd.text(s, "n bits", 7.4, 3.3, 3.4, 0.4, size=18, align="c", color=GREY)
    dd.text(s, "logical address space = 2^m bytes,  page size = 2^n bytes", 1.0, 4.0, W - 2, 0.5, size=22,
            align="c")
    dd.box(s, 2.6, 4.8, 4.8, 0.8, "20 bits → index into page table", fill="pale", size=18)
    dd.box(s, 7.4, 4.8, 3.4, 0.8, "12 bits", fill="paleblue", size=18)
    dd.text(s, "32-bit address,\n4 KB pages:", 0.3, 4.8, 2.2, 0.8, size=16, align="r")


def paging_hw(dd, s, tlb=False):
    y0 = 2.35
    dd.box(s, 0.3, y0 - 0.05, 1.2, 0.9, "CPU", size=24)
    dd.box(s, 2.0, y0, 0.75, 0.8, "p", fill="pale", size=24, font=MONO)
    dd.box(s, 2.75, y0, 0.75, 0.8, "d", fill="paleblue", size=24, font=MONO)
    dd.text(s, "logical\naddress", 2.8, y0 + 0.85, 1.3, 0.6, size=13, color=GREY)
    dd.arrow(s, 1.5, y0 + 0.4, 2.0, y0 + 0.4, width=2)
    fx = 7.6
    dd.box(s, fx, y0, 0.75, 0.8, "f", fill="pale", size=24, font=MONO)
    dd.box(s, fx + 0.75, y0, 0.75, 0.8, "d", fill="paleblue", size=24, font=MONO)
    dd.text(s, "physical\naddress", fx + 0.8, y0 + 0.85, 1.3, 0.6, size=13, color=GREY)
    dd.line(s, 3.12, y0, 3.12, 1.95, width=2); dd.line(s, 3.12, 1.95, fx + 1.12, 1.95, width=2)
    dd.arrow(s, fx + 1.12, 1.95, fx + 1.12, y0, width=2)
    dd.box(s, 10.6, 1.9, 2.2, 3.8, "", fill="light")
    dd.box(s, 10.6, 3.5, 2.2, 0.5, "frame f", fill="accent", size=16)
    dd.text(s, "physical memory", 10.5, 5.72, 2.4, 0.35, size=14, align="c")
    dd.arrow(s, fx + 1.5, y0 + 0.4, 10.6, 3.75, width=2)
    py, ph = (3.95, 1.75) if tlb else (3.6, 2.1)
    dd.box(s, 4.3, py, 1.8, ph, "", fill="white")
    dd.box(s, 4.3, py + 0.6, 1.8, 0.5, "f", fill="pale", size=18, font=MONO)
    dd.text(s, "page table", 4.3, py + ph + 0.02, 1.8, 0.35, size=14, align="c")
    dd.line(s, 2.37, y0 + 0.8, 2.37, py + 0.85, width=2)
    dd.arrow(s, 2.37, py + 0.85, 4.3, py + 0.85, width=2)
    dd.arrow(s, 6.1, py + 0.85, fx + 0.37, y0 + 0.8, width=2, color="accent")
    dd.box(s, 2.2, py + ph - 0.45, 1.3, 0.5, "PTBR", fill="black", size=16)
    dd.arrow(s, 3.5, py + ph - 0.2, 4.3, py + 0.1, width=1.5)
    if tlb:
        dd.box(s, 4.3, 2.3, 0.9, 1.0, "page #", fill="light", size=12)
        dd.box(s, 5.2, 2.3, 0.9, 1.0, "frame #", fill="light", size=12)
        dd.text(s, "TLB", 4.3, 3.3, 1.8, 0.35, size=16, bold=True, align="c")
        dd.arrow(s, 3.5, y0 + 0.4, 4.3, y0 + 0.4, width=1.5, color="blue")
        dd.arrow(s, 6.1, y0 + 0.4, fx, y0 + 0.4, "TLB hit", color="blue", size=14, width=2)
        dd.text(s, "TLB miss", 2.45, py + 0.35, 1.3, 0.4, size=13, color=GREY)


def alloc(dd, s):
    free_before = [14, 13, 18, 20, 15]
    dd.text(s, "before", 1.0, 1.65, 4.5, 0.4, size=20, bold=True, align="c")
    dd.text(s, "free-frame list", 1.0, 2.1, 4.5, 0.4, size=16, align="c", color=GREY)
    cells(dd, s, 1.15, 2.6, 0.85, 0.65, [str(f) for f in free_before], size=18, font=MONO, vertical=False)
    dd.box(s, 1.6, 4.0, 3.2, 1.6, "new process\npages 0, 1, 2, 3", fill="pale", size=18)
    dd.arrow(s, 5.6, 3.5, 7.0, 3.5, width=2.5)
    dd.text(s, "after", 7.3, 1.65, 5.0, 0.4, size=20, bold=True, align="c")
    dd.text(s, "free-frame list", 7.3, 2.1, 2.2, 0.4, size=16, color=GREY)
    dd.box(s, 7.5, 2.6, 0.85, 0.65, "15", size=18, font=MONO)
    dd.text(s, "page table", 9.9, 2.1, 2.2, 0.4, size=16, align="c", color=GREY)
    for i, f in enumerate(free_before[:4]):
        dd.text(s, str(i), 10.0, 2.65 + i * 0.65, 0.5, 0.5, size=16, color=GREY)
        dd.box(s, 10.5, 2.6 + i * 0.65, 1.2, 0.65, str(f), fill="pale", size=18, font=MONO)


def valid_bits(dd, s):
    frames, rh = [2, 3, 4, 7, 8, 9], 0.47
    dd.text(s, "pages 0 to 5", 0.5, 1.7, 3.2, 0.4, size=16, align="c", bold=True)
    cells(dd, s, 1.1, 2.15, 2.0, rh, [f"page {i}" for i in range(6)], size=15)
    dd.text(s, "page table (frame, v/i)", 4.0, 1.7, 3.6, 0.4, size=16, align="c", bold=True)
    for i in range(8):
        v = i < 6
        dd.text(s, str(i), 4.4, 2.18 + i * rh, 0.4, 0.42, size=14, color=GREY)
        dd.box(s, 4.8, 2.15 + i * rh, 1.5, rh, str(frames[i]) if v else "0", size=16, font=MONO)
        dd.box(s, 6.3, 2.15 + i * rh, 0.7, rh, "v" if v else "i", fill="white" if v else "accent",
               size=16, font=MONO)
    dd.text(s, "physical memory", 8.8, 1.7, 3.0, 0.4, size=16, align="c", bold=True)
    inv = {f: p for p, f in enumerate(frames)}
    for f in range(10):
        dd.box(s, 9.3, 2.15 + f * 0.37, 2.0, 0.37, f"page {inv[f]}" if f in inv else "",
               fill="pale" if f in inv else "white", size=13)
        dd.text(s, str(f), 11.4, 2.15 + f * 0.37, 0.5, 0.37, size=12, color=GREY)
    dd.text(s, "pages 6, 7:\n**trap**", 7.2, 4.9, 2.0, 0.8, size=15, color=ACCENT)


def shared(dd, s):
    data = {1: 1, 2: 7, 3: 2}
    code = [3, 4, 6]
    dd.text(s, "process", 0.9, 1.25, 1.4, 0.35, size=13, color=GREY, align="c")
    dd.text(s, "table", 2.6, 1.25, 1.3, 0.35, size=13, color=GREY, align="c")
    for k in range(3):
        y = 1.75 + k * 1.45
        dd.text(s, f"P{k + 1}", 0.3, y + 0.45, 0.6, 0.5, size=20, bold=True)
        cells(dd, s, 1.0, y, 1.2, 0.33, ["ed 1", "ed 2", "ed 3", f"data {k + 1}"],
              fills=["pale"] * 3 + ["paleblue"], size=12)
        cells(dd, s, 2.9, y, 0.7, 0.33, [str(c) for c in code] + [str(data[k + 1])], size=13, font=MONO)
        dd.arrow(s, 2.2, y + 0.66, 2.9, y + 0.66, width=1.2, color="grey")
    content = {1: ("data 1", "paleblue"), 2: ("data 3", "paleblue"), 3: ("ed 1", "pale"), 4: ("ed 2", "pale"),
               6: ("ed 3", "pale"), 7: ("data 2", "paleblue")}
    dd.text(s, "physical memory", 8.2, 1.38, 3.0, 0.35, size=15, bold=True, align="c")
    for f in range(9):
        lab, fill = content.get(f, ("", "white"))
        dd.box(s, 8.7, 1.8 + f * 0.46, 2.0, 0.46, lab, fill=fill, size=14)
        dd.text(s, str(f), 10.8, 1.82 + f * 0.46, 0.4, 0.4, size=12, color=GREY)
    for i, c in enumerate(code):
        dd.arrow(s, 3.6, 1.92 + i * 0.33, 8.7, 2.03 + c * 0.46, width=1.2, color="accent")
    dd.text(s, "one copy of the editor code (frames 3, 4, 6) serves all three", 3.8, 5.45, 4.8, 0.6, size=15,
            align="c")


def inverted(dd, s):
    dd.box(s, 0.4, 2.0, 1.2, 0.85, "CPU", size=22)
    cells(dd, s, 2.1, 2.02, 0.9, 0.8, ["pid", "p", "d"], fills=["pale", "pale", "paleblue"], size=20, font=MONO,
          vertical=False)
    dd.arrow(s, 1.6, 2.42, 2.1, 2.42, width=2)
    dd.box(s, 4.2, 3.1, 2.4, 2.3, "", fill="white")
    dd.box(s, 4.2, 3.9, 2.4, 0.55, "pid | p", fill="pale", size=16, font=MONO)
    dd.text(s, "i-th entry", 6.7, 3.95, 1.5, 0.45, size=15, color=ACCENT)
    dd.text(s, "inverted page table (one entry per **frame**)", 2.7, 5.5, 5.4, 0.4, size=15, align="c")
    dd.line(s, 3.0, 2.82, 3.0, 4.17, width=2); dd.arrow(s, 3.0, 4.17, 4.2, 4.17, "search", size=13, label_dy=-0.4)
    cells(dd, s, 8.2, 2.02, 0.9, 0.8, ["i", "d"], fills=["pale", "paleblue"], size=20, font=MONO, vertical=False)
    dd.arrow(s, 6.6, 4.17, 8.65, 2.82, width=2, color="accent")
    dd.line(s, 3.45, 2.02, 3.45, 1.7, width=2); dd.line(s, 3.45, 1.7, 9.55, 1.7, width=2)
    dd.arrow(s, 9.55, 1.7, 9.55, 2.02, width=2)
    dd.box(s, 10.8, 1.9, 1.9, 4.2, "physical\nmemory", fill="light", size=18)
    dd.arrow(s, 10.0, 2.42, 10.8, 3.5, width=2)


def opt_size(S, e):
    return math.sqrt(2 * S * e)


def human(b):
    for u, k in (("MB", 20), ("KB", 10)):
        if b >= 2 ** k:
            return f"{b / 2 ** k:g} {u}"
    return f"{b:g} bytes"


def pte(dd, s):
    fields = [("frame number", 4.8, "white"), ("V", 0.9, "accent"), ("R", 0.9, "pale"), ("M", 0.9, "pale"),
              ("prot", 1.3, "paleblue"), ("C", 0.9, "light")]
    x = (W - sum(f[1] for f in fields)) / 2
    for lab, w, fill in fields:
        dd.box(s, x, 2.0, w, 1.0, lab, fill=fill, size=24, font=MONO if len(lab) < 5 else SANS)
        x += w
    expl = ["**V** valid / present: is the page in RAM?", "**R** referenced: set by hardware on any access",
            "**M** modified (dirty): set on a write", "**prot**: read / write / execute rights",
            "**C**: caching disabled (device pages)"]
    d.bullet_block(s, expl, 2.0, 3.4, 9.5, 3.0, size=22, gap=4)


def demand(dd, s):
    pt = {0: 4, 2: 6, 5: 9}
    letters, rh = "ABCDEFGH", 0.47
    dd.text(s, "logical memory", 0.4, 1.65, 2.2, 0.4, size=15, bold=True, align="c")
    cells(dd, s, 0.8, 2.1, 1.4, rh, list(letters), size=16)
    dd.text(s, "page table", 3.1, 1.65, 2.6, 0.4, size=15, bold=True, align="c")
    for i in range(8):
        v = i in pt
        dd.text(s, str(i), 3.0, 2.12 + i * rh, 0.4, 0.42, size=13, color=GREY)
        dd.box(s, 3.4, 2.1 + i * rh, 1.2, rh, str(pt[i]) if v else "", size=16, font=MONO)
        dd.box(s, 4.6, 2.1 + i * rh, 0.6, rh, "v" if v else "i", fill="white" if v else "accent", size=16,
               font=MONO)
    dd.text(s, "physical memory", 6.0, 1.65, 2.8, 0.4, size=15, bold=True, align="c")
    inv = {f: letters[p] for p, f in pt.items()}
    for f in range(11):
        dd.box(s, 6.5, 2.1 + f * 0.34, 1.8, 0.34, inv.get(f, ""), fill="pale" if f in inv else "white", size=13)
        dd.text(s, str(f), 8.35, 2.08 + f * 0.34, 0.4, 0.36, size=12, color=GREY)
    dd.box(s, 9.6, 2.2, 3.2, 3.4, "", shape="can", fill="light")
    cells(dd, s, 10.0, 3.0, 0.6, 0.55, list("ABCD"), size=15, vertical=False)
    cells(dd, s, 10.0, 3.8, 0.6, 0.55, list("EFGH"), size=15, vertical=False)
    dd.text(s, "backing store", 9.6, 5.62, 3.2, 0.4, size=15, align="c")


def pf_steps(dd, s):
    dd.text(s, "process", 0.4, 2.75, 1.9, 0.4, size=14, align="c", color=GREY)
    dd.box(s, 0.4, 3.2, 1.9, 1.0, "load M", fill="white", size=20, font=MONO)
    dd.box(s, 4.0, 3.0, 1.4, 1.6, "", fill="white")
    dd.box(s, 4.0, 3.5, 1.0, 0.5, "", size=14)
    dd.box(s, 5.0, 3.5, 0.4, 0.5, "i", fill="accent", size=16, font=MONO)
    dd.text(s, "page table", 3.75, 4.62, 1.9, 0.35, size=14, align="c", color=GREY)
    dd.box(s, 3.5, 1.75, 2.4, 0.8, "operating system", fill="black", size=17)
    dd.box(s, 9.3, 1.7, 3.3, 1.9, "", shape="can", fill="light")
    dd.text(s, "page is on\nbacking store", 9.3, 2.35, 3.3, 0.8, size=16, align="c")
    dd.box(s, 9.3, 4.1, 3.3, 1.9, "", fill="white")
    dd.text(s, "physical memory", 9.3, 4.12, 3.3, 0.35, size=14, align="c", color=GREY)
    dd.box(s, 9.3, 4.8, 3.3, 0.5, "free frame", fill="pale", size=15)
    dd.arrow(s, 2.3, 3.5, 4.0, 3.75, "1 reference", size=16, label_dy=-0.5)
    dd.arrow(s, 4.7, 3.0, 4.7, 2.55, "2 trap", size=16, label_dx=0.75, label_dy=-0.25)
    dd.arrow(s, 5.9, 2.15, 9.3, 2.4, "3 page is on disk", size=16, label_dy=-0.5)
    dd.arrow(s, 9.9, 3.45, 9.9, 4.8, "4 bring in", size=16, label_dx=-1.45, label_dy=-0.2)
    dd.arrow(s, 9.3, 5.05, 5.4, 3.85, "5 reset page table", size=16, label_dx=-0.5, label_dy=0.2)
    dd.arrow(s, 4.0, 4.4, 2.3, 4.0, "6 restart", color="accent", size=16, label_dy=0.25)


def workset(dd, s):
    cw, x0 = 0.33, 0.7
    for i, p in enumerate(WSREF):
        inwin = (T1 - DELTA < i <= T1) or (T2 - DELTA < i <= T2)
        dd.box(s, x0 + i * cw, 2.6, cw, 0.6, str(p), fill="pale" if inwin else "white", size=15, font=MONO, lw=0.75)
    for t, ws, lab in ((T1, ws1, "t1"), (T2, ws2, "t2")):
        xa, xb = x0 + (t - DELTA + 1) * cw, x0 + (t + 1) * cw
        dd.line(s, xa, 3.35, xb, 3.35, color="accent", width=3)
        dd.text(s, f"Δ = {DELTA}", xa, 3.4, xb - xa, 0.4, size=15, align="c", color=ACCENT)
        dd.arrow(s, xb - cw / 2, 2.0, xb - cw / 2, 2.6, width=2)
        dd.text(s, lab, xb - cw / 2 - 0.3, 1.6, 0.6, 0.4, size=18, bold=True, align="c")
        dd.text(s, f"WS({lab}) = {{{', '.join(map(str, ws))}}}", xa - 0.5, 4.0, 4.6, 0.5, size=22, align="c")
    dd.text(s, "page reference string", 0.7, 2.15, 4, 0.4, size=15, color=GREY)


def lru_impl(dd, s, text=True):
    if text:
        d.bullet_block(s, ["**Counters**: CPU clock copied into the entry on every use; victim = smallest time",
                       "**Stack**: on a reference, move the page to the **top**; victim = **bottom**"],
                       0.6, 1.7, 6.2, 3.0, size=24, gap=10)
        dd.text(s, f"references so far:\n{' '.join(map(str, pre))}", 0.6, 4.7, 6.2, 0.9, size=20, font=MONO)
    dd.text(s, "before 7", 7.0, 1.95, 2.4, 0.5, size=16, align="c")
    dd.text(s, "after", 10.0, 1.95, 2.4, 0.5, size=16, align="c")
    cells(dd, s, 7.7, 2.6, 1.0, 0.6, [str(p) for p in stk], size=20, font=MONO,
          fills=["pale" if p == 7 else "white" for p in stk])
    cells(dd, s, 10.7, 2.6, 1.0, 0.6, [str(p) for p in after], size=20, font=MONO,
          fills=["pale" if p == 7 else "white" for p in after])
    dd.arrow(s, 8.9, 4.1, 10.5, 4.1, width=2)
    dd.text(s, "top", 6.0, 2.7, 1.65, 0.4, size=13, color=GREY, align="r")
    dd.text(s, "bottom", 6.0, 2.6 + 0.6 * len(stk) - 0.45, 1.65, 0.4, size=13, color=GREY, align="r")


def clock(dd, s, text=True):
    pages = [("A", 1), ("B", 0), ("C", 1), ("D", 1), ("E", 0), ("F", 1), ("G", 0), ("H", 1)]
    cx, cy, r = 3.3, 3.95, 1.75
    for i, (pg, rb) in enumerate(pages):
        a = math.pi / 2 - i * 2 * math.pi / len(pages)
        x, y = cx + r * math.cos(a) - 0.55, cy - r * math.sin(a) - 0.33
        dd.box(s, x, y, 1.1, 0.66, f"{pg} R={rb}", fill="pale" if rb == 0 else "white", size=14, shape="round")
    dd.arrow(s, cx, cy, cx, cy - 0.6 * r, color="accent", width=4)
    dd.text(s, "hand", cx + 0.1, cy - 0.5, 0.9, 0.4, size=14, color=ACCENT)
    if text:
        d.bullet_block(s, ["FIFO plus a **reference bit R**; a use sets **R = 1**",
                       "At a fault, look at the page under the **hand**",
                       "R = 1 → set R = 0, advance: a **second chance**",
                       "R = 0 → **replace** it, advance the hand",
                       "Here: A (R = 1) is cleared; **B is the victim**"], 6.0, 1.8, 6.9, 4.3, size=22, gap=8)


# ======================= compact layout helpers =======================
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

P2 = (W - 1.0 - 0.35) / 2      # panel widths for d.panels with 2 and 3 columns
P3 = (W - 1.0 - 0.7) / 3


def lift(floor=12):
    """d.region scales fonts down with the drawing; raise any label that fell under 12 pt
    (page number, footer and image credit lines of the kit are left alone)."""
    for k, sl in enumerate(d.prs.slides):
        for sh in list(sl.shapes)[(0 if k == 0 else 3):]:
            if sh.top is not None and sh.top > Inches(H - 0.5):
                continue
            frames = [sh.text_frame] if sh.has_text_frame else []
            if sh.has_table:
                frames += [c.text_frame for r in sh.table.rows for c in r.cells]
            for tf in frames:
                for p in tf.paragraphs:
                    for r in p.runs:
                        if r.font.size and r.font.size.pt < floor:
                            r.font.size = Pt(floor)


def cols_below(s, cols, y, size=15, x0=0.5, width=W - 1.0, gap=0.35):
    """Bullet columns from y to the bottom: cols = [(head or None, items), ...]."""
    n = len(cols)
    if not n:
        return
    cw = (width - gap * (n - 1)) / n
    for i, (head, items) in enumerate(cols):
        x, yy = x0 + i * (cw + gap), y
        if head:
            d.text(s, head, x, yy, cw, 0.36, size=16, bold=True)
            yy += 0.4
        d.bullet_block(s, items, x, yy, cw, 6.88 - yy, size=size, gap=3)


def wide(title, draw, cols, vh=3.0, notes=None, caption=None, credit=None, src=None, size=15, width=W - 1.0):
    """One wide diagram on top (scaled into the full width), bullet columns under it."""
    s = d.new(notes)
    d.heading(s, title)
    with d.region(s, 0.5, TOP, W - 1.0, vh, src=src):
        draw(d, s)
    y = TOP + vh + 0.08
    if caption:
        d.text(s, caption, 0.5, y, W - 1.0, 0.36, size=15, align="c")
        y += 0.42
    cols_below(s, cols, y, size=size, width=width)
    d._credit(s, credit)
    return s


def put(s, draw, x, y, w, h, src=None):
    with d.region(s, x, y, w, h, src=src):
        draw(d, s)


def tbl(rows, w, size=13, rh=0.34, **kw):
    """A table as a panel visual, drawn at its final size (so the region does not shrink it)."""
    return lambda dd, s: dd.table_at(s, rows, 0.5, TOP, w, rh * len(rows), size=size, **kw)


def trace_at(s, ref, n, algo, x, y, w, size=13, mark_r=False, rh=0.33):
    rows, hl, k = frame_rows(ref, n, algo, mark_r)
    cw = (w - 0.75) / len(ref)
    d.table_at(s, rows, x, y, w, rh * len(rows), size=size, hl=hl, col_w=[0.75] + [cw] * len(ref), mono=True)
    return k


def chart(name, fig):
    p = ASSETS / f"unit5_{name}.png"
    fig.tight_layout(); fig.savefig(p); plt.close(fig)
    return p


def axes(w=6, h=3.6):
    fig, ax = plt.subplots(figsize=(w, h), dpi=150)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    return fig, ax


# ======================= computations for the new slides =======================
# MIT 6.033: one entry per byte vs one per page
naive = 2 ** 32 * 4
per_page = 2 ** 20 * 4
assert naive == 16 * 2 ** 30 and per_page == 4 * 2 ** 20
VA_HEX, PT_HEX = 0x00002148, {0x2: 0x4}
vpn, voff = VA_HEX >> 12, VA_HEX & 0xFFF
PA_HEX = (PT_HEX[vpn] << 12) | voff
assert (vpn, voff, PA_HEX) == (0x2, 0x148, 0x4148)
# Lab 5 program 2 data
LAB_PT, LAB_PS = [5, 8, 2, 10], 1024
lab_rows = [["Logical", "p", "d", "Frame", "Physical"]]
for la in (2500, 1100, 5000):
    p, off = divmod(la, LAB_PS)
    if p < len(LAB_PT):
        lab_rows.append([str(la), str(p), str(off), str(LAB_PT[p]), str(LAB_PT[p] * LAB_PS + off)])
    else:
        lab_rows.append([str(la), str(p), str(off), "none", "trap"])
lab_rows[0] = ["LA", "p", "d", "f", "PA"]
assert lab_rows[1][-1] == "2500" and lab_rows[2][-1] == "8268" and lab_rows[3][-1] == "trap"
# TLB ladder
e_m, e_h1, e_h2 = 100, 0.80, 0.99
eat_e1, eat_e2 = e_h1 * e_m + (1 - e_h1) * 2 * e_m, e_h2 * e_m + (1 - e_h2) * 2 * e_m
assert (round(eat_e1), round(eat_e2)) == (120, 101)
r_m, r_t, r_target = 100, 20, 130
r_h = ((r_t + 2 * r_m) - r_target) / r_m          # h(t+m) + (1-h)(t+2m) = target
assert abs(r_h - 0.9) < 1e-9
k_m, k_t, k_h = 100, 10, 0.95
eat2 = k_h * (k_t + k_m) + (1 - k_h) * (k_t + 3 * k_m)
eat4 = k_h * (k_t + k_m) + (1 - k_h) * (k_t + 5 * k_m)
assert (round(eat2, 6), round(eat4, 6)) == (120.0, 130.0)
# two-level paging, 32-bit, 4 KB pages, 4-byte entries
per_tab = 4096 // 4
p2bits = int(math.log2(per_tab)); p1bits = 32 - 12 - p2bits
assert (p1bits, p2bits) == (10, 10)
LA2 = 0x00403ABC
p1x, p2x, dx = LA2 >> 22, (LA2 >> 12) & 0x3FF, LA2 & 0xFFF
assert (p1x, p2x, dx) == (1, 3, 0xABC)
low_mb, stack_mb = 12, 4
inner = math.ceil(low_mb / 4) + math.ceil(stack_mb / 4)   # one inner table maps 1024 x 4 KB = 4 MB
two_level_kb = (inner + 1) * 4
assert (inner, two_level_kb) == (4, 20)


def levels(va, page, entry):
    off = int(math.log2(page)); per = int(math.log2(page // entry))
    return off, per, math.ceil((va - off) / per)


LV = [(32, 4096, 4), (32, 8192, 4), (40, 16384, 8), (48, 4096, 8), (57, 4096, 8), (64, 4096, 8)]
lv = {c: levels(*c) for c in LV}
assert lv[(48, 4096, 8)][2] == 4 and lv[(57, 4096, 8)][2] == 5 and lv[(64, 4096, 8)][2] == 6
# inverted page table size
inv_frames = 4 * 2 ** 30 // 4096
inv_size = inv_frames * 8
assert inv_size == 8 * 2 ** 20
# segmentation (Silberschatz numbers)
SEG = {0: (219, 600), 1: (2300, 14), 2: (90, 100), 3: (1327, 580), 4: (1952, 96)}
SEGQ = [(0, 430), (1, 10), (2, 500), (3, 400), (4, 112)]
seg_ans = [(s_, o, SEG[s_][0] + o if o < SEG[s_][1] else None) for s_, o in SEGQ]
assert [a for _, _, a in seg_ans] == [649, 2310, None, 1727, None]
# fragmentation numbers
PG2, PROC = 2048, 72766
pages_needed = math.ceil(PROC / PG2)
last_waste = pages_needed * PG2 - PROC
assert (pages_needed, last_waste) == (36, 962)
bitmap_bytes = (2 ** 30 // 4096) // 8
assert bitmap_bytes == 32 * 1024


# buddy system (Stallings figure 7.6)
def buddy(total, ops):
    blocks, states, frag = [[0, total, None]], [("start", [(0, total, None)])], {}
    for op, name, size in ops:
        if op == "req":
            need = 1 << (size - 1).bit_length()
            cand = [b for b in blocks if b[2] is None and b[1] >= need]
            b = min(cand, key=lambda b: (b[1], b[0]))
            while b[1] > need:
                half = b[1] // 2
                b[1] = half
                blocks.insert(blocks.index(b) + 1, [b[0] + half, half, None])
            b[2] = name; frag[name] = need - size
            lab = f"{name} = {size} K"
        else:
            b = next(b for b in blocks if b[2] == name); b[2] = None
            merged = True
            while merged and b[1] < total:
                merged = False
                for x in blocks:
                    if x is not b and x[2] is None and x[1] == b[1] and x[0] == b[0] ^ b[1]:
                        blocks.remove(x); b[0] = min(b[0], x[0]); b[1] *= 2; merged = True
                        break
            lab = f"free {name}"
        states.append((lab, [tuple(x) for x in blocks]))
    return states, frag


BOPS = [("req", "A", 100), ("req", "B", 240), ("req", "C", 64), ("req", "D", 256), ("rel", "B", 0),
        ("rel", "A", 0), ("req", "E", 75), ("rel", "C", 0), ("rel", "E", 0), ("rel", "D", 0)]
bstates, bfrag = buddy(1024, BOPS)
assert sum(bfrag[k] for k in "ABCD") == 44 and bstates[-1][1] == [(0, 1024, None)]
# frame allocation
FA_M, FA = 62, [10, 127]
fa_prop = [math.floor(s_ / sum(FA) * FA_M) for s_ in FA]
assert fa_prop == [4, 57]
# demand paging with dirty victims
dv_ma, dv_clean, dv_dirty, dv_frac, dv_target = 100, 8_000_000, 20_000_000, 0.7, 200
dv_serv = (1 - dv_frac) * dv_clean + dv_frac * dv_dirty
dv_p = (dv_target - dv_ma) / (dv_serv - dv_ma)
assert dv_serv == 16_400_000 and abs(dv_p - 6.1e-6) < 1e-7
# aging (additional reference bits), 8-bit registers
AG_R = {"A": [1, 0, 1, 0], "B": [0, 1, 0, 0], "C": [1, 1, 0, 1], "D": [0, 0, 1, 1]}
ag = {}
for pg, bits in AG_R.items():
    v = 0
    for b in bits:
        v = (v >> 1) | (b << 7)
    ag[pg] = v
ag_victim = min(ag, key=ag.get)
assert ag_victim == "B" and ag["C"] == 0b10110000
# LFU / MFU on the textbook string
nf["lfu"], nf["mfu"] = (sum(simulate(REF, 3, a)[1]) for a in ("lfu", "mfu"))
# second chance on the 4-frame practice string
PQ = [1, 2, 3, 4, 2, 1, 5, 6, 2, 1, 2, 3, 7, 6, 3, 2, 1, 2, 3, 6]
pq = {a: sum(simulate(PQ, 4, a)[1]) for a in ("fifo", "lru", "opt", "sc")}
assert (pq["fifo"], pq["lru"], pq["opt"]) == (14, 10, 8)
assert pq["opt"] <= min(pq.values())

# ---- charts ----
fig, ax = axes()
hs = [i / 100 for i in range(50, 101)]
for L, st in ((1, "-"), (2, "--"), (4, ":")):
    ax.plot(hs, [h * (k_t + k_m) + (1 - h) * (k_t + (L + 1) * k_m) for h in hs], st, color="#F06E6E" if L == 1 else
            "#3B6EA8" if L == 2 else "#333333", lw=2.5, label=f"{L}-level table")
ax.set_xlabel("TLB hit ratio h", fontsize=13); ax.set_ylabel("EAT (ns)", fontsize=13)
ax.legend(frameon=False, fontsize=12); ax.tick_params(labelsize=11)
EAT_PNG = chart("eat", fig)

fig, ax = axes()
fr = list(range(1, 8))
for algo, col, st in (("fifo", "#F06E6E", "-o"), ("lru", "#3B6EA8", "--s"), ("opt", "#333333", ":^")):
    ax.plot(fr, [sum(simulate(BEL, n, algo)[1]) for n in fr], st, color=col, lw=2.2, label=algo.upper())
ax.annotate("FIFO: 3 frames 9 faults,\n4 frames 10 faults", xy=(4, bel4), xytext=(4.6, 10.5), fontsize=11,
            arrowprops=dict(arrowstyle="->"))
ax.set_xlabel("frames", fontsize=13); ax.set_ylabel("page faults", fontsize=13)
ax.set_title("string 1 2 3 4 1 2 5 1 2 3 4 5", fontsize=12)
ax.legend(frameon=False, fontsize=12); ax.tick_params(labelsize=11)
FAULTS_PNG = chart("faults", fig)

x = [i / 10 for i in range(0, 101)]
y = [min(95, 95 * (1 - math.exp(-v / 2.2))) * (1 if v < 6 else math.exp(-(v - 6) ** 2 / 3.0)) for v in x]
fig, ax = axes(6, 3.6)
ax.plot(x, y, color="#F06E6E", lw=3)
ax.set_xlabel("degree of multiprogramming", fontsize=13); ax.set_ylabel("CPU utilization", fontsize=13)
ax.set_xticks([]); ax.set_yticks([])
ax.annotate("thrashing", xy=(7.6, y[76]), xytext=(8.0, 70), fontsize=14, arrowprops=dict(arrowstyle="->"))
THRASH_PNG = chart("thrashing", fig)

fig, ax = axes(6, 3.6)
xf = [i / 10 for i in range(5, 101)]
ax.plot(xf, [60 / v for v in xf], color="#333333", lw=2.5)
ax.axhline(30, color="#F06E6E", ls="--"); ax.axhline(9, color="#3B6EA8", ls="--")
ax.text(6.2, 32, "upper bound: give more frames", fontsize=12, color="#F06E6E")
ax.text(6.2, 11, "lower bound: take frames away", fontsize=12, color="#3B6EA8")
ax.set_xlabel("number of frames", fontsize=13); ax.set_ylabel("page-fault rate", fontsize=13)
ax.set_xticks([]); ax.set_yticks([]); ax.set_ylim(0, 60)
PFF_PNG = chart("pff", fig)


# ======================= new drawings (drawn at their final size) =======================
MEMLAY = [("A", 5), (None, 3), ("B", 6), ("C", 4), (None, 2), ("D", 4)]


def bitmap_list(dd, s):
    x, y, u = 0.5, TOP, 0.24
    dd.text(s, "memory: 24 allocation units (pink = free)", x, y, 5.9, 0.3, size=13, color=GREY)
    xx = x
    for name, n in MEMLAY:
        dd.box(s, xx, y + 0.33, n * u, 0.42, name or "", fill="white" if name else "pale", size=14)
        xx += n * u
    bits = "".join(("1" if name else "0") * n for name, n in MEMLAY)
    dd.text(s, "bitmap: 1 bit per unit", x, y + 0.85, 4, 0.3, size=13, color=GREY)
    for i, b in enumerate(bits):
        dd.box(s, x + i * u, y + 1.17, u, 0.34, b, fill="pale" if b == "0" else "white", size=12, font=MONO, lw=0.75)
    dd.text(s, "linked list: P / H (hole), start, length", x, y + 1.62, 5.9, 0.3, size=13, color=GREY)
    st, bw, g = 0, 0.82, 0.17
    for i, (name, n) in enumerate(MEMLAY):
        k = "P" if name else "H"
        dd.box(s, x + i * (bw + g), y + 1.95, bw, 0.42, f"{k} {st} {n}", fill="pale" if k == "H" else "white",
               size=13, font=MONO)
        if i:
            dd.arrow(s, x + i * (bw + g) - g, y + 2.16, x + i * (bw + g), y + 2.16, width=1.2)
        st += n


def buddy_draw(dd, s):
    x0, y0, lw_, bw, rh = 0.5, TOP, 1.15, 4.8, 0.3
    u = bw / 1024
    for r, (lab, blocks) in enumerate(bstates):
        y = y0 + r * rh
        dd.text(s, lab, x0, y, lw_, rh, size=12, anchor="m")
        for a, sz, owner in blocks:
            w_ = sz * u
            txt = owner if owner else (str(sz) if w_ > 0.42 else "")
            dd.box(s, x0 + lw_ + a * u, y, w_, rh, txt, fill="pale" if owner else "white", size=12, lw=0.75)


def slab_draw(dd, s):
    x, y = 0.5, TOP
    caches = [("task_struct cache", 3), ("inode cache", 4), ("dentry cache", 5)]
    dd.text(s, "caches", x, y, 2.0, 0.3, size=13, color=GREY, align="c")
    dd.text(s, "slabs (contiguous pages) and objects", x + 2.3, y, 3.6, 0.3, size=13, color=GREY, align="c")
    for i, (name, per) in enumerate(caches):
        yy = y + 0.4 + i * 0.95
        dd.box(s, x, yy, 2.0, 0.6, name, fill="paleblue", size=12)
        dd.box(s, x + 2.4, yy - 0.05, 3.4, 0.7, "", fill="white")
        for j in range(per):
            used = (j + i) % 3 != 2
            dd.box(s, x + 2.5 + j * (3.2 / per), yy + 0.08, 3.2 / per - 0.08, 0.45, "used" if used else "free",
                   fill="pale" if used else "white", size=12, lw=0.75)
        dd.arrow(s, x + 2.0, yy + 0.3, x + 2.4, yy + 0.3, width=1.2)


def addr_split2(dd, s):
    x, y = 0.5, TOP
    dd.box(s, x, y, 3.3, 0.55, "page number  **p**", fill="pale", size=15)
    dd.box(s, x + 3.3, y, 2.3, 0.55, "offset  **d**", fill="paleblue", size=15)
    dd.text(s, "m − n bits", x, y + 0.57, 3.3, 0.3, size=12, align="c", color=GREY)
    dd.text(s, "n bits", x + 3.3, y + 0.57, 2.3, 0.3, size=12, align="c", color=GREY)
    dd.text(s, "address space 2^m bytes, page size 2^n bytes", x, y + 0.9, 5.6, 0.3, size=13, align="c")


def hex_example(dd, s):
    x, y = 0.5, TOP
    dd.text(s, "virtual address", x, y, 2.6, 0.3, size=12, color=GREY)
    dd.box(s, x, y + 0.3, 1.5, 0.5, f"0x{vpn:05X}", fill="pale", size=14, font=MONO)
    dd.box(s, x + 1.5, y + 0.3, 1.0, 0.5, f"0x{voff:03X}", fill="paleblue", size=14, font=MONO)
    dd.box(s, x + 3.2, y + 0.3, 1.0, 0.5, f"{vpn} → {PT_HEX[vpn]}", size=13)
    dd.text(s, "page table", x + 3.0, y, 1.4, 0.3, size=12, color=GREY, align="c")
    dd.arrow(s, x + 2.5, y + 0.55, x + 3.2, y + 0.55, width=1.2)
    dd.arrow(s, x + 4.2, y + 0.55, x + 4.5, y + 0.55, width=1.2)
    dd.text(s, "physical", x + 4.5, y, 1.6, 0.3, size=12, color=GREY)
    dd.box(s, x + 4.5, y + 0.3, 1.5, 0.5, f"0x{PA_HEX:04X}", fill="pale", size=14, font=MONO)


def twolevel(dd, s):
    x, y = 0.5, TOP
    for i, (lab, w_, f) in enumerate([("p1 (10)", 1.4, "pale"), ("p2 (10)", 1.4, "pale"), ("d (12)", 1.6, "paleblue")]):
        dd.box(s, x + [0, 1.4, 2.8][i], y, w_, 0.48, lab, fill=f, size=14, font=MONO)
    dd.text(s, "outer page table", x, y + 0.75, 1.9, 0.3, size=12, color=GREY, align="c")
    dd.box(s, x + 0.2, y + 1.05, 1.5, 2.0, "", fill="white")
    dd.box(s, x + 0.2, y + 1.55, 1.5, 0.4, "p1 →", fill="pale", size=13)
    dd.text(s, "inner page table\n(one page)", x + 2.2, y + 0.65, 1.9, 0.45, size=12, color=GREY, align="c")
    dd.box(s, x + 2.4, y + 1.15, 1.5, 2.0, "", fill="white")
    dd.box(s, x + 2.4, y + 2.15, 1.5, 0.4, "p2 → f", fill="pale", size=13)
    dd.text(s, "memory", x + 4.5, y + 0.75, 1.6, 0.3, size=12, color=GREY, align="c")
    dd.box(s, x + 4.6, y + 1.05, 1.4, 2.2, "", fill="light")
    dd.box(s, x + 4.6, y + 2.6, 1.4, 0.4, "frame f + d", fill="accent", size=12)
    dd.line(s, x + 0.7, y + 0.48, x + 0.7, y + 1.05, width=1.5)
    dd.arrow(s, x + 1.7, y + 1.75, x + 2.4, y + 1.35, width=1.5)
    dd.line(s, x + 2.1, y + 0.48, x + 2.1, y + 2.35, width=1.5)
    dd.arrow(s, x + 2.1, y + 2.35, x + 2.4, y + 2.35, width=1.5)
    dd.arrow(s, x + 3.9, y + 2.35, x + 4.6, y + 2.8, width=1.5, color="accent")
    dd.box(s, x - 0.05, y + 3.2, 1.3, 0.38, "PTBR", fill="black", size=12)
    dd.arrow(s, x + 0.6, y + 3.2, x + 0.6, y + 3.05, width=1.2)


def hashed(dd, s):
    x, y = 0.5, TOP
    dd.box(s, x, y, 0.7, 0.45, "p", fill="pale", size=14, font=MONO)
    dd.box(s, x + 0.7, y, 0.7, 0.45, "d", fill="paleblue", size=14, font=MONO)
    dd.box(s, x, y + 0.9, 1.4, 0.5, "hash(p)", shape="round", fill="light", size=13)
    dd.arrow(s, x + 0.35, y + 0.45, x + 0.35, y + 0.9, width=1.2)
    dd.text(s, "hash table", x + 1.9, y - 0.05, 1.2, 0.3, size=12, color=GREY, align="c")
    for i in range(5):
        dd.box(s, x + 2.0, y + 0.3 + i * 0.4, 1.0, 0.4, "", fill="pale" if i == 2 else "white", lw=1)
    dd.arrow(s, x + 1.4, y + 1.15, x + 2.0, y + 1.3, width=1.2)
    for j, (q, r) in enumerate([("q", "s"), ("p", "r")]):
        bx = x + 3.3 + j * 1.35
        dd.box(s, bx, y + 1.1, 1.15, 0.4, f"{q} | {r} | •", size=12, font=MONO, fill="pale" if q == "p" else "white")
        dd.arrow(s, bx - 0.3 + (0 if j else 0), y + 1.3, bx, y + 1.3, width=1.2)
    dd.text(s, "chain: (page, frame, next)", x + 3.1, y + 0.65, 2.7, 0.3, size=12, color=GREY, align="c")
    dd.box(s, x + 4.65, y + 2.0, 1.15, 0.45, "r | d", fill="accent", size=13, font=MONO)
    dd.arrow(s, x + 5.2, y + 1.5, x + 5.2, y + 2.0, width=1.2, color="accent")
    dd.text(s, "match p → frame r", x + 2.2, y + 2.05, 2.4, 0.35, size=12, color=ACCENT, align="r")


def seghw(dd, s):
    x, y = 0.5, TOP
    dd.box(s, x, y + 0.5, 0.8, 0.5, "CPU", size=14)
    dd.box(s, x + 1.1, y + 0.5, 0.55, 0.5, "s", fill="pale", size=15, font=MONO)
    dd.box(s, x + 1.65, y + 0.5, 0.55, 0.5, "d", fill="paleblue", size=15, font=MONO)
    dd.arrow(s, x + 0.8, y + 0.75, x + 1.1, y + 0.75, width=1.2)
    dd.text(s, "segment table (row s)", x + 0.6, y + 2.78, 2.3, 0.3, size=12, color=GREY, align="c")
    dd.box(s, x + 0.9, y + 1.55, 0.9, 0.4, "limit", fill="light", size=12)
    dd.box(s, x + 1.8, y + 1.55, 0.9, 0.4, "base", fill="light", size=12)
    dd.box(s, x + 0.9, y + 1.95, 1.8, 0.4, "", fill="pale")
    dd.box(s, x + 0.9, y + 2.35, 1.8, 0.4, "")
    dd.line(s, x + 1.37, y + 1.0, x + 1.37, y + 1.55, width=1.2)
    dd.box(s, x + 3.0, y + 0.3, 1.3, 0.9, "d < limit?", shape="diamond", size=12)
    dd.arrow(s, x + 2.2, y + 0.75, x + 3.0, y + 0.75, width=1.2)
    dd.arrow(s, x + 1.35, y + 1.95, x + 3.4, y + 1.15, width=1.2, color="grey")
    dd.box(s, x + 4.75, y + 0.45, 0.6, 0.6, "+", shape="oval", size=18)
    dd.arrow(s, x + 4.3, y + 0.75, x + 4.75, y + 0.75, "yes", size=12, label_dy=-0.33)
    dd.arrow(s, x + 2.7, y + 2.15, x + 5.05, y + 1.05, width=1.2, color="grey")
    dd.box(s, x + 4.5, y + 2.4, 1.3, 0.4, "memory", fill="light", size=12)
    dd.arrow(s, x + 5.05, y + 1.05, x + 5.15, y + 2.4, width=1.2, color="accent")
    dd.box(s, x + 2.95, y + 2.75, 1.4, 0.4, "trap", fill="accent", size=12)
    dd.arrow(s, x + 3.65, y + 1.2, x + 3.65, y + 2.75, "no", size=12, label_dx=0.25, label_dy=0.1)


def cow(dd, s):
    x, y = 0.5, TOP
    for k, (title, p1c) in enumerate([("after fork(): shared, read-only", "C"), ("P1 writes page C", "C′")]):
        yy = y + k * 1.75
        dd.text(s, title, x, yy, 3.8, 0.3, size=13, bold=True)
        dd.box(s, x, yy + 0.45, 0.6, 0.4, "P1", fill="pale", size=12)
        dd.box(s, x, yy + 1.05, 0.6, 0.4, "P2", fill="paleblue", size=12)
        frames = ["A", "B", "C"] + (["C′"] if k else [])
        for i, f in enumerate(frames):
            dd.box(s, x + 2.2, yy + 0.35 + i * 0.3, 1.1, 0.3, f, fill="accent" if f == "C′" else "white", size=12)
        for i in range(3):
            tgt = 3 if (k and i == 2) else i
            dd.line(s, x + 0.6, yy + 0.65, x + 2.2, yy + 0.5 + tgt * 0.3, color="accent" if tgt == 3 else "grey")
            dd.line(s, x + 0.6, yy + 1.25, x + 2.2, yy + 0.5 + i * 0.3, color="blue")


def fork_code(dd, s):
    code = ["void (*m)(); void f() {...}", "int main() {", "  m = f;", "  if (fork() == 0)",
            "    for (;;) { sleep(1); m(); }", "  else {", "    sleep(5); m = 0;",
            "    m();  /* parent crashes */", "  }", "}"]
    b = dd.box(s, 0.5, TOP, 3.85, 0.25 * len(code) + 0.3, fill=CODEBG, line="light", lw=1)
    b.text_frame.vertical_anchor = MSO_ANCHOR.TOP
    tf = b.text_frame; tf.margin_left = Inches(0.12); tf.margin_top = Inches(0.1)
    for i, ln in enumerate(code):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        runs(p, ln, 12, font=MONO)


MEMINFO = """MemTotal:      8048372 kB
MemFree:        412096 kB
MemAvailable:  3561248 kB
Cached:        2894560 kB
Dirty:            1832 kB
AnonPages:     3402112 kB
PageTables:      58764 kB
SwapTotal:     2097148 kB
SwapFree:      1873400 kB
Hugepagesize:     2048 kB"""


def meminfo(dd, s):
    lines = MEMINFO.split("\n")
    b = dd.box(s, 0.5, TOP, 4.2, 0.24 * len(lines) + 0.6, fill=CODEBG, line="light", lw=1)
    b.text_frame.vertical_anchor = MSO_ANCHOR.TOP
    tf = b.text_frame; tf.margin_left = Inches(0.15); tf.margin_top = Inches(0.1)
    for i, ln in enumerate(["$ cat /proc/meminfo   (excerpt)"] + lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        runs(p, ln, 12, color=GREY if i == 0 else BLACK, font=MONO)


# ======================= slides =======================
d.cover(["Logical and physical addresses", "Contiguous allocation and fragmentation", "Paging, TLB, page tables",
         "Virtual memory and page faults", "Page replacement algorithms"],
        notes="Unit 5 of PCC-IT503, lectures 19 to 23. CO5: apply different memory management schemes. "
              "Numericals and the full assignment with solutions are in assignments/unit5.pdf.")

d.two_col("Agenda and learning outcomes", "Agenda",
          ["Basics: addresses, MMU, binding, protection, swapping",
           "Contiguous allocation: fixed and variable partitions, first / next / best / worst fit",
           "Fragmentation, compaction, buddy and slab allocators",
           "Paging: page table, TLB, EAT, protection and sharing",
           "Page-table structures: multilevel, hashed, inverted; segmentation",
           "Virtual memory: demand paging, page faults, COW, working set, thrashing",
           "Page replacement: Optimal, FIFO, Second Chance, NRU, LRU (+ LFU, MFU, aging)"],
          "You will be able to",
          ["**Explain** how the MMU maps logical to physical addresses",
           "**Allocate** memory with first, best and worst fit; find fragmentation",
           "**Translate** an address under paging, two-level paging and segmentation",
           "**Compute** page-table size and EAT with a TLB and with page faults",
           "**Trace** FIFO, OPT, LRU and Second Chance; count page faults",
           "**Describe** page-fault handling, working set, dirty bit, thrashing"],
          notes="Outcomes map to CO5. Each one has a worked example in the deck or in the assignment file.")

# ---------- Part 1: basics ----------
d.statement("how does a program use memory?", "Every instruction fetch, load and store names an !!address!!.",
            notes="Open with the question (MIT 6.033 lecture 3). A running program touches memory on every instruction.")

ram, ram_cr = img("RAM Module (SDRAM-DDR4).jpg")
s = d.new(notes="Every program and every file must be brought into main memory before the CPU can use it. "
                "Memory management decides which part of which process sits in RAM at any time.")
d.heading(s, "Main memory, the memory hierarchy and the job of the OS")
put(s, hier, 0.5, TOP, 7.4, 3.2)
d.picture(s, ram, 8.3, TOP, 4.5, 2.7)
d.text(s, "a DDR4 RAM module", 8.3, TOP + 2.75, 4.5, 0.3, size=12, color=GREY, align="c")
cols_below(s, [("Main memory (RAM)", ["A large array of bytes; each byte has an **address**",
                                      "The CPU reaches only **registers** and **RAM** directly",
                                      "A program must be **loaded into RAM** to run; RAM is volatile"]),
               ("Memory management", ["**Track** each location: used or free", "**Allocate** and **deallocate**",
                                      "**Protect** processes from each other", "**Swap** to disk when RAM is short"]),
               ("Dynamic loading and linking", ["**Dynamic loading**: load a routine only when it is called",
                                                "**Dynamic linking**: link at run time; a **stub** finds the routine",
                                                "One copy of a **shared library** (.so, DLL) serves all"])],
           TOP + 3.25)
d._credit(s, ram_cr)

HB, HL = 300, 5
d.explain("Addresses in plain words",
          f"A hotel guest says: \"my room is number {HL} on my floor\". That is all the guest knows.\n"
          f"The front desk knows the floor starts at room {HB}, so the real room is {HB} + {HL} = {HB + HL}.\n"
          f"The hotel can move the guest to another floor. The guest's \"number {HL}\" still works: only the desk's "
          "starting number changes.",
          ["!!Logical address!! (virtual address): the guest's number, made by the CPU",
           "!!Physical address!!: the real room, a RAM location in the memory-address register",
           "!!MMU!! (Memory Management Unit): the front desk, in hardware, inside the CPU",
           "!!Relocation register!!: the floor's starting number",
           "**Logical address space**: all addresses a program makes; **physical address space**: the real ones"],
          notes="The analogy is the relocation register: physical = base + logical. Moving the process = changing the base.")

s = wide("Address binding and a process's address space", binding,
         [("Three binding times", ["**Compile time**: location known; **absolute code**",
                                   "**Load time**: **relocatable code**; the loader fixes addresses",
                                   "**Execution time**: the process can move; needs the **MMU**",
                                   "Compile and load time: logical = physical; execution time: they differ"])],
         vh=2.5, width=6.0,
         notes="Most modern systems bind at execution time. The right half shows what the logical address space holds.")
put(s, layout, 6.85, TOP + 2.65, 6.0, 3.6)

s = d.new(notes="Base = smallest legal address, limit = size of the range. Only the kernel can load these registers. "
                "Classic Silberschatz numbers: students often forget that base + limit itself is illegal.")
d.heading(s, "The MMU: relocation, base and limit registers")
put(s, mmu, 0.5, TOP, W - 1, 2.25)
put(s, baselimit, 0.5, TOP + 2.35, 8.0, 3.0)
B, L = 300040, 120900
d.text(s, "Worked example", 8.75, TOP + 2.4, 4.1, 0.35, size=16, bold=True)
d.bullet_block(s, [f"Base `{B}`, limit `{L}`", f"Legal: `{B}` to `{B + L - 1}`",
                   f"`{B + 100000}` → !!allowed!!", f"`{B + L}` = base + limit → !!trap!!",
                   f"`{B - 40}` < base → !!trap!!"], 8.75, TOP + 2.8, 4.1, 2.9, size=15, gap=3)
d.text(s, "physical = relocation register + logical: 14000 + 346 = !!14346!!; every user-mode address is checked "
          "**in hardware**", 0.5, 6.45, W - 1, 0.4, size=15, align="c")

s = d.new(notes="Swapping is from the teacher's notes; swap time is mostly transfer time. Silberschatz section 8.2 numbers. "
                "Mobile systems avoid disk swap to save flash wear and energy.")
d.heading(s, "Memory management techniques and swapping")
put(s, tree, 0.5, TOP, W - 1, 2.35)
put(s, swap, 0.5, TOP + 2.5, 6.0, 3.2)
SWMB, SWRATE = 100, 50
sw_one = SWMB / SWRATE
assert sw_one == 2.0
d.text(s, "Swapping and its cost", 6.9, TOP + 2.5, 5.9, 0.36, size=16, bold=True)
d.bullet_block(s, ["**Swapping**: move a process **temporarily** to the **backing store** (disk)",
                   "More processes can run than fit in RAM",
                   f"Example: {SWMB} MB process, {SWRATE} MB/s disk: out **{sw_one:g} s** + in **{sw_one:g} s** "
                   f"= !!{2 * sw_one:g} s!!",
                   "So modern systems swap **pages**, not whole processes",
                   "Linux: swap partition or swap file; Android and iOS: no disk swap"],
               6.9, TOP + 2.9, 5.9, 2.8, size=15, gap=3)

# ---------- Part 2: contiguous ----------
seats, seats_cr = img("Cinema Seats I (51830912465).jpg")
s = d.new(notes="Number of partitions = degree of multiprogramming. Partitions may be equal or unequal (teacher's L2). "
                "The cinema: a family wants seats side by side; a fixed box of six seats for three people wastes three.")
d.heading(s, "Contiguous allocation: fixed (static) partitions")
put(s, fixed, 0.5, TOP, 7.0, 4.9)
d.picture(s, seats, 7.9, TOP, 4.9, 1.75)
d.bullet_block(s, ["In plain words: a family of five wants **five seats side by side**",
                   "Each process sits in **one contiguous block**; a free block is a !!hole!!",
                   "**Single partition**: OS low, one user process (earliest systems)",
                   "**Fixed partitions**: set at **system generation**; one process each",
                   "+ simple, little overhead; unequal sizes add flexibility",
                   "− **internal fragmentation**; the partition count limits processes; "
                   "a process larger than the biggest partition cannot run"],
               7.9, TOP + 1.85, 4.95, 3.85, size=15, gap=3)
d._credit(s, seats_cr)

s = wide("Variable (dynamic) partitions and placement algorithms", variable, [], vh=2.75,
         notes="Variable partitions: no internal fragmentation, but holes appear. Next fit is in the teacher's Unit 3 notes. "
               "MFT/MVT: IBM OS/360 with a Fixed / Variable number of Tasks.")
d.table_at(s, [["Point", "Fixed", "Variable"],
               ["Partition size", "set at generation", "set on arrival"],
               ["Internal frag.", "yes (main problem)", "none*"],
               ["External frag.", "minor", "yes (main problem)"],
               ["Limit on processes", "partition count", "free memory"],
               ["Example", "OS/360 MFT", "OS/360 MVT"]],
           0.5, TOP + 2.9, 6.0, 0.33 * 6, size=13, col_w=[1.9, 2.0, 2.1], hl={(2, 1), (3, 2)})
d.text(s, "* a little, if the OS rounds requests up to a block size (exam trap)", 0.5, TOP + 4.95, 6.0, 0.5,
       size=13, color=GREY)
d.bullet_block(s, ["**First fit**: the first hole big enough; fast",
                   "**Next fit**: first fit, but start where the last search stopped",
                   "**Best fit**: the smallest hole big enough; smallest leftover",
                   "**Worst fit**: the largest hole; largest leftover",
                   "First and best fit beat worst fit in time and storage use"],
               6.85, TOP + 2.9, 6.0, 2.8, size=15, gap=3)

rows = [["Process", "Size", "First fit", "Best fit", "Worst fit"]]
for k, p in enumerate(PROCS):
    rows.append([f"P{k + 1}", f"{p} KB"] + [f"M{FIT[r][k] + 1} ({PARTS[FIT[r][k]]})" if FIT[r][k] is not None
                                           else "waits" for r in ("first", "best", "worst")])
hl = {(k + 1, c + 2) for c, r in enumerate(("first", "best", "worst")) for k in range(4) if FIT[r][k] is None}
waste = {r: sum(PARTS[i] - p for i, p in zip(FIT[r], PROCS) if i is not None) for r in FIT}
s = d.new(notes="Teacher's numerical 9. Pink cells: the process cannot be placed. Internal fragmentation = partition size "
                "minus process size, summed. The Lab 5 version (holes that shrink) is worked in the assignment file.")
d.heading(s, "Worked example: first, best and worst fit (fixed partitions)")
put(s, fit_problem, 0.5, TOP, W - 1, 2.2)
d.table_at(s, rows, 1.6, TOP + 2.4, 10.1, 0.4 * len(rows), size=16, col_w=[1.6, 1.5, 2.3, 2.3, 2.4], hl=hl)
d.text(s, f"best fit places all four; internal fragmentation: first {waste['first']} KB, best {waste['best']} KB, "
          f"worst {waste['worst']} KB", 0.5, TOP + 4.6, W - 1, 0.4, size=16, align="c")

s = d.new(notes="Fifty-percent rule (first fit): N allocated blocks lose about 0.5 N blocks to fragmentation, so one third "
                "of memory may be unusable. Compaction needs execution-time relocation. GC is from the teacher's L2 notes.")
d.heading(s, "Fragmentation and compaction")
put(s, frag, 0.5, TOP, 6.6, 3.1)
put(s, compaction, 7.3, TOP, 5.5, 3.1)
cols_below(s, [("Internal", ["Waste **inside** an allocated block", "Fixed partitions; paging (last page)",
                             f"{PROC:,} B in {PG2} B pages: {pages_needed} frames, !!{last_waste} B!! wasted"]),
               ("External", ["Free space **between** blocks, in small holes", "Variable partitions, segmentation",
                             "Total is enough, but **not contiguous**"]),
               ("Remedies", ["**Compaction**: compute new places, fix pointers, move data", "Costly; needs dynamic relocation",
                             "Real cure: **paging** or **segmentation**"])], TOP + 3.2, size=14)
d.text(s, "In plain words: cars leave a car park at random; five free spaces exist, but a bus needs three **in a row**.",
       0.5, 6.5, W - 1, 0.35, size=14, align="c", color=GREY)

s = d.new(notes="Tanenbaum figure 3.6 for bitmaps and lists. Bitmap size: 1 GB / 4 KB units = 2^18 bits = 32 KB. "
                "Garbage collection (teacher's L2): reference counting, mark and sweep, generational.")
d.heading(s, "Tracking free memory, and garbage collection")
put(s, bitmap_list, 0.5, TOP, 6.2, 2.5)
d.bullet_block(s, ["**Bitmap**: one bit per allocation unit; finding a run of k zeros is **slow**",
                   f"1 GB in 4 KB units → 2^18 bits = !!{bitmap_bytes // 1024} KB!! bitmap",
                   "**Linked list** of processes and holes, sorted by address; adjacent holes **merge**"],
               0.5, TOP + 2.65, 6.2, 2.9, size=15, gap=3)
d.text(s, "Garbage collection (language level)", 7.0, TOP, 5.8, 0.36, size=16, bold=True)
d.table_at(s, [["Approach", "How it works", "Used in"],
               ["Reference counting", "count pointers to a block; free it at 0", "CPython, Swift"],
               ["Mark and sweep", "mark reachable blocks (DFS from roots), sweep the rest to the free list",
                "Go, Lua"],
               ["Generational", "young and old spaces; copy survivors; most objects die young",
                "Java, .NET, V8"]],
           7.0, TOP + 0.45, 5.85, 3.0, size=13, col_w=[1.6, 2.9, 1.35])
d.text(s, "GC reclaims memory inside a program; the OS still gives memory in pages or partitions",
       7.0, TOP + 3.6, 5.85, 0.7, size=14, color=GREY)

d.panels("Kernel allocators: the buddy system and slabs", [
    dict(head="Buddy system (1 MB block)", draw=buddy_draw, vh=3.4,
         items=["Blocks are powers of 2; split in **halves** until the block just fits",
                "On free, join with the **buddy** (address XOR size) if it is free",
                f"Internal fragmentation here: A 28 + B 16 + C 0 + D 0 = !!{sum(bfrag[k] for k in 'ABCD')} KB!!"]),
    dict(head="Slab allocation (Linux kernel)", draw=slab_draw, vh=3.4,
         items=["A **cache** per object type; a **slab** = one or more pages cut into objects",
                "Objects are pre-built and reused: no fragmentation, fast",
                "Linux SLUB; see `sudo slabtop` or `/proc/slabinfo`"])],
    notes="Stallings figure 7.6 sequence: A 100 K, B 240 K, C 64 K, D 256 K, free B, free A, E 75 K, free C, E, D. "
          "Linux uses the buddy system for pages and slabs on top for small kernel objects.")

d.quiz("Test yourself: basics and contiguous allocation", [
    (1, "Base = 1200, limit = 800. Is address 2000 legal? Why or why not?"),
    (2, "Holes of 300, 600, 350, 200, 750, 125 KB. Which hole gets 115 KB under first, best and worst fit?"),
    (3, "In a buddy system with 1 MB, a process asks for 70 KB. What block does it get, and how much is wasted?")],
    notes="1: no, base + limit = 2000 is the first illegal address. 2: first 300, best 125, worst 750. "
          "3: a 128 KB block; 58 KB internal fragmentation.")

# ---------- Part 3: paging ----------
d.statement("what if a process need not be contiguous?", "Cut it into equal pieces and put each piece !!anywhere!!.")

shelf, shelf_cr = img("Bookshelves in Hove Library 2025-08-20.jpg")
d.explain("Paging in plain words",
          "A library has shelves cut into equal slots. A long book series is split into volumes of equal size.\n"
          "Each volume goes into any empty slot, in any order. A small index card says: volume 0 → slot 7, "
          "volume 1 → slot 2.\nTo read line 30 of volume 1, look at the card, go to slot 2, find line 30.",
          ["!!Page!!: an equal piece of the program (volume)", "!!Frame!!: an equal slot of RAM",
           "!!Page table!!: the index card", "!!Offset!!: the line inside the volume"],
          path=shelf, credit=shelf_cr,
          notes="Page size = frame size. No external fragmentation, because any free slot fits any page.")

s = d.new(notes="Silberschatz figure 8.10. MIT 6.033: one entry per byte needs 2^32 entries × 4 B = 16 GB; one entry "
                "per 4 KB page needs 2^20 × 4 B = 4 MB.")
d.heading(s, "Paging: principle of operation")
put(s, paging_model, 0.5, TOP, 7.3, 4.9)
d.bullet_block(s, ["Physical memory → fixed-size **frames**", "Logical memory → **pages** of the **same size** "
                   "(power of 2, often **4 KB**)", "Any page can go into **any free frame**",
                   "A **page table** per process: page number → frame number",
                   "The OS keeps a **frame table**: free or used by whom",
                   "!!No external fragmentation!!; internal at most one page − 1 byte",
                   f"Why pages? one entry per byte: 2^32 × 4 B = **{naive // 2 ** 30} GB**; "
                   f"per 4 KB page: 2^20 × 4 B = **{per_page // 2 ** 20} MB** (MIT 6.033)"],
               8.1, TOP, 4.75, 5.6, size=15, gap=4)

PS, LA, PT = 1024, 2500, {0: 3, 1: 6, 2: 5, 3: 1}
p_, d_ = divmod(LA, PS)
PA = PT[p_] * PS + d_
EX_ROWS = [["Address", "Page", "d bits", "p bits", "Pages"]]
for bits, ps in ((16, 1024), (32, 4096), (32, 8192), (36, 16384), (48, 4096)):
    db = int(math.log2(ps))
    EX_ROWS.append([f"{bits} bits", human(ps), str(db), str(bits - db), f"2^{bits - db}"])
s = d.new(notes="Because the page size is a power of 2, splitting is just taking high and low bits. Lab 5 program 2 uses "
                "page table [5, 8, 2, 10]: address 2500 maps to 2500 only because page 2 sits in frame 2. Address 5000 "
                "gives page 4, outside the table: the hardware traps (the lab prints 'Page Fault').")
d.heading(s, "Splitting and translating a logical address")
put(s, addr_split2, 0.5, TOP, 5.8, 1.3)
put(s, hex_example, 6.9, TOP, 5.9, 1.3)
d.text(s, "Worked example", 0.5, TOP + 1.45, 4.0, 0.36, size=16, bold=True)
d.bullet_block(s, [f"Page size {PS}; table " + ", ".join(f"{k}→{v}" for k, v in PT.items()),
                   f"p = {LA} div {PS} = **{p_}**, d = {LA} mod {PS} = **{d_}**",
                   f"page {p_} → frame **{PT[p_]}**", f"physical = {PT[p_]} × {PS} + {d_} = !!{PA}!!"],
               0.5, TOP + 1.85, 4.0, 3.0, size=15, numbered=True, gap=3)
d.text(s, "Lab 5 data: table [5, 8, 2, 10]", 4.75, TOP + 1.45, 3.6, 0.36, size=16, bold=True)
d.table_at(s, lab_rows, 4.75, TOP + 1.9, 3.6, 0.36 * 4, size=13, hl={(3, 4)})
d.text(s, "Exercise: split the address", 8.6, TOP + 1.45, 4.25, 0.36, size=16, bold=True)
d.table_at(s, EX_ROWS, 8.6, TOP + 1.9, 4.25, 0.34 * 6, size=12, col_w=[1.05, 0.8, 0.6, 0.6, 1.2])
d.text(s, "physical address = frame × page size + offset;   d bits = log2(page size);   p bits = address bits − d bits",
       0.5, 6.4, W - 1, 0.4, size=15, align="c")

s = d.new(notes="Steps: split the address, index the page table with p, get frame f, join f with d. The free-frame list: "
                "a process of n pages needs n free frames.")
d.heading(s, "Paging hardware and page allocation")
put(s, lambda dd, s_: paging_hw(dd, s_), 0.5, TOP, 7.6, 3.4)
put(s, alloc, 0.5, TOP + 3.5, 7.6, 2.15)
d.bullet_block(s, ["The CPU makes (**p**, **d**)", "**PTBR** (page-table base register) points to this process's table",
                   "Index the table with **p**; read frame **f**", "Physical address = (**f**, **d**)",
                   "Context switch: load another PTBR value",
                   "**Page allocation**: take n frames from the **free-frame list**; record them in the page table and "
                   "the **frame table**",
                   "Cost: **two** memory accesses per reference (table + data)"],
               8.4, TOP, 4.45, 5.6, size=15, gap=4, numbered=False)

s = d.new(notes="Silberschatz figures 8.15 (valid-invalid bit) and 8.16 (shared pages). A user / supervisor bit (MIT 6.033) guards kernel pages. Arrows are shown only for P1; "
                "P2 and P3 point to the same three code frames.")
d.heading(s, "Protection and sharing")
put(s, valid_bits, 0.5, TOP, 6.0, 3.0)
put(s, shared, 6.85, TOP, 6.0, 3.0)
cols_below(s, [("Protection bits in each entry", ["**R / W / X** bits: a bad write → trap",
                                                  "**Valid-invalid bit**: page in this process?",
                                                  "**PTLR** (table length register): p ≥ PTLR → trap"]),
               ("Sharing", ["**Reentrant** (read-only) code: one copy for all", "Each process keeps its own data",
                            "Shared libraries, fork() pages"]),
               ("Paging: + and −", ["+ no external fragmentation, easy swapping", "+ easy sharing and protection",
                                    "− internal fragmentation; table memory", "− extra access per reference: needs a TLB"])],
           TOP + 3.1, size=15)

i386, i386_cr = img("Intel 80386 DX die.JPG")
eat1 = 0.90 * (50 + 400) + 0.10 * (50 + 800)
assert round(eat1) == 490
s = d.new(notes="Teacher's L4: the TLB is hardware, all entries are searched at once, it is cleared on a context switch. "
                "The 80386 (1985) was the first x86 with on-chip paging; its TLB held 32 entries.")
d.heading(s, "The TLB (translation look-aside buffer)")
put(s, lambda dd, s_: paging_hw(dd, s_, tlb=True), 0.5, TOP, 7.6, 3.4)
d.picture(s, i386, 8.5, TOP, 4.3, 2.9)
d.text(s, "Intel 80386 die: paging unit and TLB on chip", 8.3, TOP + 2.95, 4.7, 0.3, size=12, color=GREY, align="c")
cols_below(s, [("TLB facts", ["**Associative memory**: all entries searched **in parallel**; 32 to 1,024",
                              "**Hit**: frame found; **miss**: walk the table, add the entry",
                              "Context switch: **flush**, or tag entries with an **ASID**",
                              "In plain words: a phone's **recent calls** list vs the contacts book"]),
               ("Effective access time (EAT)", ["!!EAT = h(t + m) + (1 − h)(t + 2m)!!",
                                                "t = TLB time, m = memory time, h = hit ratio",
                                                "Teacher's L4: m = 400 µs, t = 50 µs, h = 90%",
                                                f"EAT = 0.9 × 450 + 0.1 × 850 = !!{eat1:.0f} µs!! (vs 800 µs)"])],
           TOP + 3.4, size=15)
d._credit(s, i386_cr)

d.panels("TLB numericals: easy → medium → hard", [
    dict(head="Easy (TLB time ignored)", items=[
        f"m = {e_m} ns, hit ratio {e_h1:.0%}", f"EAT = {e_h1} × {e_m} + {1 - e_h1:.1f} × {2 * e_m}",
        f"= !!{eat_e1:.0f} ns!! ({eat_e1 / e_m - 1:.0%} slower than m)",
        f"hit ratio {e_h2:.0%}: EAT = !!{eat_e2:.0f} ns!!", "Without a TLB: 2m = 200 ns"]),
    dict(head="Medium: find the hit ratio", items=[
        f"m = {r_m} ns, t = {r_t} ns; we want EAT = {r_target} ns",
        f"h({r_t + r_m}) + (1 − h)({r_t + 2 * r_m}) = {r_target}",
        f"{r_t + 2 * r_m} − {r_m}h = {r_target}", f"h = {r_t + 2 * r_m - r_target}/{r_m} = !!{r_h:.2f}!!",
        "Rule: each 1% of misses costs 1% of m"]),
    dict(head="Hard: TLB + multilevel table", path=EAT_PNG, vh=2.4, items=[
        f"m = {k_m}, t = {k_t}, h = {k_h}; a miss walks L levels: t + (L + 1)m",
        f"2 levels: 0.95 × 110 + 0.05 × 310 = !!{eat2:.0f} ns!!",
        f"4 levels: 0.95 × 110 + 0.05 × 510 = !!{eat4:.0f} ns!!"])],
    notes="Silberschatz 9th ed. section 8.5 for the easy case. More practice with full solutions: assignment file.")

cases = [(4 * 2 ** 10, 8, "4 KB"), (16 * 2 ** 20, 2, "16 MB"), (256 * 2 ** 30, 32, "256 GB")]
pages3 = 2 ** 32 // (4 * 2 ** 10)
pt3 = pages3 * 4
frames4 = 64 * 2 ** 20 // (4 * 2 ** 10)
fbits4 = int(math.log2(frames4))
fb5 = 30 - 12
d.panels("Page-table size: formulas and the teacher's numericals", [
    dict(head="Formulas", items=["n address bits → **2^n** locations", "page size 2^d → **d offset bits**",
                                 "frames = RAM / page size", "entries = process size / page size",
                                 "table size = entries × entry size", "optimal page size **p = √(2Se)**"]),
    dict(head="Worked", items=[
        f"32-bit, 4 KB pages, 4 B entries: 2^20 × 4 B = !!{pt3 // 2 ** 20} MB!!",
        f"64 MB RAM: 2^{fbits4} frames → {fbits4}-bit frame no. ≈ 2 B; table ≈ 2^20 × 2 B = !!2 MB!!",
        f"30-bit physical, 4 KB pages, 32-bit entry: {fb5} frame bits; !!{32 - fb5} bits!! left for protection"]),
    dict(head="Optimal page size", draw=tbl([["S", "e", "2Se", "p"]] +
                                            [[lab, f"{e} B", f"2^{int(math.log2(2 * S * e))}", human(opt_size(S, e))]
                                             for S, e, lab in cases], P3, size=14, rh=0.42), vh=1.8,
         items=["Overhead = Se/p (table) + p/2 (last page); minimum at p = √(2Se)"])],
    notes="Teacher's numericals 3 to 8. Full step-by-step solutions are in the assignment file.")

x86, x86_cr = img("X86 Paging 4K.svg")
s = d.new(notes="Silberschatz 8.6.1. A 4 KB inner table holds 1024 four-byte entries and maps 4 MB. "
                "x86-64: 48-bit addresses, 9 + 9 + 9 + 9 + 12; Intel 5-level paging (57 bits) since Ice Lake, Linux 4.14.")
d.heading(s, "Hierarchical (multilevel) paging: page the page table")
put(s, twolevel, 0.5, TOP, 6.4, 3.3)
d.picture(s, x86, 7.2, TOP, 5.6, 3.1)
d.text(s, "x86 32-bit paging: page directory → page table → 4 KB page", 7.2, TOP + 3.12, 5.6, 0.3, size=12,
       color=GREY, align="c")
lv_rows = [["VA", "Page", "Entry", "Levels"]] + [[f"{a}", human(b), f"{c} B", str(lv[(a, b, c)][2])]
                                               for a, b, c in LV]
cols_below(s, [("32-bit, 4 KB pages, 4 B entries", [
    f"entries per page = 4096 / 4 = {per_tab} → **{p2bits} bits**", f"p1 = 32 − 12 − 10 = **{p1bits} bits**",
    f"0x{LA2:08X}: p1 = **{p1x}**, p2 = **{p2x}**, d = **0x{dx:X}**"]),
    ("Why it saves memory", [f"Process: {low_mb} MB low + {stack_mb} MB stack", f"{inner} inner + 1 outer table = "
                             f"!!{two_level_kb} KB!!", "vs **4 MB** for one flat table"]),
    ], TOP + 3.5, size=14, width=8.3)
d.table_at(s, lv_rows, 9.15, TOP + 3.5, 3.7, 0.29 * len(lv_rows), size=12)
d._credit(s, x86_cr)

s = d.new(notes="Hashed tables suit address spaces wider than 32 bits; a clustered variant maps several pages per element. "
                "Inverted table (teacher's L4): one entry per frame; search on (pid, p), the index i is the frame. "
                "Used in PowerPC and IA-64.")
d.heading(s, "Hashed and inverted page tables")
put(s, hashed, 0.5, TOP, 5.6, 2.7)
put(s, inverted, 6.4, TOP, 6.45, 2.9)
cols_below(s, [("Hashed page table", ["Hash the page number **p** into a bucket",
                                      "Walk the chain until the page matches; read frame **r**",
                                      "Size grows with **pages in use**, not address width"]),
               ("Inverted page table", ["**One entry per frame**, one table for the system",
                                        "Entry = (pid, p); the index **i** is the frame",
                                        f"4 GB RAM, 4 KB frames, 8 B entries: 2^20 × 8 B = !!{inv_size // 2 ** 20} MB!! "
                                        "in total", "− search is slow (hash it); sharing is hard"]),
               ("Compared", ["**Flat**: size by address width; 1 lookup", "**Multilevel**: by pages used; L lookups",
                             "**Hashed**: by pages used; chain walk", "**Inverted**: by RAM size; search"])],
           TOP + 3.05, size=14)

s = d.new(notes="TLB reach = entries × page size. x86-64 supports 4 KB, 2 MB and 1 GB pages; ARM64 4, 16 and 64 KB; "
                "Apple M-series macOS uses 16 KB pages.")
d.heading(s, "Choosing the page size")
reach = [(n, ps, n * ps) for n, ps in ((64, 4096), (64, 2 * 2 ** 20), (1536, 4096))]
assert reach[1][2] == 128 * 2 ** 20
d.table_at(s, [["TLB entries", "Page size", "TLB reach"]] + [[str(n), human(ps), human(r)] for n, ps, r in reach],
           0.5, TOP, 5.5, 0.4 * 4, size=15)
d.text(s, "**TLB reach** = entries × page size: memory the TLB can map without a miss", 0.5, TOP + 1.7, 5.5, 0.7,
       size=14)
cols_below(s, [("Small pages (e.g. 512 B, 4 KB)", ["+ less **internal fragmentation** (half a page per region)",
                                                     "+ match **locality** better; less unused data read",
                                                     "− larger page tables", "− more TLB misses and page faults"]),
               ("Large pages (2 MB, 1 GB)", ["+ small page tables, large TLB reach", "+ fewer faults; disk I/O per page "
                                             "is cheaper", "− more internal fragmentation", "Linux **huge pages**, "
                                             "Windows **large pages**"])], TOP + 2.5, x0=0.5, width=W - 1, size=15)
d.bullet_block(s, ["Real sizes: x86-64 **4 KB**, 2 MB, 1 GB", "ARM64: 4, 16 or 64 KB", "Apple M-series macOS: 16 KB",
                   "Trend: pages grow as RAM grows"], 6.5, TOP, 6.35, 2.3, size=15, gap=3)

s = d.new(notes="Silberschatz figure 8.8 numbers. A segment is a logical unit: main program, stack, a function. "
                "x86-64 keeps segments flat except FS/GS (thread-local storage).")
d.heading(s, "Segmentation: variable-size logical pieces")
put(s, seghw, 0.5, TOP, 5.9, 3.3)
d.table_at(s, [["Seg", "Base", "Limit"]] + [[str(k), str(b_), str(l_)] for k, (b_, l_) in SEG.items()],
           6.7, TOP, 2.6, 0.33 * 6, size=13)
d.table_at(s, [["(s, d)", "Check", "Physical"]] +
           [[f"({s_}, {o})", f"{o} < {SEG[s_][1]}" if a is not None else f"{o} ≥ {SEG[s_][1]}",
             str(a) if a is not None else "trap"] for s_, o, a in seg_ans],
           9.5, TOP, 3.35, 0.33 * 6, size=13, hl={(i + 1, 2) for i, (_, _, a) in enumerate(seg_ans) if a is None})
d.text(s, "physical = base + d, only if d < limit", 6.7, TOP + 2.1, 6.15, 0.35, size=14, align="c")
cols_below(s, [("In plain words", ["A textbook's **chapters** have different lengths; you say \"chapter 3, page 7\"",
                                   "Address = (**s**, **d**); the **segment table** holds base and limit"]),
               ("Paging", ["Fixed-size **pages**; invisible to the programmer", "Internal fragmentation",
                           "Table: frame number"]),
               ("Segmentation", ["Variable **segments**: code, data, stack", "External fragmentation",
                                 "**Segmented paging**: (s, p, d)"])], TOP + 3.5, size=14)

d.quiz("Test yourself: paging", [
    (1, "Page size 1 KB, page table {0: 5, 1: 2, 2: 7}. Translate logical address 2100."),
    (2, "m = 50 ns, TLB = 5 ns, hit ratio 90%. Find the effective access time."),
    (3, "34-bit logical addresses, 8 KB pages, 4-byte entries: how big is a flat page table? Why use two levels?")],
    notes="1: p = 2, d = 52, frame 7: 7 × 1024 + 52 = 7220. 2: 0.9 × 55 + 0.1 × 105 = 60 ns. "
          "3: 2^21 entries × 4 B = 8 MB per process; two levels allocate only the inner tables in use.")

# ---------- Part 4: virtual memory ----------
d.statement("can a program run with only part of it in memory?",
            "Yes: keep only what it uses !!now!!. The rest waits on disk.")

atlas, atlas_cr = img("University of Manchester Atlas, January 1963.JPG")
d.explain("Virtual memory in plain words",
          "Your desk holds six books; your shelf holds two hundred. You keep on the desk only the books you use now.\n"
          "When you need another, you fetch it and put back one you no longer use. You can work with all two hundred "
          "books on a six-book desk.",
          ["!!Virtual memory!!: run programs larger than RAM", "!!Demand paging!!: fetch a page only when it is used",
           "!!Page fault!!: the book is not on the desk", "!!Backing store!!: the shelf (swap space on disk)",
           "First system: **Atlas**, Manchester, 1962 (\"one-level store\")"],
          path=atlas, credit=atlas_cr,
          notes="Definition: virtual memory lets a process execute when it is not completely in memory.")

vm, vm_cr = img("Virtual memory.svg")
s = d.new(notes="Stallings calls these 'hardware and control structures'. MIT 6.033 shows the P, R/W and U/S bits. "
                "Without restartable instructions demand paging fails.")
d.heading(s, "Virtual memory: hardware and control structures")
d.picture(s, vm, 0.5, TOP, 4.3, 3.2)
put(s, pte, 5.1, TOP, 7.75, 3.2)
cols_below(s, [("Basics", ["Logical memory is separated from physical memory", "A program can be **larger than RAM**",
                           "More processes in memory → better CPU use; less I/O"]),
               ("Structures", ["Page table with **V**, **R**, **M** and protection bits", "**MMU** + **TLB** on every access",
                               "**Page-fault trap**; **backing store**; **instruction restart**"]),
               ("Locality of reference", ["**Temporal**: used now → used again soon (loops)",
                                          "**Spatial**: nearby addresses soon (arrays, code)",
                                          "This is why the TLB and demand paging **work**"])], TOP + 3.35, size=14)
d._credit(s, vm_cr)

wide("Demand paging", demand,
     [("Demand paging", ["Load a page **only when it is referenced**", "A **lazy swapper** (pager) does this",
                         "Missing pages are marked **i** (invalid) in the table",
                         "**Pure demand paging**: start with zero pages"]),
      ("Why it works", ["Programs touch a **small part** of their space at a time", "Less I/O, less memory, faster start",
                        "**i** means: illegal **or** on disk; touching it → **page fault**"]),
      ("Minor vs major fault", ["**Minor**: page already in RAM (shared library, page cache); map it", "**Major**: read "
                                "it from disk (milliseconds)", "Linux: `/usr/bin/time -v` counts both"])],
     vh=2.9, notes="Silberschatz figure 9.5: pages A, C and F are resident; the rest are on the backing store.")

ma, pfs = 200, 8_000_000
p1 = 1 / 1000
eat_pf = (1 - p1) * ma + p1 * pfs
pmax = (ma * 1.1 - ma) / (pfs - ma)
s = d.new(notes="Silberschatz figure 9.6. Draw this in the exam. A fault costs milliseconds; a memory access nanoseconds. "
                "The hard example is Silberschatz exercise 9.21 style.")
d.heading(s, "Handling a page fault, and what it costs")
put(s, pf_steps, 0.5, TOP, 7.0, 3.0)
d.bullet_block(s, ["Reference; entry is **i** → **trap**", "Illegal → abort; else find the page on disk",
                   "Get a **free frame** (or a **victim**)", "**Disk read**; CPU runs others meanwhile",
                   "Update the table, set **v**", "**Restart** the instruction"], 7.8, TOP, 5.05, 3.0, size=15,
               numbered=True, gap=3)
cols_below(s, [("EAT with page faults", ["!!EAT = (1 − p) × ma + p × fault time!!",
                                         f"ma = {ma} ns, fault = 8 ms, p = 1/1000",
                                         f"EAT = **{eat_pf / 1000:.1f} µs**: {eat_pf / ma:.0f}× slower",
                                         f"< 10% slowdown needs p < !!1 in {math.ceil(1 / pmax):,}!!"]),
               ("Dirty bit", ["**M** bit: set by hardware on a **write**", "Clean victim: just overwrite the frame",
                              "**Dirty** victim: **write it back** first", "Saves up to half the page I/O"]),
               ("Hard: dirty victims", [f"ma {dv_ma} ns; fault 8 ms clean, 20 ms dirty; {dv_frac:.0%} dirty",
                                        f"service = 0.3 × 8 + 0.7 × 20 = **{dv_serv / 1e6:.1f} ms**",
                                        f"EAT ≤ {dv_target} ns → p ≤ {dv_target - dv_ma}/{dv_serv - dv_ma:,.0f}",
                                        f"p ≤ !!{dv_p:.1e}!! (1 in {1 / dv_p:,.0f})"])], TOP + 3.1, size=15)

d.panels("Copy-on-write and memory-mapped files", [
    dict(head="Copy-on-write (COW)", draw=cow, vh=3.4,
         items=["fork() shares all pages **read-only**", "A write traps; the kernel copies **only that page**",
                "fork() + exec() copies almost nothing"]),
    dict(head="MIT 6.033 fork demo", draw=fork_code, vh=3.0,
         items=["Both processes see `m` at the **same virtual address**", "Parent sets m = 0 and crashes; the child "
                "keeps calling f", "Same address, **different frames**: separate page tables"]),
    dict(head="Memory-mapped files", items=["`p = mmap(NULL, len, PROT_READ, MAP_SHARED, fd, 0);`",
                                           "File blocks become **pages** of the address space",
                                           "First touch → page fault → read the block",
                                           "Writes mark pages **dirty**; written back later",
                                           "Shared libraries are mapped this way (`/proc/self/maps`)",
                                           "Linux also uses **zero-fill-on-demand** pages for heap and stack"])],
    notes="Silberschatz 9.3 (COW) and 9.7 (memory-mapped files). The fork demo is from MIT 6.033 lecture 3.")

d.panels("Allocating frames to processes", [
    dict(head="Equal vs proportional", draw=tbl([["Process", "Pages", "Equal", "Prop."]] +
                                                 [[f"P{i + 1}", str(sz), str(FA_M // 2), str(a)]
                                                  for i, (sz, a) in enumerate(zip(FA, fa_prop))],
                                                 P3, size=13, rh=0.4), vh=1.25,
         items=[f"{FA_M} free frames, two processes", "**Equal**: m / n frames each",
                f"**Proportional**: a_i = s_i / S × m: {FA[0]}/{sum(FA)} × {FA_M} ≈ {fa_prop[0]}, "
                f"{FA[1]}/{sum(FA)} × {FA_M} ≈ {fa_prop[1]}", "Priority-based: by priority instead of size",
                "**Minimum**: an instruction's pages must fit (IBM 370 MVC: 6)"]),
    dict(head="Global vs local replacement", items=[
        "**Global**: the victim may belong to **any** process", "+ better throughput; used by most systems",
        "− a process cannot control its own fault rate",
        "**Local**: the victim comes from the **faulting** process", "+ predictable", "− frames may sit unused"]),
    dict(head="Page-fault frequency (PFF)", path=PFF_PNG, vh=2.4,
         items=["Rate > upper bound → give the process frames", "Rate < lower bound → take frames away",
                "No free frames → **suspend** a process"])],
    notes="Silberschatz 9.5. Proportional example: 62 frames for processes of 10 and 127 pages gives 4 and 57.")

WSREF = [2, 6, 1, 5, 7, 7, 7, 7, 5, 1, 6, 2, 3, 4, 1, 2, 3, 4, 4, 4, 3, 4, 3, 4, 4, 4, 1, 3, 2, 3, 4, 4, 4, 3, 4, 4]
DELTA, T1, T2 = 10, 9, 26
ws1, ws2 = sorted(set(WSREF[T1 - DELTA + 1:T1 + 1])), sorted(set(WSREF[T2 - DELTA + 1:T2 + 1]))
s = wide("Working set and thrashing", workset, [], vh=2.3,
         caption=f"WSS(t1) = {len(ws1)} pages, WSS(t2) = {len(ws2)} pages: the locality **shrank**",
         notes="Silberschatz figure 9.20 with delta = 10. The curve is qualitative, not measured data. "
               "Kitchen analogy: with too little counter space, the cook only fetches and returns tools.")
y0 = TOP + 2.8
d.bullet_block(s, ["**Working set** WS(t, Δ): pages used in the last **Δ** references",
                   "Δ too small misses the locality; too large overlaps several",
                   "Total demand **D = Σ WSS_i**; if **D > m** frames → thrashing → suspend a process"],
               0.5, y0, 4.3, 3.9, size=14, gap=3)
d.bullet_block(s, ["!!Thrashing!!: more time **paging** than executing", "Cause: too few frames for the working set",
                   "Faults ↑ → CPU idle → OS adds processes → worse",
                   "In plain words: a cook in a tiny kitchen only **fetches and returns** tools"],
               5.0, y0, 3.9, 3.9, size=14, gap=3)
d.picture(s, THRASH_PNG, 9.05, y0, 3.8, 2.35)

s = d.new(notes="Values are an example from an 8 GB Linux laptop; they vary. Linux reclaims pages with two LRU lists "
                "(active, inactive) and, since 6.1, optionally the multi-generational LRU. Android's lmkd and iOS's "
                "jetsam kill background apps instead of swapping to flash.")
d.heading(s, "Virtual memory in real systems")
put(s, meminfo, 0.5, TOP, 4.4, 3.4)
d.table_at(s, [["System", "Swap area", "Low memory", "Victim choice"],
               ["Linux", "swap partition / file, zram", "reclaim; OOM killer", "active / inactive LRU lists"],
               ["Windows", "pagefile.sys", "trim working sets", "per-process working set, clock-like"],
               ["Android", "zRAM (compressed RAM)", "lmkd kills apps", "Linux kernel lists"],
               ["iOS / macOS", "no swap (iOS); compressed RAM", "jetsam kills apps", "compression first"]],
           5.2, TOP, 7.65, 0.42 * 5, size=13, col_w=[1.4, 2.25, 1.9, 2.1])
cols_below(s, [(None, ["**MemAvailable**: what new programs can use without swapping",
                       "**Cached**: file pages; clean ones are cheap victims", "**Dirty**: pages waiting for write-back"]),
               (None, ["**PageTables**: memory used by page tables", "**Hugepagesize** 2048 kB: x86-64 large pages",
                       "`vmstat 1`: columns **si / so** = pages swapped in / out per second"])],
           TOP + 3.6, x0=0.5, width=W - 1, size=15)

# ---------- Part 5: page replacement ----------
fridge, fridge_cr = img("Open refrigerator with food at night.jpg")
d.explain("Page replacement in plain words",
          "The fridge is full and you bring a new carton of milk. Something must go out.\n"
          "Best: throw out what you will not need for the longest time (you must know the future). "
          "Simple: throw out the oldest item. Practical: throw out what nobody touched for the longest time.",
          ["!!Victim!!: the page chosen to leave", "!!Reference string!!: the pages used, in order",
           "Steps: find a free frame; none → pick a victim; **dirty** → write it out; read the new page; restart",
           "Compare algorithms by **page faults** on one string; hit ratio = hits / references"],
          path=fridge, credit=fridge_cr,
          notes="Optimal, FIFO and LRU in the analogy. The goal is the lowest page-fault rate.")

s = d.new(notes="Pink cells: the page just loaded, and the faults. Belady, 1969: FIFO with 4 frames faults more than with 3. "
                "Stack algorithms (OPT, LRU): the pages in memory with n frames are a subset of those with n + 1.")
d.heading(s, "FIFO and Belady's anomaly")
k = trace_at(s, REF, 3, "fifo", 0.5, TOP, W - 1, size=13)
d.text(s, f"FIFO, 3 frames: victim = the page **in memory longest**. !!{k} faults!!, {len(REF) - k} hits. "
          "Simple, but an old page may be heavily used.", 0.5, TOP + 1.75, W - 1, 0.4, size=15)
k3 = trace_at(s, BEL, 3, "fifo", 0.5, TOP + 2.3, 6.0, size=12, rh=0.3)
k4 = trace_at(s, BEL, 4, "fifo", 6.85, TOP + 2.3, 6.0, size=12, rh=0.3)
assert (k3, k4) == (bel3, bel4)
d.text(s, f"3 frames: !!{k3} faults!!", 0.5, TOP + 4.45, 6.0, 0.35, size=15, align="c")
d.text(s, f"4 frames: !!{k4} faults!!: one frame more, one fault more", 6.85, TOP + 4.45, 6.0, 0.35, size=15, align="c")
d.text(s, "**Belady's anomaly**: more frames can give more faults under FIFO. OPT and LRU never show it: they are "
          "**stack algorithms**.", 0.5, TOP + 4.95, W - 1, 0.6, size=15, align="c")

s = d.new(notes="OPT is like SJF in CPU scheduling: optimal, but needs the future; used as a benchmark. At each fault OPT "
                "looks ahead along the string, LRU looks back.")
d.heading(s, "Optimal (OPT) and LRU (least recently used)")
k_o = trace_at(s, REF, 3, "opt", 0.5, TOP, W - 1, size=13, rh=0.31)
d.text(s, f"**OPT**: victim = the page **not used for the longest time in the future**. !!{k_o} faults!!: the minimum; "
          "needs the future, so a **benchmark** only.", 0.5, TOP + 1.6, W - 1, 0.6, size=15)
k_l = trace_at(s, REF, 3, "lru", 0.5, TOP + 2.35, W - 1, size=13, rh=0.31)
d.text(s, f"**LRU**: victim = the page **not used for the longest time in the past**. !!{k_l} faults!!: between OPT "
          f"({nf['opt']}) and FIFO ({nf['fifo']}); no Belady's anomaly.", 0.5, TOP + 3.95, W - 1, 0.6, size=15)
d.text(s, f"4 frames, string {' '.join(map(str, PQ))}: FIFO {pq['fifo']}, LRU {pq['lru']}, OPT {pq['opt']} faults "
          "(full traces in the assignment)", 0.5, TOP + 4.75, W - 1, 0.6, size=14, color=GREY, align="c")

stk = []
pre = [4, 7, 0, 7, 1, 0, 1, 2, 1, 2]
for p in pre:
    if p in stk:
        stk.remove(p)
    stk.insert(0, p)
after = [7] + [q for q in stk if q != 7]
s = d.new(notes="Silberschatz figure 9.16 (stack). Clock: frames in a circular list, a hand sweeps around. Aging "
                "(Tanenbaum): shift each counter right on every clock tick and put R in the top bit; the smallest "
                "counter is the victim.")
d.heading(s, "Implementing LRU, and its approximations: clock and aging")
put(s, lambda dd, s_: lru_impl(dd, s_, text=False), 0.5, TOP, 2.6, 2.9)
d.bullet_block(s, ["**Counters**: copy the clock into the entry on each use; victim = smallest",
                   "**Stack**: move a used page to the **top**; victim = **bottom**",
                   f"Here: references `{' '.join(map(str, pre))}`, then 7",
                   "Both need hardware help on **every** reference"], 3.2, TOP, 3.4, 2.9, size=14, gap=3)
put(s, lambda dd, s_: clock(dd, s_, text=False), 6.85, TOP, 2.8, 2.9)
d.bullet_block(s, ["**Second chance (clock)**: FIFO + **R bit**", "Hand on R = 1 → clear R, advance",
                   "Hand on R = 0 → **replace** it", "Here: A is cleared; **B is the victim**"],
               9.75, TOP, 3.1, 2.9, size=14, gap=3)
d.text(s, "Aging: 8-bit counter per page, R bits over 4 ticks", 0.5, TOP + 3.05, 6.0, 0.36, size=16, bold=True)
d.table_at(s, [["Page", "R at t1..t4", "Counter after t4"]] +
           [[pg, " ".join(map(str, AG_R[pg])), f"{ag[pg]:08b}"] for pg in AG_R],
           0.5, TOP + 3.45, 6.0, 0.33 * 5, size=13, mono=True, hl={(list(AG_R).index(ag_victim) + 1, None)})
d.text(s, f"smallest counter → victim !!{ag_victim}!!", 0.5, TOP + 5.15, 6.0, 0.35, size=15, align="c")
d.text(s, "Enhanced second chance (R, M)", 6.85, TOP + 3.05, 6.0, 0.36, size=16, bold=True)
d.bullet_block(s, ["Use **R** and the dirty bit **M** as a pair in the clock",
                   "Prefer (0, 0): not used, clean; then (0, 1); then (1, 0); last (1, 1)",
                   "May sweep the circle several times; avoids writing dirty pages",
                   "Old Macintosh virtual memory used this scheme"], 6.85, TOP + 3.45, 6.0, 2.3, size=15, gap=3)

nru = [("A", 1, 1), ("B", 0, 1), ("C", 1, 0), ("D", 0, 1)]
cls = {p: 2 * r + m for p, r, m in nru}
low = min(cls.values())
s = d.new(notes="Second chance convention: a new page has R = 0; with R = 1 on load the counts differ, so state the "
                "convention. NRU is Tanenbaum's: R is cleared on every clock interrupt (for example every 20 ms), so "
                "class 1 (not referenced, modified) can occur.")
d.heading(s, "Second Chance trace and NRU (not recently used)")
k_sc = trace_at(s, REF, 3, "sc", 0.5, TOP, W - 1, size=13, mark_r=True, rh=0.31)
d.text(s, f"Second Chance (clock): `*` = R bit 1. A new page has R = 0; a hit sets R = 1. !!{k_sc} faults!! "
          f"(FIFO: {nf['fifo']}). A queue version gives the same count.", 0.5, TOP + 1.6, W - 1, 0.6, size=15)
d.table_at(s, [["Class", "R", "M", "Meaning", "Order"], ["0", "0", "0", "not referenced, clean", "first"],
               ["1", "0", "1", "not referenced, dirty", "second"], ["2", "1", "0", "referenced, clean", "third"],
               ["3", "1", "1", "referenced, dirty", "last"]],
           0.5, TOP + 2.35, 6.6, 0.36 * 5, size=13, col_w=[0.8, 0.5, 0.5, 3.4, 1.4], hl={(1, None)})
d.table_at(s, [["Page", "R", "M", "Class"]] + [[p, str(r), str(m), str(cls[p])] for p, r, m in nru],
           7.5, TOP + 2.35, 5.35, 0.36 * 5, size=13,
           hl={(i + 1, 3) for i, (p, _, _) in enumerate(nru) if cls[p] == low})
d.text(s, "NRU: remove a page at random from the **lowest non-empty class**", 0.5, TOP + 4.3, 6.6, 0.7, size=15)
d.text(s, f"no class 0 page; lowest is class {low} → victim: !!{' or '.join(p for p in cls if cls[p] == low)}!!",
       7.5, TOP + 4.3, 5.35, 0.7, size=15)

s = d.new(notes="NRU has no fault count for a bare reference string: it depends on when R bits are cleared. "
                "LFU / MFU convention: the count starts at 1 when a page is loaded; ties go to the oldest page.")
d.heading(s, "Comparing the algorithms")
d.table_at(s, [["Algorithm", "Victim", "Faults*", "Belady?", "Practical?"],
               ["Optimal", "used farthest in future", str(nf["opt"]), "no", "benchmark"],
               ["FIFO", "oldest page", str(nf["fifo"]), "yes", "yes"],
               ["LRU", "least recently used", str(nf["lru"]), "no", "costly"],
               ["Second Chance", "oldest with R = 0", str(nf["sc"]), "possible", "yes"],
               ["NRU", "lowest (R, M) class", "n/a", "possible", "yes"],
               ["LFU", "smallest use count", str(nf["lfu"]), "possible", "costly"],
               ["MFU", "largest use count", str(nf["mfu"]), "possible", "costly"]],
           0.5, TOP, 7.4, 0.36 * 8, size=13, col_w=[1.6, 2.6, 0.9, 1.1, 1.2])
d.text(s, "* faults on the textbook string 7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1 with 3 frames", 0.5, TOP + 2.95,
       7.4, 0.35, size=12, color=GREY)
d.picture(s, FAULTS_PNG, 8.2, TOP, 4.65, 2.9)
cols_below(s, [("Counting algorithms", ["**LFU**: a heavily used page has a large count", "− an old page used a lot "
                                        "early stays too long", "**MFU**: a small count means the page just arrived"]),
               ("In real systems", ["Exact LRU is too costly: systems use **R bits**", "Linux: active / inactive lists; "
                                    "Windows: working sets", "OPT is the yardstick for all"])],
           TOP + 3.55, x0=0.5, width=W - 1, size=14)

d.quiz("Test yourself: virtual memory and replacement", [
    (1, "What does the dirty bit record, and how does it save disk I/O?"),
    (2, "Clock: A (R = 0), B (R = 1), C (R = 1); the hand points at B. Which page is the victim?"),
    (3, "String 1 2 3 1 4 5 with 3 frames: count FIFO faults. Why can LRU never show Belady's anomaly?")],
    notes=f"1: a write to the page since it was loaded; clean victims need no write-back. 2: B and C get R = 0, "
          f"the hand reaches A with R = 0: victim A. 3: {sum(simulate([1, 2, 3, 1, 4, 5], 3, 'fifo')[1])} faults; "
          "LRU is a stack algorithm: the set with n frames is a subset of the set with n + 1.")
assert sum(simulate([1, 2, 3, 1, 4, 5], 3, "fifo")[1]) == 5

d.two_col("Summary and exam traps", "Summary",
          ["The **MMU** maps logical to physical addresses at run time",
           "Contiguous allocation: first / next / best / worst fit; **fragmentation**",
           "**Paging**: page table + **TLB**; multilevel, hashed, inverted tables",
           "**Virtual memory**: demand paging, page faults, COW, working set",
           "Replacement: **OPT** ideal, **LRU** close, **FIFO** shows Belady; clock, NRU, aging use R and M bits"],
          "Exam traps",
          ["**base + limit** is the first **illegal** address", "Paging removes **external**, not internal, "
           "fragmentation", "Page-table entries = **virtual** pages, not frames",
           "Use **t** in EAT only when the TLB time is given", "A page fault is **normal**; only an illegal address is an "
           "error", "More frames can mean **more** faults under FIFO"],
          notes="Practice: assignments/unit5.pdf has 18 questions with full solutions.")

d.references(["Course teacher's notes: Unit 5 Memory Management, L1, L2, L4, Unit 3, numericals on memory management; "
              "Lab assignment 5", "MIT OpenCourseWare 6.033 Computer System Engineering, Spring 2018, Lecture 3 "
              "(virtual memory, fork demo)", "Linux kernel documentation: memory management (proc, slab, MGLRU)"])

lift()

if __name__ == "__main__":
    print("faults", nf, "belady", bel3, bel4, "teacher", tf, "practice", pq)
    d.save()
