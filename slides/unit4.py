"""Unit 4: Deadlocks. Run: ~/.venvs/os-sem3/bin/python slides/unit4.py"""
import math
from oslides import *

d = Deck(4, "Deadlocks")
CODEBG = RGBColor(0xF6, 0xF6, 0xF6)


# ---------- numbers: every value on a slide comes from here ----------
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def add(a, b): return tuple(x + y for x, y in zip(a, b))
def le(a, b): return all(x <= y for x, y in zip(a, b))
def v(t): return " ".join(map(str, t))


def safety(avail, alloc, need):
    """Banker's safety algorithm, scanning P0..Pn-1 in repeated passes (the order the teacher uses).
    Returns (rows, sequence, safe); one row per check: (Pi, need_i, work_before, ok, work_after)."""
    n, work, fin, rows, seq = len(alloc), tuple(avail), [False] * len(alloc), [], []
    seen = set()  # a check with the same Work cannot change its answer: show it once
    progress = True
    while progress and not all(fin):
        progress = False
        for i in range(n):
            if fin[i]:
                continue
            ok = le(need[i], work)
            new = add(work, alloc[i]) if ok else None
            if (i, work) not in seen:
                rows.append((i, need[i], work, ok, new))
                seen.add((i, work))
            if ok:
                work, fin[i], progress = new, True, True
                seq.append(i)
    return rows, seq, all(fin)


def request(avail, alloc, need, i, req):
    """Resource-request algorithm. Returns (verdict, new_avail, new_alloc, new_need, safety result)."""
    if not le(req, need[i]):
        return "error", None, None, None, None
    if not le(req, avail):
        return "wait", None, None, None, None
    a2 = sub(avail, req)
    al2 = [add(x, req) if k == i else x for k, x in enumerate(alloc)]
    n2 = [sub(x, req) if k == i else x for k, x in enumerate(need)]
    res = safety(a2, al2, n2)
    return ("grant" if res[2] else "unsafe"), a2, al2, n2, res


# Example A: Silberschatz, 5 processes, A=10 B=5 C=7 (also the teacher's slides and Banker.docx)
A_alloc = [(0, 1, 0), (2, 0, 0), (3, 0, 2), (2, 1, 1), (0, 0, 2)]
A_max = [(7, 5, 3), (3, 2, 2), (9, 0, 2), (2, 2, 2), (4, 3, 3)]
A_avail = (3, 3, 2)
A_need = [sub(m, a) for m, a in zip(A_max, A_alloc)]
A_rows, A_seq, A_safe = safety(A_avail, A_alloc, A_need)
assert A_need == [(7, 4, 3), (1, 2, 2), (6, 0, 0), (0, 1, 1), (4, 3, 1)]
assert A_safe and A_seq == [1, 3, 4, 0, 2]          # teacher: P2,P4,P5,P1,P3 in 1-based names
A_r1 = request(A_avail, A_alloc, A_need, 1, (1, 0, 2))
assert A_r1[0] == "grant" and A_r1[1] == (2, 3, 0) and A_r1[4][1] == [1, 3, 4, 0, 2]
A_r4 = request(*A_r1[1:4], 4, (3, 3, 0))
A_r0 = request(*A_r1[1:4], 0, (0, 2, 0))
assert A_r4[0] == "wait" and A_r0[0] == "unsafe"
# teacher's Q3 grants (1,0,2) to the FIRST process (her P1 = our P0) after checking only Request <= Available
assert request(A_avail, A_alloc, A_need, 0, (1, 0, 2))[0] == "unsafe"

# Example B: teacher's exercise 1 (exampleofbankeralgorithm1.pdf), 4 resource types
B_alloc = [(0, 1, 1, 0), (1, 2, 3, 1), (1, 3, 6, 5), (0, 6, 3, 2), (0, 0, 1, 4)]
B_max = [(0, 2, 1, 0), (1, 6, 5, 2), (2, 3, 6, 6), (0, 6, 5, 2), (0, 6, 5, 6)]
B_avail = (1, 5, 2, 0)
B_need = [sub(m, a) for m, a in zip(B_max, B_alloc)]
B_rows, B_seq, B_safe = safety(B_avail, B_alloc, B_need)
assert B_need == [(0, 1, 0, 0), (0, 4, 2, 1), (1, 0, 0, 1), (0, 0, 2, 0), (0, 6, 4, 2)]
assert B_safe and B_seq == [0, 3, 4, 1, 2]
B_total = add(B_avail, tuple(map(sum, zip(*B_alloc))))
assert B_total == (3, 17, 16, 12)
B_ra = request(B_avail, B_alloc, B_need, 1, (2, 1, 1, 0))
B_rb = request(B_avail, B_alloc, B_need, 1, (0, 2, 1, 0))
assert B_ra[0] == "error" and B_rb[0] == "grant" and B_rb[4][1] == [0, 3, 4, 1, 2]

# Example C: teacher's exercise 3 (unsafe)
C_alloc = [(1, 0, 1), (2, 1, 2), (3, 0, 0), (1, 0, 1)]
C_max = [(2, 1, 1), (5, 4, 4), (3, 1, 1), (1, 1, 1)]
C_avail = (2, 1, 1)
C_need = [sub(m, a) for m, a in zip(C_max, C_alloc)]
C_rows, C_seq, C_safe = safety(C_avail, C_alloc, C_need)
assert C_need == [(1, 1, 0), (3, 3, 2), (0, 1, 1), (0, 1, 0)] and not C_safe and C_seq == [0, 2, 3]
C_total = add(C_avail, tuple(map(sum, zip(*C_alloc))))

# Example D: detection algorithm (Silberschatz), A=7 B=2 C=6
D_alloc = [(0, 1, 0), (2, 0, 0), (3, 0, 3), (2, 1, 1), (0, 0, 2)]
D_req = [(0, 0, 0), (2, 0, 2), (0, 0, 0), (1, 0, 0), (0, 0, 2)]
D_avail = (0, 0, 0)
D_rows, D_seq, D_ok = safety(D_avail, D_alloc, D_req)   # detection = safety with Request in place of Need
assert D_ok and D_seq == [0, 2, 3, 4, 1]
D2_req = [r if k != 2 else (0, 0, 1) for k, r in enumerate(D_req)]
D2_rows, D2_seq, D2_ok = safety(D_avail, D_alloc, D2_req)
assert not D2_ok and D2_seq == [0]

