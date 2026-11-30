"""Unit 5: Memory management. Builds decks/unit5.pptx + .pdf. Every number on a slide is computed here."""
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
    last, order, R, ptr = {}, [], [0] * n, 0
    for t, p in enumerate(ref):
        if p in slots:
            faults.append(False)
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
            if algo in ("fifo", "opt"):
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


def pr_slide(title, ref, n, algo, lines, notes, mark_r=False):
    """Frame table plus a few lines below it (rule of the algorithm, fault count)."""
    rows, hl, k = frame_rows(ref, n, algo, mark_r)
    cw = min(0.85, 11.4 / len(ref))
    s = d.table(title, rows, hl=hl, size=16 if len(ref) > 12 else 20, col_w=[1.0] + [cw] * len(ref), mono=True,
                notes=notes)
    y = 1.75 + min(0.55 * len(rows), 5.4) + 0.2
    d.bullet_block(s, [ln.format(k=k, hits=len(ref) - k, n=len(ref)) for ln in lines], 0.9, y, W - 1.8, 6.95 - y,
                   size=22, gap=6)
    return k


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
        dd.box(s, x, yy, w, h, lab, fill=fill, size=size if h > 0.32 else 11)
        pos.append((yy, h)); yy += h
    return pos


def cells(dd, s, x, y, w, h, labels, fills=None, size=16, font=SANS, vertical=True):
    for i, lab in enumerate(labels):
        f = fills[i] if fills else "white"
        if vertical:
            dd.box(s, x, y + i * h, w, h, lab, fill=f, size=size, font=font)
        else:
            dd.box(s, x + i * w, y, w, h, lab, fill=f, size=size, font=font)


# ======================= slides =======================
d.cover(["Logical and physical addresses", "Contiguous allocation and fragmentation", "Paging, TLB, protection",
         "Virtual memory and page faults", "Page replacement algorithms"],
        notes="Unit 5 of PCC-IT503. About 6 lectures. Course outcome CO5: analyze memory management techniques.")

d.bullets("Agenda", ["Basic concepts: logical and physical addresses, MMU, binding",
                     "Contiguous allocation: fixed and variable partitions, first / best / worst fit",
                     "Fragmentation and compaction",
                     "Paging: page table, TLB, effective access time, protection and sharing",
                     "Virtual memory: locality, demand paging, page faults, working set, dirty bit",
                     "Page replacement: Optimal, FIFO, Second Chance, NRU, LRU",
                     "Numericals and practice questions"], numbered=True, size=26)

d.bullets("Learning outcomes", ["**Explain** logical vs physical address and how the MMU maps them",
                                "**Allocate** memory with first, best and worst fit; identify fragmentation",
                                "**Translate** a logical address under paging; compute page-table size",
                                "**Compute** effective access time with a TLB and with page faults",
                                "**Trace** FIFO, Optimal, LRU and Second Chance; count page faults",
                                "**Describe** page-fault handling, working set, dirty bit, thrashing"],
          size=26, notes="These map to CO5 (Analyze, L4). Each outcome has a worked example later in the deck.")

# ---------- Part 1: basics ----------
d.statement("how does a program use memory?", "Every instruction fetch, load and store names an !!address!!.",
            notes="Open with the question. A running program touches memory on every instruction.")

ram, ram_cr = img("RAM Module (SDRAM-DDR4).jpg")
d.split("Main memory: the basics", ["**Main memory (RAM)**: a large array of bytes, each with an **address**",
                                     "CPU can access only **registers** and **main memory** directly",
                                     "A program must be **loaded into memory** to run",
                                     "RAM is **volatile** and limited: the OS must share it among processes"],
        path=ram, caption="A DDR4 RAM module", credit=ram_cr,
        notes="Every program and every file must be brought into main memory before the CPU can use it.")


def hier(dd, s):
    levels = [("Registers", 3.0, "pale"), ("Cache", 4.6, "pale"), ("Main memory (RAM)", 6.2, "accent"),
              ("Secondary storage (disk, SSD)", 7.8, "light")]
    for i, (lab, w, f) in enumerate(levels):
        dd.box(s, (W - w) / 2, 1.9 + i * 1.05, w, 0.85, lab, fill=f, size=22, bold=i == 2)
    dd.arrow(s, 1.6, 5.9, 1.6, 2.0, width=2.5)
    dd.text(s, "faster,\ncostlier\nper byte", 0.3, 3.2, 1.2, 1.2, size=16, align="c")
    dd.arrow(s, 11.7, 2.0, 11.7, 5.9, width=2.5)
    dd.text(s, "larger,\ncheaper,\nslower", 11.85, 3.2, 1.3, 1.2, size=16, align="c")


d.diagram("The memory hierarchy", hier, caption="the OS manages **main memory**; disk holds what does not fit",
          notes="Memory management decides which part of which process sits in RAM at any time.")

d.bullets("What does memory management do?", ["**Track** every memory location: allocated or free",
                                              "**Allocate** memory to a process when it needs it",
                                              "**Deallocate** memory when the process ends or releases it",
                                              "**Protect** each process from the others and the OS from all",
                                              "**Swap** processes between memory and disk when memory is short"],
          takeaway="goal: keep many processes in memory, !!safely!! and !!efficiently!!",
          notes="Definition for exams: memory management is the OS function that controls and coordinates main memory.")

d.two_col("Dynamic loading and dynamic linking", "Dynamic loading",
          ["A routine is **loaded only when it is called**", "Unused routines (e.g. error handlers) never load",
           "Better memory use; done by the program"],
          "Dynamic linking", ["**Linking is postponed** until run time", "A small **stub** locates the library routine",
                              "One copy of a **shared library** (DLL, .so) serves all"],
          notes="Both appear in the teacher's notes under basics. Static linking copies the library into every binary.")

d.two_col("Logical vs physical address", "Logical address",
          ["Generated by the **CPU**", "Also called **virtual address**", "User program sees only this",
           "Set of all = **logical address space**"],
          "Physical address", ["Seen by the **memory unit**", "Loaded into the memory-address register",
                               "User cannot see it directly", "Set of all = **physical address space**"],
          takeaway="the **MMU** maps logical to physical at run time",
          notes="Compile-time and load-time binding give identical logical and physical addresses; execution-time binding gives different ones.")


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


