"""Unit 4: Deadlocks. Build: ~/.venvs/os-sem3/bin/python slides/unit4.py  (at most 50 compact slides)

Every number comes from assignments/unit4.py (the assignment file), which computes it and checks it with asserts;
this file loads that module, so the deck and the assignment can never disagree.

Gap check (old 65-slide deck vs syllabus unit 4, teacher's unit 2_deadlock.pdf + exampleofbankeralgorithm1.pdf +
Banker.docx, Silberschatz ch. 7, Stallings ch. 6, Tanenbaum ch. 6, lab sheet assignment 7):
  missing or thin                                      -> covered by
  - plain-language analogies                           -> explain(): deadlock, conditions, Banker's, recovery
  - IPC topics as deadlock examples (syllabus text)    -> semaphores, philosophers, producer-consumer, messages
  - reusable vs consumable resources (Stallings)       -> table on the IPC slide
  - RAG from a description, single vs multi instance   -> RAG exercise slide; detection comparison; assignment Q13-Q14
  - minimum resources n(k-1)+1                         -> chart slide; assignment Q5-Q6
  - more Banker's numericals, increasing difficulty    -> largest safe request, Example 4 (totals only, 1-unit
                                                          request unsafe); assignment Q7-Q12, Q16
  - livelock vs deadlock vs starvation                 -> comparison table
  - ostrich approach, combined approach (Howard)       -> methods slide; comparison slide
  - real systems: Linux lockdep, 2PL, InnoDB, Postgres -> real-systems slide; lock-ordering code slide
  - exam traps                                         -> traps / limits slide
  - lab assignment 7 (Banker's in C, RAG detection)    -> two "From the lab" slides; full programs in the assignment
Moved to assignments/unit4.{md,pdf}: practice and numerical questions with worked answers (20 questions).
"""
import importlib.util, math, re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from oslides import *

_spec = importlib.util.spec_from_file_location("a4", ROOT.parent / "assignments" / "unit4.py")
A = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(A)
sub, add, v, P, seqtxt = A.sub, A.add, A.v, A.P, A.seqtxt

d = Deck(4, "Deadlocks")


def trace_rows(rows, need_word="Need", names=None):
    nm = names or [P(i) for i in range(50)]
    out = [["#", "Proc", need_word, "Work", "fits?", "New Work"]]
    for k, (i, nd, w, ok, new) in enumerate(rows, 1):
        out.append([str(k), nm[i], v(nd), v(w), "**yes**" if ok else "no", v(new) if ok else "-"])
    return out


TW = [0.45, 0.7, 1.25, 1.3, 0.75, 1.4]   # trace table columns (5.85 in)


def tbl(rows, col_w, size=15, hl=(), mono=False, rh=0.36, align="c"):
    """Draw callback for a panel: a table at its natural size."""
    return lambda d, s: d.table_at(s, rows, 0.5, 1.2, sum(col_w), rh * len(rows), size=size, hl=hl, col_w=col_w,
                                   mono=mono, align=align)


def trace_tbl(rows, word="Need", names=None, size=14):
    return tbl(trace_rows(rows, word, names), TW, size=size, mono=True,
               hl={(k, None) for k, r in enumerate(rows, 1) if r[3]})


# ---------- local drawing helpers (the kit stays untouched) ----------
def code_box(d, s, code, x, y, w, h, size=16, head=None):
    if head:
        d.text(s, head, x, y, w, 0.4, size=16, bold=True, align="c")
        y, h = y + 0.45, h - 0.45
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


def codep(code, w=5.9, h=3.0, size=16):
    """Draw callback: one code box for a panel."""
    return lambda d, s: code_box(d, s, code, 0.5, 1.2, w, h, size=size)


def code2(title, left, right, lhead=None, rhead=None, caption=None, notes=None, size=16):
    def draw(d, s):
        h = 4.95 if caption else 5.6
        code_box(d, s, left, 0.6, TOP, 5.95, h, size=size, head=lhead)
        code_box(d, s, right, 6.8, TOP, 5.95, h, size=size, head=rhead)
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


# ---------- charts ----------
C_ACC, C_BLUE, C_GREY = "#F06E6E", "#3B6EA8", "#888888"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13, "axes.spines.top": False,
                     "axes.spines.right": False})

fig, ax = plt.subplots(figsize=(6.2, 4.4), dpi=150)
ns = list(range(1, 9))
for k, c in [(2, C_BLUE), (3, C_ACC), (4, C_GREY)]:
    ys = [A.min_res([k] * n) for n in ns]
    ax.plot(ns, ys, "-o", color=c, lw=2.2, ms=5, label=f"each needs k = {k}")
    ax.annotate(f"k = {k}", (ns[-1], ys[-1]), xytext=(6, 0), textcoords="offset points", va="center", color=c)
ax.annotate(f"6 processes, k = 3:\n{A.min_res([3] * 6)} units", (6, A.min_res([3] * 6)), xytext=(6.3, 4),
            arrowprops=dict(arrowstyle="->", color="black"), fontsize=12)