# Example E: single resource type, 12 tape drives (safe state)
E_max, E_alloc, E_free = [10, 4, 9], [5, 2, 2], 3
assert sum(E_alloc) + E_free == 12
E_rows, E_seq, E_safe = safety((E_free,), [(a,) for a in E_alloc], [(m - a,) for m, a in zip(E_max, E_alloc)])
assert E_safe and E_seq == [1, 0, 2]
E2_rows, E2_seq, E2_safe = safety((E_free - 1,), [(5,), (2,), (3,)], [(5,), (2,), (6,)])
assert not E2_safe and E2_seq == [1]

# Example F: practice exercise (classic exam data), answers go to the speaker notes
F_alloc = [(0, 0, 1, 2), (1, 0, 0, 0), (1, 3, 5, 4), (0, 6, 3, 2), (0, 0, 1, 4)]
F_max = [(0, 0, 1, 2), (1, 7, 5, 0), (2, 3, 5, 6), (0, 6, 5, 2), (0, 6, 5, 6)]
F_avail = (1, 5, 2, 0)
F_need = [sub(m, a) for m, a in zip(F_max, F_alloc)]
F_rows, F_seq, F_safe = safety(F_avail, F_alloc, F_need)
F_r = request(F_avail, F_alloc, F_need, 1, (0, 4, 2, 0))
assert F_safe and F_r[0] == "grant"


def P(i): return f"P{i}"
def seqtxt(seq): return ", ".join(P(i) for i in seq)


def trace_rows(rows, need_word="Need"):
    out = [["Check", "Process", need_word, "Work", f"{need_word} <= Work?", "New Work"]]
    for k, (i, nd, w, ok, new) in enumerate(rows, 1):
        out.append([str(k), P(i), v(nd), v(w), "**yes**" if ok else "no", v(new) if ok else "-"])
    return out


# ---------- local helpers (the kit stays untouched) ----------
def code_box(d, s, code, x, y, w, h, size=22, head=None):
    if head:
        d.text(s, head, x, y, w, 0.45, size=20, bold=True, align="c")
        y, h = y + 0.5, h - 0.5
    lines = code.strip("\n").split("\n")
    longest = max(len(l.replace("!!", "")) for l in lines)
    size = min(size, int((h - 0.3) * 72 / 1.22 / len(lines)), int((w - 0.45) * 72 / 0.62 / longest))
    b = d.box(s, x, y, w, min(h, len(lines) * size * 1.2 / 72 + 0.35), fill=CODEBG, line="light", lw=1)
    tf = b.text_frame
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = Inches(0.2); tf.margin_top = Inches(0.12)
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run(); r.text = ln.replace("!!", "") or " "
        r.font.name, r.font.size, r.font.color.rgb = MONO, Pt(size), BLACK
        if "!!" in ln:
            r.font.color.rgb = ACCENT; r.font.bold = True
    return b


def code2(title, left, right, lhead=None, rhead=None, caption=None, notes=None, size=22):
    def draw(d, s):
        h = 4.35 if caption else 5.0
        code_box(d, s, left, 0.6, 1.65, 5.95, h, size=size, head=lhead)
        code_box(d, s, right, 6.8, 1.65, 5.95, h, size=size, head=rhead)
    return d.diagram(title, draw, caption=caption, notes=notes)


def circle(d, s, cx, cy, r, text="", fill="white", size=18, line="black"):
    return d.box(s, cx - r, cy - r, 2 * r, 2 * r, text, fill=fill, shape="oval", size=size, line=line)


PR = 0.4  # process circle radius


def rag(d, s, procs, ress, edges, label_side=None):
    """Resource-allocation graph. procs {name: (x, y)}; ress {name: (x, y, instances)};
    edges: ("P1", "R1") request, ("R1.0", "P2") assignment from instance 0, ("P1", "R2", "claim") claim edge."""
    geo = {}
    for name, (x, y) in procs.items():
        circle(d, s, x, y, PR, name, fill="paleblue", size=18)
    for name, (x, y, n) in ress.items():
        w, h = 0.25 + 0.38 * n, 0.7
        d.box(s, x - w / 2, y - h / 2, w, h, "", fill="white", lw=2)
        dots = []
        for k in range(n):
            dx = x - w / 2 + 0.31 + 0.38 * k
            d.box(s, dx - 0.07, y - 0.07, 0.14, 0.14, "", fill="black", shape="oval", line="none")
            dots.append((dx, y))
        side = (label_side or {}).get(name, "l")
        if side == "t":
            d.text(s, name, x - 0.4, y - h / 2 - 0.42, 0.8, 0.4, size=18, bold=True, align="c")
        else:
            lx = x - w / 2 - 0.62 if side == "l" else x + w / 2 + 0.05
            d.text(s, name, lx, y - 0.22, 0.6, 0.44, size=18, bold=True, align="r" if side == "l" else "l")
        geo[name] = (x, y, w / 2, h / 2, dots)

    def on_circle(c, toward):
        dx, dy = toward[0] - c[0], toward[1] - c[1]
        L = math.hypot(dx, dy)
        return c[0] + PR * dx / L, c[1] + PR * dy / L

    def on_rect(g, toward):
        x, y, hw, hh, _ = g
        dx, dy = toward[0] - x, toward[1] - y
        t = min(hw / abs(dx) if dx else 1e9, hh / abs(dy) if dy else 1e9)
        return x + t * dx, y + t * dy

    for e in edges:
        a, b = e[0], e[1]
        claim = len(e) > 2
        if a.startswith("P"):            # request or claim edge: process -> resource border
            pc, g = procs[a], geo[b]
            end = on_rect(g, pc)
            st = on_circle(pc, end)
            d.arrow(s, *st, *end, width=2, dash=claim, color="grey" if claim else "black")
        else:                            # assignment edge: instance dot -> process
            rn, k = a.split(".")
            dot = geo[rn][4][int(k)]
            pc = procs[b]
            end = on_circle(pc, dot)
            d.arrow(s, *dot, *end, width=2, color="accent")


# ---------- opening ----------
d.cover(["What a deadlock is, and its four conditions", "Resource-allocation graphs",
         "Prevention and avoidance (Banker's algorithm)", "Detection and recovery"],
        notes="Unit 4 of PCC-IT503. About 5 lecture hours, lessons 16 to 18.")

d.bullets("Agenda", [
    "Definition and **system model**",
    "Bridge from Unit 3: deadlocks with **semaphores**",
    "Four **necessary conditions** (Coffman)",
    "**Resource-allocation graph** (RAG)",
    "Deadlock **prevention**",
    "Deadlock **avoidance**: safe state, RAG algorithm, **Banker's algorithm**",
    "Deadlock **detection** and **recovery**",
], numbered=True, size=26, notes="Road map for the unit.")

