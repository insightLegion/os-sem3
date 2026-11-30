"""Unit 5 assignment: Memory management. Computes every number, writes assignments/unit5.md and renders unit5.pdf.
Run from the repo root: ~/.venvs/os-sem3/bin/python assignments/unit5.py"""
import math, sys
from pathlib import Path

sys.path.insert(0, "assignments")
from doc import render  # noqa: E402

OUT = Path("assignments/unit5.md")
E, M, Hd = '<span class="lvl">Easy</span>', '<span class="lvl m">Medium</span>', '<span class="lvl h">Hard</span>'


# ---------------- simulators (same rules as slides/unit5.py) ----------------
def simulate(ref, n, algo):
    """Returns (states, faults, rbits). FIFO, OPT, LRU, SC (clock: new page R = 0, a hit sets R = 1)."""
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
                        return 10 ** 9 - order.index(k)
                i = max(range(n), key=nxt); order.remove(i)
            else:
                while slots[ptr] is not None and R[ptr]:
                    R[ptr] = 0; ptr = (ptr + 1) % n
                i = ptr; R[i] = 0; ptr = (ptr + 1) % n
            slots[i] = p
            if algo in ("fifo", "opt"):
                order.append(i)
        last[p] = t
        states.append(list(slots)); rstates.append(list(R))
    return states, faults, rstates


def trace(ref, n, algo, mark_r=False):
    """Markdown frame table; a page loaded at this step is in bold, F marks a fault."""
    states, faults, rb = simulate(ref, n, algo)
    lines = ["| Ref | " + " | ".join(map(str, ref)) + " |", "|---" * (len(ref) + 1) + "|"]
    for f in range(n):
        row = []
        for t, st in enumerate(states):
            v = "" if st[f] is None else str(st[f]) + ("*" if mark_r and rb[t][f] else "")
            if faults[t] and st[f] == ref[t] and (t == 0 or states[t - 1][f] != ref[t]):
                v = f"**{v}**"
            row.append(v)
        lines.append(f"| F{f + 1} | " + " | ".join(row) + " |")
    lines.append("| Fault | " + " | ".join("F" if x else "" for x in faults) + " |")
    return "\n".join(lines), sum(faults)


def fits_fixed(parts, procs, rule):
    free, out = list(parts), []
    for p in procs:
        ok = [i for i, s in enumerate(free) if s is not None and s >= p]
        if not ok:
            out.append(None); continue
        i = ok[0] if rule == "first" else (min(ok, key=lambda i: free[i]) if rule == "best" else
                                           max(ok, key=lambda i: free[i]))
        out.append(i); free[i] = None
    return out


def fits_var(holes, procs, rule):
    """Lab 5 model: the hole shrinks by the process size and stays usable. Next fit starts at the last block used."""
    free, out, steps, ptr = list(holes), [], [list(holes)], 0
    for p in procs:
        n = len(free)
        if rule == "next":
            order = [(ptr + k) % n for k in range(n)]
            ok = [i for i in order if free[i] >= p]
            i = ok[0] if ok else None
        else:
            ok = [i for i in range(n) if free[i] >= p]
            i = None if not ok else (ok[0] if rule == "first" else
                                     min(ok, key=lambda i: free[i]) if rule == "best" else max(ok, key=lambda i: free[i]))
        out.append(i)
        if i is not None:
            free[i] -= p; ptr = i
        steps.append(list(free))
    return out, free, steps


def buddy(total, ops):
    blocks, states, frag = [[0, total, None]], [("start", [(0, total, None)])], {}
    for op, name, size in ops:
        if op == "req":
            need = 1 << (size - 1).bit_length()
            b = min([b for b in blocks if b[2] is None and b[1] >= need], key=lambda b: (b[1], b[0]))
            while b[1] > need:
                half = b[1] // 2
                b[1] = half
                blocks.insert(blocks.index(b) + 1, [b[0] + half, half, None])
            b[2] = name; frag[name] = need - size
            lab = f"request {name} = {size} KB"
        else:
            b = next(b for b in blocks if b[2] == name); b[2] = None
            merged = True
            while merged and b[1] < total:
                merged = False
                for x in blocks:
                    if x is not b and x[2] is None and x[1] == b[1] and x[0] == b[0] ^ b[1]:
                        blocks.remove(x); b[0] = min(b[0], x[0]); b[1] *= 2; merged = True
                        break
            lab = f"release {name}"
        states.append((lab, [tuple(x) for x in blocks]))
    return states, frag