ax.set_xlabel("number of processes n"); ax.set_ylabel("units needed: n(k-1)+1")
ax.set_xlim(0.5, 9.2); ax.grid(axis="y", color="#e5e5e5")
fig.tight_layout(); fig.savefig(ASSETS / "unit4_minres.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.0, 3.6), dpi=150)
steps = [("start", A.A_avail)] + [(P(i), new) for i, _, _, ok, new in A.A_rows if ok]
x = range(len(steps))
for j, (nm, c) in enumerate([("A", C_ACC), ("B", C_BLUE), ("C", C_GREY)]):
    ax.bar([t + (j - 1) * 0.26 for t in x], [w[j] for _, w in steps], 0.26, color=c, label=nm)
ax.set_xticks(list(x)); ax.set_xticklabels([f"{n}\nfinishes" if n != "start" else "start" for n, _ in steps])
ax.set_ylabel("Work (free units)"); ax.legend(frameon=False, ncol=3, loc="upper left")
ax.grid(axis="y", color="#e5e5e5"); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig(ASSETS / "unit4_work.png"); plt.close(fig)
assert steps[-1][1] == A.A_total

# ---------- images (Wikimedia Commons) ----------
p_gl, cr_gl = credit_and_path(d, "New York City Gridlock.jpg")
p_br, cr_br = credit_and_path(d, "One Lane Bridge (15803414196).jpg")
p_ph, cr_ph = credit_and_path(d, "An illustration of the dining philosophers problem.png")
p_dc, cr_dc = credit_and_path(d, "Narayan Ramdas Iyer at Diamond Crossing, Nagpur, India.jpg")
p_os, cr_os = credit_and_path(d, "Struthio camelus portrait Whipsnade Zoo.jpg")
p_st, cr_st = credit_and_path(d, "All-way stop intersection in San Francisco.jpg")
p_bk, cr_bk = credit_and_path(d, "State Bank of India Hudkeshwar Nagpur.jpg")
p_tp, cr_tp = credit_and_path(d, "IBM 2401 tape drives at the Computer History Museum.jpg")
p_dj, cr_dj = credit_and_path(d, "Edsger Wybe Dijkstra.jpg")
p_tw, cr_tw = credit_and_path(d, "Tow truck - I-65.jpg")
p_sv, cr_sv = credit_and_path(d, "Datacenter Server Racks (22370909788).jpg")

# ==================== opening ====================
d.cover(["What a deadlock is, and its four conditions", "Resource-allocation graphs",
         "Prevention and avoidance (Banker's algorithm)", "Detection and recovery, real systems, lab"],
        notes="Unit 4 of PCC-IT503. About 5 lecture hours, lessons 16 to 18. Numericals with full solutions: "
              "assignments/unit4.pdf.")

d.two_col("Agenda and learning outcomes", "Agenda", [
    "Definition, **system model**, examples from Unit 3",
    "Four **necessary conditions** (Coffman)",
    "**Resource-allocation graph** (RAG)",
    "**Prevention**: break one condition",
    "**Avoidance**: safe states, **Banker's algorithm**",
    "**Detection** and **recovery**",
    "Real systems and the **lab** (assignment 7)",
], "You will be able to", [
    "**Define** deadlock; **state** the four conditions",
    "**Draw** and **read** a RAG; decide if it is deadlocked",
    "**Explain** how prevention breaks each condition",
    "**Apply** the Banker's safety and request algorithms",
    "**Apply** the detection algorithm; **choose** a recovery",
    "**Write** a Banker's program (lab 7)",
], takeaway="course outcome CO4: !!inspect process synchronization and deadlock!!",
    notes="Maps to CO4 in the syllabus. Banker's numericals are almost certain in the exam.")

d.statement("every process waits for another.\nwho moves first?", "Nobody. That is a deadlock.",
            notes="Open with the question; then the bridge and the gridlock photo.")

d.explain("Deadlock in plain words", (
    "Two cars drive onto a one-lane bridge from both ends. They meet in the middle.\n"
    "Each car needs the part of the bridge that the other car holds. Neither driver will back up.\n"
    "Nobody can move, and nobody outside can help unless one car is towed away."), [
    "!!Deadlock!!: every process in a set waits for an event that only **another process in the set** can cause",
    "!!Resource!!: anything a process must hold to continue (bridge lane, printer, lock, memory)",
    "Each use is **request -> use -> release**",
    "The waiting never ends by itself",
], path=p_br, credit=cr_br, notes="Silberschatz's bridge-crossing example. The towing truck is 'recovery'.")

d.panels("Definition, system model and a real gridlock", [
    dict(head="A real deadlock", path=p_gl, caption="gridlock in New York City", items=[
        "Each car **holds** its piece of road and **waits** for the next",
        "No car can **back up**; the waiting forms a **circle**"], credit=cr_gl),
    dict(head="Definition", items=[
        "A set of processes is **deadlocked** when **every** process in the set waits for an event "
        "that only **another process in the set** can cause",
        "The event is usually the **release of a resource**",
        "No process in the set can **run**, **release** resources or be **woken up**",
        "In plain words: everybody waits, nobody gives"]),
    dict(head="System model", items=[
        "Resource **types** R1 ... Rm: CPU cycles, memory, files, printers, locks",
        "Type Ri has **Wi identical instances**",
        "A process uses a resource in 3 steps: **request** (wait if busy), **use**, **release**",
        "Request and release are **system calls** or semaphore `wait()` / `signal()`"]),
], notes="Teacher's slides 2 and 3. Exam definition (Silberschatz / Tanenbaum).")


# ==================== examples from unit 3 ====================
SEM_CODE = """/* S = Q = 1 */
/* P0 */     /* P1 */
!!wait(S);    wait(Q);
!!wait(Q);    wait(S);
 ...use...    ...use...
signal(S);   signal(Q);
signal(Q);   signal(S);"""


def phil_ring(d, s):
    cx, cy, R = 3.4, 4.0, 1.75
    for i in range(5):
        a = math.radians(90 - 72 * i)
        circle(d, s, cx + R * math.cos(a), cy - R * math.sin(a), 0.45, f"P{i}", fill="paleblue", size=20)
    for i in range(5):
        a1, a2 = math.radians(90 - 72 * i), math.radians(90 - 72 * (i + 1))
        x1, y1 = cx + R * math.cos(a1), cy - R * math.sin(a1)
        x2, y2 = cx + R * math.cos(a2), cy - R * math.sin(a2)
        L = math.hypot(x2 - x1, y2 - y1)
        ux, uy = (x2 - x1) / L, (y2 - y1) / L
        d.arrow(s, x1 + 0.5 * ux, y1 + 0.5 * uy, x2 - 0.5 * ux, y2 - 0.5 * uy, width=2.5, color="accent")
    d.text(s, "Pi waits for P(i+1)", cx - 1.5, cy - 0.2, 3.0, 0.4, size=18, align="c", color=ACCENT)


d.panels("Deadlocks you met in Unit 3", [
    dict(head="Semaphores in the wrong order", draw=codep(SEM_CODE, w=3.85, h=2.9, size=18), items=[
        "P0 holds S, waits for Q; P1 holds Q, waits for S: !!deadlock!!",
        "Only an **unlucky interleaving** shows it, so tests often miss it"]),
    dict(head="Dining philosophers", draw=phil_ring, items=[
        "All five take the **left** chopstick first",
        "Each **holds** one and **waits** for the right one: a **cycle**",
        "Unit 3's fixes each **break the cycle**"]),
    dict(head="The classic picture", path=p_ph, credit=cr_ph, items=[
        "Five philosophers, five chopsticks, two needed to eat"]),
], notes="Arrows in the ring show 'waits for': this is a wait-for graph, which we meet again in detection.")

PC_CODE = """/* producer, WRONG */
!!wait(mutex);
!!wait(empty);
put(item);
signal(mutex);
signal(full);"""
MSG_CODE = """P0: receive(P1, &m);
    send(P1, r);
P1: receive(P0, &m);
    send(P0, r);"""
d.panels("More IPC deadlocks, and two kinds of resources", [
    dict(head="Producer-consumer bug", draw=codep(PC_CODE, w=3.85, h=2.6, size=18), items=[
        "Buffer full: producer holds **mutex**, sleeps on **empty**",
        "Consumer waits for **mutex**: nobody removes an item: !!deadlock!!",
        "Rule: wait on the **counting** semaphore first"]),
    dict(head="Message passing", draw=codep(MSG_CODE, w=3.85, h=2.0, size=18), vh=2.0, items=[
        "Both processes **receive before they send**",
        "Each waits for a message only the other can send",
        "No lock is held, but the four conditions still hold for the **messages**"]),
    dict(head="Reusable vs consumable", draw=tbl([
        ["", "Reusable", "Consumable"],
        ["Examples", "CPU, memory, files, locks", "messages, signals, interrupts"],
        ["After use", "released, used again", "destroyed"],
        ["Deadlock", "hold A, wait B", "wait for a lost message"],
    ], [1.0, 1.4, 1.45], size=14, rh=0.62, align="l"), vh=3.0, items=[
        "Both kinds can deadlock (Stallings)", "Banker's algorithm handles only **reusable** resources"]),
], notes="The syllabus repeats the Unit 3 IPC topics; here they appear only as deadlock examples.")

# ==================== conditions ====================
d.explain("Four conditions in plain words", (
    "Think of the bridge again.\n"
    "Only one car fits on each part of the bridge. Each car keeps its part while it waits for the next part. "
    "Nobody can lift a car away. And the waiting goes round in a circle.\n"
    "Take away any one of these four facts, and the jam cannot form."), [
    "!!Mutual exclusion!!: at least one resource is **non-shareable**",
    "!!Hold and wait!!: a process **holds** one resource and **waits** for more",
    "!!No preemption!!: a resource is released only **voluntarily** by its holder",
    "!!Circular wait!!: P0 waits for P1, P1 for P2, ..., Pn for P0",
    "Coffman, Elphick, Shoshani (1971): deadlock needs **all four at once**",
], notes="Teacher's slide 4. Circular wait implies hold and wait, so the four are not independent.")

d.panels("Seeing the conditions, and are they sufficient?", [
    dict(head="The conditions in the gridlock", draw=tbl([
        ["Condition", "In the traffic gridlock"],
        ["Mutual exclusion", "one car per piece of road"],
        ["Hold and wait", "a car keeps its place while it waits"],
        ["No preemption", "a car cannot be lifted away"],
        ["Circular wait", "the queue goes round the block"],
    ], [1.5, 2.35], size=14, rh=0.5, align="l"), vh=2.6, items=[
        "Remove **any one** condition and the gridlock cannot form"]),
    dict(head="Necessary and sufficient?", items=[
        "The four conditions are **necessary**: no deadlock without all four",
        "With **one instance** per resource type: circular wait **=** deadlock (also **sufficient**)",
        "With **several instances**: a cycle makes deadlock **possible**, not certain",
        "The resource-allocation graph makes this **visible** (next section)"]),
    dict(head="A law that deadlocks", path=p_dc, credit=cr_dc, vh=2.6, caption="diamond crossing, Nagpur", items=[
        "Old Kansas rule: when two trains meet at a crossing, **both** stop and **neither** starts "
        "until the other has gone",
        "Both trains hold the crossing approach and wait: deadlock by design"]),
], notes="Syllabus: 'necessary and sufficient conditions'. The Kansas law is quoted in Silberschatz.")

d.table("Deadlock vs livelock vs starvation", [
    ["", "Deadlock", "Livelock", "Starvation"],
    ["State", "**blocked**, does nothing", "**running**, keeps changing state", "one process waits, others run"],
    ["Progress", "none", "none (busy, but useless)", "the others progress"],
    ["Example", "P0 holds S waits Q; P1 holds Q waits S",
     "two threads `trylock`, back off and retry in step for ever", "low-priority process never gets the CPU"],
    ["Everyday picture", "two cars on a one-lane bridge", "two people in a corridor, both step aside the same way",
     "a polite person never gets through a door"],
    ["Ends by itself?", "never", "possible, by chance", "possible, not guaranteed"],
    ["Cure", "prevent, avoid, or detect and recover", "**random** back-off times", "**aging**: raise priority over time"],
], col_w=[2.0, 3.4, 3.6, 3.4], size=15, align="l",
    note="deadlocked processes also starve; a starving process is **not** always deadlocked",
    notes="Teacher's slide 21 compares deadlock and starvation; livelock is the third case students confuse.")

# ==================== RAG ====================


def rag_legend(d, s):
    circle(d, s, 1.8, 2.3, PR, "Pi", fill="paleblue")
    d.text(s, "process", 2.5, 2.05, 3, 0.5, size=20)
    rag(d, s, {}, {"Rj": (1.8, 3.7, 3)}, [])
    d.text(s, "resource type, **3 instances** (dots)", 2.7, 3.45, 4.2, 0.5, size=20)
    rag(d, s, {"Pi": (7.6, 2.3)}, {"Rj": (10.6, 2.3, 2)}, [("Pi", "Rj")], label_side={"Rj": "r"})
    d.text(s, "**request edge** Pi -> Rj: Pi waits for Rj", 7.0, 2.85, 6.0, 0.5, size=20)
    rag(d, s, {"Pi": (7.6, 4.0)}, {"Rj": (10.6, 4.0, 2)}, [("Rj.0", "Pi")], label_side={"Rj": "r"})
    d.text(s, "**assignment edge** Rj -> Pi: Pi holds one instance", 7.0, 4.55, 6.0, 0.5, size=20)


d.panels("Resource-allocation graph (RAG): notation", [
    dict(draw=rag_legend, vh=3.4, items=[
        "In plain words: a **map of who holds what and who waits for what** (Holt, 1972)",
        "Vertices: **processes** (circles) and **resource types** (boxes, one dot per instance)",
        "A **request edge** points to the **box**; an **assignment edge** starts at a **dot**",
        "Single-instance type: e.g. one CPU, one printer; multi-instance: e.g. registers, tape drives (teacher's slide 17)"]),
], notes="Teacher's slides 17 and 18.")

RAG1_P = {"P1": (1.5, 3.9), "P2": (4.4, 3.9), "P3": (7.3, 3.9)}
RAG1_R = {"R1": (2.95, 2.25, 1), "R3": (5.85, 2.25, 1), "R2": (2.95, 5.55, 2), "R4": (5.85, 5.55, 3)}
RAG1_E = [("P1", "R1"), ("R1.0", "P2"), ("P2", "R3"), ("R3.0", "P3"), ("R2.0", "P1"), ("R2.1", "P2")]

d.panels("Reading a RAG: no cycle, and a cycle", [
    dict(head="No cycle: no deadlock", draw=lambda d, s: rag(d, s, RAG1_P, RAG1_R, RAG1_E), vh=3.2, items=[
        "P1 holds R2, waits for R1; P2 holds R1 and R2, waits for R3; P3 holds R3",
        "**No cycle**: P3 finishes, then P2, then P1"]),
    dict(head="P3 also requests R2: deadlock", draw=lambda d, s: rag(d, s, RAG1_P, RAG1_R, RAG1_E + [("P3", "R2")]),
         vh=3.2, items=[
        "Cycles P1 -> R1 -> P2 -> R3 -> P3 -> R2 -> P1 and P2 -> R3 -> P3 -> R2 -> P2",
        "Both R2 instances are held by waiting processes: !!deadlock!! of P1, P2, P3"]),
], notes="Silberschatz's example. Black arrows: requests. Salmon arrows: assignments.")


def rag_cycle_ok(d, s):
    rag(d, s, {"P1": (1.4, 4.1), "P2": (6.4, 2.1), "P3": (6.4, 4.1), "P4": (6.4, 6.1)},
        {"R1": (3.9, 3.0, 2), "R2": (3.9, 5.2, 2)},
        [("P1", "R1"), ("R1.0", "P2"), ("R1.1", "P3"), ("P3", "R2"), ("R2.0", "P1"), ("R2.1", "P4")],
        label_side={"R1": "t", "R2": "t"})


d.panels("A cycle is not always a deadlock", [
    dict(head="Cycle, but no deadlock", draw=rag_cycle_ok, vh=3.3, items=[
        "Cycle P1 -> R1 -> P3 -> R2 -> P1, but **P2** and **P4** are outside it",
        "P4 finishes and releases R2: P3 gets it: !!no deadlock!!"]),
    dict(head="The rule", draw=tbl([
        ["Graph", "Single instance", "Several instances"],
        ["No cycle", "no deadlock", "no deadlock"],
        ["Cycle", "!!deadlock!!", "deadlock **possible**"],
    ], [1.6, 2.1, 2.2], size=17, rh=0.6), vh=2.0, items=[
        "Cycle = **necessary** condition",
        "For single instances it is also **sufficient**",
        "Several instances: run the **detection algorithm** (later) to decide",
        "**Exam trap**: do not answer 'deadlock' only because you see a cycle"]),
], notes="Teacher's slides 19 and 20.")

RX_P = {"P1": (1.0, 3.9), "P2": (3.2, 3.9), "P3": (5.4, 3.9)}
RX_R = {"R1": (2.1, 2.3, 1), "R3": (4.3, 2.3, 1), "R2": (2.1, 5.5, 2)}
RX_E1 = [("R1.0", "P1"), ("P1", "R2"), ("R2.0", "P2"), ("P2", "R3"), ("R3.0", "P3"), ("R2.1", "P3"), ("P3", "R1")]
RX_E2 = [("R1.0", "P1"), ("P1", "R2"), ("R2.0", "P2"), ("P2", "R3"), ("R3.0", "P3"), ("R2.1", "P4"), ("P3", "R1")]
assert A.R1_dead == ["P1", "P2", "P3"] and A.R2_dead == []
d.panels("Exercise: draw the RAG from a description, then decide", [
    dict(head="The description", items=[
        "R1 and R3: **1** instance; R2: **2** instances",
        "P1 holds R1, requests R2",
        "P2 holds one R2, requests R3",
        "P3 holds R3, requests R1",
        "(a) The second R2 is held by **P3**",
        "(b) The second R2 is held by **P4**, which requests nothing",
        "Method: draw circles, boxes and dots; add assignment edges, then request edges; look for a cycle; "
        "check who is **outside** it"]),
    dict(head="(a) deadlock: P1, P2, P3", draw=lambda d, s: rag(d, s, RX_P, RX_R, RX_E1), vh=3.0, items=[
        "Every R2 instance is held inside the cycle; nothing is free"]),
    dict(head="(b) no deadlock", draw=lambda d, s: rag(d, s, dict(RX_P, P4=(4.3, 5.5)), RX_R, RX_E2), vh=3.0,
         items=["P4 finishes and frees R2 -> P1 -> P3 -> P2", "Same cycle, different answer"]),
], notes=f"Checked by the lab program: (a) {A.R1_dead}, (b) {A.R2_dead}. Assignment Q13 has the full trace.")

d.quiz("Test yourself: conditions and graphs", [
    (1, "Which of the four conditions does a one-lane bridge with a 'reverse is allowed' rule break?"),
    (2, "A RAG has a cycle and every resource has one instance. Deadlock or not? And with two instances?"),
    (3, "Can a single process deadlock by itself? Think of a non-recursive lock it already holds."),
], notes="1: no preemption (a car can be 'preempted' back off the bridge). 2: single: yes, deadlock; "
         "two instances: only possibly, check who is outside the cycle. 3: yes: a thread that calls "
         "lock(m) twice on a non-recursive mutex waits for itself (a cycle of length one).")

# ==================== methods and prevention ====================
d.split("Four ways to handle deadlocks", [
    "**Prevention**: make one of the four conditions impossible",
    "**Avoidance**: check each request; never enter an **unsafe** state",
    "**Detection and recovery**: let it happen, find it, break it",
    "**Ignorance**, the !!ostrich approach!!: assume it never happens",
    ("Why ignore it?", ["deadlocks are **rare**; prevention costs on **every** request",
                        "Tanenbaum: if a crash from a bug happens weekly, a deadlock every 5 years is not worth fixing",
                        "Linux and Windows ignore deadlocks in user programs: the programmer must avoid them"]),
    "**Combined approach** (Howard, 1973): different methods for different resource classes",
], path=p_os, caption="the ostrich 'puts its head in the sand' (a myth)", credit=cr_os, ratio=0.6,
    notes="Teacher's slide 5 lists the same four methods.")

d.table("Prevention: break one condition", [
    ["Condition", "How to break it", "Example", "Cost"],
    ["Mutual exclusion", "make resources **shareable**", "read-only files; **spooling**: only the printer "
     "daemon uses the printer", "rarely possible: a mutex is non-shareable by nature"],
    ["Hold and wait", "**Protocol 1**: request **all** resources at the start\n**Protocol 2**: request only when "
     "holding **none**", "a copy job asks for DVD drive, disk file and printer at once",
     "**low utilization**; **starvation** of processes that need many popular resources"],
    ["No preemption", "a process that must wait **releases** what it holds; or take resources from **another "
     "waiting** process", "CPU registers, memory pages (state can be saved)", "not for printers, tape drives, locks"],
    ["Circular wait", "number the types **F(Ri)**; request only in **increasing** order", "F(tape) = 1, F(disk) = 5, "
     "F(printer) = 12", "!!practical!!: lock ordering"],
], col_w=[1.9, 3.7, 3.6, 3.0], size=16, align="l",
    note="In plain words: prevention changes the **rules of the road** so a jam can never form",
    notes="Silberschatz 7.4. The DVD-disk-printer example is his.")

d.panels("Break circular wait: resource ordering", [
    dict(head="The rule", items=[
        "Give each resource type a number **F(Ri)**",
        "Request resources only in **increasing** order of F",
        "To get Rj, first release every Ri with F(Ri) >= F(Rj)",
        "Linux: the kernel documents its **lock order** (e.g. at the top of `mm/rmap.c`)"]),
    dict(head="Why it works (proof)", items=[
        "Suppose a cycle P0 -> P1 -> ... -> Pn -> P0",
        "Pi waits for Ri, held by Pi+1",
        "Pi+1 holds Ri, requests Ri+1: **F(Ri) < F(Ri+1)**",
        "Around the cycle: F(R0) < F(R1) < ... < **F(R0)**",
        "A number is not less than itself: !!contradiction!!"]),
    dict(head="An ordering rule on the road", path=p_st, credit=cr_st, vh=2.9, items=[
        "All-way stop: cars go **in order of arrival**",
        "A fixed order means no circle of waiting"]),
], notes="A common 5-mark proof (Silberschatz).")

code2("Lock ordering in code: a bank transfer", """
void transfer(acct *from, acct *to,
              int amt) {
  !!lock(&from->m);
  !!lock(&to->m);
  from->bal -= amt; to->bal += amt;
  unlock(&to->m); unlock(&from->m);
}
/* T1: transfer(A, B)  holds A, waits B
   T2: transfer(B, A)  holds B, waits A */
""", """
void transfer(acct *from, acct *to,
              int amt) {
  acct *lo = from->id < to->id ? from : to;
  acct *hi = from->id < to->id ? to : from;
  !!lock(&lo->m);    /* lower id first */
  !!lock(&hi->m);
  from->bal -= amt; to->bal += amt;
  unlock(&hi->m); unlock(&lo->m);
}
""", lhead="Deadlock: order depends on the arguments", rhead="Fixed: always lock the lower account id first",
      caption="Linux checks lock order at run time with !!lockdep!!: \"possible circular locking dependency detected\"",
      notes="Silberschatz calls the left case a dynamic lock-order deadlock. Assignment Q19.")

d.split("How many resources make deadlock impossible?", [
    "n processes, each needs at most **k** units of one type",
    "Worst case: each holds **k - 1** and waits; nothing is free",
    "One more unit lets one process finish, and it frees all it holds",
    "!!total >= n(k - 1) + 1!!  (different needs: sum of (k_i - 1) + 1)",
    ("Worked examples:", [f"3 processes, k = 2: 3 x 1 + 1 = **{A.min_res([2] * 3)}**",
                          f"6 processes, k = 3: 6 x 2 + 1 = **{A.min_res([3] * 6)}**",
                          f"needs 3, 4, 5: 2 + 3 + 4 + 1 = **{A.min_res([3, 4, 5])}**",
                          f"6 drives, k = 2: at most **{A.MR_n_max}** processes"]),
], path=ASSETS / "unit4_minres.png", caption="checked by brute force over all states", ratio=0.5,
    notes="Frequent GATE / university question. Inverse forms in assignment Q6.")

# ==================== avoidance ====================
d.statement("can the OS look ahead\nand refuse a dangerous request?",
            "Avoidance: each process declares its maximum need in advance.",
            notes="Prevention restricts how requests are made. Avoidance decides each request at run time.")

d.explain("The Banker's idea in plain words", (
    "A bank has a fixed amount of cash. Each customer has a credit limit and may borrow up to it, step by step.\n"
    "The banker gives a loan only if, after it, there is still some order in which every customer can get "
    "their full limit and pay back. Otherwise the customer waits, even if the cash is in the safe."), [
    "!!Max claim!!: the most a process may ever request",
    "!!Safe state!!: some order lets every process finish",
    "!!Safe sequence!!: that order <P1, ..., Pn>",
    "Avoidance grants a request only if the new state is **still safe**",
], path=p_bk, credit=cr_bk, notes="Dijkstra, 1965. Teacher's slide 8: the banker decides whether to sanction a loan.")


def state_sets(d, s):
    d.box(s, 1.2, 1.8, 6.6, 4.3, "", shape="round", fill="paleblue", line="blue", lw=2)
    d.text(s, "safe", 1.5, 2.0, 2.5, 0.6, size=28, bold=True, color=BLUE)
    d.box(s, 3.4, 2.7, 4.1, 3.1, "", shape="oval", fill="pale", line="accent", lw=2)
    d.text(s, "unsafe", 3.9, 3.0, 3.1, 0.5, size=26, bold=True, color=ACCENT, align="c")
    d.box(s, 4.35, 3.75, 2.2, 1.5, "deadlock", shape="oval", fill="accent", size=22, bold=True)



d.panels("Safe state, unsafe state, and 12 tape drives", [
    dict(head="Safe, unsafe, deadlocked", draw=state_sets, vh=2.6, items=[
        "**Safe**: a safe sequence exists: no deadlock",
        "**Unsafe**: deadlock **possible**, not certain",
        "Deadlock states are a **subset** of unsafe states"]),
    dict(head="Example: 12 tape drives", draw=tbl([
        ["Proc", "Max", "Holds", "Need"],
        *[[P(i), str(A.E_max[i]), str(A.E_alloc[i]), str(A.E_need[i])] for i in range(3)],
        ["Free", "", str(A.E_free), ""],
    ], [1.2, 1.2, 1.2, 1.2], size=16, rh=0.42), vh=2.3, items=[
        f"Safe: <{seqtxt(A.E_seq)}>. P1 needs {A.E_need[1]} <= {A.E_free}; then {A.E_free + A.E_alloc[1]} free, "
        f"P0 needs {A.E_need[0]}; then {A.E_free + A.E_alloc[1] + A.E_alloc[0]}, P2 needs {A.E_need[2]}",
        f"Give P2 **one more**: free {A.E_free - 1}; after P1, {A.E_free - 1 + A.E_alloc[1]} free; "
        f"P0 needs {A.E_need[0]}, P2 needs {A.E_need[2] - 1}: !!unsafe!!"]),
    dict(head="Tape drives, 1960s", path=p_tp, credit=cr_tp, vh=2.6, items=[
        "So P2 must **wait**, even though a drive is free",
        "Avoidance can leave resources **idle**"]),
], notes="Silberschatz's 12 tape drives example. Work through it on the board.")


def rag_claim(d, s):
    procs, ress = {"P1": (1.3, 4.0), "P2": (4.9, 4.0)}, {"R1": (3.1, 2.6, 1), "R2": (3.1, 5.4, 1)}
    d.text(s, "current state: safe", 0.6, 1.6, 5.2, 0.4, size=20, bold=True, align="c")
    rag(d, s, procs, ress, [("R1.0", "P1"), ("P2", "R1"), ("P1", "R2", "claim"), ("P2", "R2", "claim")])
    procs2 = {"P1": (7.9, 4.0), "P2": (11.5, 4.0)}
    ress2 = {"R1": (9.7, 2.6, 1), "R2": (9.7, 5.4, 1)}
    d.text(s, "if R2 is given to P2: !!cycle!!", 7.2, 1.6, 5.2, 0.4, size=20, bold=True, align="c")
    rag(d, s, procs2, ress2, [("R1.0", "P1"), ("P2", "R1"), ("P1", "R2", "claim"), ("R2.0", "P2")])
    d.line(s, 6.6, 1.7, 6.6, 6.0, color="light", width=1.5)


d.diagram("Single instances: the resource-allocation-graph algorithm", rag_claim,
          caption="dashed !!claim edge!! Pi - -> Rj: Pi may request Rj later | grant a request only if **no cycle** forms",
          notes="Single instance per resource type only. Cycle detection costs O(n^2). P2's request must wait.")

d.panels("Banker's algorithm (Dijkstra): the data", [
    dict(head="The idea", path=p_dj, credit=cr_dj, vh=2.4, caption="Edsger W. Dijkstra", items=[
        "For **several instances** of each type",
        "Each process declares its **Max** at start",
        "On each request: **pretend** to grant, run the **safety algorithm**",
        "Safe: grant. Unsafe: the process **waits**"]),
    dict(head="n processes, m resource types", draw=tbl([
        ["Name", "Size", "Meaning"],
        ["Available", "m", "Available[j] = k: k free instances of Rj"],
        ["Max", "n x m", "Pi may request at most Max[i][j] of Rj"],
        ["Allocation", "n x m", "Pi now holds Allocation[i][j] of Rj"],
        ["Need", "n x m", "Pi may still need Need[i][j] more of Rj"],
        ["Finish", "n", "true when Pi can finish (teacher's slide 9)"],
    ], [1.3, 0.8, 3.85], size=15, rh=0.5, align="l"), vh=3.1, items=[
        "!!Need[i][j] = Max[i][j] - Allocation[i][j]!!",
        "Vectors compare **element by element**: X <= Y if X[j] <= Y[j] for every j",
        "Banker's algorithm = **safety algorithm** + **resource-request algorithm**"]),
], notes="Teacher's slide 9.")

code2("Safety algorithm and resource-request algorithm", """
1. Work = Available;
   Finish[i] = false for all i
2. Find i with Finish[i] == false
   and !!Need[i] <= Work
   none found: go to 4
3. Work = Work + Allocation[i];
   Finish[i] = true; go to 2
4. all Finish[i] true: SAFE
   (the order found = safe sequence)
""", """
1. Request[i] <= Need[i]?
   no: ERROR (over max claim)
2. Request[i] <= Available?
   no: Pi WAITS
3. pretend to allocate:
   Available  -= Request[i]
   Allocation[i] += Request[i]
   Need[i]    -= Request[i]
   !!run the safety algorithm
   safe: grant | unsafe: wait, restore
""", lhead="Safety (cost m x n^2)", rhead="Resource request for Pi",
      caption="**exam trap**: never skip step 1 (Request <= Need) or the safety check in step 3",
      notes="Teacher's slides 10 and 11, Silberschatz 7.5.3.")

# ---- Example 1 (Silberschatz)
d.table("Example 1: snapshot at T0 (A = 10, B = 5, C = 7)", [
    ["Process", "Allocation A B C", "Max A B C", "Need = Max - Alloc", "Available A B C"],
    *[[P(i), v(A.A_alloc[i]), v(A.A_max[i]), v(A.A_need[i]), v(A.A_avail) if i == 0 else ""] for i in range(5)],
], col_w=[1.6, 2.6, 2.2, 3.0, 2.6], size=17, mono=True, hl={(r, 3) for r in range(1, 6)},
    note="questions: (a) **Need** (b) **safe**? (c) can P1 get (1, 0, 2)? (d) the **largest** request P0 can get",
    notes=f"Total = Allocation column sums + Available = {v(A.A_total)}. Teacher's slides 12 to 16 use the same "
          "numbers with names P1 to P5. Need row P0: 7 5 3 - 0 1 0 = 7 4 3.")

d.panels("Example 1: safety algorithm, step by step", [
    dict(head="Scan P0..P4 again and again", draw=trace_tbl(A.A_rows), vh=3.2, items=[
        f"All Finish = true: !!SAFE!!, safe sequence **<{seqtxt(A.A_seq)}>**",
        "Silberschatz gives <P1, P3, P4, P2, P0>: **several** safe sequences can exist"]),
    dict(head="Work grows as processes finish", path=ASSETS / "unit4_work.png", vh=3.2, items=[
        f"Each finished process **returns** its Allocation; final Work = total = {v(A.A_total)}",
        "Why it is safe to assume: a process that gets its full Need **will** finish"]),
], notes="Teacher's answer: P2, P4, P5, P1, P3 in 1-based names = P1, P3, P4, P0, P2.")

a_st, a_av, a_al, a_nd, a_res = A.A_r1
d.panels("Example 1: P1 requests (1, 0, 2)", [
    dict(head="Resource-request algorithm", draw=tbl([
        ["Check", "Values", "Result"],
        ["Request <= Need[1]?", f"1 0 2 <= {v(A.A_need[1])}", "yes"],
        ["Request <= Available?", f"1 0 2 <= {v(A.A_avail)}", "yes"],
        ["new Available", f"{v(A.A_avail)} - 1 0 2", v(a_av)],
        ["new Allocation[1]", f"{v(A.A_alloc[1])} + 1 0 2", v(a_al[1])],
        ["new Need[1]", f"{v(A.A_need[1])} - 1 0 2", v(a_nd[1])],
    ], [2.4, 2.2, 1.2], size=15, rh=0.45, hl={(3, 2), (4, 2), (5, 2)}), vh=2.9, items=[
        "Then run the safety algorithm on the **new** state"]),
    dict(head="Safety check on the new state", draw=trace_tbl(a_res[0]), vh=3.2, items=[
        f"Safe sequence <{seqtxt(a_res[1])}>: !!grant!! P1's request"]),
], notes="Same answer as Silberschatz. The teacher's Q3 asks this for her P1 (our P0) and checks only Request <= "
         "Available; for our P0 the same request makes the state unsafe.")

r0 = A.A_r0
k3 = A.A_k[3]
d.panels("Example 1: more requests, and the largest safe request", [
    dict(head="After P1's request (Available = " + v(a_av) + ")", items=[
        f"**P4 requests (3, 3, 0)**: <= Need[4] = {v(a_nd[4])}, but not <= Available = {v(a_av)} "
        "(A short): P4 **waits**",
        f"**P0 requests (0, 2, 0)**: <= Need[0] and <= Available; pretend: Available = {v(r0[1])}; "
        "no process has Need <= Work: !!unsafe!!, P0 **waits**",
        "Resources can be free and the request still **refused**"]),
    dict(head="At T0: largest k for P0's request (0, k, 0)", draw=tbl([
        ["k", "Available after", "Safe sequence", "Verdict"],
        *[[str(k), v(A.A_k[k][1]), f"<{seqtxt(A.A_k[k][4][1])}>" if A.A_k[k][0] == "grant" else "none",
           "**grant**" if A.A_k[k][0] == "grant" else "!!unsafe!!"] for k in (1, 2, 3)],
    ], [0.5, 1.6, 2.9, 1.1], size=14, rh=0.5), vh=2.1, items=[
        f"Answer: **k = {A.A_kmax}**. At k = 3 no B is left; every process except P2 needs a B, and P2 needs 6 A",
        "Method: raise k one step at a time; stop at the first **unsafe** value"]),
], notes=f"P0 case after P1: Need after pretend = {', '.join(v(x) for x in r0[3])}; none fits in {v(r0[1])}. "
         "Assignment Q11 has the full trace.")

# ---- Example 2 (teacher)
d.panels("Example 2 (teacher): 5 processes, 4 resource types", [
    dict(head=f"Available = {v(A.B_avail)}, total = {v(A.B_total)}", draw=tbl([
        ["Proc", "Allocation", "Max", "Need"],
        *[[P(i), v(A.B_alloc[i]), v(A.B_max[i]), v(A.B_need[i])] for i in range(5)],
    ], [0.9, 1.7, 1.6, 1.7], size=15, mono=True, rh=0.42, hl={(r, 3) for r in range(1, 6)}), vh=2.6, items=[
        "Total = Available + column sums of Allocation",
        "Need = Max - Allocation, row by row"]),
    dict(head="Safety algorithm", draw=trace_tbl(A.B_rows), vh=3.2, items=[
        f"!!SAFE!!: safe sequence <{seqtxt(A.B_seq)}> (teacher: P0, P3, P4, P1, P2)"]),
], notes="exampleofbankeralgorithm1.pdf, exercise 1.")

b_st, b_av, b_al, b_nd, b_res = A.B_rb
d.panels("Example 2: two requests from P1", [
    dict(head="Checks", items=[
        f"**(a) (2, 1, 1, 0)**: Request <= Need[1] = {v(A.B_need[1])}? **no**, A = 2 > 0: "
        "**error**, P1 exceeds its maximum claim",
        f"**(b) (0, 2, 1, 0)**: <= Need[1] = {v(A.B_need[1])} and <= Available = {v(A.B_avail)}",
        f"pretend: Available = {v(b_av)}, Need[1] = {v(b_nd[1])}",
        f"safety: <{seqtxt(b_res[1])}>: safe, so !!grant!!",
        "Teacher's answer to (a) says 'not enough A'; the earlier check **Request <= Need** already fails"]),
    dict(head="(b) safety after the pretend allocation", draw=trace_tbl(b_res[0]), vh=3.2, items=[
        "Work vectors match the teacher's: 1 4 2 0, 1 10 5 2, 1 10 6 6, 2 14 10 7"]),
], notes="exampleofbankeralgorithm1.pdf, exercise 2.")


def ex3_draw(d, s):
    y1, y2 = TOP, TOP + 2.75
    d.text(s, f"**Example 3** (teacher's exercise 3): Available = **{v(A.C_avail)}**", 0.5, y1, 12.3, 0.4, size=17)
    d.table_at(s, [["Proc", "Alloc", "Max", "Need"],
                   *[[P(i), v(A.C_alloc[i]), v(A.C_max[i]), v(A.C_need[i])] for i in range(4)]],
               0.5, y1 + 0.45, 5.4, 0.36 * 5, size=15, mono=True, hl={(2, 3)}, col_w=[1.2, 1.4, 1.4, 1.4])
    t = [r[1:] for r in trace_rows(A.C_rows)]
    d.table_at(s, t, 6.3, y1 + 0.45, 6.5, 0.36 * len(t), size=15, mono=True,
               hl={(k, None) for k, r in enumerate(A.C_rows, 1) if r[3]}, col_w=[1.0, 1.3, 1.4, 1.2, 1.6])
    d.text(s, f"**Example 4** (only totals given: {v(A.G_total)}): Available = Total - column sums = "
              f"**{v(A.G_avail)}**; then P1 asks for only **(0 1 0 0)**", 0.5, y2, 12.3, 0.4, size=17)
    d.table_at(s, [["Proc", "Alloc", "Max", "Need after"],
                   *[[P(i), v(A.G_alloc[i]), v(A.G_max[i]), v(A.G_r1[3][i])] for i in range(3)]],
               0.5, y2 + 0.45, 5.4, 0.36 * 4, size=15, mono=True, col_w=[1.0, 1.4, 1.5, 1.5])
    t = [r[1:] for r in trace_rows(A.G_r1[4][0])]
    d.table_at(s, t, 6.3, y2 + 0.45, 6.5, 0.36 * len(t), size=15, mono=True, col_w=[1.0, 1.3, 1.4, 1.2, 1.6])


d.diagram("Examples 3 and 4: two unsafe states", ex3_draw,
          caption=f"Ex. 3: P0, P2, P3 finish, then Work = {v(A.C_rows[-1][2])} < P1's Need: !!unsafe!! | "
                  f"Ex. 4: Available {v(A.G_r1[1])}, every process needs a B: !!unsafe!!, a small request is not always safe",
          notes=(f"Ex. 3: total B = {A.C_total[1]}, but P1's Max for B is 4, so P1 can never finish; the teacher's data "
                 "has this flaw, the answer 'unsafe' is still right. Ex. 4 (assignment Q10): before the request the "
                 f"state is safe <{seqtxt(A.G_seq)}>; the one-unit request makes it unsafe."))

d.two_col("Exam traps, and limits of the Banker's algorithm", "Exam traps", [
    "Need = **Max - Allocation**, not Max - Available",
    "Compare vectors **element by element**",
    "Check **Request <= Need** before Request <= Available",
    "After a grant, run the safety check on the **new** state",
    "**Unsafe** is not **deadlocked**",
    "Safe sequences are **not unique**: any valid order earns marks",
    "Only totals given? **Available = Total - column sums**",
], "Limits", [
    "Each process must state its **maximum need in advance**",
    "The number of processes and resources must be **fixed**",
    "Processes must **return** resources in finite time",
    "The safety check costs **m x n^2** on every request",
    "Resources may stay idle: **low utilization**",
    "So general-purpose OSs (Linux, Windows) **do not** use it",
], notes="Why real general-purpose OSs rarely use the Banker's algorithm.")

d.quiz("Test yourself: avoidance", [
    (1, "Available = (2, 1), Need[P0] = (2, 2). Can P0 finish now? Why compare element by element?"),
    (2, "The state is unsafe. Is the system deadlocked? Give one way it can still finish."),
    (3, "Why does a request that makes the state unsafe have to wait, even when enough units are free?"),
], notes="1: no: B needs 2 but only 1 free; one element larger is enough to fail. 2: not necessarily; a process may "
         "release resources before it uses its full Max, so all can finish. 3: granting it can lead to a state from "
         "which no order lets every process finish (example: 12 tape drives, P2's extra drive).")

# ==================== detection and recovery ====================
d.statement("what if we let deadlocks happen\nand clean up afterwards?",
            "Detection: look for a deadlock now and then; then recover.",
            notes="Used when deadlocks are rare and prevention or avoidance costs too much.")


def wfg_draw(d, s):
    d.text(s, "resource-allocation graph", 0.4, 1.3, 6.2, 0.4, size=18, bold=True, align="c")
    procs = {"P1": (1.2, 2.6), "P2": (5.6, 2.6), "P3": (3.4, 5.7), "P4": (3.4, 4.0)}
    ress = {"R2": (3.4, 2.6, 1), "R1": (1.2, 4.55, 1), "R3": (5.6, 4.55, 1)}
    rag(d, s, procs, ress, [("R1.0", "P1"), ("P1", "R2"), ("R2.0", "P2"), ("P2", "R3"), ("R3.0", "P3"),
                            ("P3", "R1"), ("P4", "R2")],
        label_side={"R3": "r", "R2": "t", "R1": "l"})
    d.line(s, 6.75, 1.4, 6.75, 6.1, color="light", width=1.5)
    d.text(s, "wait-for graph", 6.9, 1.3, 6.0, 0.4, size=18, bold=True, align="c")
    pos = {"P1": (7.9, 2.25), "P2": (11.6, 2.25), "P3": (9.75, 5.35), "P4": (11.6, 4.15)}
    for n, (x, y) in pos.items():
        circle(d, s, x, y, PR, n, fill="paleblue")
    for a, b in [("P1", "P2"), ("P2", "P3"), ("P3", "P1"), ("P4", "P2")]:
        (x1, y1), (x2, y2) = pos[a], pos[b]
        L = math.hypot(x2 - x1, y2 - y1)
        ux, uy = (x2 - x1) / L, (y2 - y1) / L
        d.arrow(s, x1 + PR * ux, y1 + PR * uy, x2 - PR * ux, y2 - PR * uy, width=2.5,
                color="black" if a == "P4" else "accent")


d.diagram("Single instances: the wait-for graph", wfg_draw,
          caption="remove resource nodes: **Pi -> Pj** if Pi waits for a resource Pj holds | cycle P1 -> P2 -> P3 -> P1:"
                  " !!deadlock!! | P4 is not in the cycle but waits for ever",
          notes="Deadlock if and only if the wait-for graph has a cycle (single instances). Cycle search: O(n^2), "
                "or O(n + e) with depth-first search.")

d.panels("Single vs several instances; when to run detection", [
    dict(head="Two detection methods", draw=tbl([
        ["", "Single instance", "Several instances"],
        ["Graph", "**wait-for graph**", "RAG with instance counts"],
        ["Test", "find a **cycle** (DFS)", "**detection algorithm** (graph reduction)"],
        ["Cycle means", "deadlock", "only possible deadlock"],
        ["Cost", "O(n^2)", "O(m x n^2)"],
        ["Lab 7 part 2", "`find_cycle()`", "`detect()`"],
    ], [1.6, 2.1, 2.2], size=15, rh=0.5, align="l"), vh=3.2, items=[
        "In plain words: the detector is a **guard** who walks round and checks who waits for whom"]),
    dict(head="When to run detection?", items=[
        "Depends on how **often** deadlocks occur and how **many** processes they affect",
        "On **every** request that cannot be granted: finds the culprit, but costly",
        "**Periodically**, e.g. once an hour",
        "When **CPU utilization** drops (e.g. below 40%)",
        "Rarely run: deadlocks found **late**, and the culprit is unclear"]),
], notes="Silberschatz 7.6.")

d.panels("Detection algorithm (several instances)", [
    dict(head="Like safety, but with the current Request", draw=codep("""
1. Work = Available;
   Finish[i] = (Allocation[i] == 0)
2. find i: Finish[i] == false
   and !!Request[i] <= Work
   none: go to 4
3. Work += Allocation[i];
   Finish[i] = true; go to 2
4. Finish[i] == false:
   !!Pi is deadlocked
""", w=5.6, h=3.8, size=17), vh=3.8, items=[
        "**Optimistic**: assume Pi finishes and releases everything",
        "A process holding nothing cannot be in a deadlock (step 1)"]),
    dict(head="Snapshot: A = 7, B = 2, C = 6", draw=tbl([
        ["Proc", "Allocation", "Request", "Available"],
        *[[P(i), v(A.D_alloc[i]), v(A.D_req[i]), v(A.D_avail) if i == 0 else ""] for i in range(5)],
    ], [1.0, 1.6, 1.6, 1.6], size=16, mono=True, rh=0.45), vh=2.7, items=[
        "**Request** = what each process **is waiting for now** (not Need)",
        "Silberschatz's example; next slide runs it twice"]),
], notes="Silberschatz 7.6.2.")

d.panels("Detection example: run it, then P2 asks for one more C", [
    dict(head="As given", draw=trace_tbl(A.D_rows, "Req"), vh=3.0, items=[
        f"All Finish = true: !!no deadlock!! (order <{seqtxt(A.D_seq)}>)"]),
    dict(head="Request[2] = 0 0 1", draw=trace_tbl(A.D2_rows, "Req"), vh=3.0, items=[
        f"Only P0 finishes; Work = {v(A.D2_rows[-1][2])} fits no other request",
        "!!P1, P2, P3, P4 are deadlocked!!"]),
], notes="Silberschatz gives <P0, P2, P3, P1, P4>; any order that works is fine.")

d.explain("Recovery in plain words", (
    "The jam is already there. Now someone must pay.\n"
    "Either a car is towed away (a process is killed), or a car is pushed back to an earlier point and tries "
    "again later (a resource is taken away and the process rolls back)."), [
    "!!Termination!!: abort **all** deadlocked processes (sure, costly) or **one at a time** (re-run detection after each)",
    "!!Victim!! choice: priority, time used and left, resources held and needed, interactive or batch",
    "!!Preemption!!: take resources from the victim; **rollback** to a safe point (simplest: total rollback)",
    "**Starvation**: the same victim each time; fix: count **rollbacks** in the cost",
], path=p_tw, credit=cr_tw, notes="Silberschatz 7.7. Aborting a process during a file update can leave data inconsistent.")

d.table("Comparing the methods", [
    ["", "Prevention", "Avoidance", "Detection + recovery", "Ignore (ostrich)"],
    ["Idea", "break one condition", "stay in safe states", "find and break deadlock", "assume it never happens"],
    ["Advance information", "none", "**max need** of each process", "none", "none"],
    ["Resource utilization", "low", "medium", "high", "high"],
    ["Run-time cost", "low", "safety check per request", "periodic check + recovery", "none"],
    ["Deadlock possible?", "no", "no", "!!yes, then fixed!!", "yes, user reboots"],
    ["Used by", "kernel lock ordering", "some real-time systems", "databases", "Linux, Windows (user level)"],
], col_w=[2.4, 2.4, 2.5, 2.6, 2.6], size=15,
    note="**Combined approach** (Howard, 1973): order the resource **classes**; inside each class use the best method: "
         "internal resources -> ordering, memory -> preemption, devices and files -> avoidance, swap space -> preallocation",
    notes="Revision table across the whole unit.")

d.panels("Deadlocks in real systems", [
    dict(head="Linux kernel", draw=codep("""WARNING: possible circular
locking dependency detected
task is trying to acquire:
  (&b->lock)
but already holds:
  (&a->lock)""", w=3.85, h=2.3, size=16), vh=2.3, items=[
        "**Prevention** by lock ordering",
        "!!lockdep!! records the order of every lock pair and warns on the **first** wrong order, "
        "before a real deadlock happens"]),
    dict(head="Databases", path=p_sv, credit=cr_sv, vh=2.0, items=[
        "!!Two-phase locking!! (2PL): **growing** phase, then **shrinking** phase; it can deadlock",
        "**Detection**: wait-for graph; roll back a **victim** transaction",
        "MySQL InnoDB: `ERROR 1213 ... Deadlock found`; PostgreSQL checks after `deadlock_timeout` (1 s)"]),
    dict(head="Prevention by timestamps", draw=tbl([
        ["Ti asks for Tj's lock", "Wait-die", "Wound-wait"],
        ["Ti older", "Ti **waits**", "Tj **rolled back**"],
        ["Ti younger", "Ti **dies**", "Ti **waits**"],
    ], [1.45, 1.2, 1.2], size=14, rh=0.6, align="l"), vh=1.9, items=[
        "Only older-waits-for-younger (or the reverse) edges: **no cycle**",
        "Java: `jstack` prints **Found one Java-level deadlock**",
        "Windows: **Driver Verifier** has deadlock detection"]),
], notes="Real systems combine methods: prevention inside the kernel, detection in databases, ignorance for users.")

# ==================== from the lab ====================
SAFE_C = re.sub(r" {2,}/\*", "  /*", "int safe(void)" + A.BANKER_C.split("int safe(void)")[1].split("/* resource-request")[0])


def lab1(d, s):
    code_box(d, s, SAFE_C.strip(), 0.5, TOP, 7.6, 5.65, size=15, head="safe(): the safety algorithm")
    code_box(d, s, A.BANKER_OUT.strip(), 8.35, TOP, 4.5, 4.1, size=15, head="Output on the textbook data")
    d.bullet_block(s, ["`request()` adds the three request checks", "Full program: assignment Q17"],
                   8.35, TOP + 4.25, 4.5, 1.3, size=15, gap=3)


d.diagram("From the lab (assignment 7.1): Banker's algorithm in C", lab1,
          notes="Compiled with gcc -std=c99 -Wall -Werror and run when the deck is built; the asserts compare the output "
                "with the Python safety algorithm. Banker.docx (teacher) has the same data.")

DETECT_PY = A.RAG_PY.split("def wait_for")[0].strip()
RAG_OUT3 = "\n".join(l.replace("deadlocked", "dead") for l in A.RAG_OUT.strip().split("\n") if not l.startswith("Wait-for"))


def lab2(d, s):
    code_box(d, s, DETECT_PY, 0.5, TOP, 12.3, 4.65, size=15)
    code_box(d, s, RAG_OUT3, 0.5, TOP + 4.75, 6.2, 1.1, size=14)
    d.bullet_block(s, ["Exercises 1, 2: the RAG exercise slide; single instances: `wait_for()` + DFS `find_cycle()`",
                       "Full program and test data: assignment Q18"], 6.9, TOP + 4.7, 5.9, 1.2, size=14, gap=2)


d.diagram("From the lab (assignment 7.2): deadlock detection from a RAG", lab2,
          notes="Lab sheet assignment 7, program 2: 'Implement Deadlock Detection Algorithm using Resource Allocation "
                "Graph'. Graph reduction erases processes whose requests can be met.")

d.quiz("Test yourself: detection and recovery", [
    (1, "Why can a process that holds no resources never be part of a deadlock?"),
    (2, "In a wait-for graph, P5 waits for P2, and P2 is on a cycle. Is P5 deadlocked?"),
    (3, "A database rolls back the same short transaction every time. Which problem is this, and the fix?"),
], notes="1: nobody can wait for it, so it cannot be in a cycle (detection step 1 sets Finish true). 2: it is not on "
         "the cycle, but it waits for ever; the detection algorithm reports it as deadlocked too. 3: starvation of the "
         "victim; count rollbacks in the victim cost (or use timestamps: wait-die / wound-wait keep the old timestamp).")

d.summary([
    "Deadlock: each process in a set waits for **another in the set**",
    "Four conditions: **mutual exclusion, hold and wait, no preemption, circular wait**",
    "RAG: cycle **=** deadlock for single instances; only **possible** for several",
    "Prevention breaks a condition; **resource ordering** is practical; n(k - 1) + 1 units are always enough",
    "Avoidance: **Banker's** safety + request algorithms keep the state safe",
    "Detection: **wait-for graph** or detection algorithm; then **terminate** or **preempt**",
    "Real systems: lockdep in Linux, detection in databases, the ostrich elsewhere",
], notes="Numericals with full solutions: assignments/unit4.pdf (20 questions).")

d.references(["Coffman, Elphick, Shoshani: System Deadlocks, ACM Computing Surveys 3(2), 1971",
              "Howard: Mixing solutions to the deadlock problem, CACM 16(7), 1973",
              "Course teacher's notes: deadlock slides, Banker's algorithm examples, Banker.docx; lab sheet assignment 7",
              "Linux kernel documentation: Runtime locking correctness validator (lockdep)"])
assert len(d.prs.slides) <= 50, len(d.prs.slides)
d.save()