d.bullets("Learning outcomes", [
    "**Define** deadlock and **state** the four necessary conditions",
    "**Draw** and **read** a resource-allocation graph",
    "**Explain** how prevention breaks each condition",
    "**Apply** the Banker's safety and resource-request algorithms",
    "**Apply** the detection algorithm and **choose** a recovery method",
], size=26, takeaway="course outcome CO4: !!apply deadlock prevention and avoidance!!",
    notes="Maps to CO4 in the lesson plan. Banker's numericals are almost certain in the exam.")

d.statement("every process waits for another.\nwho moves first?", "Nobody. That is a deadlock.",
            notes="Open with the question; then show the gridlock photo.")

p_gl, cr_gl = credit_and_path(d, "New York City Gridlock.jpg")
d.split("A real deadlock: traffic gridlock", [
    "Each car **holds** its piece of road",
    "Each car **waits** for the road ahead",
    "No car can **back up**",
    "The waiting forms a **circle** round the block",
], path=p_gl, caption="gridlock in New York City", credit=cr_gl, ratio=0.55, size=26,
    notes="The four Coffman conditions are all visible here. Come back to this photo after the conditions slide.")

d.bullets("Deadlock: definition", [
    "A set of processes is **deadlocked** when",
    "**every** process in the set waits for an event",
    "that only **another process in the set** can cause",
    "The event is usually the **release of a resource**",
], size=30, takeaway="no process in the set can !!run, release resources or be woken up!!",
    notes="Exam definition (Silberschatz / Tanenbaum).")

d.bullets("System model", [
    "Resource **types** R1, R2, ..., Rm (CPU cycles, memory, files, printers, locks)",
    "Type Ri has **Wi identical instances**",
    ("Each process uses a resource in three steps:", [
        "**request**: wait if the resource is not free",
        "**use**: operate on the resource",
        "**release**: give it back"]),
    "Request and release are **system calls** or semaphore `wait()` / `signal()`",
], size=26, notes="Teacher's slide 3: request, use, release.")

# ---------- bridge from unit 3 ----------
code2("Bridge from Unit 3: semaphores in the wrong order", """
semaphore S = 1, Q = 1;

/* process P0 */
!!wait(S);
!!wait(Q);
   /* use both */
signal(S);
signal(Q);
""", """


/* process P1 */
!!wait(Q);
!!wait(S);
   /* use both */
signal(Q);
signal(S);
""", caption="P0 holds S and waits for Q; P1 holds Q and waits for S: !!deadlock!!",
      notes="Same example as Unit 3. It deadlocks only with an unlucky interleaving, which makes it hard to test.")


def phil_ring(d, s):
    cx, cy, R = 3.4, 4.0, 1.75
    for i in range(5):
        a = math.radians(90 - 72 * i)
        circle(d, s, cx + R * math.cos(a), cy - R * math.sin(a), 0.45, f"P{i}", fill="paleblue")
    for i in range(5):
        a1, a2 = math.radians(90 - 72 * i), math.radians(90 - 72 * (i + 1))
        x1, y1 = cx + R * math.cos(a1), cy - R * math.sin(a1)
        x2, y2 = cx + R * math.cos(a2), cy - R * math.sin(a2)
        L = math.hypot(x2 - x1, y2 - y1)
        ux, uy = (x2 - x1) / L, (y2 - y1) / L
        d.arrow(s, x1 + 0.5 * ux, y1 + 0.5 * uy, x2 - 0.5 * ux, y2 - 0.5 * uy, width=2.5, color="accent")
    d.text(s, "Pi waits for P(i+1)", cx - 1.5, cy - 0.2, 3.0, 0.4, size=16, align="c", color=ACCENT)
    d.bullet_block(s, ["All five pick up the **left** chopstick", "Each **holds** one, **waits** for the right one",
                       "Chopstick i+1 is held by the neighbour", "The waits form a **cycle**: deadlock",
                       "Fixes in Unit 3 each **break the cycle**"], 6.6, 1.9, 6.2, 4.6, size=24, gap=10)


d.diagram("Bridge from Unit 3: dining philosophers", phil_ring,
          notes="Arrows show 'waits for'. This is a wait-for graph, which we meet again in detection.")

# ---------- conditions ----------
d.bullets("Four necessary conditions (Coffman, 1971)", [
    ("**1. Mutual exclusion**", ["At least one resource is non-shareable: one process at a time"]),
    ("**2. Hold and wait**", ["A process holds at least one resource and waits for more"]),
    ("**3. No preemption**", ["A resource is released only voluntarily by its holder"]),
    ("**4. Circular wait**", ["P0 waits for P1, P1 for P2, ..., Pn for P0"]),
], size=26, takeaway="deadlock is possible only if !!all four hold at the same time!!",
    notes="Coffman, Elphick and Shoshani, 1971. Circular wait implies hold and wait, so the four are not independent.")

d.table("The four conditions in the gridlock photo", [
    ["Condition", "In the traffic gridlock"],
    ["Mutual exclusion", "one car per piece of road"],
    ["Hold and wait", "a car keeps its place while it waits to move"],
    ["No preemption", "a car cannot be lifted out of the way"],
    ["Circular wait", "the queue goes round the block back to itself"],
], col_w=[3.6, 7.6], size=22, align="l",
    note="remove **any one** condition and the gridlock cannot form",
    notes="Return to the photo. Ask: which condition would a traffic rule break?")

d.bullets("Necessary and sufficient?", [
    "The four conditions are **necessary**: no deadlock without all four",
    "They are **not always sufficient**",
    "With **one instance** of each resource type: circular wait **= deadlock**",
    "With **several instances**: a cycle means deadlock is **possible**, not certain",
], size=28, takeaway="the resource-allocation graph makes this !!visible!!",
    notes="Syllabus: 'necessary and sufficient conditions'. Next slides show this with graphs.")

d.table("Deadlock vs starvation", [
    ["", "Deadlock", "Starvation"],
    ["What", "processes wait for **each other** forever", "one process waits **indefinitely**"],
    ["Others", "**no** process in the set runs", "**other** processes keep running"],
    ["Cause", "the four conditions, circular wait", "unfair scheduling or priorities"],
    ["Ends by itself?", "never", "possible, but not guaranteed"],
    ["Cure", "prevent, avoid, or detect and recover", "**aging**: raise priority with waiting time"],
], col_w=[2.6, 4.8, 4.8], size=20, align="l",
    notes="Teacher's slide 21. Deadlock implies starvation of the processes involved; the reverse is false.")