def bstr(blocks):
    return ", ".join(f"**{o}** {s}" if o else f"free {s}" for _, s, o in blocks)


# ---------------- numbers ----------------
# B1 (teacher 1, 2)
q1 = 2 ** 22 * 2
q2 = int(math.log2(16 * 2 ** 30 // 4))
assert q1 == 8 * 2 ** 20 and q2 == 32
# B2 (teacher 9)
PARTS, PROCS = [200, 400, 600, 500, 300, 250], [357, 210, 468, 491]
FX = {r: fits_fixed(PARTS, PROCS, r) for r in ("first", "best", "worst")}
assert FX["first"] == [1, 2, 3, None] and FX["best"] == [1, 5, 3, 2] and FX["worst"] == [2, 3, None, None]
wf = {r: sum(PARTS[i] - p for i, p in zip(FX[r], PROCS) if i is not None) for r in FX}
# B3 (Lab 5 program 1 data); first / best / worst checked against the lab's own C program
HOLES, REQ = [100, 500, 200, 300, 600], [212, 417, 112, 426]
VF = {r: fits_var(HOLES, REQ, r) for r in ("first", "next", "best", "worst")}
assert VF["first"][0] == [1, 4, 1, None] and VF["first"][1] == [100, 176, 200, 300, 183]
assert VF["best"][0] == [3, 1, 2, 4] and VF["best"][1] == [100, 83, 88, 88, 174]
assert VF["worst"][0] == [4, 1, 4, None] and VF["worst"][1] == [100, 83, 200, 300, 276]
assert VF["next"][0] == [1, 4, 4, None]
# B4 buddy (Stallings fig. 7.6)
BOPS = [("req", "A", 100), ("req", "B", 240), ("req", "C", 64), ("req", "D", 256), ("rel", "B", 0),
        ("rel", "A", 0), ("req", "E", 75), ("rel", "C", 0), ("rel", "E", 0), ("rel", "D", 0)]
bst, bfr = buddy(1024, BOPS)
assert sum(bfr[k] for k in "ABCD") == 44 and bfr["E"] == 53 and bst[-1][1] == [(0, 1024, None)]
# B5 (teacher 3-8)
pt3 = 2 ** 20 * 4
fbits4 = int(math.log2(64 * 2 ** 20 // 4096))
fb5 = 30 - 12
opt = [(4 * 2 ** 10, 8), (16 * 2 ** 20, 2), (256 * 2 ** 30, 32)]
optp = [math.isqrt(2 * S * e) for S, e in opt]
assert pt3 == 4 * 2 ** 20 and fbits4 == 14 and fb5 == 18 and optp == [256, 8192, 4 * 2 ** 20]
# B6 translation
PT6, PS6 = [3, 9, 6, 1], 2048
tr6 = []
for la in (1500, 4200, 7000, 9000):
    p, d = divmod(la, PS6)
    tr6.append((la, p, d, PT6[p] * PS6 + d if p < len(PT6) else None))
assert [t[3] for t in tr6] == [7644, 12392, 2904, None]
# B7 TLB
eat_t = 0.9 * (50 + 400) + 0.1 * (50 + 800)
m7, t7, h7 = 120, 20, 0.85
eat7 = h7 * (t7 + m7) + (1 - h7) * (t7 + 2 * m7)
h7b = ((t7 + 2 * m7) - 150) / m7
assert round(eat_t) == 490 and round(eat7) == 158 and abs(h7b - 110 / 120) < 1e-12
eat7c = 0.8 * (20 + 100) + 0.2 * (20 + 200)
assert round(eat7c) == 140
# B8 two-level
VA8 = 0x12345678
p1, p2, d8 = VA8 >> 22, (VA8 >> 12) & 0x3FF, VA8 & 0xFFF
assert (p1, p2, d8) == (0x48, 0x345, 0x678)
inner8 = math.ceil(64 / 4) + math.ceil(8 / 4)     # 64 MB code+data+heap, 8 MB stack; one inner table maps 4 MB
lv48 = math.ceil((48 - 12) / 9)
lv40 = math.ceil((40 - 14) / int(math.log2(16384 // 8)))
assert inner8 == 18 and lv48 == 4 and lv40 == 3
# B9 segmentation (Silberschatz figure)
SEG = {0: (1400, 1000), 1: (6300, 400), 2: (4300, 400), 3: (3200, 1100), 4: (4700, 1000)}
SQ = [(2, 53), (3, 852), (0, 1222), (4, 999), (1, 400)]
sa = [(s, o, SEG[s][0] + o if o < SEG[s][1] else None) for s, o in SQ]
assert [a for *_, a in sa] == [4353, 4052, None, 5699, None]
# B10 dirty victims
ma, clean, dirty, frac, target = 150, 10_000_000, 25_000_000, 0.6, 300
serv = (1 - frac) * clean + frac * dirty
pmax = (target - ma) / (serv - ma)
assert serv == 19_000_000 and abs(pmax - 7.895e-6) < 1e-8
pq_e = (1 - 0.0001) * 100 + 0.0001 * 10_000_000
assert round(pq_e, 2) == 1099.99
# B11 teacher 10-12
TREF = [4, 7, 6, 1, 7, 6, 1, 2, 7, 2]
TT = {a: trace(TREF, 3, a) for a in ("fifo", "lru", "opt")}
assert {a: v[1] for a, v in TT.items()} == {"fifo": 6, "lru": 6, "opt": 5}
# B12 4-frame string (also checked with the Lab 5 C program: FIFO 14, LRU 10, OPT 8)
PQ = [1, 2, 3, 4, 2, 1, 5, 6, 2, 1, 2, 3, 7, 6, 3, 2, 1, 2, 3, 6]
PT_ = {a: trace(PQ, 4, a, mark_r=(a == "sc")) for a in ("fifo", "lru", "opt", "sc")}
assert (PT_["fifo"][1], PT_["lru"][1], PT_["opt"][1]) == (14, 10, 8)
BEL = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
b3, b4 = sum(simulate(BEL, 3, "fifo")[1]), sum(simulate(BEL, 4, "fifo")[1])
assert (b3, b4) == (9, 10)
# B13 working set + proportional allocation
WS = [1, 2, 1, 3, 4, 4, 3, 5, 1, 2]
ws5, ws10 = sorted(set(WS[1:5])), sorted(set(WS[6:10]))
assert ws5 == [1, 2, 3, 4] and ws10 == [1, 2, 3, 5]
FR, SZ = 120, [30, 90, 180]
prop = [s * FR // sum(SZ) for s in SZ]
assert prop == [12, 36, 72]


def tbl(header, rows):
    out = ["| " + " | ".join(header) + " |", "|---" * len(header) + "|"]
    out += ["| " + " | ".join(map(str, r)) + " |" for r in rows]
    return "\n".join(out)


def blk(i, sizes):
    return f"B{i + 1}" if i is not None else "waits"


# ---------------- document ----------------
md = f"""# Unit 5 Assignment: Memory Management

PCC-IT503 Operating Systems | B.Tech IT, Semester 3 | 20 questions, easy to hard, with full solutions

How to use this sheet: try each question first, then read the solution under it. Every number here is computed and
checked by `assignments/unit5.py`. Units: KB = 2^10 bytes, MB = 2^20 bytes, GB = 2^30 bytes; memory is byte-addressable
unless the question says otherwise.

## Part A: Concepts

### A1. Logical and physical addresses {E}

Define *logical address* and *physical address*. Which hardware maps one to the other? At which binding time are they different?

<div class="ans" markdown="1">
- A *logical address* (virtual address) is the address the CPU makes when a program runs. The program sees only this address.
- A *physical address* is the address the memory unit sees, the value loaded into the memory-address register.
- The *MMU* (Memory Management Unit) maps them at run time. In the simplest MMU, physical = *relocation register* + logical.
  Example: 14000 + 346 = 14346.
- Compile-time and load-time binding give the same logical and physical addresses. *Execution-time binding* gives different
  addresses, because the process can move while it runs.
</div>

### A2. Fragmentation {E}

What are internal and external fragmentation? Where does each one occur? Can we remove them completely?

<div class="ans" markdown="1">
- *Internal fragmentation*: unused space **inside** an allocated block. The block is bigger than the request.
  It occurs with fixed partitions and in the last page of a process under paging.
- *External fragmentation*: free memory **between** blocks. The total is enough, but no single hole is big enough.
  It occurs with variable partitions and segmentation.
- External fragmentation can be removed completely: use *paging* (any frame fits any page) or *compaction*.
- Internal fragmentation cannot be removed under paging. We can make it smaller with a smaller page size
  (on average half a page is lost per process).
- Exam trap: variable partitions have no internal fragmentation, unless the OS rounds each request up to a block size.
</div>

### A3. Page fault {E}

What is a page fault? List the steps the OS takes to handle it.

<div class="ans" markdown="1">
A *page fault* is a reference to a page that is valid but **not in memory** now. It is a normal event, not an error.

1. The process references the page. The entry has the *valid-invalid bit* = i, so the hardware traps to the OS.
2. The OS checks its table. If the address is illegal, it ends the process. If it is legal, the page is on disk.
3. The OS finds a *free frame*. If there is none, a page-replacement algorithm chooses a *victim* (a *dirty* victim is written out first).
4. The OS starts a disk read of the page into the frame. The CPU runs other processes meanwhile.
5. When the read is complete, the OS updates the page table and sets the bit to v.
6. The instruction that caused the fault is *restarted*.
</div>

### A4. Locality, demand paging and the dirty bit {M}

Explain *locality of reference*. Why does it make demand paging work? What does the *dirty bit* save?

<div class="ans" markdown="1">
- *Temporal locality*: a location used now is likely to be used again soon (a loop). *Spatial locality*: nearby
  locations are likely to be used soon (an array, sequential code).
- A program uses a small set of pages (its *locality*) at a time. *Demand paging* loads a page only when it is used,
  so only the current locality must be in RAM. Page faults are rare, and the program runs nearly at full speed.
- The *dirty bit* (modify bit, M) is set by the hardware when a page is written. When the victim is clean, the copy on
  disk is still correct, so the OS does not write it back. This saves one disk write for each clean victim: up to half the page I/O.
</div>

## Part B: Numericals and tracing

### B1. Memory and address size (teacher's numericals 1, 2) {E}

(a) An address has 22 bits and the memory is 2-byte addressable. Find the memory size.

(b) A memory of 16 GB is 4-byte addressable. How many address bits are needed?

<div class="ans" markdown="1">
(a) Locations = 2^22. Size = 2^22 × 2 B = 2^23 B = **{q1 // 2 ** 20} MB**.

(b) 2^n × 4 B = 16 GB = 2^34 B, so 2^n = 2^34 / 2^2 = 2^32 and **n = {q2} bits**.
</div>

### B2. Fixed partitions: first, best and worst fit (teacher's numerical 9) {E}

Six fixed partitions of 200, 400, 600, 500, 300 and 250 KB (in this order). Processes of 357, 210, 468 and 491 KB arrive
in this order. Each partition holds one process. Allocate them with first fit, best fit and worst fit, and find the
internal fragmentation.

<div class="ans" markdown="1">
{tbl(["Process", "Size (KB)", "First fit", "Best fit", "Worst fit"],
     [[f"P{k + 1}", p] + [f"M{FX[r][k] + 1} ({PARTS[FX[r][k]]})" if FX[r][k] is not None else "waits"
                          for r in ("first", "best", "worst")] for k, p in enumerate(PROCS)])}

- *First fit*: P1 → M2 (400, the first partition ≥ 357); P2 → M3 (600; M1 = 200 is too small); P3 → M4 (500).
  No free partition ≥ 491 is left, so P4 waits.
- *Best fit*: P1 → M2 (400, the smallest ≥ 357); P2 → M6 (250); P3 → M4 (500); P4 → M3 (600). All four are placed.
- *Worst fit*: P1 → M3 (600), P2 → M4 (500). The largest free partition is now M2 (400) < 468, so P3 and P4 wait.
- Internal fragmentation (partition − process, summed): first **{wf['first']} KB**, best **{wf['best']} KB**,
  worst **{wf['worst']} KB**.
</div>

### B3. Variable partitions with shrinking holes (Lab 5, program 1) {M}

Holes of 100, 500, 200, 300 and 600 KB (blocks B1 to B5). Requests of 212, 417, 112 and 426 KB arrive in this order.
After an allocation, the rest of the hole stays free. Use first fit, next fit, best fit and worst fit.

<div class="ans" markdown="1">
{tbl(["Process", "Size", "First fit", "Next fit", "Best fit", "Worst fit"],
     [[f"P{k + 1}", p] + [blk(VF[r][0][k], HOLES) for r in ("first", "next", "best", "worst")]
      for k, p in enumerate(REQ)] + [["Holes left", ""] + [" ".join(map(str, VF[r][1])) for r in ("first", "next", "best", "worst")]])}

Best fit, step by step (the hole chosen at each step is in bold):

{tbl(["Step", "B1", "B2", "B3", "B4", "B5"],
     [["start"] + VF["best"][2][0]] +
     [[f"P{k + 1} = {REQ[k]}"] + [f"**{v}**" if i == VF["best"][0][k] else str(v) for i, v in enumerate(VF["best"][2][k + 1])]
      for k in range(4)])}

- *First fit* scans from B1 each time: 212 → B2 (500 → 288), 417 → B5 (600 → 183), 112 → B2 (288 → 176). No hole ≥ 426 is left.
- *Next fit* starts where the last search stopped: 212 → B2; from B2: 417 → B5; from B5: 112 → B5 (183 → 71);
  from B5 the search wraps round and finds no hole ≥ 426.
- *Best fit* places all four and leaves the smallest pieces. *Worst fit* breaks up the big holes early, so 426 KB waits.
- The lab's C program gives the same first, best and worst fit results.
</div>

### B4. The buddy system {M}

A 1 MB block is managed with the buddy system. The requests are: A = 100 KB, B = 240 KB, C = 64 KB, D = 256 KB, release B,
release A, E = 75 KB, release C, release E, release D. Show memory after each step and the internal fragmentation of A to E.

<div class="ans" markdown="1">
Each request gets the smallest power of 2 that is large enough: 100 → 128, 240 → 256, 64 → 64, 256 → 256, 75 → 128.
A block is split into two *buddies* until it is the right size. On release, a free block joins its buddy (address XOR size) if the buddy is free.

{tbl(["Step", "Memory from address 0 (KB)"], [[lab, bstr(b)] for lab, b in bst])}

Internal fragmentation: A {bfr['A']}, B {bfr['B']}, C {bfr['C']}, D {bfr['D']}, E {bfr['E']} KB.
For A to D together: **{sum(bfr[k] for k in 'ABCD')} KB**. At the end all buddies join again into one 1024 KB block.
</div>

### B5. Page-table size and optimal page size (teacher's numericals 3 to 8) {M}

(a) 32-bit logical addresses, 4 KB pages, 4-byte entries: find the page-table size.

(b) 64 MB physical memory, 32-bit virtual addresses, 4 KB pages: find the approximate page-table size.

(c) 32-bit virtual, 30-bit physical addresses, 4 KB pages, 32-bit entries: how many bits are left for protection and other information?

(d) Find the optimal page size for: 4 KB space with 8-byte entries; 16 MB with 2-byte entries; 256 GB with 32-byte entries.

<div class="ans" markdown="1">
(a) Entries = 2^32 / 2^12 = 2^20. Size = 2^20 × 4 B = **{pt3 // 2 ** 20} MB**.

(b) Physical address = log2(64 MB) = 26 bits. Offset = 12 bits. Frame number = 26 − 12 = **{fbits4} bits** ≈ 2 bytes.
Entries = 2^32 / 2^12 = 2^20. Size ≈ 2^20 × 2 B = **2 MB**.

(c) Frames = 2^30 / 2^12 = 2^18, so the frame number needs {fb5} bits. Bits left = 32 − {fb5} = **{32 - fb5} bits**.

(d) *Optimal page size* p = √(2 × S × e). The overhead is S·e/p (page table) + p/2 (half a page lost):
the derivative is zero at p = √(2Se).

{tbl(["S", "e", "2Se", "p"], [[lab, f"{e} B", f"2^{int(math.log2(2 * S * e))}", f"2^{int(math.log2(p))} B = {lab2}"]
                              for (S, e), p, lab, lab2 in zip(opt, optp, ["4 KB", "16 MB", "256 GB"],
                                                              ["256 B", "8 KB", "4 MB"])])}
</div>

### B6. Address translation {M}

Page size = 2 KB. Page table: page 0 → frame 3, 1 → 9, 2 → 6, 3 → 1. Translate the logical addresses 1500, 4200, 7000 and 9000.

<div class="ans" markdown="1">
p = address div 2048, d = address mod 2048, physical = frame × 2048 + d.

{tbl(["Logical", "p", "d", "Frame", "Physical"],
     [[la, p, d, PT6[p] if a is not None else "-", a if a is not None else "trap (p ≥ 4)"] for la, p, d, a in tr6])}

Address 9000 gives page 4, but the table has only 4 entries (0 to 3). The hardware compares p with the
*page-table length register* and traps: this is an illegal address, not a page fault. (The Lab 5 program prints "Page Fault" here.)
</div>

### B7. TLB and effective access time {M}

(a) Teacher's L4: memory access 400 µs, TLB access 50 µs, hit ratio 90%. Find the EAT with and without the TLB.

(b) Memory 120 ns, TLB 20 ns, hit ratio 85%: find the EAT. Which hit ratio gives an EAT of 150 ns?

(c) Memory 100 ns, TLB 20 ns, hit ratio 80%: find the EAT.

<div class="ans" markdown="1">
*EAT* = h (t + m) + (1 − h)(t + 2m). A hit needs the TLB and one memory access. A miss needs the TLB, the page table and the data.

(a) Without TLB: 2 × 400 = 800 µs. With TLB: 0.9 × 450 + 0.1 × 850 = 405 + 85 = **{eat_t:.0f} µs**.

(b) EAT = 0.85 × 140 + 0.15 × 260 = 119 + 39 = **{eat7:.0f} ns**.
For 150 ns: h × 140 + (1 − h) × 260 = 150 → 260 − 120h = 150 → h = 110/120 = **{h7b:.4f}** (about 91.7%).

(c) EAT = 0.8 × 120 + 0.2 × 220 = 96 + 44 = **{eat7c:.0f} ns**.
</div>

### B8. Two-level paging {Hd}

A system has 32-bit logical addresses, 4 KB pages and 4-byte entries, with a two-level page table.

(a) Split the address into p1, p2 and d.

(b) Find p1, p2 and d for 0x12345678.

(c) A process uses 64 MB at the bottom of its space and 8 MB of stack at the top. How much page-table memory does it need?

(d) How many levels are needed for 48-bit addresses (4 KB pages, 8-byte entries) and for 40-bit addresses (16 KB pages, 8-byte entries)?

<div class="ans" markdown="1">
(a) Offset = log2(4096) = 12 bits. One page holds 4096 / 4 = 1024 entries, so p2 = 10 bits. p1 = 32 − 12 − 10 = 10 bits.

(b) 0x12345678 = 0001 0010 00 | 11 0100 0101 | 0110 0111 1000. p1 = 0x{p1:X} = **{p1}**, p2 = 0x{p2:X} = **{p2}**, d = 0x{d8:X} = **{d8}**.

(c) One inner table (4 KB) maps 1024 × 4 KB = 4 MB. Bottom: 64 / 4 = 16 tables; stack: 8 / 4 = 2 tables.
Total = {inner8} inner + 1 outer = {inner8 + 1} pages = **{(inner8 + 1) * 4} KB**, against 4 MB for one flat table.

(d) Levels = ⌈(address bits − offset bits) / bits per level⌉.
48-bit: offset 12, 4096 / 8 = 512 entries = 9 bits, ⌈36 / 9⌉ = **{lv48} levels** (x86-64).
40-bit: offset 14, 16384 / 8 = 2048 entries = 11 bits, ⌈26 / 11⌉ = **{lv40} levels**.
</div>

### B9. Segmentation {M}

Segment table (base, limit): 0 (1400, 1000), 1 (6300, 400), 2 (4300, 400), 3 (3200, 1100), 4 (4700, 1000).
Find the physical address of (2, 53), (3, 852), (0, 1222), (4, 999) and (1, 400).

<div class="ans" markdown="1">
Rule: if d < limit, physical = base + d; else the hardware traps (addressing error).

{tbl(["(s, d)", "Check", "Physical"], [[f"({s}, {o})", f"{o} < {SEG[s][1]}" if a is not None else f"{o} ≥ {SEG[s][1]}",
                                      a if a is not None else "trap"] for s, o, a in sa])}

Note (1, 400): d = limit is already outside the segment, as base + limit is with base and limit registers.
</div>

### B10. Demand paging with dirty victims {Hd}

Memory access = 150 ns. A page fault takes 10 ms when the victim is clean and 25 ms when it is dirty; 60% of victims are dirty.
(a) What is the highest page-fault rate p that keeps the EAT at or below 300 ns?

(b) With ma = 100 ns, fault time 10 ms and
p = 0.0001, find the EAT.

<div class="ans" markdown="1">
(a) Average fault service = 0.4 × 10 + 0.6 × 25 = **{serv / 1e6:g} ms** = {serv:,.0f} ns.
EAT = (1 − p) × 150 + p × 19,000,000 ≤ 300 → 150 + p × (19,000,000 − 150) ≤ 300 →
p ≤ 150 / 18,999,850 = **{pmax:.2e}**: at most about 1 fault in {1 / pmax:,.0f} accesses.

(b) EAT = 0.9999 × 100 + 0.0001 × 10,000,000 = 99.99 + 1000 = **{pq_e:,.2f} ns**: about 11 times slower than memory.
</div>

### B11. FIFO, LRU and Optimal, 3 frames (teacher's numericals 10 to 12) {M}

Reference string 4 7 6 1 7 6 1 2 7 2, three frames, initially empty. Count the faults and find the hit and miss ratios
for FIFO, LRU and Optimal.

<div class="ans" markdown="1">
Bold = the page loaded at that step; F = page fault.

**FIFO** (victim = oldest page):

{TT['fifo'][0]}

**LRU** (victim = least recently used):

{TT['lru'][0]}

**Optimal** (victim = used farthest in the future):

{TT['opt'][0]}

{tbl(["Algorithm", "Faults", "Hits", "Hit ratio", "Miss ratio"],
     [[a.upper(), v[1], 10 - v[1], f"{(10 - v[1]) / 10:.0%}", f"{v[1] / 10:.0%}"] for a, v in TT.items()])}
</div>

### B12. Four frames, four algorithms, and Belady's anomaly {Hd}

(a) String 1 2 3 4 2 1 5 6 2 1 2 3 7 6 3 2 1 2 3 6, four frames. Count faults for FIFO, LRU, Optimal and Second Chance.

(b) Show Belady's anomaly with FIFO on 1 2 3 4 1 2 5 1 2 3 4 5.

<div class="ans" markdown="1">
**FIFO**: {PT_['fifo'][1]} faults

{PT_['fifo'][0]}

**LRU**: {PT_['lru'][1]} faults

{PT_['lru'][0]}

**Optimal**: {PT_['opt'][1]} faults

{PT_['opt'][0]}

**Second Chance** (* = reference bit 1; a new page enters with R = 0, a hit sets R = 1): {PT_['sc'][1]} faults

{PT_['sc'][0]}

Optimal gives the minimum ({PT_['opt'][1]}); LRU ({PT_['lru'][1]}) is close; FIFO ({PT_['fifo'][1]}) is worst. The Lab 5 C program
prints the same FIFO, LRU and Optimal counts.

(b) FIFO gives **{b3} faults with 3 frames** and **{b4} faults with 4 frames**: one more frame, one more fault. This is
*Belady's anomaly*. OPT and LRU are *stack algorithms* (the pages in memory with n frames are always a subset of those with n + 1),
so they never show it.
</div>

### B13. Working set and frame allocation {M}

(a) String 1 2 1 3 4 4 3 5 1 2 (times 1 to 10), Δ = 4. Find WS(5) and WS(10).

(b) 120 free frames; processes of 30, 90 and 180 pages. Allocate frames equally and proportionally.

<div class="ans" markdown="1">
(a) The *working set* WS(t, Δ) = pages used in the last Δ references up to time t.
WS(5): references 2 to 5 = 2 1 3 4 → **{{{', '.join(map(str, ws5))}}}**.
WS(10): references 7 to 10 = 3 5 1 2 → **{{{', '.join(map(str, ws10))}}}**. Both have size 4.

(b) *Equal*: 120 / 3 = **40 frames each**. *Proportional*: a_i = s_i / S × m with S = 300:
30/300 × 120 = **{prop[0]}**, 90/300 × 120 = **{prop[1]}**, 180/300 × 120 = **{prop[2]}**.
</div>

## Part C: Long and design questions

### C1. Thrashing on a server {Hd}

A server with 16 GB RAM runs 40 worker processes. CPU use drops to 10% and the disk is busy all the time. Explain what
happens and propose two OS-level fixes and one fix outside the OS.

<div class="ans" markdown="1">
- This is *thrashing*: the sum of the working sets (D = Σ WSS_i) is larger than the number of frames. Each process
  faults, waits for the disk, and steals frames from the others, which then fault too. The CPU waits; a naive scheduler
  sees low CPU use and starts **more** processes, which makes it worse.
- OS fix 1: *working-set* or *page-fault-frequency* control. Keep each process's fault rate between a lower and an upper bound;
  when no frames are free, **suspend** (swap out) whole processes to lower the degree of multiprogramming.
- OS fix 2: use *local replacement* (or per-process memory limits such as Linux cgroups), so one process cannot steal
  the frames of all the others.
- Outside the OS: run fewer workers (a smaller pool), add RAM, or reduce each worker's memory footprint.
  Check with `vmstat 1` (columns si / so) and the "major faults" count.
</div>

### C2. Page tables for a 64-bit system {Hd}

Explain why a 64-bit system cannot use a single-level page table. Compare multilevel, hashed and inverted tables and
say which one you would choose for a general-purpose OS.

<div class="ans" markdown="1">
- A flat table for 64-bit addresses with 4 KB pages has 2^52 entries; at 8 B each this is 2^55 B = 32 PB per process. Impossible.
- *Multilevel*: memory grows with the pages in use; a TLB miss costs one access per level (4 on x86-64, 5 with 57-bit
  addresses). Hardware walks the table; huge pages (2 MB, 1 GB) cut the levels.
- *Hashed*: one hash table keyed by page number; good for sparse spaces; a miss walks a chain.
- *Inverted*: one entry per frame for the whole system (4 GB RAM / 4 KB × 8 B = 8 MB in total); small, but lookup needs a
  search or hash, and *shared pages* are hard because each frame holds one (pid, page).
- Choice: *multilevel* with a large TLB and huge pages, as Linux, Windows and macOS use on x86-64 and ARM64.
</div>

### C3. Review the Lab 5 sample code {M}

The Lab 5 sample programs declare `int page_table[n];` and `int pages[n];` and only then check the input. Find the
problem, and say whether the FIFO, LRU and Optimal parts give correct counts.

<div class="ans" markdown="1">
- The arrays are *variable-length arrays* sized by user input. They are declared **before** the program checks n > 0.
  A value of 0 or a negative value gives undefined behaviour. Fix: read n, check `n > 0 && n <= MAX`, then declare the array
  (or use a fixed `MAX` size).
- The translation program prints "Page Fault!" when p ≥ n. That is an illegal address (a trap), not a page fault.
  It also does not check that a frame number is valid.
- The page-replacement program gives correct counts. Compiled and run on the strings of B11 and B12, it prints
  FIFO 6, LRU 6, Optimal 5 and FIFO 14, LRU 10, Optimal 8: the same as the traces above.
</div>
"""

OUT.write_text(md)
n_q = md.count("\n### ")
assert 12 <= n_q <= 20, n_q
print(f"{OUT.name}: {n_q} questions")
render(OUT)