d.diagram("Address binding: when are addresses fixed?", binding,
          caption="most modern systems bind at !!execution time!!",
          notes="Binding maps symbolic names to addresses. Execution-time binding is the one that needs hardware support.")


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


d.diagram("The MMU: relocation register", mmu,
          caption="physical = relocation register + logical: 14000 + 346 = !!14346!!",
          notes="The Memory Management Unit is hardware inside the CPU. The user program never sees the real address.")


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


d.diagram("Protection with base and limit registers", baselimit,
          caption="every user-mode address is checked **in hardware**",
          notes="Base = smallest legal physical address, limit = size of the range. Only the kernel can load these registers.")

B, L = 300040, 120900
d.bullets("Worked example: base and limit", [f"Base = `{B}`, limit = `{L}`",
                                              f"Legal addresses: `{B}` to `{B + L - 1}`",
                                              f"Address `{B + 100000}`: {B} ≤ it < {B + L}, so !!allowed!!",
                                              f"Address `{B + L}`: not < base + limit, so !!trap!!",
                                              f"Address `{B - 40}`: below base, so !!trap!!"],
          size=26, notes="Classic Silberschatz numbers. Students often forget that base + limit itself is illegal.")


def tree(dd, s):
    dd.box(s, 4.9, 1.75, 3.5, 0.7, "Memory management", fill="black", size=20)
    dd.box(s, 1.6, 2.95, 3.0, 0.65, "Contiguous", fill="pale", size=20)
    dd.box(s, 8.4, 2.95, 3.2, 0.65, "Non-contiguous", fill="paleblue", size=20)
    for x in (3.1, 10.0):
        dd.line(s, 6.65, 2.45, x, 2.95)
    left = [("Fixed partition\n(static)", 0.6), ("Variable partition\n(dynamic)", 3.0)]
    right = [("Paging", 6.0), ("Multilevel\npaging", 7.45), ("Inverted\npaging", 8.9), ("Segmentation", 10.35),
             ("Segmented\npaging", 11.8)]
    for lab, x in left:
        dd.box(s, x, 4.2, 2.2, 0.95, lab, size=16)
        dd.line(s, 3.1, 3.6, x + 1.1, 4.2)
    for lab, x in right:
        dd.box(s, x - 0.05, 4.2, 1.35, 0.95, lab, size=13)
        dd.line(s, 10.0, 3.6, x + 0.62, 4.2)


d.diagram("Memory management techniques", tree, caption="this unit: both branches, then **virtual memory**",
          notes="From the teacher's notes. Contiguous: one block per process. Non-contiguous: a process is split into pieces.")


def swap(dd, s):
    column(dd, s, 1.5, 1.9, 2.6, [("operating\nsystem", 1, "light"), ("user\nspace", 3, "white")], 4, 4.0, size=18)
    dd.box(s, 8.4, 1.9, 3.6, 4.0, "", shape="can", fill="light")
    dd.text(s, "backing store", 8.4, 5.95, 3.6, 0.4, size=18, align="c")
    dd.box(s, 9.2, 2.9, 1.6, 0.7, "P1", fill="pale", size=20)
    dd.box(s, 9.2, 4.5, 1.6, 0.7, "P2", fill="paleblue", size=20)
    dd.text(s, "main memory", 1.5, 5.95, 2.6, 0.4, size=18, align="c")
    dd.arrow(s, 4.1, 3.25, 9.2, 3.25, "1  swap out", size=18)
    dd.arrow(s, 9.2, 4.85, 4.1, 4.85, "2  swap in", size=18)


d.diagram("Swapping", swap, caption="a process moves **temporarily** to disk; more processes than fit in RAM can run",
          notes="Swapping is from the teacher's notes. Swap time is mostly transfer time, proportional to the amount swapped.")

# ---------- Part 2: contiguous ----------
d.bullets("Contiguous memory allocation", ["Each process sits in **one contiguous block** of memory",
                                           ("**Single partition**: OS in low memory, one user process in the rest",
                                            ["Earliest systems; no multiprogramming"]),
                                           ("**Multiple partitions**: several processes at once",
                                            ["**Fixed** (static) partitions", "**Variable** (dynamic) partitions"]),
                                           "A free block of memory is called a !!hole!!"],
          notes="The OS keeps a table of which parts of memory are allocated and which are holes.")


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


d.diagram("Fixed (static) partitioning", fixed,
          caption="partitions are set at **system generation**; one process per partition",
          notes="The number of partitions = degree of multiprogramming. Partitions may be equal or unequal in size.")

d.two_col("Fixed partitions: pros and cons", "Advantages",
          ["Simple to implement and manage", "Little OS overhead",
           "Unequal sizes give **some flexibility**"],
          "Disadvantages", ["**Internal fragmentation**", "Number of partitions limits active processes",
                            "Process larger than the biggest partition cannot run",
                            "Small jobs waste partition space"],
          notes="From the teacher's L2 notes: advantages and disadvantages of unequal-size fixed partitions.")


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


d.diagram("Variable (dynamic) partitioning", variable,
          caption="each process gets **exactly** what it asks for; holes appear as processes leave (sizes in MB)",
          notes="No internal fragmentation, but the free memory breaks into holes scattered across memory.")

d.bullets("Choosing a hole: placement algorithms", [("**First fit**: the **first** hole that is big enough",
                                                      ["Fast: stops searching early"]),
                                                     ("**Best fit**: the **smallest** hole that is big enough",
                                                      ["Searches the whole list; leaves the smallest leftover"]),
                                                     ("**Worst fit**: the **largest** hole",
                                                      ["Leaves the largest leftover hole"]),
                                                     "First and best fit beat worst fit in time and storage use"],
          notes="Exam definitions. Simulations show first fit is generally fastest; best and first are similar in storage use.")