# ---------- RAG ----------
d.statement("how can we see a deadlock?", "Draw who holds what, and who waits for what.",
            notes="Resource-allocation graph (Holt, 1972).")


def rag_legend(d, s):
    circle(d, s, 1.8, 2.5, PR, "Pi", fill="paleblue")
    d.text(s, "process", 2.5, 2.25, 3, 0.5, size=24)
    rag(d, s, {}, {"Rj": (1.8, 4.1, 3)}, [])
    d.text(s, "resource type, **3 instances** (dots)", 2.7, 3.85, 4.2, 0.5, size=24)
    rag(d, s, {"Pi": (7.6, 2.5)}, {"Rj": (10.6, 2.5, 2)}, [("Pi", "Rj")], label_side={"Rj": "r"})
    d.text(s, "**request edge** Pi -> Rj: Pi waits for Rj", 7.2, 3.1, 5.8, 0.5, size=22)
    rag(d, s, {"Pi": (7.6, 4.4)}, {"Rj": (10.6, 4.4, 2)}, [("Rj.0", "Pi")], label_side={"Rj": "r"})
    d.text(s, "**assignment edge** Rj -> Pi: Pi holds one instance", 7.2, 5.0, 5.8, 0.5, size=22)
    d.text(s, "request edge points to the **box**; assignment edge starts at a **dot**", 0.8, 5.9, 11.8, 0.5,
           size=22, align="c", color=GREY)


d.diagram("Resource-allocation graph: notation", rag_legend,
          notes="Vertices: processes (circles) and resource types (rectangles). Edges: request and assignment.")

RAG1_P = {"P1": (1.5, 3.9), "P2": (4.4, 3.9), "P3": (7.3, 3.9)}
RAG1_R = {"R1": (2.95, 2.25, 1), "R3": (5.85, 2.25, 1), "R2": (2.95, 5.55, 2), "R4": (5.85, 5.55, 3)}
RAG1_E = [("P1", "R1"), ("R1.0", "P2"), ("P2", "R3"), ("R3.0", "P3"), ("R2.0", "P1"), ("R2.1", "P2")]


def rag_no_cycle(d, s):
    rag(d, s, RAG1_P, RAG1_R, RAG1_E)
    d.bullet_block(s, ["P1 holds R2, waits for R1", "P2 holds R1, R2, waits for R3", "P3 holds R3",
                       "**No cycle**: P3 finishes, then P2, then P1"], 8.4, 1.9, 4.6, 4.4, size=22, gap=10)


d.diagram("RAG without a cycle: no deadlock", rag_no_cycle,
          notes="Silberschatz's example. Black arrows: requests. Salmon arrows: assignments.")


def rag_deadlock(d, s):
    rag(d, s, RAG1_P, RAG1_R, RAG1_E + [("P3", "R2")])
    d.bullet_block(s, ["Now P3 also requests **R2**", "Cycle: P1 -> R1 -> P2 -> R3 -> P3 -> R2 -> P1",
                       "Cycle: P2 -> R3 -> P3 -> R2 -> P2", "Both R2 instances are held by waiters",
                       "!!Deadlock!!: P1, P2, P3"], 8.4, 1.9, 4.6, 4.4, size=22, gap=10)


d.diagram("RAG with a cycle: deadlock", rag_deadlock,
          notes="Every instance in the cycle is held by a process in the cycle, so nobody can finish.")


def rag_cycle_ok(d, s):
    rag(d, s, {"P1": (1.4, 4.1), "P2": (6.4, 2.1), "P3": (6.4, 4.1), "P4": (6.4, 6.1)},
        {"R1": (3.9, 3.0, 2), "R2": (3.9, 5.2, 2)},
        [("P1", "R1"), ("R1.0", "P2"), ("R1.1", "P3"), ("P3", "R2"), ("R2.0", "P1"), ("R2.1", "P4")],
        label_side={"R1": "t", "R2": "t"})
    d.bullet_block(s, ["Cycle: P1 -> R1 -> P3 -> R2 -> P1", "But **P2** and **P4** are not in the cycle",
                       "P4 finishes and releases R2: P3 gets it", "!!No deadlock!!"], 8.4, 1.9, 4.6, 4.4,
                   size=22, gap=10)


d.diagram("RAG with a cycle but no deadlock", rag_cycle_ok,
          notes="Several instances per type: a cycle is necessary but not sufficient.")

d.diagram("Reading a resource-allocation graph", lambda d, s: d.table_at(s, [
    ["Graph", "Single instance per type", "Several instances per type"],
    ["No cycle", "no deadlock", "no deadlock"],
    ["Cycle", "!!deadlock!!", "deadlock **possible**"],
], 0.9, 2.2, 11.5, 2.7, size=28, col_w=[2.7, 4.4, 4.4]),
    caption="cycle = **necessary** condition; for single instances it is also **sufficient**",
    notes="Teacher's slides 19 and 20 make the same two points.")

# ---------- methods ----------
d.bullets("Methods for handling deadlocks", [
    "**Prevention**: make one of the four conditions impossible",
    "**Avoidance**: check each request; never enter an **unsafe** state",
    "**Detection and recovery**: let it happen, find it, break it",
    "**Ignorance** (ostrich algorithm): assume it never happens",
], size=28, takeaway="Linux and Windows !!ignore!! deadlocks: programmers must avoid them",
    notes="Teacher's slide 5 lists the same four methods.")

# ---------- prevention ----------
d.statement("prevention: make one condition impossible",
            "Break any one of the four, and deadlock cannot occur.",
            notes="Go through the four conditions one by one.")

d.bullets("Break mutual exclusion?", [
    "**Shareable** resources need no lock: read-only files",
    "Some resources are **non-shareable by nature**: printer, mutex lock",
    "**Spooling**: only the printer daemon uses the real printer",
], size=28, takeaway="usually !!not possible!!: we cannot make every resource shareable",
    notes="Silberschatz: in general we cannot prevent deadlocks by denying mutual exclusion.")

d.bullets("Break hold and wait", [
    ("**Protocol 1:** request **all** resources before the process starts", ["e.g. a copy job asks for DVD drive, disk file and printer at once"]),
    ("**Protocol 2:** request resources only when holding **none**", ["release everything before asking again"]),
    ("Drawbacks:", ["**low resource utilization**: held but unused for a long time",
                    "**starvation**: a process that needs many popular resources may wait forever"]),
], size=24, notes="Silberschatz's DVD-disk-printer example.")

d.bullets("Break no preemption", [
    ("If a process holding resources requests one that is **not free**:", [
        "**release** (preempt) all resources it holds",
        "restart it when it can get old **and** new resources"]),
    ("Or: take the resource from **another waiting** process", [
        "only if that process is itself waiting"]),
    "Works for resources whose state can be **saved**: CPU registers, memory",
], size=24, takeaway="not usable for printers, tape drives or mutex locks",
    notes="Silberschatz. Preemption is natural for CPU and memory, not for devices.")

d.bullets("Break circular wait", [
    "Give each resource type a number: **F(Ri)**",
    "Example: F(tape drive) = 1, F(disk drive) = 5, F(printer) = 12",
    "A process requests resources only in **increasing** order of F",
    "To get Rj it must first release every Ri with F(Ri) >= F(Rj)",
], size=26, takeaway="the most !!practical!! prevention method (lock ordering)",
    notes="Silberschatz's F numbering. Linux lockdep checks lock ordering at run time.")

d.bullets("Why ordering prevents circular wait", [
    "Suppose a cycle exists: P0 -> P1 -> ... -> Pn -> P0",
    "Pi waits for Ri, which is held by Pi+1",
    "Pi+1 holds Ri and requests Ri+1, so **F(Ri) < F(Ri+1)**",
    "Around the cycle: F(R0) < F(R1) < ... < F(Rn) < **F(R0)**",
    "A number cannot be less than itself: !!contradiction!!",
], size=26, notes="Proof by contradiction, Silberschatz. A common 5-mark question.")

d.table("Prevention at a glance", [
    ["Condition", "How to break it", "Cost"],
    ["Mutual exclusion", "make resources shareable (spooling)", "rarely possible"],
    ["Hold and wait", "request all at once, or only when holding none", "low utilization, starvation"],
    ["No preemption", "take resources away from waiting processes", "only for savable state"],
    ["Circular wait", "number resources, request in increasing order", "!!practical!!"],
], col_w=[2.8, 5.8, 3.4], size=20, align="l",
    notes="Revision table for the exam.")

# ---------- avoidance ----------
d.statement("can the OS look ahead\nand refuse a dangerous request?",
            "Avoidance: each process declares its maximum need in advance.",
            notes="Prevention restricts how requests are made. Avoidance decides each request at run time.")

d.bullets("Safe state", [
    "A state is **safe** if a **safe sequence** <P1, P2, ..., Pn> exists",
    "Each Pi can get its remaining need from **free resources + those held by all Pj, j < i**",
    "Then every process can finish, one after another",
    "If no such sequence exists, the state is **unsafe**",
], size=26, takeaway="avoidance: grant a request only if the new state is !!still safe!!",
    notes="Silberschatz definition. A state = Available, Allocation and Max of every process.")


def state_sets(d, s):
    d.box(s, 1.2, 1.8, 6.6, 4.3, "", shape="round", fill="paleblue", line="blue", lw=2)
    d.text(s, "safe", 1.5, 2.0, 2.5, 0.6, size=28, bold=True, color=BLUE)
    d.box(s, 3.4, 2.7, 4.1, 3.1, "", shape="oval", fill="pale", line="accent", lw=2)
    d.text(s, "unsafe", 3.9, 3.0, 3.1, 0.5, size=26, bold=True, color=ACCENT, align="c")
    d.box(s, 4.35, 3.75, 2.2, 1.5, "deadlock", shape="oval", fill="accent", size=22, bold=True)
    d.bullet_block(s, ["Safe state: **no deadlock** possible", "Unsafe state: deadlock **possible**, not certain",
                       "Deadlock states are a **subset** of unsafe states", "Avoidance keeps the system in the **safe** region"],
                   8.2, 1.9, 4.8, 4.4, size=22, gap=10)


d.diagram("Safe, unsafe and deadlocked states", state_sets,
          notes="Silberschatz figure. Unsafe does not mean deadlocked: the processes may release resources early.")

E_need = [m - a for m, a in zip(E_max, E_alloc)]
d.table("Safe state example: 12 tape drives", [
    ["Process", "Max", "Allocated", "Need"],
    *[[P(i), str(E_max[i]), str(E_alloc[i]), str(E_need[i])] for i in range(3)],
    ["Free", "", str(E_free), ""],
], col_w=[2.4, 2.4, 2.4, 2.4], size=22,
    note=(f"safe sequence <{seqtxt(E_seq)}>: P1 needs {E_need[1]} <= {E_free}; then "
          f"{E_free + E_alloc[1]} free, P0 needs {E_need[0]}; then {E_free + E_alloc[1] + E_alloc[0]} free, "
          f"P2 needs {E_need[2]}"),
    notes="Silberschatz's 12 tape drives example. Work through it on the board.")

d.bullets("One extra drive makes it unsafe", [
    f"P2 asks for **1 more** drive; suppose we grant it: free = {E_free - 1}",
    f"P1 can still finish (needs {E_need[1]}): free becomes {E_free - 1 + E_alloc[1]}",
    f"P0 needs {E_need[0]}, P2 now needs {E_need[2] - 1}: both > {E_free - 1 + E_alloc[1]}",
    "No safe sequence: the state is **unsafe**",
], size=28, takeaway="avoidance says: P2 must !!wait!!, even though a drive is free",
    notes="The mistake was granting P2's request. This is why avoidance can leave resources idle.")

# RAG algorithm


def rag_claim(d, s):
    procs, ress = {"P1": (1.3, 4.0), "P2": (4.9, 4.0)}, {"R1": (3.1, 2.6, 1), "R2": (3.1, 5.4, 1)}
    d.text(s, "current state: safe", 0.6, 1.6, 5.2, 0.4, size=20, bold=True, align="c")
    rag(d, s, procs, ress, [("R1.0", "P1"), ("P2", "R1"), ("P1", "R2", "claim"), ("P2", "R2", "claim")])
    procs2 = {"P1": (7.9, 4.0), "P2": (11.5, 4.0)}
    ress2 = {"R1": (9.7, 2.6, 1), "R2": (9.7, 5.4, 1)}
    d.text(s, "if R2 is given to P2: !!cycle!!", 7.2, 1.6, 5.2, 0.4, size=20, bold=True, align="c")
    rag(d, s, procs2, ress2, [("R1.0", "P1"), ("P2", "R1"), ("P1", "R2", "claim"), ("R2.0", "P2")])
    d.line(s, 6.6, 1.7, 6.6, 6.0, color="light", width=1.5)