def fit_problem(dd, s):
    dd.text(s, "Partitions (in memory order)", 0.8, 1.8, 6, 0.4, size=20, bold=True)
    for i, p in enumerate(PARTS):
        dd.box(s, 0.8 + i * 1.95, 2.35, 1.8, 0.9, f"M{i + 1}\n{p} KB", fill="light", size=18)
    dd.text(s, "Processes (arrive in this order)", 0.8, 3.75, 6, 0.4, size=20, bold=True)
    for i, p in enumerate(PROCS):
        dd.box(s, 0.8 + i * 2.6, 4.3, 2.3, 0.9, f"P{i + 1} = {p} KB", fill="pale", size=20)


d.diagram("Worked example: first, best and worst fit", fit_problem,
          caption="fixed partitions, one process each: allocate with **first**, **best** and **worst** fit",
          notes="This is the teacher's numerical 9. Let students try it before the next slide.")

rows = [["Process", "Size", "First fit", "Best fit", "Worst fit"]]
for k, p in enumerate(PROCS):
    rows.append([f"P{k + 1}", f"{p} KB"] + [f"M{FIT[r][k] + 1} ({PARTS[FIT[r][k]]})" if FIT[r][k] is not None
                                           else "waits" for r in ("first", "best", "worst")])
hl = {(k + 1, c + 2) for c, r in enumerate(("first", "best", "worst")) for k in range(4) if FIT[r][k] is None}
waste = {r: sum(PARTS[i] - p for i, p in zip(FIT[r], PROCS) if i is not None) for r in FIT}
d.table("Solution: allocation table", rows, hl=hl, size=22, col_w=[1.7, 1.6, 2.6, 2.6, 2.6],
        note=f"best fit places all four; internal fragmentation: first {waste['first']} KB, "
             f"best {waste['best']} KB, worst {waste['worst']} KB",
        notes="Pink cells: process cannot be placed. Internal fragmentation = partition size minus process size, summed.")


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


d.diagram("Internal vs external fragmentation", frag,
          caption="fragmentation: free memory that **cannot be used**",
          notes="Internal: allocated block larger than the request. External: enough total free memory, but not contiguous.")

d.two_col("Fragmentation: the two kinds", "Internal",
          ["Unused space **inside** an allocated block", "Cause: fixed-size blocks or partitions",
           "Seen in **fixed partitions**, **paging** (last page)", "Reduce: **smaller** blocks / pages"],
          "External", ["Free space **between** blocks, in small holes", "Cause: processes load and leave",
                       "Seen in **variable partitions**, segmentation",
                       "Fix: **compaction** or **non-contiguous** allocation"],
          takeaway="paging removes external fragmentation; internal stays (at most one page minus 1 byte per process)",
          notes="Fifty-percent rule: with first fit, about 0.5 N blocks are lost to fragmentation for N allocated blocks.")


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


d.diagram("Compaction", compaction,
          caption="shuffle processes to one end: holes of 8 + 6 + 10 MB become **one 24 MB hole**",
          notes="Compaction needs execution-time (dynamic) relocation. It is expensive: every moved byte is copied.")

d.bullets("Compaction and other remedies", [("Compaction in **3 phases**",
                                             ["Compute the new location of each block",
                                              "Update every pointer by the distance its block moves",
                                              "Move the data"]),
                                            "Possible only with **dynamic relocation**; costly in CPU time",
                                            ("**Garbage collection** (language level)",
                                             ["Reference counting, mark and sweep, generational"]),
                                            "Real cure: **non-contiguous allocation**: paging, segmentation"],
          notes="Teacher's L2 notes list compaction phases and garbage collection as ways to fight external fragmentation.")

# ---------- Part 3: paging ----------
d.statement("what if a process need not be contiguous?", "Cut it into equal pieces and put each piece !!anywhere!!.")

d.bullets("Paging: principle of operation", ["Physical memory is split into fixed-size **frames**",
                                             "Logical memory is split into **pages** of the **same size**",
                                             "Size is a power of 2: typically **4 KB**",
                                             "Any page can go into **any free frame**",
                                             "A **page table** per process maps page number → frame number"],
          takeaway="no external fragmentation; process need not be contiguous",
          notes="Page size = frame size. The OS keeps a frame table recording which frames are free.")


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


d.diagram("Paging model", paging_model, caption="contiguous for the program, **scattered** in physical memory",
          notes="Same picture as Silberschatz figure 8.10. Read it row by row: page 0 is in frame 1, and so on.")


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


d.diagram("Splitting a logical address", addr_split,
          caption="physical address = (frame number × page size) + offset",
          notes="Because the page size is a power of 2, splitting the address is just taking high and low bits.")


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


d.diagram("Paging hardware", lambda dd, s: paging_hw(dd, s),
          caption="the **page-table base register** (PTBR) points to the current process's table",
          notes="Steps: split the address, index the page table with p, get frame f, join f with offset d.")

PS, LA, PT = 1024, 2500, {0: 3, 1: 6, 2: 5, 3: 1}
p_, d_ = divmod(LA, PS)
PA = PT[p_] * PS + d_
d.bullets("Worked example: address translation", [f"Page size = {PS} bytes; page table: " +
                                                   ", ".join(f"{k}→{v}" for k, v in PT.items()),
                                                   f"Logical address = `{LA}`",
                                                   f"p = {LA} div {PS} = **{p_}**,  d = {LA} mod {PS} = **{d_}**",
                                                   f"Page {p_} is in frame **{PT[p_]}**",
                                                   f"Physical = {PT[p_]} × {PS} + {d_} = !!{PA}!!"],
          numbered=True, notes="The same steps work for any page size. Use binary when the page size is a power of 2.")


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


d.diagram("Page allocation: the free-frame list", alloc,
          caption="a process of **n** pages needs **n** free frames; the OS records them in a **frame table**",
          notes="The OS keeps one frame table for the whole machine: for each frame, free or which process and page.")

d.diagram("Paging hardware with a TLB", lambda dd, s: paging_hw(dd, s, tlb=True),
          caption="**TLB**: small, fast associative cache of recent page → frame entries",
          notes="On a hit, no page-table access is needed. On a miss, look up the page table, then load the entry into the TLB.")