d.diagram("Resource-allocation-graph algorithm", rag_claim,
          caption="dashed **claim edge** Pi - -> Rj: Pi may request Rj later | grant only if no cycle forms",
          notes="Single instance per resource type only. Cycle detection costs O(n^2). P2's request must wait.")

# Banker's
d.bullets("Banker's algorithm (Dijkstra)", [
    "For **several instances** of each resource type",
    "Like a bank: never lend cash so that it cannot meet **all** customers' needs",
    "Each process declares its **maximum** need when it starts",
    "On each request: pretend to grant it, run the **safety algorithm**",
    "Safe: grant. Unsafe: the process **waits**",
], size=26, notes="Teacher's slide 8. Two parts: safety algorithm + resource-request algorithm.")

d.table("Banker's data structures (n processes, m resource types)", [
    ["Name", "Size", "Meaning"],
    ["Available", "m", "Available[j] = k: k free instances of Rj"],
    ["Max", "n x m", "Max[i][j] = k: Pi may request at most k of Rj"],
    ["Allocation", "n x m", "Allocation[i][j] = k: Pi now holds k of Rj"],
    ["Need", "n x m", "Need[i][j] = k: Pi may still need k more of Rj"],
], col_w=[2.4, 1.6, 7.8], size=22, align="l",
    note="!!Need[i][j] = Max[i][j] - Allocation[i][j]!!",
    notes="Learn the four names and the Need formula. Vectors compare element by element: X <= Y if X[j] <= Y[j] for all j.")

d.code("Safety algorithm", """
1. Work = Available;
   Finish[i] = false  for i = 0 .. n-1

2. Find an i such that
      Finish[i] == false  and  !!Need[i] <= Work
   If no such i exists, go to step 4.

3. Work = Work + Allocation[i];
   Finish[i] = true;
   Go to step 2.

4. If Finish[i] == true for all i:
      the system is in a SAFE state.
""", side=["Work = free resources **now**", "Pick any process that can **finish**",
           "It finishes and **returns** what it holds", "Order of finishing = **safe sequence**",
           "Cost: **m x n^2** operations"], size=22,
       notes="Silberschatz. Teacher's slide 10 has the same steps.")

d.code("Resource-request algorithm (for Pi)", """
1. If Request[i] <= Need[i], go to 2.
   Else ERROR: Pi exceeds its maximum claim.

2. If Request[i] <= Available, go to 3.
   Else Pi must WAIT: not enough free.

3. Pretend to allocate:
     Available     = Available - Request[i];
     Allocation[i] = Allocation[i] + Request[i];
     Need[i]       = Need[i] - Request[i];
   !!Run the safety algorithm.
   Safe:   grant the request.
   Unsafe: Pi waits; restore the old state.
""", size=22, notes="Teacher's slide 11. Students often forget step 3's safety check.")

# ---- Example A
d.statement("worked example 1", "5 processes, 3 resource types: A = 10, B = 5, C = 7 instances.",
            notes="Silberschatz's example. The teacher's slides use the same numbers with names P1 to P5.")

d.table("Example 1: snapshot at time T0", [
    ["Process", "Allocation  A B C", "Max  A B C", "Available  A B C"],
    *[[P(i), v(A_alloc[i]), v(A_max[i]), v(A_avail) if i == 0 else ""] for i in range(5)],
], col_w=[2.0, 3.4, 3.0, 3.4], size=22, mono=True,
    note="questions: (a) the **Need** matrix (b) is the state **safe**? (c) can P1's request (1, 0, 2) be granted?",
    notes=f"Total = Allocation column sums + Available = {v(add(A_avail, tuple(map(sum, zip(*A_alloc)))))}.")

d.table("Example 1: Need = Max - Allocation", [
    ["Process", "Max  A B C", "Allocation  A B C", "Need  A B C"],
    *[[P(i), v(A_max[i]), v(A_alloc[i]), v(A_need[i])] for i in range(5)],
], col_w=[2.0, 3.2, 3.4, 3.2], size=22, mono=True, hl={(r, 3) for r in range(1, 6)},
    note="Need is what each process **may still ask for**",
    notes="Subtract element by element. Check one row aloud, e.g. P0: 7 5 3 - 0 1 0 = 7 4 3.")

d.table("Example 1: safety algorithm, step by step", trace_rows(A_rows),
        col_w=[1.2, 1.6, 2.0, 2.2, 2.8, 2.4], size=20, mono=True,
        hl={(k, None) for k, r in enumerate(A_rows, 1) if r[3]},
        note=f"all Finish = true: !!SAFE!!, safe sequence <{seqtxt(A_seq)}>",
        notes=f"Scan P0..P4 again and again. Silberschatz gives <P1, P3, P4, P2, P0>: more than one safe sequence can exist. Final Work = total = {v(A_rows[-1][4])}.")

a_status, a_av, a_al, a_nd, a_res = A_r1
d.table("Example 1: P1 requests (1, 0, 2)", [
    ["Check", "Values", "Result"],
    ["Request <= Need[1] ?", f"1 0 2 <= {v(A_need[1])}", "yes"],
    ["Request <= Available ?", f"1 0 2 <= {v(A_avail)}", "yes"],
    ["new Available", f"{v(A_avail)} - 1 0 2", v(a_av)],
    ["new Allocation[1]", f"{v(A_alloc[1])} + 1 0 2", v(a_al[1])],
    ["new Need[1]", f"{v(A_need[1])} - 1 0 2", v(a_nd[1])],
], col_w=[3.6, 4.4, 2.4], size=22, hl={(3, 2), (4, 2), (5, 2)},
    note="now run the safety algorithm on this **new** state",
    notes="Steps 1 to 3 of the resource-request algorithm.")

d.table("Example 1: safety check after the request", trace_rows(a_res[0]),
        col_w=[1.2, 1.6, 2.0, 2.2, 2.8, 2.4], size=20, mono=True,
        hl={(k, None) for k, r in enumerate(a_res[0], 1) if r[3]},
        note=f"safe sequence <{seqtxt(a_res[1])}>: !!grant!! P1's request",
        notes="Same answer as Silberschatz.")

r4, r0 = A_r4, A_r0
d.bullets("Example 1: two more requests (after P1's)", [
    (f"**P4 requests (3, 3, 0)**", [f"3 3 0 <= Need[4] = {v(a_nd[4])}: yes",
                                    f"3 3 0 <= Available = {v(a_av)}: **no** (A short)",
                                    "P4 must **wait**"]),
    (f"**P0 requests (0, 2, 0)**", [f"0 2 0 <= Need[0] and <= Available: yes",
                                    f"new Available = {v(r0[1])}: no process has Need <= Work",
                                    "state **unsafe**: P0 must !!wait!!"]),
], size=24, takeaway="resources can be free and the request still **refused**",
    notes=f"P0 case: Need after pretend = {', '.join(v(x) for x in r0[3])}; none fits in {v(r0[1])}.")

# ---- Example B (teacher)
d.statement("worked example 2", "Teacher's exercise: 5 processes, 4 resource types A, B, C, D.",
            notes="From exampleofbankeralgorithm1.pdf, exercise 1 and 2.")

d.table("Example 2: snapshot and Need", [
    ["Process", "Allocation  A B C D", "Max  A B C D", "Need  A B C D"],
    *[[P(i), v(B_alloc[i]), v(B_max[i]), v(B_need[i])] for i in range(5)],
], col_w=[1.8, 3.6, 3.2, 3.4], size=22, mono=True, hl={(r, 3) for r in range(1, 6)},
    note=f"Available = **{v(B_avail)}** | total instances = {v(B_total)}",
    notes="Need computed with Python, same as the teacher's sheet.")

d.table("Example 2: safety algorithm", trace_rows(B_rows),
        col_w=[1.2, 1.6, 2.4, 2.6, 2.8, 2.6], size=20, mono=True,
        hl={(k, None) for k, r in enumerate(B_rows, 1) if r[3]},
        note=f"!!SAFE!!: safe sequence <{seqtxt(B_seq)}>",
        notes="Matches the teacher's answer P0, P3, P4, P1, P2.")

b_st, b_av, b_al, b_nd, b_res = B_rb
d.bullets("Example 2: two requests from P1", [
    ("**(a) P1 requests (2, 1, 1, 0)**", [f"Request <= Need[1] = {v(B_need[1])}? **no**: A = 2 > 0",
                                          "Error: P1 exceeds its maximum claim (and only 1 A is free)"]),
    ("**(b) P1 requests (0, 2, 1, 0)**", [f"<= Need[1] = {v(B_need[1])}: yes;  <= Available = {v(B_avail)}: yes",
                                          f"pretend: Available = {v(b_av)}, Need[1] = {v(b_nd[1])}",
                                          f"safety: <{seqtxt(b_res[1])}>: **safe**, so !!grant!!"]),
], size=24, notes="Teacher's exercise 2. Her answer to (a) says 'not enough A'; the earlier check Request <= Need already fails.")

d.table("Example 2(b): safety after granting (0, 2, 1, 0)", trace_rows(b_res[0]),
        col_w=[1.2, 1.6, 2.4, 2.6, 2.8, 2.6], size=20, mono=True,
        hl={(k, None) for k, r in enumerate(b_res[0], 1) if r[3]},
        note=f"safe sequence <{seqtxt(b_res[1])}>",
        notes="Matches the teacher's work vectors 1 4 2 0, 1 10 5 2, 1 10 6 6, 2 14 10 7.")

def ex3_draw(d, s):
    d.table_at(s, [["Proc", "Alloc", "Max", "Need"],
                   *[[P(i), v(C_alloc[i]), v(C_max[i]), v(C_need[i])] for i in range(4)]],
               0.5, 1.8, 5.4, 2.6, size=20, mono=True, hl={(2, 3)}, col_w=[1.2, 1.4, 1.4, 1.4])
    d.text(s, f"Available = **{v(C_avail)}**", 0.5, 4.6, 5.4, 0.5, size=22, align="c")
    t = [r[1:] for r in trace_rows(C_rows)]
    t[0][0], t[0][3] = "Proc", "fits?"
    d.table_at(s, t, 6.3, 1.8, 6.5, 0.55 * len(t), size=18, mono=True,
               hl={(k, None) for k, r in enumerate(C_rows, 1) if r[3]}, col_w=[1.0, 1.3, 1.4, 1.2, 1.6])


d.diagram("Example 3 (teacher): an unsafe state", ex3_draw,
    caption=f"P0, P2, P3 finish; then Work = {v(C_rows[-1][2])} and P1 needs {v(C_need[1])}: !!UNSAFE!!",
    notes=(f"Total B = {C_total[1]}, but P1's Max for B is 4, so P1 can never finish. "
           "Teacher's exercise 3; the data has this flaw, the answer 'unsafe' is still right."))

d.bullets("Limits of the Banker's algorithm", [
    "Each process must state its **maximum need in advance**",
    "The number of processes and resources must be **fixed**",
    "Processes must **return** resources in finite time",
    "Running the safety check on **every** request is costly: m x n^2",
    "Resources may stay idle: **low utilization**",
], size=26, notes="Why real general-purpose OSs rarely use it.")

# ---------- detection ----------
d.statement("what if we let deadlocks happen\nand clean up afterwards?",
            "Detection: look for a deadlock now and then; then recover.",
            notes="Used when deadlocks are rare and prevention or avoidance costs too much.")


def wfg_draw(d, s):
    d.text(s, "resource-allocation graph", 0.4, 1.55, 6.2, 0.4, size=20, bold=True, align="c")
    procs = {"P1": (1.2, 2.85), "P2": (5.6, 2.85), "P3": (3.4, 5.95), "P4": (3.4, 4.25)}
    ress = {"R2": (3.4, 2.85, 1), "R1": (1.2, 4.8, 1), "R3": (5.6, 4.8, 1)}
    rag(d, s, procs, ress, [("R1.0", "P1"), ("P1", "R2"), ("R2.0", "P2"), ("P2", "R3"), ("R3.0", "P3"),
                            ("P3", "R1"), ("P4", "R2")],
        label_side={"R3": "r", "R2": "t", "R1": "l"})
    d.line(s, 6.75, 1.7, 6.75, 6.3, color="light", width=1.5)
    d.text(s, "wait-for graph", 6.9, 1.55, 6.0, 0.4, size=20, bold=True, align="c")
    pos = {"P1": (7.9, 2.5), "P2": (11.6, 2.5), "P3": (9.75, 5.6), "P4": (11.6, 4.4)}
    for n, (x, y) in pos.items():
        circle(d, s, x, y, PR, n, fill="paleblue")
    for a, b in [("P1", "P2"), ("P2", "P3"), ("P3", "P1"), ("P4", "P2")]:
        (x1, y1), (x2, y2) = pos[a], pos[b]
        L = math.hypot(x2 - x1, y2 - y1)
        ux, uy = (x2 - x1) / L, (y2 - y1) / L
        d.arrow(s, x1 + PR * ux, y1 + PR * uy, x2 - PR * ux, y2 - PR * uy, width=2.5,
                color="black" if a == "P4" else "accent")
    d.text(s, "cycle P1 -> P2 -> P3 -> P1: !!deadlock!!", 6.9, 6.3, 6.0, 0.4, size=18, align="c")