d.bullets("Translation look-aside buffer (TLB)", ["Hardware **associative memory**: all entries searched **in parallel**",
                                                  "Small: typically 32 to 1,024 entries",
                                                  "**TLB hit**: frame number found, one memory access",
                                                  "**TLB miss**: walk the page table, then add the entry",
                                                  "On a context switch: **flush** the TLB, or tag entries with an **ASID**",
                                                  "**Hit ratio** h: fraction of lookups found in the TLB"],
          notes="Teacher's L4: TLB is hardware, all locations accessed at once, cleared on context switch.")

d.bullets("Effective access time (EAT) with a TLB", ["t = TLB access time, m = memory access time, h = hit ratio",
                                                     "Hit: `t + m`  (TLB, then data)",
                                                     "Miss: `t + 2m`  (TLB, page table, data)",
                                                     "!!EAT = h(t + m) + (1 − h)(t + 2m)!!",
                                                     "Without a TLB: `EAT = 2m`"],
          size=28, notes="Some books ignore t because it is small. Read the question to see whether TLB time is given.")

m1, t1, h1 = 400, 50, 0.90
eat1 = h1 * (t1 + m1) + (1 - h1) * (t1 + 2 * m1)
d.bullets("Worked example 1: EAT with a TLB", [f"Memory access = {m1} µs, TLB access = {t1} µs, hit ratio = {h1:.0%}",
                                               f"Without TLB: 2 × {m1} = **{2 * m1} µs**",
                                               f"Hit: {t1} + {m1} = {t1 + m1};  miss: {t1} + 2 × {m1} = {t1 + 2 * m1}",
                                               f"EAT = {h1} × {t1 + m1} + {1 - h1:.1f} × {t1 + 2 * m1} = "
                                               f"{h1 * (t1 + m1):.0f} + {(1 - h1) * (t1 + 2 * m1):.0f}",
                                               f"EAT = !!{eat1:.0f} µs!!  (saves {2 * m1 - eat1:.0f} µs per access)"],
          numbered=True, notes="Teacher's L4 example. Answer 490 µs.")

def valid_bits(dd, s):
    frames, rh = [2, 3, 4, 7, 8, 9], 0.47
    dd.text(s, "process: pages 0 to 5", 0.5, 1.7, 3.2, 0.4, size=16, align="c", bold=True)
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


d.diagram("Protection: the valid-invalid bit", valid_bits,
          caption="**v**: page is in the process's logical address space; **i**: illegal, the hardware traps",
          notes="Silberschatz figure 8.15. Pages 6 and 7 are outside the process, so the bit is i.")

d.bullets("Protection bits in the page table", ["Each entry carries **protection bits**",
                                                ("Read-only / read-write / execute-only", ["Write to a read-only page → **trap**"]),
                                                "**Valid-invalid bit**: is the page part of this process?",
                                                "**Page-table length register (PTLR)**: page number ≥ PTLR → trap",
                                                "Checks are done **in hardware**, in parallel with translation"],
          notes="The kernel/user bit (U/S on x86) also lives in the entry. MIT 6.033 shows P, R/W and U/S bits.")


def shared(dd, s):
    data = {1: 1, 2: 7, 3: 2}
    code = [3, 4, 6]
    dd.text(s, "process", 0.9, 1.38, 1.4, 0.35, size=13, color=GREY, align="c")
    dd.text(s, "page table", 2.6, 1.38, 1.3, 0.35, size=13, color=GREY, align="c")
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


d.diagram("Sharing: shared pages", shared,
          caption="**reentrant** (read-only) code is shared; each process keeps its **own data** page",
          notes="Arrows shown only for P1. P2 and P3 tables point to the same three frames for the code.")

d.two_col("Paging: advantages and disadvantages", "Advantages",
          ["**No external fragmentation**", "Any free frame can be used", "Easy swapping: equal-size units",
           "Easy **sharing** and **protection** per page"],
          "Disadvantages", ["**Internal fragmentation** in the last page", "Page table uses memory (4 MB per process at 32 bits)",
                            "Extra memory access per reference (needs a TLB)", "More complex hardware (MMU, TLB)"],
          notes="Teacher's slide lists advantages; the syllabus also asks for disadvantages of paging.")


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


d.diagram("Inverted page table", inverted,
          caption="one table for the **whole system**: the matching entry's **index i** is the frame number",
          notes="Teacher's L4. Saves memory (table size depends on RAM, not on processes) but searching is slow; hashing helps.")

# ---------- numericals on paging ----------
d.bullets("Numericals: formulas to remember", ["Address of **n** bits → **2^n** locations; memory = 2^n × location size",
                                               "Page size = 2^d bytes → **d offset bits**",
                                               "Frames = memory size / page size;  frame bits = log2(frames)",
                                               "Pages = process size / page size = **page-table entries**",
                                               "Page-table size = entries × entry size",
                                               "Optimal page size = **√(2 × S × e)**  (S = process size, e = entry size)"],
          size=24, notes="From the teacher's numericals document. Frame size always equals page size.")