d.diagram("Single instance: the wait-for graph", wfg_draw,
          notes="Remove resource nodes and collapse edges: Pi -> Pj if Pi waits for a resource held by Pj. "
                "Deadlock if and only if the wait-for graph has a cycle. Cycle search costs O(n^2).")

d.code("Detection algorithm (several instances)", """
1. Work = Available;
   for each i:
     Finish[i] = (Allocation[i] == 0);

2. Find an i such that
     Finish[i] == false and !!Request[i] <= Work
   If no such i exists, go to step 4.

3. Work = Work + Allocation[i];
   Finish[i] = true;  go to step 2.

4. If Finish[i] == false for some i:
     !!Pi is deadlocked.
""", side=["Like the safety algorithm, but uses the **current Request**, not Need",
           "Optimistic: assume Pi finishes and **releases** everything",
           "Cost: **m x n^2**"], size=22,
       notes="Silberschatz. A process holding nothing cannot be part of a deadlock, hence step 1.")

d.table("Detection example: snapshot (A = 7, B = 2, C = 6)", [
    ["Process", "Allocation  A B C", "Request  A B C", "Available  A B C"],
    *[[P(i), v(D_alloc[i]), v(D_req[i]), v(D_avail) if i == 0 else ""] for i in range(5)],
], col_w=[2.0, 3.4, 3.2, 3.4], size=22, mono=True,
    note="Request = what each process **is waiting for now**",
    notes="Silberschatz's example.")

d.table("Detection example: run the algorithm", trace_rows(D_rows, need_word="Request"),
        col_w=[1.2, 1.6, 2.2, 2.2, 3.2, 2.4], size=20, mono=True,
        hl={(k, None) for k, r in enumerate(D_rows, 1) if r[3]},
        note=f"all Finish = true: !!no deadlock!! (order <{seqtxt(D_seq)}>)",
        notes="Silberschatz gives <P0, P2, P3, P1, P4>; any order that works is fine.")

d.table("Now P2 asks for one more C: Request[2] = 0 0 1", trace_rows(D2_rows, need_word="Request"),
        col_w=[1.2, 1.6, 2.2, 2.2, 3.2, 2.4], size=20, mono=True,
        hl={(k, None) for k, r in enumerate(D2_rows, 1) if r[3]},
        note="only P0 can finish: !!P1, P2, P3, P4 are deadlocked!!",
        notes="After P0 returns its B, Work = 0 1 0; no other request fits.")

d.bullets("When to run detection?", [
    ("Depends on:", ["how **often** deadlocks occur", "how **many** processes they affect"]),
    "On **every** request that cannot be granted: finds the culprit, but costly",
    "**Periodically**, e.g. once an hour",
    "When **CPU utilization** drops (e.g. below 40%)",
], size=26, notes="Silberschatz. Running it rarely finds deadlocks late and cannot tell who caused them.")

# ---------- recovery ----------
d.bullets("Recovery 1: process termination", [
    "**Abort all** deadlocked processes: sure, but expensive",
    "**Abort one at a time** until the cycle is gone: re-run detection each time",
    ("Choose the victim by:", ["priority", "time used and time left", "resources held and still needed",
                               "interactive or batch"]),
], size=26, notes="Aborting a process in the middle of a file update can leave data inconsistent.")

d.bullets("Recovery 2: resource preemption", [
    ("**Select a victim**", ["take resources from the process that costs least"]),
    ("**Rollback**", ["return the victim to a safe state and restart it from there",
                      "simplest: **total rollback** (abort and restart)"]),
    ("**Starvation**", ["the same process may be the victim every time",
                        "fix: count **rollbacks** in the cost factor"]),
], size=26, notes="Silberschatz: three issues of resource preemption.")

d.table("Comparing the methods", [
    ["", "Prevention", "Avoidance", "Detection + recovery"],
    ["Idea", "break one condition", "stay in safe states", "find and break deadlock"],
    ["Advance information", "none", "**max need** of each process", "none"],
    ["Resource utilization", "low", "medium", "high"],
    ["Run-time cost", "low", "safety check per request", "periodic check + recovery"],
    ["Deadlock possible?", "no", "no", "!!yes, then fixed!!"],
], col_w=[3.0, 3.0, 3.4, 3.4], size=20,
    notes="Revision table across the whole unit.")

# ---------- wrap-up ----------
d.bullets("Practice questions (1)", [
    "Define **deadlock**. Explain the **four necessary conditions**. **[5]**",
    "Draw a **RAG** with a cycle but no deadlock. Explain. **[5]**",
    "How can each condition be **prevented**? Which method is practical? **[8]**",
    "Differentiate **safe, unsafe** and **deadlocked** states. **[4]**",
    "Compare **deadlock** and **starvation**. **[4]**",
    "Explain **recovery** by termination and by resource preemption. **[6]**",
], numbered=True, size=24, notes="Typical theory questions. Marks in brackets are a guide.")

d.table("Practice question: Banker's numerical", [
    ["Process", "Allocation  A B C D", "Max  A B C D"],
    *[[P(i), v(F_alloc[i]), v(F_max[i])] for i in range(5)],
], col_w=[2.0, 4.0, 3.6], size=22, mono=True,
    note=f"Available = **{v(F_avail)}**. (a) Need matrix (b) safe? (c) can P1 get **(0, 4, 2, 0)** at once?",
    notes=(f"Answers: Need = {'; '.join(v(x) for x in F_need)}. Safe, sequence <{seqtxt(F_seq)}>. "
           f"(c) grant: new Available {v(F_r[1])}, safe sequence <{seqtxt(F_r[4][1])}>."))

d.summary([
    "Deadlock: each process in a set waits for **another in the set**",
    "Four conditions: **mutual exclusion, hold and wait, no preemption, circular wait**",
    "RAG: cycle **=** deadlock for single instances; only **possible** for several",
    "Prevention breaks a condition; **resource ordering** is practical",
    "Avoidance: **Banker's** safety + request algorithms keep the state safe",
    "Detection: **wait-for graph** or detection algorithm; then **terminate** or **preempt**",
], notes="One line per topic.")

d.references(["Coffman, Elphick, Shoshani: System Deadlocks, ACM Computing Surveys 3(2), 1971",
              "Course teacher's notes: deadlock slides, Banker's algorithm examples, Banker.docx"])
d.save()