n1 = 22; s1 = 2 ** n1 * 2
n2 = int(math.log2(16 * 2 ** 30 // 4))
d.two_col("Worked examples: memory and address size", "Q1: 22-bit, 2-byte words",
          [f"Locations = 2^{n1}", f"Size = 2^{n1} × 2 = 2^{int(math.log2(s1))} bytes",
           f"= !!{s1 // 2 ** 20} MB!!"],
          "Q2: 16 GB, 4-byte words", ["2^n × 4 B = 16 GB = 2^34 B", "2^n = 2^34 / 2^2 = 2^32",
                                                 f"n = !!{n2} bits!!"],
          size=24, notes="Teacher's numericals 1 and 2. Byte-addressable means one location = 1 byte.")

pages3 = 2 ** 32 // (4 * 2 ** 10)
pt3 = pages3 * 4
d.bullets("Worked example: page-table size", ["32-bit logical address, 4 KB pages, 4-byte entries, byte-addressable",
                                              f"Process size = 2^32 B = 4 GB",
                                              f"Pages = 4 GB / 4 KB = 2^32 / 2^12 = 2^{int(math.log2(pages3))} = "
                                              f"{pages3:,} entries",
                                              f"Page-table size = 2^20 × 4 B = !!{pt3 // 2 ** 20} MB!!"],
          numbered=True, notes="Teacher's numerical 3 (a GATE question). 4 MB for every process: this is why multilevel tables exist.")

frames4 = 64 * 2 ** 20 // (4 * 2 ** 10)
fbits4 = int(math.log2(frames4))
d.bullets("Worked example: page table for 64 MB RAM",
          ["Given: 64 MB RAM, 32-bit virtual address, 4 KB pages",
           f"Physical address = log2(64 MB) = **26 bits**; offset = **12 bits**",
           f"Frames = 2^26 / 2^12 = 2^{fbits4} → frame number = **{fbits4} bits**",
           f"Entries = 2^32 / 2^12 = 2^20",
           f"Entry ≈ {fbits4} bits, round to 16 bits = 2 bytes",
           f"Page-table size ≈ 2^20 × 2 B = !!{2 ** 20 * 2 // 2 ** 20} MB!!"],
          numbered=True, notes="Teacher's numerical 4 and the L4 example 'space wasted in maintaining the page table'.")

fb5 = 30 - 12
d.bullets("Worked example: bits left for protection", ["Virtual address 32 bits, physical address 30 bits",
                                                       "Page size 4 KB, page-table entry 32 bits",
                                                       f"Frames = 2^30 / 2^12 = 2^{fb5} → {fb5} bits of frame number",
                                                       f"Bits left for protection and other info = 32 − {fb5} = !!{32 - fb5} bits!!"],
          numbered=True, notes="Teacher's numerical 5. The virtual address size does not matter here.")


def opt_size(S, e):
    return math.sqrt(2 * S * e)


def human(b):
    for u, k in (("MB", 20), ("KB", 10)):
        if b >= 2 ** k:
            return f"{b / 2 ** k:g} {u}"
    return f"{b:g} bytes"


cases = [(4 * 2 ** 10, 8, "4 KB"), (16 * 2 ** 20, 2, "16 MB"), (256 * 2 ** 30, 32, "256 GB")]
d.table("Worked example: optimal page size  p = √(2Se)",
        [["Process size S", "Entry size e", "2Se", "Optimal page size"]] +
        [[lab, f"{e} B", f"2^{int(math.log2(2 * S * e))}", human(opt_size(S, e))] for S, e, lab in cases],
        col_w=[3, 2.6, 2.2, 3.4], size=22,
        note="minimises page-table space + internal fragmentation (about half a page per process)",
        notes="Teacher's numericals 6, 7, 8. Overhead = S e / p + p / 2; set the derivative to zero to get p = sqrt(2 S e).")

# ---------- segmentation (teacher covers it) ----------
d.two_col("Segmentation vs paging", "Paging", ["Fixed-size **pages**", "Invisible to the programmer",
                                              "Internal fragmentation", "Address = (p, d)", "Page table: frame number"],
          "Segmentation", ["Variable-size **segments**: main, stack, functions", "Matches the programmer's view",
                           "External fragmentation", "Address = (s, d)",
                           "Segment table: base, limit; trap if d ≥ limit"],
          takeaway="**segmented paging**: each segment is paged; address = (s, p, d)",
          notes="A common 5-mark exam question: differentiate paging and segmentation.")

# ---------- Part 4: virtual memory ----------
d.statement("can a program run with only part of it in memory?", "Yes: keep only what it uses !!now!!. The rest waits on disk.")

d.bullets("Virtual memory: basics", ["Separates **logical** memory from **physical** memory",
                                     "A program can be **larger than RAM**",
                                     "Only the needed pages are in memory; the rest stay on **disk**",
                                     "More processes in memory → better CPU use",
                                     "Less I/O to load or swap a program",
                                     "Implemented by **demand paging** (or demand segmentation)"],
          notes="Definition: virtual memory is a technique that allows execution of processes that are not completely in memory.")

vm, vm_cr = img("Virtual memory.svg")
d.split("Virtual memory: pages in RAM or on disk", ["Each process sees one **contiguous** virtual address space",
                                                    "Each page is in a **RAM frame** or on **disk**",
                                                    "Frames of other processes sit in between",
                                                    "The page table records where each page is"],
        path=vm, credit=vm_cr, ratio=0.55,
        notes="Yellow: one process's virtual pages. Arrows: the page table mapping to RAM frames or to disk.")

d.bullets("Hardware and control structures", [("**Page table** per process, one entry per page",
                                                ["Frame number, **present/valid** bit, protection bits",
                                                 "**Reference (R)** bit and **modify / dirty (M)** bit"]),
                                               "**MMU** and **TLB**: translation on every access",
                                               "**Page-fault trap**: hardware raises it on an invalid entry",
                                               "**Backing store** (swap space) on disk",
                                               "**Instruction restart**: re-run the faulting instruction"],
          notes="Stallings calls these 'hardware and control structures'. Without restartable instructions demand paging fails.")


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


d.diagram("A page-table entry", pte, notes="Same idea as the MIT slide on page-table entries. Exact layout varies by CPU.")

d.bullets("Locality of reference", ["Programs access a **small part** of their address space at a time",
                                    ("**Temporal** locality", ["A location used now is likely used again soon (loops)"]),
                                    ("**Spatial** locality", ["Nearby locations are likely used soon (arrays, code)"]),
                                    "A **locality** = set of pages used together; it moves as the program runs",
                                    "This is why the TLB and demand paging **work**"],
          notes="If programs jumped randomly over memory, virtual memory would thrash all the time.")

d.bullets("Demand paging", ["Load a page **only when it is referenced**",
                            "A **lazy swapper** (pager) never brings in a page it does not need",
                            "Pages not in memory are marked **invalid** in the page table",
                            "**Pure demand paging**: start with zero pages in memory",
                            "Less I/O, less memory, faster start, more users"],
          notes="Teacher: when a process is swapped in, its pages are brought in only when needed.")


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
        dd.text(s, str(f), 8.35, 2.08 + f * 0.34, 0.4, 0.36, size=11, color=GREY)
    dd.box(s, 9.6, 2.2, 3.2, 3.4, "", shape="can", fill="light")
    cells(dd, s, 10.0, 3.0, 0.6, 0.55, list("ABCD"), size=15, vertical=False)
    cells(dd, s, 10.0, 3.8, 0.6, 0.55, list("EFGH"), size=15, vertical=False)
    dd.text(s, "backing store", 9.6, 5.62, 3.2, 0.4, size=15, align="c")


d.diagram("Some pages in memory, the rest on disk", demand,
          caption="**i** now means: not valid **or** valid but on disk. Touching it causes a **page fault**",
          notes="Silberschatz figure 9.5. Pages A, C and F are resident.")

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
    dd.arrow(s, 9.9, 3.45, 9.9, 4.8, "4 bring in", size=16, label_dx=-1.15, label_dy=-0.2)
    dd.arrow(s, 9.3, 5.05, 5.4, 3.85, "5 reset page table", size=16, label_dx=-0.5, label_dy=0.2)
    dd.arrow(s, 4.0, 4.4, 2.3, 4.0, "6 restart", color="accent", size=16, label_dy=0.25)


d.diagram("Handling a page fault", pf_steps, caption="six steps: !!reference, trap, locate, read, update, restart!!",
          notes="Silberschatz figure 9.6. Draw this in the exam.")

d.bullets("Page-fault handling: the steps", ["Process references a page; entry is **invalid** → **trap** to OS",
                                             "OS checks an internal table: illegal → **abort**; legal but not in memory → continue",
                                             "Find a **free frame** (or choose a **victim** page)",
                                             "Schedule a **disk read** of the page into the frame; CPU runs other processes",
                                             "On completion: update the page table, set bit to **valid**",
                                             "**Restart** the instruction that caused the fault"],
          numbered=True, size=24, takeaway="**page fault**: a reference to a page that is !!not in memory!!",
          notes="Write these six steps as a numbered list in the exam. A page fault costs milliseconds; a memory access nanoseconds.")

d.bullets("Effective access time with page faults", ["p = page-fault rate (0 ≤ p ≤ 1), ma = memory access time",
                                                     "!!EAT = (1 − p) × ma + p × page-fault service time!!",
                                                     ("Page-fault service time includes", ["Service the trap",
                                                                                          "**Read the page** (seek + latency + transfer)",
                                                                                          "Restart the process"]),
                                                     "Fault service ≈ 8 ms ≫ ma ≈ 200 ns: keep **p tiny**"],
          notes="If the victim page is dirty, service time includes writing it out too, roughly doubling it.")

ma, pfs = 200, 8_000_000
p1 = 1 / 1000
eat_pf = (1 - p1) * ma + p1 * pfs
pmax = (ma * 1.1 - ma) / (pfs - ma)
d.bullets("Worked example: EAT with page faults", [f"ma = {ma} ns, page-fault service = 8 ms = {pfs:,} ns",
                                                   f"EAT = (1 − p) × {ma} + p × {pfs:,} = {ma} + {pfs - ma:,} × p",
                                                   f"p = 1/1000: EAT = **{eat_pf:,.1f} ns ≈ {eat_pf / 1000:.1f} µs** "
                                                   f"({eat_pf / ma:.0f}× slower)",
                                                   f"For < 10% slowdown: {ma * 1.1:.0f} > {ma} + {pfs - ma:,} p",
                                                   f"p < {pmax:.7f}: at most !!1 fault in {math.ceil(1 / pmax):,} accesses!!"],
          numbered=True, size=24, notes="Silberschatz numbers. The message: page faults must be extremely rare.")

d.bullets("Dirty page and the dirty bit", ["**Dirty bit** (modify bit, M): hardware sets it when the page is **written**",
                                           "**Dirty page**: changed since it was loaded",
                                           "Victim is **clean** → just overwrite the frame (disk copy is current)",
                                           "Victim is **dirty** → **write it back** to disk first",
                                           "Saves one disk write for every clean victim: up to **half** the I/O"],
          notes="Read-only code pages are never dirty. Clean victims are preferred by NRU and enhanced second chance.")

WSREF = [2, 6, 1, 5, 7, 7, 7, 7, 5, 1, 6, 2, 3, 4, 1, 2, 3, 4, 4, 4, 3, 4, 3, 4, 4, 4, 1, 3, 2, 3, 4, 4, 4, 3, 4, 4]
DELTA, T1, T2 = 10, 9, 26
ws1, ws2 = sorted(set(WSREF[T1 - DELTA + 1:T1 + 1])), sorted(set(WSREF[T2 - DELTA + 1:T2 + 1]))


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


d.diagram("Working set: an example", workset,
          caption=f"WSS(t1) = {len(ws1)} pages, WSS(t2) = {len(ws2)} pages: the locality **shrank**",
          notes="Silberschatz figure 9.20 with delta = 10. The window covers the last 10 references.")

d.bullets("Working-set model", ["**Working set** WS(t, Δ): pages referenced in the last **Δ** references",
                                "Δ too small: misses the locality; too large: overlaps several",
                                "WSS_i = size of the working set of process i",
                                "Total demand **D = Σ WSS_i**",
                                "If **D > m** (frames available): **thrashing** → suspend a process",
                                "Keeps multiprogramming high and fault rate low"],
          notes="The OS gives each process enough frames for its working set; that is the working-set strategy.")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

x = [i / 10 for i in range(0, 101)]
y = [min(95, 95 * (1 - math.exp(-v / 2.2))) * (1 if v < 6 else math.exp(-(v - 6) ** 2 / 3.0)) for v in x]
fig, ax = plt.subplots(figsize=(7, 4.2), dpi=150)
ax.plot(x, y, color="#F06E6E", lw=3)
ax.set_xlabel("degree of multiprogramming", fontsize=14); ax.set_ylabel("CPU utilization", fontsize=14)
ax.set_xticks([]); ax.set_yticks([])
ax.annotate("thrashing", xy=(7.6, y[76]), xytext=(8.0, 70), fontsize=15, arrowprops=dict(arrowstyle="->"))
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
fig.tight_layout(); fig.savefig(ASSETS / "unit5_thrashing.png"); plt.close(fig)
d.split("Thrashing", ["**Thrashing**: a process spends more time **paging** than executing",
                      "Cause: too few frames for its working set",
                      "Faults rise → CPU idle → OS adds more processes → worse",
                      ("Cures", ["Working-set model", "Page-fault frequency control", "Reduce multiprogramming"])],
        path=ASSETS / "unit5_thrashing.png", caption="illustrative curve", size=24, ratio=0.5,
        notes="From the teacher's last slide. The curve is qualitative, not measured data.")

# ---------- Part 5: page replacement ----------
d.statement("memory is full. which page must go?", "A page fault with no free frame needs a !!victim!!.")

d.bullets("Basic page replacement", ["Find the wanted page on disk",
                                     ("Find a free frame", ["If none: choose a **victim** with the replacement algorithm",
                                                            "If the victim is **dirty**, write it to disk"]),
                                     "Read the wanted page into the frame; update the page tables",
                                     "Restart the process"],
          numbered=True, takeaway="compare algorithms by the number of **page faults** on one reference string",
          notes="Goal: the lowest page-fault rate. Hit ratio = hits / references; miss ratio = faults / references.")

pr_slide("FIFO: first in, first out", REF, 3, "fifo",
         ["Victim = the page **in memory longest** (head of a FIFO queue). 3 frames",
          "Simple, but an old page may be **heavily used**",
          "!!{k} page faults!!, {hits} hits in {n} references"],
         "Pink frame cell: the page just loaded. Victim is always the oldest resident page.")

pr_slide("Belady's anomaly: FIFO with 3 frames", BEL, 3, "fifo",
         ["Expected: **more frames → fewer faults**. FIFO can break this rule",
          "3 frames: !!{k} page faults!!"],
         "Belady, 1969. Next slide: the same string with 4 frames.")
pr_slide("Belady's anomaly: FIFO with 4 frames", BEL, 4, "fifo",
         ["4 frames: !!{k} page faults!!: one frame **more**, one fault **more**",
          "OPT and LRU never show it: they are **stack algorithms**"],
         "Stack algorithm: the pages in memory with n frames are always a subset of those with n + 1 frames.")

pr_slide("Optimal (OPT, MIN)", REF, 3, "opt",
         ["Victim = the page **not used for the longest time in the future**",
          "Lowest possible fault rate, but needs the future: a **benchmark** only",
          "!!{k} page faults!!: the minimum"],
         "Like SJF in CPU scheduling: optimal but needs the future. At each fault look ahead along the string.")

pr_slide("LRU: least recently used", REF, 3, "lru",
         ["Victim = the page **not used for the longest time in the past**",
          "Recent past predicts near future; no Belady's anomaly",
          "!!{k} page faults!!: between OPT (" + str(nf["opt"]) + ") and FIFO (" + str(nf["fifo"]) + ")"],
         "OPT looks forward in time; LRU looks backward. At each fault look back along the string.")

stk = []
pre = [4, 7, 0, 7, 1, 0, 1, 2, 1, 2]
for p in pre:
    if p in stk:
        stk.remove(p)
    stk.insert(0, p)
after = [7] + [q for q in stk if q != 7]


def lru_impl(dd, s):
    d.bullet_block(s, ["**Counters**: CPU clock copied into the entry on every use; victim = smallest time",
                       "**Stack**: on a reference, move the page to the **top**; victim = **bottom**"],
                   0.6, 1.7, 6.2, 3.0, size=24, gap=10)
    dd.text(s, "stack before\nreferencing 7", 7.0, 1.7, 2.4, 0.8, size=16, align="c")
    dd.text(s, "after", 10.0, 1.7, 2.4, 0.8, size=16, align="c")
    cells(dd, s, 7.7, 2.6, 1.0, 0.6, [str(p) for p in stk], size=20, font=MONO,
          fills=["pale" if p == 7 else "white" for p in stk])
    cells(dd, s, 10.7, 2.6, 1.0, 0.6, [str(p) for p in after], size=20, font=MONO,
          fills=["pale" if p == 7 else "white" for p in after])
    dd.arrow(s, 8.9, 4.1, 10.5, 4.1, width=2)
    dd.text(s, "top", 6.95, 2.7, 0.7, 0.4, size=13, color=GREY)
    dd.text(s, "bottom", 6.75, 2.6 + 0.6 * len(stk) - 0.45, 0.9, 0.4, size=13, color=GREY)
    dd.text(s, f"references so far:\n{' '.join(map(str, pre))}", 0.6, 4.7, 6.2, 0.9, size=20, font=MONO)


d.diagram("Implementing LRU: counters or a stack", lru_impl,
          caption="both need hardware help on **every** reference: costly, so real systems **approximate** LRU",
          notes="Silberschatz figure 9.16. The page at the bottom of the stack is the LRU page.")


def clock(dd, s):
    pages = [("A", 1), ("B", 0), ("C", 1), ("D", 1), ("E", 0), ("F", 1), ("G", 0), ("H", 1)]
    cx, cy, r = 3.3, 3.95, 1.75
    for i, (pg, rb) in enumerate(pages):
        a = math.pi / 2 - i * 2 * math.pi / len(pages)
        x, y = cx + r * math.cos(a) - 0.55, cy - r * math.sin(a) - 0.33
        dd.box(s, x, y, 1.1, 0.66, f"{pg}  R={rb}", fill="pale" if rb == 0 else "white", size=14, shape="round")
    dd.arrow(s, cx, cy, cx, cy - 0.6 * r, color="accent", width=4)
    dd.text(s, "hand", cx + 0.1, cy - 0.5, 0.9, 0.4, size=14, color=ACCENT)
    d.bullet_block(s, ["FIFO plus a **reference bit R**; a use sets **R = 1**",
                       "At a fault, look at the page under the **hand**",
                       "R = 1 → set R = 0, advance: a **second chance**",
                       "R = 0 → **replace** it, advance the hand",
                       "Here: A (R = 1) is cleared; **B is the victim**"], 6.0, 1.8, 6.9, 4.3, size=22, gap=8)


d.diagram("Second Chance (clock)", clock, caption="pages with **R = 0** (pink) are candidates; if all R = 1 it becomes FIFO",
          notes="Called clock because the frames form a circular list with a hand that sweeps around.")

pr_slide("Second Chance trace (3 frames)", REF, 3, "sc",
         ["`*` = reference bit 1. A new page enters with R = 0; a hit sets R = 1",
          "!!{k} page faults!!"],
         "Convention: a newly loaded page has R = 0. With R = 1 on load the counts differ; state your convention.",
         mark_r=True)

d.table("NRU: not recently used", [["Class", "R", "M", "Meaning", "Victim?"],
                                   ["0", "0", "0", "not referenced, not modified", "best"],
                                   ["1", "0", "1", "not referenced, modified", "second"],
                                   ["2", "1", "0", "referenced, not modified", "third"],
                                   ["3", "1", "1", "referenced, modified", "last"]],
        col_w=[1.2, 0.9, 0.9, 5.6, 1.8], size=22, hl={(1, None)},
        note="remove a page at random from the **lowest non-empty class**",
        notes="Tanenbaum's NRU. R and M are set by hardware; R is cleared on every clock interrupt (for example every 20 ms).")

nru = [("A", 1, 1), ("B", 0, 1), ("C", 1, 0), ("D", 0, 1)]
cls = {p: 2 * r + m for p, r, m in nru}
low = min(cls.values())
d.table("NRU: example", [["Page", "R", "M", "Class"]] + [[p, str(r), str(m), str(cls[p])] for p, r, m in nru],
        col_w=[2, 1.5, 1.5, 2], size=24, hl={(i + 1, 3) for i, (p, _, _) in enumerate(nru) if cls[p] == low},
        note=f"no class 0 page; lowest class is {low} → victim chosen at random from "
             f"!!{' or '.join(p for p in cls if cls[p] == low)}!!",
        notes="Class 1 (not referenced but modified) looks impossible, but it appears when the clock interrupt clears R.")

d.table("Comparing the algorithms (3 frames, same string)",
        [["Algorithm", "Victim", "Faults", "Belady?", "Practical?"],
         ["Optimal", "used farthest in future", str(nf["opt"]), "no", "no (benchmark)"],
         ["FIFO", "oldest page", str(nf["fifo"]), "yes", "yes"],
         ["LRU", "least recently used", str(nf["lru"]), "no", "costly hardware"],
         ["Second Chance", "oldest with R = 0", str(nf["sc"]), "possible", "yes"],
         ["NRU", "lowest (R, M) class", "n/a", "possible", "yes"]],
        col_w=[2.6, 3.8, 1.4, 1.6, 2.6], size=20,
        notes="NRU needs the timing of R-bit resets, so it has no fault count for a bare reference string.")

# teacher's numericals 10-12
for algo, title, num in (("fifo", "FIFO", 10), ("lru", "LRU", 11), ("opt", "Optimal", 12)):
    k = tf[algo]
    pr_slide(f"Exam problem: {title}, 3 frames", TREF, 3, algo,
             [f"String `{' '.join(map(str, TREF))}`, frames initially empty",
              f"faults = **{{k}}**,  hits = {{hits}}",
              f"hit ratio = {{hits}}/{{n}} = !!{(10 - k) / 10:.0%}!!,  miss ratio = {k}/10 = !!{k / 10:.0%}!!"],
             f"Teacher's numerical {num}. Hit ratio = hits / references.")

d.bullets("Practice questions (1)", ["Differentiate logical and physical address. How does the MMU map them?",
                                     "Explain internal and external fragmentation. How does compaction help?",
                                     "Partitions 100, 500, 200, 300, 600 KB; processes 212, 417, 112, 426 KB: apply first, best, worst fit",
                                     "Explain paging hardware with a TLB. Hit ratio 80%, memory 100 ns, TLB 20 ns: find EAT",
                                     "32-bit logical address, 8 KB pages, 4-byte entries: find the page-table size",
                                     "Explain shared pages and the valid-invalid bit with diagrams"],
          numbered=True, size=22, notes="Typical 5 and 10 mark questions. Answers: EAT = 0.8 x 120 + 0.2 x 220 = 140 ns; page table = 2^19 x 4 B = 2 MB.")

d.bullets("Practice questions (2)", ["What is a page fault? List the steps the OS takes to handle it",
                                     "Define working set, dirty bit, locality of reference and thrashing",
                                     "String 1 2 3 4 2 1 5 6 2 1 2 3 7 6 3 2 1 2 3 6, 4 frames: count faults for FIFO, LRU, OPT",
                                     "What is Belady's anomaly? Show it with an example",
                                     "Explain Second Chance and NRU page replacement",
                                     "ma = 100 ns, fault service 10 ms, p = 0.0001: find EAT"],
          numbered=True, size=22, notes="Answers for question 3 and 6 are on the next slide's notes.")

PQ = [1, 2, 3, 4, 2, 1, 5, 6, 2, 1, 2, 3, 7, 6, 3, 2, 1, 2, 3, 6]
pq = {a: sum(simulate(PQ, 4, a)[1]) for a in ("fifo", "lru", "opt")}
pq_eat = (1 - 0.0001) * 100 + 0.0001 * 10_000_000
d.summary(["Logical addresses are mapped to physical ones by the **MMU** at run time",
           "Contiguous allocation: first / best / worst fit; suffers **fragmentation**",
           "**Paging**: pages → frames via a page table; the **TLB** makes it fast",
           "**Virtual memory**: demand paging + page faults; locality makes it work",
           "Replacement: **OPT** is ideal, **LRU** approximates it, **FIFO** shows Belady's anomaly",
           "Second Chance and NRU use the **R** and **M** bits"],
          notes=f"Answers to practice (2): Q3 with 4 frames: FIFO {pq['fifo']}, LRU {pq['lru']}, OPT {pq['opt']} faults. "
                f"Q6: EAT = {pq_eat:,.2f} ns.")

d.references(["Course teacher's notes: Unit 5 Memory Management, L1, L2, L4, numericals on memory management",
              "MIT OpenCourseWare 6.033 Computer System Engineering, Spring 2018, Lecture 3 (virtual memory): design reference"])

if __name__ == "__main__":
    print("faults", nf, "belady", bel3, bel4, "teacher", tf, "practice", pq)
    d.save()
