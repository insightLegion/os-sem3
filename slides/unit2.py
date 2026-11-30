"""Unit 2: Processes, threads and CPU scheduling. Build: ~/.venvs/os-sem3/bin/python slides/unit2.py

Every number on a scheduling slide comes from schedule() / rt_schedule() below; the asserts check the
simulator against the worked answers in the teacher's notes (material/unit2-4/unit 2.pdf, slides 20-28).

Gap check (old deck of 91 slides vs syllabus, teacher's unit 2.pdf slides 1-39, Silberschatz ch. 3, 4, 6, lab sheets).
Deck: at most 50 compact slides. "A" = worked out in assignments/unit2.py (it imports the simulator above the DECK line).
  missing or thin                              -> covered by
  - plain-language analogies                   -> explain slides (process, thread, scheduling, real time) + one-liners
  - program vs process vs thread               -> three-column table
  - dispatcher, dispatch latency, mode switch  -> step-by-step slide with latency timeline
  - CPU-bound vs I/O-bound, burst histogram    -> burst-cycle slide with chart
  - criteria as numbers                        -> utilisation and throughput from the SJF Gantt chart; A
  - second worked example per algorithm        -> A: lab set (FCFS/SJF/RR), FCFS with idle CPU, one set through 4 algorithms
  - effect of quantum, switch cost             -> quantum chart; A: RR with switch cost
  - starvation and aging                       -> 'aging' key in the simulator, before/after Gantt charts; A
  - multilevel queue, MLFQ, HRRN               -> diagrams + results on one slide; A: mlfq() and 'hrrn' step by step
  - thread libraries, Java, thread pools, Amdahl -> code slide, pool diagram, chart
  - concurrency vs parallelism, multicore      -> diagram + die photo
  - Linux CFS / EEVDF, affinity, NUMA, load balancing -> multiprocessor slide; A: cfs() worked example
  - hard vs soft real time, priority inversion -> explain slide (pacemaker), Mars Pathfinder case
  - more RM / EDF examples                     -> A: 3-task set above the bound, harmonic U = 1, RM fails / EDF meets
  - IPC preview (teacher slides 30-38)         -> one slide (models + mechanisms)
  - lab: fork/getpid/getppid/wait, exec, zombie/orphan, scheduling programs -> lab slide; A: fork_run() puzzles, exec
    family, zombie and orphan
  - quizzes, assignment set, answer key        -> 2 "Test yourself" slides + 2 one-line questions; A has the full set
"""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#888888", "axes.labelcolor": "#222222"})
from oslides import Deck, credit_and_path, W, H, MONO, GREY, ACCENT, BLUE, ASSETS

# ======================================================================
# scheduling simulator (1 time unit per step; all inputs are integers)
# ======================================================================
AGE_EVERY = 3   # aging: priority number drops by 1 for every AGE_EVERY units spent waiting
KEYS = {
    "fcfs": lambda p, rem, t: (p["at"], p["i"]),
    "sjf": lambda p, rem, t: (p["bt"], p["at"], p["i"]),
    "srtf": lambda p, rem, t: (rem[p["n"]], p["at"], p["i"]),
    "prio": lambda p, rem, t: (p["pr"], p["at"], p["i"]),      # lower number = higher priority
    "prio_p": lambda p, rem, t: (p["pr"], p["at"], p["i"]),
    "aging": lambda p, rem, t: (max(0, p["pr"] - (t - p["at"]) // AGE_EVERY), p["at"], p["i"]),  # non-pre-emptive
    "hrrn": lambda p, rem, t: (-(t - p["at"] + p["bt"]) / p["bt"], p["at"], p["i"]),  # highest (W + S) / S
    "rr": None,                                             # FIFO ready queue
}
PREEMPTIVE = {"srtf", "prio_p"}


def schedule(procs, algo, q=None):
    """procs: [(name, arrival, burst[, priority])]. Returns dict with slots, per-process rows, trace, events."""
    P = [dict(n=p[0], at=p[1], bt=p[2], pr=p[3] if len(p) > 3 else 0, i=i) for i, p in enumerate(procs)]
    rem = {p["n"]: p["bt"] for p in P}
    first, ct, timeline, trace, events = {}, {}, [], [], []
    queue, cur, used, t, last = [], None, 0, 0, None
    while len(ct) < len(P):
        new = [p for p in P if p["at"] == t]
        queue += new                                        # arrivals join before a pre-empted process
        done_now = bool(timeline) and timeline[-1] is not None and timeline[-1] in ct and ct[timeline[-1]] == t
        if cur and (algo in PREEMPTIVE or (algo == "rr" and used == q)):
            queue.append(cur); cur = None
        if cur is None and queue:
            key = KEYS[algo]
            cur = queue.pop(0) if key is None else min(queue, key=lambda p: key(p, rem, t))
            if key is not None:
                queue.remove(cur)
            used = 0
            if cur["n"] != last:
                trace.append((t, cur["n"], [p["n"] for p in queue]))
        if new or done_now:
            cand = ([cur] if cur else []) + queue
            events.append((t, [p["n"] for p in new], {p["n"]: rem[p["n"]] for p in sorted(cand, key=lambda p: p["i"])},
                           cur["n"] if cur else None))
        timeline.append(cur["n"] if cur else None)
        if cur:
            first.setdefault(cur["n"], t)
            rem[cur["n"]] -= 1; used += 1; last = cur["n"]
            if rem[cur["n"]] == 0:
                ct[cur["n"]] = t + 1; cur = None
        else:
            last = None
        t += 1
    slots = []
    for k, n in enumerate(timeline):
        if slots and slots[-1][0] == n:
            slots[-1] = (n, slots[-1][1], k + 1)
        else:
            slots.append((n, k, k + 1))
    rows = []
    for p in P:
        c = ct[p["n"]]
        rows.append(dict(n=p["n"], at=p["at"], bt=p["bt"], pr=p["pr"], ct=c, tat=c - p["at"],
                         wt=c - p["at"] - p["bt"], rt=first[p["n"]] - p["at"]))
    switches = sum(1 for a, b in zip(slots, slots[1:]) if a[0] and b[0])
    return dict(slots=slots, rows=rows, trace=trace, events=events, switches=switches,
                avg_tat=sum(r["tat"] for r in rows) / len(rows), avg_wt=sum(r["wt"] for r in rows) / len(rows),
                avg_rt=sum(r["rt"] for r in rows) / len(rows))


def rt_schedule(tasks, policy, horizon):
    """tasks: [(name, C, period)], deadline = end of period. policy 'rm' or 'edf'. Returns slots, misses."""
    jobs, timeline, misses = [], [], []
    for t in range(horizon + 1):
        for j in [j for j in jobs if j["dl"] <= t and j["rem"] > 0]:
            misses.append((j["n"], j["dl"], j["rem"])); jobs.remove(j)
        if t == horizon:
            break
        for name, c, p in tasks:
            if t % p == 0:
                jobs.append(dict(n=name, rem=c, dl=t + p, per=p))
        jobs = [j for j in jobs if j["rem"] > 0]
        if jobs:
            key = (lambda j: (j["per"], j["n"])) if policy == "rm" else (lambda j: (j["dl"], j["n"]))
            j = min(jobs, key=key); j["rem"] -= 1; timeline.append(j["n"])
        else:
            timeline.append(None)
    slots = []
    for k, n in enumerate(timeline):
        if slots and slots[-1][0] == n:
            slots[-1] = (n, slots[-1][1], k + 1)
        else:
            slots.append((n, k, k + 1))
    return slots, misses


def mlfq(procs, quanta=(4, 8, None)):
    """Multilevel feedback queue: Q0 RR q0, Q1 RR q1, last queue FCFS. New arrivals enter Q0. A process that uses
    its whole quantum drops one level. A process pre-empted by a higher queue goes to the tail of its own queue
    (fresh quantum next time). Returns slots ((name, level), start, end), completion times, demotion events."""
    P = [dict(n=p[0], at=p[1], bt=p[2], i=i) for i, p in enumerate(procs)]
    rem, level, Q = {p["n"]: p["bt"] for p in P}, {}, [[] for _ in quanta]
    cur, used, t, tl, ct, moves = None, 0, 0, [], {}, []
    while len(ct) < len(P):
        for p in P:
            if p["at"] == t:
                Q[0].append(p); level[p["n"]] = 0
        if cur:
            lv = level[cur["n"]]
            if quanta[lv] is not None and used == quanta[lv]:
                level[cur["n"]] = lv + 1; Q[lv + 1].append(cur); moves.append((t, cur["n"], lv + 1)); cur = None
            elif any(Q[k] for k in range(lv)):
                Q[lv].append(cur); moves.append((t, cur["n"], "pre-empted")); cur = None
        if cur is None:
            for k in range(len(Q)):
                if Q[k]:
                    cur = Q[k].pop(0); used = 0; break
        tl.append((cur["n"], level[cur["n"]]) if cur else None)
        if cur:
            rem[cur["n"]] -= 1; used += 1
            if rem[cur["n"]] == 0:
                ct[cur["n"]] = t + 1; cur = None
        t += 1
    slots = []
    for k, x in enumerate(tl):
        if slots and slots[-1][0] == x:
            slots[-1] = (x, slots[-1][1], k + 1)
        else:
            slots.append((x, k, k + 1))
    return slots, ct, moves


def cfs(weights, ticks):
    """Linux CFS idea: run the task with the smallest vruntime for 1 ms; vruntime += 1 ms x 1024 / weight."""
    vr, tl, log = {k: 0.0 for k in weights}, [], []
    for t in range(ticks):
        n = min(vr, key=lambda k: (vr[k], k))
        log.append((t, dict(vr), n)); tl.append(n); vr[n] += 1024 / weights[n]
    return tl, vr, log


def fork_run(prog):
    """Count processes and printed lines for a fork() puzzle written in Python: prog(fork, out).
    fork() returns 1 in the parent (child pid > 0) and 0 in the child. Every path of fork results is one process.
    Returns (processes, lines printed with '\\n' to a terminal, lines when stdout is a buffered file)."""
    class More(Exception):
        pass
    procs = prints = buffered = 0
    stack = [[]]
    while stack:
        path = stack.pop()
        it, out, used = iter(path), [], [0]

        def fork():
            try:
                v = next(it)
            except StopIteration:
                raise More
            used[0] += 1
            return v
        try:
            prog(fork, lambda _: out.append(used[0]))
        except More:
            stack += [path + [1], path + [0]]
            continue
        born = max([k + 1 for k, v in enumerate(path) if v == 0], default=0)  # forks done before it existed
        procs += 1; prints += sum(1 for c in out if c >= born); buffered += len(out)
    return procs, prints, buffered


def num(x):
    """6.60 -> '6.6', 7.0 -> '7'"""
    return f"{x:.2f}".rstrip("0").rstrip(".")


# ---------------- teacher's examples (unit 2.pdf, slides 20-28) and self-check ----------------
FCFS_SET = [("P0", 0, 2), ("P1", 1, 6), ("P2", 2, 4), ("P3", 3, 9), ("P4", 6, 12)]
SJF_SET = [("P1", 1, 7), ("P2", 3, 3), ("P3", 6, 2), ("P4", 7, 10), ("P5", 9, 8)]
SRTF_SET = [("P1", 0, 8), ("P2", 1, 4), ("P3", 2, 2), ("P4", 3, 1), ("P5", 4, 3), ("P6", 5, 2)]
RR_SET = [("P1", 0, 5), ("P2", 1, 6), ("P3", 2, 3), ("P4", 3, 1), ("P5", 4, 5), ("P6", 6, 4)]
PRIO_SET = [("P1", 0, 3, 2), ("P2", 2, 5, 6), ("P3", 1, 4, 3), ("P4", 4, 2, 5), ("P5", 6, 9, 7), ("P6", 5, 4, 4),
            ("P7", 7, 10, 10)]
PPRIO_SET = [("P1", 0, 1, 2), ("P2", 1, 7, 6), ("P3", 2, 3, 3), ("P4", 3, 6, 5), ("P5", 4, 5, 4), ("P6", 5, 15, 10),
             ("P7", 6, 8, 9)]
FCFS, SJF, SRTF = schedule(FCFS_SET, "fcfs"), schedule(SJF_SET, "sjf"), schedule(SRTF_SET, "srtf")
RR, PRIO, PPRIO = schedule(RR_SET, "rr", q=4), schedule(PRIO_SET, "prio"), schedule(PPRIO_SET, "prio_p")
ct = lambda r: [x["ct"] for x in r["rows"]]
assert ct(FCFS) == [2, 8, 12, 21, 33]
assert ct(SJF) == [8, 13, 10, 31, 21]
assert ct(SRTF) == [20, 10, 4, 5, 13, 7]
assert [x["rt"] for x in SRTF["rows"]] == [0, 0, 0, 1, 6, 0]      # RT = first run - AT
# the teacher's RT column lists the time of first run instead: 0, 1, 2, 4, 10, 5
assert ct(RR) == [17, 23, 11, 12, 24, 21]
assert ct(PRIO) == [3, 18, 7, 13, 27, 11, 37]
assert ct(PPRIO) == [1, 22, 5, 16, 10, 45, 30]
assert [s[0] for s in RR["slots"]] == ["P1", "P2", "P3", "P4", "P5", "P1", "P6", "P2", "P5"]
assert SJF["slots"][0] == (None, 0, 1)                  # CPU idle until P1 arrives

# ---------------- new worked examples (own sets) and their self-check ----------------
LAB_SET = [("P1", 0, 10), ("P2", 0, 5), ("P3", 0, 8)]          # lab sheet: burst_time[] = {10, 5, 8}
LAB = {k: schedule(LAB_SET, k, q=4) for k in ("fcfs", "sjf", "rr")}
assert [r["wt"] for r in LAB["fcfs"]["rows"]] == [0, 10, 15] and num(LAB["fcfs"]["avg_wt"]) == "8.33"
assert num(LAB["sjf"]["avg_wt"]) == "6" and num(LAB["rr"]["avg_wt"]) == "12.67"
IDLE_SET = [("P1", 0, 4), ("P2", 2, 3), ("P3", 9, 2), ("P4", 10, 4)]
IDLE = schedule(IDLE_SET, "fcfs")
assert (None, 7, 9) in IDLE["slots"] and IDLE["avg_wt"] == 0.75
EX = [("P1", 0, 5), ("P2", 1, 3), ("P3", 2, 1), ("P4", 3, 2), ("P5", 4, 3)]
EXR = {k: schedule(EX, k, q=2) for k in ("fcfs", "sjf", "srtf", "rr")}
assert [num(EXR[k]["avg_wt"]) for k in ("fcfs", "sjf", "srtf", "rr")] == ["4.6", "4", "3", "5.8"]
HR_SET = [("A", 0, 3), ("B", 2, 6), ("C", 4, 4), ("D", 6, 5), ("E", 8, 2)]   # Stallings Table 9.4
HR = schedule(HR_SET, "hrrn")
assert [s_[0] for s_ in HR["slots"]] == ["A", "B", "C", "E", "D"]
AG_SET = [("PL", 0, 4, 5)] + [(f"H{k + 1}", a, 3, 2) for k, a in enumerate([0, 2, 5, 8, 11, 14])]
AG0, AG1 = schedule(AG_SET, "prio"), schedule(AG_SET, "aging")
assert AG0["rows"][0]["wt"] == 18 and AG1["rows"][0]["wt"] == 9
MLFQ_SET = [("A", 0, 20), ("B", 3, 6), ("C", 8, 3), ("D", 14, 10)]
MLQ, MLQ_CT, MLQ_MV = mlfq(MLFQ_SET)
assert MLQ_CT == {"C": 11, "B": 20, "D": 34, "A": 39} and (14, "A", "pre-empted") in MLQ_MV
CFS_W = {"A": 1024, "B": 2048}
CFS_TL, CFS_VR, CFS_LOG = cfs(CFS_W, 12)
assert CFS_TL.count("B") == 8 and CFS_TL.count("A") == 4 and CFS_VR == {"A": 4.0, "B": 4.0}

# ======================================================================
# DECK (at most 50 slides). The assignment file assignments/unit2.py runs only the part above this line.
# ======================================================================
from oslides import TOP, SHADES, CODEBG

d = Deck(2, "Processes, Threads and CPU Scheduling")


def stack(title, draw, h, left, right=None, notes=None, credit=None, size=15, src=None):
    """A full-width diagram on top (scaled into height h), one or two bullet columns under it."""
    s = d.new(notes)
    d.heading(s, title)
    with d.region(s, 0.5, TOP, W - 1.0, h, src=src):
        draw(d, s)
    y = TOP + h + 0.12
    if right is None:
        d.bullet_block(s, left, 0.7, y, W - 1.4, 6.9 - y, size=size, gap=3)
    else:
        d.bullet_block(s, left, 0.6, y, 5.95, 6.9 - y, size=size, gap=3)
        d.bullet_block(s, right, 6.8, y, 5.95, 6.9 - y, size=size, gap=3)
    d._credit(s, credit)
    return s


def slide(title, notes=None):
    s = d.new(notes)
    d.heading(s, title)
    return s


def tbl(s, rows, x, y, col_w, rh=0.34, size=14, hl=(), align="c"):
    return d.table_at(s, rows, x, y, sum(col_w), rh * len(rows), size=size, col_w=col_w, hl=hl, align=align)


def codebox(s, src, x, y, w, size=13):
    """Monospace block; a line holding !!...!! is drawn in the accent colour."""
    lines = src.strip("\n").split("\n")
    h = len(lines) * size * 1.2 / 72 + 0.3
    d.box(s, x, y, w, h, fill=CODEBG, line="light", lw=1)
    d.text(s, "\n".join(lines), x + 0.15, y + 0.1, w - 0.3, h - 0.2, size=size, font=MONO)
    return h


def unwrap_narrow(s, limit=0.5):
    """Gantt labels in boxes narrower than `limit` inches: no wrapping, no margins (P1 stays on one line)."""
    from pptx.util import Inches, Pt
    for sh in s.shapes:
        if sh.has_text_frame and sh.shape_type == 1 and sh.width < Inches(limit) and sh.text_frame.text:
            tf = sh.text_frame
            tf.word_wrap = False
            tf.margin_left = tf.margin_right = 0
            for p in tf.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(12)


def gantt_row(s, slots, x0, y, wid, h=0.6, label=None, size=14, end=None, colors=None):
    end = end or max(b for _, _, b in slots)
    u = wid / end
    order = list(dict.fromkeys(n for n, _, _ in slots if n))
    if label:
        d.text(s, label, x0, y - 0.38, wid, 0.35, size=14, bold=True)
    for n, a, b in slots:
        fill = (colors or {}).get(n) or (SHADES[order.index(n) % len(SHADES)] if n else "white")
        d.box(s, x0 + a * u, y, (b - a) * u, h, n or "idle", fill=fill, size=size if (b - a) * u > 0.45 else 12,
              color=GREY if not n else None)
    ticks = sorted({t for _, a, b in slots for t in (a, b)})
    for t in ticks:
        d.text(s, str(t), x0 + t * u - 0.3, y + h, 0.6, 0.3, size=12, align="c")


def avg_line(res, key="wt"):
    vals = [r[key] for r in res["rows"]]
    total = sum(vals)
    name = {"wt": "waiting", "tat": "turnaround", "rt": "response"}[key]
    return f"average {name} time = ({' + '.join(map(str, vals))}) / {len(vals)} = {total}/{len(vals)} = !!{num(total / len(vals))}!!"


def gantt_solution(title, res, cols, notes, side=None, side_w=None, given=None):
    """Problem and solution on one slide: Gantt chart, the full table (AT and BT are the given data), averages."""
    s = slide(title, notes)
    gantt_row(s, res["slots"], 0.8, TOP + 0.5, W - 1.6, h=0.7, label="Gantt chart", size=15)
    unwrap_narrow(s)
    head = {"pr": "Priority", "at": "AT", "bt": "BT", "ct": "CT", "tat": "TAT = CT - AT", "wt": "WT = TAT - BT",
            "rt": "RT"}
    rows = [["Process"] + [head[c] for c in cols]]
    for r in res["rows"]:
        rows.append([r["n"]] + [str(r[c]) for c in cols])
    avg = {"tat": num(res["avg_tat"]), "wt": num(res["avg_wt"]), "rt": num(res["avg_rt"])}
    rows.append(["Average"] + [avg.get(c, "") for c in cols])
    widths = {"pr": 1.0, "at": 0.8, "bt": 0.8, "ct": 0.8, "tat": 1.9, "wt": 1.9, "rt": 0.8}
    cw = [1.2] + [widths[c] for c in cols]
    y = TOP + 1.7
    rh = min(0.36, 3.3 / len(rows))
    x = (W - sum(cw)) / 2 if side is None else 0.6
    tbl(s, rows, x, y, cw, rh=rh, size=14, hl={(len(rows) - 1, None)})
    if side is not None:
        tbl(s, side, x + sum(cw) + 0.35, y, side_w, rh=min(0.36, 3.3 / len(side)), size=13,
            hl={(i, 1) for i in range(1, len(side))})
    lines = ([given] if given else []) + [avg_line(res, "tat").replace("!!", "**"), avg_line(res)]
    tw = W - 1.2 if side is None else sum(cw)
    d.text(s, "\n".join(lines), 0.6, y + rh * len(rows) + 0.1, tw, 0.9, size=15 if side is None else 14,
           align="c")
    return s


# ---------------- drawing functions reused from the long deck ----------------
def memory(d, s):
    x, w = 3.4, 3.2
    d.text(s, "max", x - 1.0, 1.8, 0.9, 0.4, size=16, align="r")
    d.text(s, "0", x - 1.0, 5.75, 0.9, 0.4, size=16, align="r")
    d.box(s, x, 1.8, w, 0.75, "stack", fill="pale", size=22)
    d.box(s, x, 2.55, w, 1.5, "", fill="white")
    d.arrow(s, x + w / 2, 2.6, x + w / 2, 3.05, width=2)
    d.arrow(s, x + w / 2, 4.0, x + w / 2, 3.55, width=2)
    for i, (t, f) in enumerate([("heap", "paleblue"), ("data", "light"), ("text", "light")]):
        d.box(s, x, 4.05 + i * 0.7, w, 0.7, t, fill=f, size=22)
    notes = [(2.0, "function calls: parameters, return address, local variables"),
             (3.1, "free: stack and heap grow towards each other"),
             (4.2, "memory allocated at run time (`malloc`, `new`)"),
             (4.9, "global and static variables"),
             (5.6, "program code")]
    for y, t in notes:
        d.text(s, t, x + w + 0.3, y - 0.05, 5.8, 0.45, size=18)


def five_state(d, s):
    O = dict(fill="paleblue", shape="oval", size=20)
    d.box(s, 0.7, 1.85, 2.0, 0.85, "new", **O)
    d.box(s, 10.6, 1.85, 2.2, 0.85, "terminated", **O)
    d.box(s, 3.0, 3.35, 2.2, 0.85, "ready", **O)
    d.box(s, 8.1, 3.35, 2.2, 0.85, "running", fill="pale", shape="oval", size=20)
    d.box(s, 5.55, 5.05, 2.2, 0.85, "waiting", **O)
    d.arrow(s, 2.3, 2.65, 3.4, 3.4, "admitted", width=2, size=16, label_dx=-1.2, label_dy=-0.1)
    d.arrow(s, 9.9, 3.4, 11.0, 2.65, "exit", width=2, size=16, label_dx=0.9, label_dy=-0.1)
    d.arrow(s, 5.2, 3.6, 8.1, 3.6, "scheduler dispatch", width=2, size=16, label_dy=-0.45)
    d.arrow(s, 8.1, 3.97, 5.2, 3.97, "interrupt (time slice over)", width=2, size=16, label_dy=0.08)
    d.arrow(s, 8.7, 4.2, 7.5, 5.1, "I/O or event wait", width=2, size=16, label_dx=2.0, label_dy=-0.15)
    d.arrow(s, 5.8, 5.1, 4.6, 4.2, "I/O or event completion", width=2, size=16, label_dx=-2.2, label_dy=-0.15)


def seven_state(d, s):
    O = dict(shape="oval", size=17)
    d.box(s, 0.5, 2.0, 1.6, 0.75, "new", fill="paleblue", **O)
    d.box(s, 3.2, 2.0, 2.0, 0.75, "ready", fill="paleblue", **O)
    d.box(s, 7.6, 2.0, 2.0, 0.75, "running", fill="pale", **O)
    d.box(s, 11.2, 2.0, 1.6, 0.75, "exit", fill="paleblue", **O)
    d.box(s, 7.6, 3.75, 2.0, 0.75, "blocked", fill="paleblue", **O)
    d.box(s, 3.0, 5.4, 2.4, 0.75, "ready / suspend", fill="light", **O)
    d.box(s, 7.4, 5.4, 2.4, 0.75, "blocked / suspend", fill="light", **O)
    a = dict(width=1.8)
    t = dict(size=15)
    d.arrow(s, 2.1, 2.37, 3.2, 2.37, **a)
    d.text(s, "admit", 2.1, 1.9, 1.1, 0.4, align="c", **t)
    d.arrow(s, 5.2, 2.22, 7.6, 2.22, **a)
    d.text(s, "dispatch", 5.2, 1.75, 2.4, 0.4, align="c", **t)
    d.arrow(s, 7.6, 2.55, 5.2, 2.55, **a)
    d.text(s, "timeout", 5.2, 2.6, 2.4, 0.4, align="c", **t)
    d.arrow(s, 9.6, 2.37, 11.2, 2.37, **a)
    d.text(s, "release", 9.6, 1.9, 1.6, 0.4, align="c", **t)
    d.arrow(s, 8.6, 2.75, 8.6, 3.75, **a)
    d.text(s, "event wait", 8.75, 3.05, 2.0, 0.4, **t)
    d.arrow(s, 7.6, 4.05, 5.0, 2.75, **a)
    d.text(s, "event occurs", 4.3, 3.35, 2.2, 0.4, align="r", **t)
    d.arrow(s, 8.6, 4.5, 8.6, 5.4, **a)
    d.text(s, "suspend", 8.75, 4.75, 1.6, 0.4, **t)
    d.arrow(s, 7.4, 5.78, 5.4, 5.78, **a)
    d.text(s, "event occurs", 5.4, 5.8, 2.0, 0.4, align="c", **t)
    d.arrow(s, 3.9, 5.4, 3.9, 2.75, **a)
    d.text(s, "activate", 2.4, 3.9, 1.4, 0.4, align="r", **t)
    d.arrow(s, 4.5, 2.75, 4.5, 5.4, **a)
    d.text(s, "suspend", 4.6, 4.45, 1.4, 0.4, **t)
    d.text(s, "grey = suspended (swapped out to disk)", 9.0, 6.25, 4.0, 0.4, size=15, color=GREY)


def tree(d, s):
    B = dict(fill="white", size=16, font=MONO)
    d.box(s, 5.4, 1.8, 2.6, 0.65, "systemd  pid 1", fill="pale", size=16, font=MONO)
    kids = [("logind  pid 512", 0.8), ("sshd  pid 830", 4.3), ("kthreadd  pid 2", 9.0)]
    for t, x in kids:
        d.box(s, x, 3.0, 3.0, 0.65, t, **B)
        d.line(s, 6.7, 2.45, x + 1.5, 3.0, width=1.5)
    d.box(s, 4.3, 4.2, 3.0, 0.65, "sshd  pid 2201", **B); d.line(s, 5.8, 3.65, 5.8, 4.2)
    d.box(s, 4.3, 5.4, 3.0, 0.65, "bash  pid 2205", fill="paleblue", size=16, font=MONO); d.line(s, 5.8, 4.85, 5.8, 5.4)
    for t, x in [("ps  pid 2310", 8.2), ("vim  pid 2311", 10.3)]:
        d.box(s, x, 5.4, 2.0, 0.65, t, **B)
    d.line(s, 7.3, 5.72, 8.2, 5.72)
    d.box(s, 9.0, 4.2, 3.0, 0.65, "kworker ...", **B); d.line(s, 10.5, 3.65, 10.5, 4.2)


def ipc_models(d, s):
    for k, (title, x) in enumerate([("(a) shared memory", 0.9), ("(b) message passing", 7.0)]):
        d.text(s, title, x, 1.65, 5.4, 0.45, size=20, bold=True, align="c")
        d.box(s, x + 0.6, 2.25, 4.2, 0.7, "process A", fill="paleblue", size=18)
        d.box(s, x + 0.6, 3.65 if k == 0 else 3.25, 4.2, 0.7, "process B", fill="paleblue", size=18)
        d.box(s, x + 0.6, 4.95, 4.2, 0.75, "kernel", fill="light", size=18)
    d.box(s, 1.5, 2.95, 4.2, 0.7, "shared memory region", fill="pale", size=17)
    d.text(s, "A writes, B reads: no kernel call per message", 0.9, 5.85, 5.4, 0.5, size=16, align="c", color=GREY)
    d.box(s, 9.2, 5.07, 1.2, 0.5, "M", fill="pale", size=16, bold=True)
    d.arrow(s, 8.3, 2.95, 9.3, 5.07, width=1.8, label="send(M)", label_dx=-1.1, label_dy=0.15, size=15)
    d.arrow(s, 10.3, 5.07, 10.9, 3.95, width=1.8, label="receive(M)", label_dx=1.3, label_dy=0.2, size=15)
    d.text(s, "kernel copies each message: slower, but works across a network", 7.0, 5.85, 5.4, 0.5, size=16,
           align="c", color=GREY)


def pcb(d, s):
    fields = [("pointer  |  process state", "next PCB in queue; ready, running, ..."),
              ("process number (PID)", "unique id; also parent PID"),
              ("program counter", "address of the next instruction"),
              ("CPU registers", "accumulator, index, stack pointer, flags"),
              ("CPU-scheduling information", "priority, pointers to queues"),
              ("memory-management information", "base/limit, page or segment table"),
              ("accounting information", "CPU time used, time limits"),
              ("I/O status information", "devices allocated, list of open files")]
    x, w, h = 1.0, 4.9, 0.56
    for i, (f, note) in enumerate(fields):
        y = 1.75 + i * h
        d.box(s, x, y, w, h, f, fill="pale" if i in (0, 2) else "white", size=17)
        d.arrow(s, x + w + 0.1, y + h / 2, x + w + 0.7, y + h / 2, width=1.2, color="grey")
        d.text(s, note, x + w + 0.8, y + 0.07, 6.2, 0.45, size=17)


def ctx(d, s):
    xa, xb = 1.6, 11.7
    d.text(s, "process P0", xa - 1.0, 1.65, 2.0, 0.4, size=18, bold=True, align="c")
    d.text(s, "operating system", 4.6, 1.65, 4.2, 0.4, size=18, bold=True, align="c")
    d.text(s, "process P1", xb - 1.0, 1.65, 2.0, 0.4, size=18, bold=True, align="c")

    def run(x, y1, y2, active):
        d.line(s, x, y1, x, y2, color="accent" if active else "grey", width=6 if active else 1.5, dash=not active)
        left = x < 6
        d.text(s, "executing" if active else "idle", 0.25 if left else x + 0.15, (y1 + y2) / 2 - 0.2, 1.2, 0.4,
               size=15, color=ACCENT if active else GREY, align="r" if left else "l")
    for i, (t, y) in enumerate([("save state into PCB0", 2.8), ("reload state from PCB1", 3.33),
                                ("save state into PCB1", 4.55), ("reload state from PCB0", 5.08)]):
        d.box(s, 4.6, y, 4.2, 0.45, t, fill="paleblue", size=17)
    run(xa, 2.1, 2.75, True); run(xb, 2.1, 3.85, False)
    d.arrow(s, xa, 2.75, 4.6, 3.02, width=1.5)
    d.text(s, "interrupt or system call", 1.8, 2.2, 2.8, 0.4, size=15)
    d.arrow(s, 8.8, 3.55, xb, 3.85, width=1.5)
    run(xb, 3.85, 4.5, True); run(xa, 2.75, 5.55, False)
    d.arrow(s, xb, 4.5, 8.8, 4.77, width=1.5)
    d.text(s, "interrupt or system call", 8.9, 4.0, 2.8, 0.4, size=15, align="r")
    d.arrow(s, 4.6, 5.3, xa, 5.55, width=1.5)
    run(xa, 5.55, 6.2, True); run(xb, 4.5, 6.2, False)
    d.text(s, "overhead", 8.95, 3.0, 1.5, 0.4, size=16, color=ACCENT, bold=True)
    d.text(s, "overhead", 3.0, 4.75, 1.5, 0.4, size=16, color=ACCENT, bold=True, align="r")


def threads_fig(d, s):
    def proc(x, n, label):
        w = 1.55 * max(n, 3)
        d.box(s, x, 1.75, w + 0.3, 4.4, "", fill="none", line="grey")
        for i, t in enumerate(["code", "data", "files"]):
            d.box(s, x + 0.15 + i * w / 3, 1.95, w / 3, 0.6, t, fill="light", size=17)
        cw = w / n
        for k in range(n):
            cx = x + 0.15 + k * cw
            d.box(s, cx + 0.07, 2.75, cw - 0.14, 0.55, "registers", fill="paleblue", size=15)
            d.box(s, cx + 0.07, 3.3, cw - 0.14, 0.55, "stack", fill="paleblue", size=15)
            d.arrow(s, cx + cw / 2, 4.0, cx + cw / 2, 5.5, color="accent", width=3)
        d.text(s, label, x, 5.6, w + 0.3, 0.45, size=18, bold=True, align="c")
    proc(1.0, 1, "single-threaded process")
    proc(6.9, 3, "multithreaded process")
    d.text(s, "thread", 3.6, 4.5, 1.2, 0.4, size=16, color=ACCENT)


def server(d, s):
    d.box(s, 0.8, 3.0, 2.2, 1.0, "client", fill="paleblue", size=22)
    d.box(s, 5.5, 3.0, 2.4, 1.0, "server", fill="pale", size=22)
    d.box(s, 10.3, 3.0, 2.2, 1.0, "new thread", fill="light", size=22)
    d.arrow(s, 3.0, 3.5, 5.5, 3.5, "(1) request", width=2, size=18)
    d.arrow(s, 7.9, 3.5, 10.3, 3.5, "(2) create thread", width=2, size=18)
    d.arrow(s, 10.3, 3.85, 3.0, 3.85, width=1.5, dash=True)
    d.text(s, "(3) the thread serves the request", 7.0, 3.95, 3.3, 0.4, size=14, color=GREY)
    d.box(s, 5.1, 5.0, 3.2, 0.8, "(4) server resumes listening", fill="white", line="accent", size=18)
    d.arrow(s, 6.7, 4.0, 6.7, 5.0, width=2, both=True, color="accent")


def pool(d, s):
    d.box(s, 0.8, 2.6, 2.2, 1.4, "requests\narrive", fill="light", size=18)
    d.arrow(s, 3.0, 3.3, 3.7, 3.3, width=2)
    for k in range(5):
        d.box(s, 3.7 + k * 0.6, 2.95, 0.6, 0.7, f"r{k + 1}", fill="paleblue", size=14)
    d.text(s, "task queue", 3.7, 3.7, 3.0, 0.4, size=16, color=GREY, align="c")
    d.arrow(s, 6.7, 3.3, 7.5, 3.3, width=2)
    d.box(s, 7.5, 1.85, 4.9, 2.95, "", fill="none", line="grey")
    d.text(s, "pool of 4 threads (made at start-up)", 7.5, 1.9, 4.9, 0.4, size=16, align="c", color=GREY)
    for k in range(4):
        busy = k < 3
        d.box(s, 7.75 + k * 1.15, 2.65, 1.0, 1.6, "busy" if busy else "idle", fill="pale" if busy else "white",
              size=15)


def model(n_user, n_kernel, links):
    def draw(d, s, x, y, w, h):
        d.text(s, "user\nspace", x, y + 0.5, 1.2, 0.8, size=15, color=GREY)
        d.line(s, x, y + 1.95, x + w, y + 1.95, color="accent", width=1.5, dash=True)
        d.text(s, "kernel\nspace", x, y + 2.9, 1.2, 0.8, size=15, color=GREY)
        x0, w0 = x + 1.3, w - 1.3
        ux = [x0 + (k + 0.5) * w0 / n_user for k in range(n_user)]
        kx = [x0 + (k + 0.5) * w0 / n_kernel for k in range(n_kernel)]
        for a, b in links:
            d.line(s, ux[a], y + 1.15, kx[b], y + 2.95, width=1.5)
        for cx in ux:
            d.box(s, cx - 0.3, y + 0.55, 0.6, 0.6, "", fill="paleblue", shape="oval")
        for cx in kx:
            d.box(s, cx - 0.4, y + 2.95, 0.8, 0.8, "K", fill="pale", shape="oval", size=20, bold=True)
        d.text(s, "circles: user threads;  K: kernel threads", x, y + 3.95, w, 0.4, size=14, color=GREY, align="c")
    return draw


def burst(d, s):
    seq = [("CPU burst", "load, store,\nadd, read file"), ("I/O burst", "wait for I/O"),
           ("CPU burst", "store, increment,\nwrite file"), ("I/O burst", "wait for I/O"), ("CPU burst", "...")]
    for i, (k, t) in enumerate(seq):
        x = 0.8 + i * 2.4
        d.box(s, x, 2.0, 2.2, 1.2, t, fill="pale" if k.startswith("CPU") else "light", size=15)
        d.text(s, k, x, 3.25, 2.2, 0.4, size=16, bold=True, align="c")
        if i:
            d.arrow(s, x - 0.2, 2.6, x, 2.6, width=1.5)


def queues(d, s):
    d.box(s, 0.9, 1.9, 4.3, 0.6, "ready queue", fill="paleblue", size=18)
    d.arrow(s, 5.2, 2.2, 5.7, 2.2, width=2)
    d.box(s, 5.7, 1.85, 1.3, 0.7, "CPU", fill="accent", shape="oval", size=18, bold=True)
    d.arrow(s, 7.0, 2.2, 7.6, 2.2, width=2)
    d.text(s, "exit", 7.65, 2.0, 0.8, 0.4, size=16)
    d.line(s, 6.35, 2.55, 6.35, 5.75, width=1.5)
    rows = [(3.05, [("I/O request", "none", 4.65, 1.5), ("I/O queue", "paleblue", 2.95, 1.5), ("I/O", "light", 1.3, 1.4)]),
            (3.95, [("time slice expired", "none", 2.95, 3.2)]),
            (4.85, [("fork a child", "none", 4.65, 1.5), ("child executes", "light", 2.95, 1.5)]),
            (5.75, [("wait for an interrupt", "none", 4.65, 1.5), ("interrupt occurs", "light", 2.95, 1.5)])]
    for y, items in rows:
        d.arrow(s, 6.35, y, items[0][2] + items[0][3], y, width=1.5)
        for k, (t, f, x, w) in enumerate(items):
            oval = t in ("I/O", "child executes", "interrupt occurs")
            d.box(s, x, y - 0.3, w, 0.6, t, fill=f, line="none" if f == "none" else "black", size=14,
                  shape="oval" if oval else "rect")
            if k:
                px = items[k - 1][2]
                d.arrow(s, px, y, x + w, y, width=1.5)
        d.line(s, items[-1][2], y, 0.75, y, width=1.5)
    d.line(s, 0.75, 5.75, 0.75, 2.2, width=1.5)
    d.arrow(s, 0.75, 2.2, 0.9, 2.2, width=1.5)


def sched3(d, s):
    d.box(s, 0.6, 2.3, 1.5, 1.3, "job pool\n(disk)", fill="light", shape="can", size=16)
    d.box(s, 3.4, 2.65, 3.6, 0.6, "ready queue", fill="paleblue", size=18)
    d.box(s, 8.6, 2.45, 1.6, 1.0, "CPU", fill="accent", shape="oval", size=20, bold=True)
    d.arrow(s, 2.1, 2.95, 3.4, 2.95, width=2)
    d.arrow(s, 7.0, 2.95, 8.6, 2.95, width=2)
    d.arrow(s, 10.2, 2.95, 11.4, 2.95, width=2)
    d.text(s, "exit", 11.5, 2.75, 1.0, 0.4, size=18)
    d.box(s, 1.6, 1.75, 2.3, 0.5, "long-term", fill="white", line="accent", size=16, bold=True)
    d.box(s, 6.6, 1.75, 2.3, 0.5, "short-term", fill="white", line="accent", size=16, bold=True)
    d.box(s, 6.8, 4.3, 2.4, 0.6, "I/O waiting queue", fill="paleblue", size=16)
    d.line(s, 9.4, 3.45, 9.4, 4.6, width=1.5)
    d.arrow(s, 9.4, 4.6, 9.2, 4.6, width=1.5)
    d.line(s, 6.8, 4.6, 4.6, 4.6, width=1.5)
    d.arrow(s, 4.6, 4.6, 4.6, 3.25, width=1.5)
    d.text(s, "I/O done", 4.7, 4.15, 1.4, 0.4, size=14, color=GREY)
    d.box(s, 2.1, 5.4, 3.4, 0.7, "swapped-out processes\n(partly executed, on disk)", fill="light", size=14)
    d.arrow(s, 3.3, 5.4, 3.3, 3.25, width=1.5)
    d.arrow(s, 4.0, 3.25, 4.0, 5.4, width=1.5)
    d.text(s, "swap in", 2.2, 4.0, 1.1, 0.4, size=14, color=GREY, align="r")
    d.box(s, 5.9, 5.5, 2.6, 0.5, "medium-term", fill="white", line="accent", size=16, bold=True)
    d.line(s, 5.9, 5.75, 5.5, 5.75, color="accent", width=1.5)


# ---------------- small native diagrams for shared slides ----------------

def conc_small(s, x, y, w):
    tasks = ["T1", "T2", "T3", "T4"]
    fills = ["pale", "paleblue", "light", "white"]
    lab = 1.2
    u = (w - lab) / 12
    d.text(s, "concurrency: one core", x, y, 5, 0.35, size=14, bold=True)
    for k in range(12):
        t = tasks[k % 4]
        d.box(s, x + lab + k * u, y + 0.4, u, 0.45, t, fill=fills[k % 4], size=13)
    d.text(s, "core", x, y + 0.45, lab, 0.35, size=13, color=GREY)
    d.text(s, "parallelism: two cores", x, y + 1.0, 5, 0.35, size=14, bold=True)
    for c, row in enumerate([["T1", "T3"] * 3, ["T2", "T4"] * 3]):
        for k, t in enumerate(row):
            d.box(s, x + lab + k * 2 * u, y + 1.4 + c * 0.5, 2 * u, 0.45, t, fill=fills[tasks.index(t)], size=13)
        d.text(s, f"core {c + 1}", x, y + 1.45 + c * 0.5, lab, 0.35, size=13, color=GREY)
    d.arrow(s, x + lab, y + 2.45, x + w, y + 2.45, width=1.5)
    d.text(s, "time", x + w - 0.7, y + 2.47, 0.7, 0.3, size=12, color=GREY)


def mp_small(s, x, y):
    d.text(s, "Asymmetric", x, y, 3.4, 0.35, size=15, bold=True, align="c")
    d.box(s, x + 0.7, y + 0.45, 2.0, 0.65, "master CPU:\nscheduler, I/O", fill="accent", size=13)
    for k in range(3):
        d.box(s, x + 0.05 + k * 1.15, y + 1.7, 1.0, 0.45, f"CPU {k + 1}", fill="paleblue", size=13)
        d.arrow(s, x + 1.7, y + 1.1, x + 0.55 + k * 1.15, y + 1.7, width=1.2)
    d.text(s, "others run user code only", x, y + 2.25, 3.4, 0.35, size=13, align="c")
    x2 = x + 3.8
    d.text(s, "Symmetric (SMP)", x2, y, 3.6, 0.35, size=15, bold=True, align="c")
    d.box(s, x2 + 0.1, y + 0.45, 3.4, 0.45, "common ready queue", fill="paleblue", size=13)
    for k in range(4):
        cx = x2 + 0.1 + k * 0.87
        d.box(s, cx, y + 1.15, 0.78, 0.45, f"CPU {k}", fill="pale", size=13)
        d.arrow(s, cx + 0.39, y + 0.9, cx + 0.39, y + 1.15, width=1.2)
        d.box(s, cx, y + 1.85, 0.78, 0.4, "queue", fill="white", size=12)
        d.arrow(s, cx + 0.39, y + 1.85, cx + 0.39, y + 1.6, width=1.2)
    d.text(s, "or one private queue per CPU", x2, y + 2.3, 3.6, 0.35, size=13, align="c")


def periodic_small(s, x, y, w):
    u = w / 100
    p, t_, dl = 30, 10, 25
    base = y + 1.2
    d.line(s, x, base, x + 100 * u, base, width=2)
    for k in range(4):
        st = x + k * p * u
        d.box(s, st + 3 * u, base - 0.5, t_ * u, 0.5, "t", fill="pale", size=13)
        d.line(s, st, base - 0.95, st, base + 0.15, width=1.5)
        if k * p + dl <= 100:
            d.line(s, st + dl * u, base - 0.75, st + dl * u, base, color="accent", width=2, dash=True)
    d.text(s, "d", x + dl * u - 0.2, base - 1.1, 0.4, 0.35, size=14, color=ACCENT, bold=True, align="c")
    d.arrow(s, x, y + 0.15, x + p * u, y + 0.15, width=1.5, both=True)
    d.text(s, "period p", x + p * u + 0.1, y - 0.05, 1.3, 0.35, size=14)
    d.text(s, "time ->", x + w - 0.8, base + 0.05, 0.8, 0.3, size=12, color=GREY)


def tstates_small(s, x, y):
    O = dict(shape="oval", size=13, fill="paleblue")
    d.box(s, x, y + 0.7, 1.0, 0.5, "new", **O)
    d.box(s, x + 1.45, y + 0.7, 1.1, 0.5, "ready", **O)
    d.box(s, x + 3.15, y + 0.7, 1.25, 0.5, "running", fill="pale", shape="oval", size=13)
    d.box(s, x + 4.85, y + 0.7, 1.15, 0.5, "finished", **O)
    d.box(s, x + 2.3, y + 1.75, 1.25, 0.5, "blocked", **O)
    d.arrow(s, x + 1.0, y + 0.95, x + 1.45, y + 0.95, width=1.5)
    d.arrow(s, x + 2.55, y + 0.85, x + 3.15, y + 0.85, width=1.5)
    d.arrow(s, x + 3.15, y + 1.07, x + 2.55, y + 1.07, width=1.5)
    d.arrow(s, x + 4.4, y + 0.95, x + 4.85, y + 0.95, width=1.5)
    d.arrow(s, x + 3.6, y + 1.2, x + 3.3, y + 1.75, width=1.5)
    d.arrow(s, x + 2.5, y + 1.75, x + 2.1, y + 1.2, width=1.5)
    d.text(s, "spawn", x + 0.8, y + 0.35, 0.9, 0.3, size=12, align="c")
    d.text(s, "dispatch / preempt", x + 2.1, y + 0.35, 1.9, 0.3, size=12, align="c")
    d.text(s, "block", x + 3.6, y + 1.4, 0.8, 0.3, size=12)
    d.text(s, "unblock", x + 1.3, y + 1.4, 0.9, 0.3, size=12, align="r")


def latency_small(s, x, y, w):
    parts = [("event", 0.12, "white"), ("interrupt\nprocessing", 0.22, "light"),
             ("conflicts", 0.3, "paleblue"), ("dispatch", 0.36, "pale")]
    cx = x
    for t, f, fill in parts:
        d.box(s, cx, y + 0.55, f * w, 0.75, t, fill=fill, size=13)
        cx += f * w
    a = x + 0.34 * w
    d.arrow(s, a, y + 0.3, x + w, y + 0.3, width=1.8, both=True, color="accent")
    d.text(s, "dispatch latency", a, y - 0.1, x + w - a, 0.35, size=14, bold=True, align="c", color=ACCENT)
    d.text(s, "conflicts: pre-empt kernel code, release resources held by low-priority processes", x, y + 1.35, w,
           0.5, size=12, color=GREY)


def benefits_small(s, x, y, w):
    items = [("Responsiveness", "UI stays live while one thread blocks"),
             ("Resource sharing", "memory and files shared; no IPC"),
             ("Economy", "cheaper to create and switch"),
             ("Scalability", "threads run on many cores")]
    bw = (w - 0.3) / 4
    for i, (h_, t) in enumerate(items):
        d.box(s, x + i * (bw + 0.1), y, bw, 1.15, "", fill="paleblue" if i % 2 == 0 else "pale", line="none")
        d.text(s, h_, x + i * (bw + 0.1) + 0.08, y + 0.05, bw - 0.16, 0.35, size=15, bold=True)
        d.text(s, t, x + i * (bw + 0.1) + 0.08, y + 0.45, bw - 0.16, 0.7, size=13)


def mlq_fig(s, x, y):
    qs_ = [("system processes", "pale"), ("interactive processes", "paleblue"), ("interactive editing", "paleblue"),
           ("batch processes", "light"), ("student processes", "light")]
    d.text(s, "highest priority", x, y - 0.35, 3.5, 0.3, size=12, color=GREY)
    for k, (t, f) in enumerate(qs_):
        d.box(s, x, y + k * 0.5, 3.5, 0.42, t, fill=f, size=13)
        d.arrow(s, x + 3.5, y + k * 0.5 + 0.21, x + 4.1, y + 1.3, width=1.2)
    d.box(s, x + 4.1, y + 1.05, 1.0, 0.5, "CPU", fill="accent", shape="oval", size=13, bold=True)
    d.text(s, "lowest priority", x, y + 2.45, 3.5, 0.3, size=12, color=GREY)


def mlfq_fig(s, x, y):
    rows = [("Q0: RR, q = 4", "pale"), ("Q1: RR, q = 8", "paleblue"), ("Q2: FCFS", "light")]
    for k, (t, f) in enumerate(rows):
        d.box(s, x, y + k * 0.95, 2.8, 0.55, t, fill=f, size=14)
        if k < 2:
            d.arrow(s, x + 1.4, y + k * 0.95 + 0.55, x + 1.4, y + (k + 1) * 0.95, width=1.5)
            d.text(s, "whole quantum used: move down", x + 2.9, y + k * 0.95 + 0.55, 2.6, 0.35, size=12,
                   color=GREY)
    d.arrow(s, x - 0.6, y + 0.27, x, y + 0.27, width=1.5)
    d.text(s, "new", x - 0.65, y - 0.1, 0.6, 0.3, size=12)


def fork_tree(s, x, y):
    """for (i = 0; i < 3; i++) fork();  -> 8 processes; each child is labelled with the loop index of its fork."""
    nodes = {"P0": (x + 2.0, y), "C1 i=0": (x + 0.3, y + 0.75), "C2 i=1": (x + 2.0, y + 0.75),
             "C3 i=2": (x + 3.7, y + 0.75), "C4 i=1": (x - 0.3, y + 1.5), "C5 i=2": (x + 0.95, y + 1.5),
             "C6 i=2": (x + 2.2, y + 1.5), "C7 i=2": (x - 0.3, y + 2.25)}
    edges = [("P0", "C1 i=0"), ("P0", "C2 i=1"), ("P0", "C3 i=2"), ("C1 i=0", "C4 i=1"), ("C1 i=0", "C5 i=2"),
             ("C2 i=1", "C6 i=2"), ("C4 i=1", "C7 i=2")]
    for a, b in edges:
        (xa, ya), (xb, yb) = nodes[a], nodes[b]
        d.line(s, xa + 0.5, ya + 0.4, xb + 0.5, yb, width=1.2)
    for n, (nx, ny) in nodes.items():
        d.box(s, nx, ny, 1.0, 0.4, n, fill="pale" if n == "P0" else "white", size=12, font=MONO)


# ======================================================================
# slides
# ======================================================================
d.cover(["Processes: states, PCB, context switch", "Threads and multithreading models",
         "CPU scheduling: FCFS, SJF, SRTF, RR, priority, multilevel queues",
         "Multiprocessor and real-time scheduling (RM, EDF)", "From the lab: fork(), wait(), exec()"],
        notes="Unit 2: the largest unit, 10 lectures (lesson plan L5-L11). L5 process, states; L6 PCB, context switch, "
              "relationship; L7 threads; L8 objectives and schedulers; L9 criteria, pre-emption, FCFS; L10 SJF, SRTF, RR, "
              "priority; L11 multiprocessor, RM, EDF. Outcomes (CO2, CO3): draw the state diagram, explain the PCB and "
              "the context switch, compare thread models, distinguish the schedulers, solve scheduling numericals, "
              "test a real-time task set. More worked numericals: assignments/unit2.pdf.")

# ---------------- processes ----------------
d.statement("what is a process?", "A program on disk does nothing. Something must run it.",
            notes="Open the Task Manager or run `ps aux`: each line is a process.")

d.explain("Process: a program in execution", "A !!program!! is like a **recipe** printed in a book. It does nothing "
          "by itself.\nA !!process!! is a cook **using** the recipe: the cook has a place in the recipe (step 4), "
          "ingredients on the table and a hot pan.\nTwo cooks can follow one recipe at the same time: one program, "
          "two processes.", [
              "**process**: the program while it runs; the OS's **unit of work**; it is created, scheduled, ended",
              "!!program counter (PC)!!: address of the next instruction (the cook's place in the recipe)",
              "!!PID!!: process identifier, a unique number for each process",
              "**job**, **task** and **process** mean the same here",
          ], notes="Exam definition: a process is a program in execution; it is an active entity with a program counter "
                   "and a set of resources. Ask: open the same app twice: how many programs and processes? (1 and 2)")

s = slide("A process in memory; program vs process",
          notes="Silberschatz Fig 3.1 (stack grows down, heap grows up) and teacher slide 4 (a common 3-mark question).")
with d.region(s, 0.3, TOP + 0.1, 7.6, 4.9):
    memory(d, s)
d.text(s, "the program is only the **text** section; the process is all of it plus the CPU state", 0.4, 6.2, 7.4,
       0.6, size=15, align="c")
tbl(s, [["Program", "Process"], ["set of instructions", "instructions being executed"],
        ["**passive** entity", "**active** entity"], ["static object", "dynamic object"],
        ["on disk", "in main memory"], ["exists until deleted", "limited life"],
        ["needs no resources", "needs CPU, memory, I/O, files"]], 8.2, TOP + 0.1, [2.25, 2.45], rh=0.42, size=14)
d.bullet_block(s, ["A process has: code, **PC**, registers, stack, data, heap, open files",
                   "One program can run as **many processes** (three browser windows)"], 8.1, 4.3, 4.8, 2.5, size=15)

stack("Process states", five_state, 3.75, [
    "**new**: being created.  **ready**: waiting for the CPU.  **running**: executing",
    "**waiting** (blocked): waits for an event, e.g. I/O.  **terminated**: finished",
    "On one CPU only !!one process is running!!; many can be ready or waiting",
], [
    "In plain words: a clinic with **one doctor**. Desk = new, waiting room = ready, with the doctor = running, "
    "blood test = waiting, gone home = terminated",
    "After the test the patient goes back to the **waiting room**, not to the doctor",
], notes="Silberschatz Fig 3.2. Five-state model; names vary: waiting = blocked, terminated = exit. Exam trap: a waiting "
         "process would not use a free CPU; a ready one would.")

p_top, cr_top = credit_and_path(d, "Output of the command line tool named top.png")
s = slide("Process state transitions, and states on a real system",
          notes="Note: waiting -> running is NOT allowed; a process must go through ready. Linux shows ready and running "
                "both as R. Try `top` or `ps -eo pid,stat,cmd` in the lab (Assignment 1, Q5).")
tbl(s, [["Transition", "When it happens", "Who does it"],
        ["new -> ready", "process created and admitted", "long-term scheduler"],
        ["ready -> running", "chosen to run (**dispatch**)", "short-term scheduler"],
        ["running -> ready", "time slice over, or higher priority arrives", "interrupt, scheduler"],
        ["running -> waiting", "asks for I/O or waits for an event", "the process (system call)"],
        ["waiting -> ready", "I/O done or event occurs", "interrupt handler"],
        ["running -> terminated", "`exit()` or killed", "process / OS"]],
    0.5, TOP + 0.1, [2.2, 3.7, 2.3], rh=0.45, size=14, align="l")
d.text(s, "**waiting -> running** does not exist: after the event the process joins the **ready** queue",
       0.5, 4.5, 8.2, 0.7, size=15)
d.picture(s, p_top, 8.95, TOP + 0.1, 3.9, 2.9)
d.bullet_block(s, ["`top` on Linux: **Tasks** line counts running, sleeping (= waiting), stopped, **zombie**",
                   "Column **S**: R = running/ready, S = sleeping;  **PID** from the PCB"], 8.9, 4.2, 4.0, 2.6,
               size=14)
d._credit(s, cr_top)

stack("Suspended states (seven-state model)", seven_state, 4.35, [
    "**Suspend**: the **medium-term scheduler** swaps a process out to disk to free memory or improve the job mix; "
    "**activate** brings it back.  Grey states are on disk",
], notes="Stallings Fig 3.9b. A blocked process that is swapped out stays blocked-suspended until its event occurs.")

stack("Process relationship: the process tree", tree, 3.5, [
    "Every process is created by a **parent**; children of one parent are **siblings**",
    "Child **shares all, some or none** of the parent's resources",
    "Parent and child run **concurrently**, or the parent **waits** for the child",
], [
    "`fork()`: copy of the parent; the child continues **after** fork",
    "`exec()`: **replaces** the memory image with a new program",
    "`wait()`: the parent blocks until a child ends.  Windows: `CreateProcess()` = fork + exec",
], notes="Linux: `pstree -p` shows this. Every process has a PID and a PPID. Some ids here are examples. Teacher slide 7: "
         "fork copies the parent PCB into a new child PCB; exec replaces the child image.")

d.code("fork(), exec(), wait() and process termination", r"""pid_t pid = fork();
if (pid < 0) {           /* error */
  perror("fork");
} else if (pid == 0) {   /* child */
!!  execlp("ls", "ls", "-l", NULL);
} else {                 /* parent */
  wait(NULL);
  printf("child %d done\n", pid);
}""", side=["`fork()` returns **0** to the child, the **child's PID** to the parent, -1 on error",
            "The child becomes `ls -l`: this is how a **shell** runs a command",
            "Normal end: `exit(status)`; the parent collects it with `wait()`; the OS frees memory and files",
            "!!Zombie!!: child ended, parent has not called `wait()`; only the PCB entry remains",
            "!!Orphan!!: parent ended first; `init`/`systemd` adopts the child",
            "**Cascading termination**: some systems end all children with the parent"],
    notes="Silberschatz Fig 3.8. If exec succeeds it never returns. A parent may also abort a child that used too "
          "much or is no longer needed.")

stack("Cooperating processes and IPC (preview of Unit 3)", ipc_models, 3.4, [
    "**Independent**: shares no data, cannot affect others.  **Cooperating**: shares data or sends messages",
    "Why cooperate: information sharing, speed-up, modularity, convenience; needs !!IPC!! (inter-process "
    "communication)",
], [
    "**pipe**: one-way stream between related processes (`ls | wc -l`); **FIFO**: named pipe, unrelated processes",
    "**message queue**: kernel list found by an id; **direct** send(P, msg) vs **indirect** via a **mailbox**",
], notes="Teacher slides 29-38, Silberschatz Fig 3.12. Shared memory is faster after set-up; message passing is "
         "easier for small data and works across a network. Teacher's analogy for a pipe: a tap filling a bucket.")

# ---------------- PCB and context switch ----------------
stack("Process control block (PCB)", pcb, 4.3, [
    "A **data structure** the OS keeps for **every** process (also: task control block), found by its **PID**",
    "Created with the process, deleted when it ends; all PCBs form the !!process table!!",
], [
    "In plain words: the **patient file** in a hospital: any doctor who opens it knows where treatment stopped",
    "Linux: `struct task_struct` (state, pid, parent, prio, mm, files, thread) in `<linux/sched.h>`",
], notes="Teacher slides 8-11. In a 5-mark answer draw this box and write one line per field. Process privileges are "
         "sometimes listed too. Some fields change often (PC), some rarely (PID).")

stack("Context switch", ctx, 4.0, [
    "Switching the CPU from one process to another: **save** the old state into **its PCB**, **load** the new "
    "state from **its PCB**",
    "Caused by an **interrupt**, a **system call** or the end of a time slice; the basis of multitasking",
], [
    "In plain words: a **bookmark** in each of three books you read in turns",
    "Context-switch time is !!pure overhead!!: no useful work; a few microseconds",
], notes="Silberschatz Fig 3.4, teacher slides 18-19. Time depends on memory speed, number of registers, and hardware "
         "support (e.g. several register sets).")

qn, sw = 10, 1
s = slide("Context switch step by step; dispatcher and dispatch latency",
          notes="Silberschatz 3.2.3 and Fig 6.13 (simplified). Hidden costs: the cache and TLB of the new process are "
                "cold. Real-time systems need a pre-emptive kernel to keep the 'conflicts' phase short.")
d.bullet_block(s, [
    "Timer interrupt or system call: CPU enters **kernel mode**",
    "Save PC, registers, stack pointer of P0 in **PCB0**; set its state; queue it",
    "Scheduler picks P1; the !!dispatcher!! loads **PCB1**, switches the memory map",
    "Return to **user mode** and jump to P1's PC",
], 0.5, TOP + 0.05, 6.2, 2.6, size=15, numbered=True)
d.bullet_block(s, [
    "Exam trap: a !!mode switch!! (user -> kernel -> user, e.g. a system call) keeps the same process; a context "
    "switch changes the process",
    "A thread switch inside one process keeps the memory map: **cheaper**",
], 0.5, 3.85, 6.2, 1.6, size=15)
latency_small(s, 7.0, TOP + 0.45, 5.8)
d.text(s, "!!Dispatch latency!!: time to stop one process and start another", 7.0, 3.55, 5.8, 0.4, size=15)
tbl(s, [["Worked example", "overhead"],
        [f"q = {qn} ms, switch = {sw} ms:  {sw} / ({qn} + {sw})", f"**{100 * sw / (qn + sw):.2f} %**"],
        [f"q = 2 ms, switch = {sw} ms:  {sw} / (2 + {sw})", f"**{100 * sw / (2 + sw):.2f} %**"]],
    7.0, 4.05, [4.3, 1.5], rh=0.4, size=14)
d.text(s, "small q: better response, **more overhead**", 7.0, 5.3, 5.8, 0.35, size=14, align="c")
d.text(s, "Test yourself:  Where is the PC of a process kept while it is not running?   Quantum 4 ms, switch 0.5 ms: "
       "what fraction of CPU time is overhead?", 0.5, 5.75, W - 1.0, 0.9, size=15, color=ACCENT)
s.notes_slide.notes_text_frame.text += (f"  Answers: in its PCB; 0.5 / 4.5 = {100 * 0.5 / 4.5:.1f} %.")

# ---------------- threads ----------------
p_cook, cr_cook = credit_and_path(d, "Cooks in kitchen at Hotel Benjamin Franklin, Seattle, 1954.jpg")
d.explain("Can one process do two things at once? Threads", "A restaurant **kitchen** is the process: one set of "
          "shelves, one fridge, one order list.\nEach **cook** is a !!thread!!: each has a place in a recipe and own "
          "hands, but all share the kitchen.\nAdding a cook is cheaper than building a second kitchen.", [
              "**thread**: the basic unit of CPU use; one flow of control in a process; a !!lightweight process!!",
              "**shared**: code, data, heap, open files.  **own**: thread ID, PC, registers, stack",
              "!!TCB!! (thread control block): the small PCB of a thread",
              "Example: a word processor checks spelling while you type",
          ], path=p_cook, credit=cr_cook,
          notes="Lecture 7. If two cooks reach for the same pan at once there is trouble: the race condition of Unit 3.")

s = slide("Single-threaded and multithreaded processes; thread states",
          notes="Silberschatz Fig 4.1, Stallings 4.1. If a process is swapped out, all its threads go with it, because they "
                "share the address space: so there is no suspend state for a single thread.")
with d.region(s, 0.5, TOP, W - 1.0, 3.55):
    threads_fig(d, s)
d.bullet_block(s, ["Threads share **code, data, files**; each has its own **registers and stack**",
                   "A traditional (heavyweight) process has **one** thread",
                   "Thread states: as for a process; operations **spawn, block, unblock, finish**",
                   "**No suspend** state for one thread: swapping moves the whole process"], 0.6, 4.85, 6.1, 2.0,
               size=15, gap=3)
tstates_small(s, 6.9, 4.55)

s = slide("Program vs process vs thread; benefits of threads",
          notes="Answers both 'program vs process' and 'process vs thread'. Solaris: creating a process is about 30x "
                "slower than a thread; a switch about 5x. Silberschatz 4.1.2: the four benefits (4 marks).")
tbl(s, [["", "Program", "Process", "Thread"],
        ["what it is", "file of instructions", "program in execution", "flow of control in a process"],
        ["memory", "on disk only", "own address space", "shares the process's space"],
        ["own parts", "code, static data", "PCB, memory, files", "TCB: PC, registers, stack"],
        ["create / switch", "-", "**slow**", "**fast**"],
        ["communication", "-", "IPC (pipes, messages)", "shared memory"],
        ["a crash affects", "-", "that process only", "the whole process"],
        ["example", "`/usr/bin/firefox`", "one Firefox window", "the tab that plays a video"]],
    0.9, TOP + 0.05, [2.2, 2.7, 3.1, 3.5], rh=0.42, size=14)
benefits_small(s, 0.9, 5.2, 11.5)
d.text(s, "Benefits of threads", 0.9, 4.82, 4, 0.35, size=14, bold=True, color=GREY)

s = slide("Threads in a server: one thread per request, or a thread pool",
          notes="Silberschatz Fig 4.2 and 4.5.1. Creating a process per request would be much slower. Without a bound, a "
                "flood of requests could create thousands of threads and run the system out of memory.")
with d.region(s, 0.5, TOP, W - 1.0, 2.15):
    server(d, s)
with d.region(s, 0.5, 3.45, W - 1.0, 2.35):
    pool(d, s)
d.bullet_block(s, ["**Thread per request**: never stops accepting clients, but creates a thread for every request",
                   "Java `Executors.newFixedThreadPool(4)`; web servers; Android"], 0.6, 5.9, 5.95, 1.0, size=14,
               gap=2)
d.bullet_block(s, ["A !!thread pool!! makes N threads once; each takes the next task from the queue",
                   "Faster (no creation per request); the number of threads is **bounded**"], 6.8, 5.9, 5.95, 1.0,
               size=14, gap=2)

amdahl = lambda S, N: 1 / (S + (1 - S) / N)
assert round(amdahl(0.25, 2), 2) == 1.6 and round(amdahl(0.25, 4), 2) == 2.29
cores = list(range(1, 17))
fig, ax = plt.subplots(figsize=(5.6, 3.4), dpi=150)
ax.plot(cores, cores, color="#bbbbbb", linewidth=1.5, linestyle="--", label="ideal")
for S_, col in [(0.05, "#3B6EA8"), (0.25, "#F06E6E"), (0.5, "#333333")]:
    ax.plot(cores, [amdahl(S_, n) for n in cores], color=col, linewidth=2.2, label=f"S = {int(S_ * 100)} %")
ax.set_xlabel("cores N"); ax.set_ylabel("speed-up"); ax.set_ylim(0, 16.5)
ax.grid(axis="y", color="#e5e5e5", linewidth=0.8); ax.legend(frameon=False, fontsize=11, loc="upper left")
fig.tight_layout()
APNG = ASSETS / "unit2_amdahl.png"
fig.savefig(APNG); plt.close(fig)
p_die, cr_die = credit_and_path(d, "Intel i5-2500 40X (49703147742).jpg")
s = slide("Concurrency, parallelism and Amdahl's law",
          notes="Silberschatz Fig 4.3, 4.4 and 4.2 (Amdahl). A single core gives concurrency only; parallelism needs more "
                "cores. The serial part S sets the limit 1/S.")
conc_small(s, 0.6, TOP, W - 1.2)
d.text(s, "!!concurrency!!: all tasks make progress by taking turns.  !!parallelism!!: tasks run at the same instant", 0.6, TOP + 2.55, W - 1.2, 0.35, size=14, align="c")
d.bullet_block(s, ["!!Amdahl's law!!: speed-up <= 1 / (S + (1 - S) / N)",
                   "S = serial part, N = cores",
                   f"S = 0.25, N = 2: 1 / (0.25 + 0.375) = **{amdahl(0.25, 2):.2f}**",
                   f"N = 4: **{amdahl(0.25, 4):.2f}**;  N -> infinity: 1 / S = **4**"], 0.5, 4.05, 4.4, 2.8, size=14,
               gap=2)
d.picture(s, APNG, 5.0, 4.0, 4.1, 2.75)
d.picture(s, p_die, 9.3, 4.15, 3.6, 2.0)
d.text(s, "four cores on one chip (Intel Core i5-2500 die)", 9.3, 6.2, 3.6, 0.35, size=12, color=GREY, align="c")
d._credit(s, cr_die)

d.table("User-level vs kernel-level threads", [
    ["Basis", "User-level threads (ULT)", "Kernel-level threads (KLT)"],
    ["managed by", "a **thread library** in user space", "the OS **kernel**"],
    ["kernel aware?", "no", "yes; the kernel schedules each thread"],
    ["create / switch", "fast: **no kernel call**", "slower: each operation is a **system call**"],
    ["blocking system call", "**blocks the whole process**", "blocks only that thread"],
    ["multiprocessor use", "no", "yes: threads run in parallel"],
    ["portability", "runs on any OS", "OS-specific"],
    ["examples", "Java green threads, early Solaris", "Windows, Linux, macOS"],
], col_w=[2.8, 4.6, 4.6], size=15,
    note="the link between user threads and kernel threads is the **multithreading model** (next slide)",
    notes="3-mark or 5-mark comparison question.")

s = d.panels("Multithreading models", [
    dict(head="Many-to-one", draw=lambda d_, s_: model(4, 1, [(0, 0), (1, 0), (2, 0), (3, 0)])(d_, s_, 0.5, 1.2, 4.0, 4.4),
         vh=2.8, items=["**Many** user threads -> **one** kernel thread", "Fast management in user space",
                        "One blocking call **blocks all**; no parallelism", "Solaris **green threads**, early Java"]),
    dict(head="One-to-one", draw=lambda d_, s_: model(4, 4, [(0, 0), (1, 1), (2, 2), (3, 3)])(d_, s_, 0.5, 1.2, 4.0, 4.4),
         vh=2.8, items=["**Each** user thread -> **its own** kernel thread", "A block stops one thread; runs in **parallel**",
                        "Cost: one kernel thread each", "**Linux**, **Windows** (most common)"]),
    dict(head="Many-to-many", draw=lambda d_, s_: model(4, 3, [(0, 0), (1, 0), (1, 1), (2, 1), (2, 2), (3, 2)])(
        d_, s_, 0.5, 1.2, 4.0, 4.4), vh=2.8,
         items=["**Many** user -> **same or fewer** kernel threads", "Parallel; a block does not stop all",
                "**Two-level**: may also bind 1:1", "Old Solaris, Windows ThreadFiber"]),
], notes="In plain words: a bank. Customers are user threads, clerks are kernel threads. One clerk for all = many-to-one; "
         "a clerk each = one-to-one; a shared pool of clerks = many-to-many. Most OS moved to one-to-one.")
d.text(s, "In plain words: customers (user threads) and bank clerks (kernel threads): one clerk for all, a clerk "
       "each, or a shared pool", 0.5, 6.45, W - 1.0, 0.4, size=14, align="c", color=ACCENT)

s = slide("Thread libraries: Pthreads and Java",
          notes="Silberschatz 4.4. On Linux each pthread is a kernel thread (one-to-one); the JVM maps each Java thread "
                "onto an OS thread. Windows: CreateThread() / WaitForSingleObject(). Exam trap: t.run() runs the code in "
                "the CURRENT thread; only t.start() makes a new one. Android: long work on the main thread freezes the "
                "screen ('App not responding' after about 5 s).")
d.text(s, "POSIX Pthreads (C)", 0.5, TOP, 6.0, 0.35, size=15, bold=True)
codebox(s, r"""#include <pthread.h>
#include <stdio.h>
void *work(void *arg) {
  printf("thread %ld\n", (long)arg);
  return NULL;
}
int main(void) {
  pthread_t t[3];
  for (long i = 0; i < 3; i++)
    pthread_create(&t[i], NULL, work, (void *)i);
  for (int i = 0; i < 3; i++)
    pthread_join(t[i], NULL);
}""", 0.5, TOP + 0.4, 6.0, size=13)
d.text(s, "Java threads", 6.8, TOP, 6.0, 0.35, size=15, bold=True)
codebox(s, r"""class Worker implements Runnable {
  public void run() {
    System.out.println("worker");
  }
}
public class Main {
  public static void main(String[] a)
      throws InterruptedException {
    Thread t = new Thread(new Worker());
    t.start();   // new thread calls run()
    t.join();    // wait for it to end
  }
}""", 6.8, TOP + 0.4, 6.0, size=13)
d.bullet_block(s, ["`pthread_create()` starts a thread; `pthread_join()` waits (like `wait()`); compile with "
                   "`gcc t.c -pthread`; output order **varies**",
                   "Java: `start()` creates the thread, `join()` waits; calling `run()` directly does **not** "
                   "create one.  Windows: `CreateThread()`"], 0.5, 5.15, W - 1.0, 1.7, size=15, gap=3)

d.quiz("Test yourself: processes and threads", [
    (1, "Which parts does each thread have for itself, and which parts do threads of one process share?"),
    (2, "In the many-to-one model one thread calls a blocking `read()`. What happens to the other threads? Why?"),
    (3, "A program is 20 % serial. What is the best speed-up on 4 cores? What is the limit with many cores?"),
], notes=f"1. Own: thread ID, PC, registers, stack. Shared: code, data, heap, open files. 2. All block: the kernel "
         f"sees only one thread. 3. 1 / (0.2 + 0.8/4) = {amdahl(0.2, 4):.2f}; limit 1 / 0.2 = 5.")

# ---------------- scheduling ----------------
d.explain("Who gets the CPU next? CPU scheduling", "A doctor's **receptionist** decides which patient goes in "
          "next. Should it be the one who came first? The one with the quickest problem? The emergency?\n"
          "The OS has the same job: many processes are **ready**, one CPU is free. The rule it uses is the "
          "!!scheduling algorithm!!.", [
              "!!CPU scheduler!! (short-term scheduler): picks the next process from the **ready queue**",
              "**dispatcher**: gives the CPU to that process",
              "goal of multiprogramming: keep the **CPU busy** all the time",
              "**pre-emptive**: the OS may take the CPU away; **non-pre-emptive**: it may not",
          ], notes="Lecture 8: process scheduling.")

bx = [0.5 + 0.06 * k for k in range(0, 260)]
fig, ax = plt.subplots(figsize=(5.4, 3.0), dpi=150)
ax.plot(bx, [math.exp(-x / 3.5) + 0.12 * math.exp(-((x - 9) / 4) ** 2) for x in bx], color="#3B6EA8", linewidth=2.2)
ax.set_xlabel("CPU burst length (ms)"); ax.set_ylabel("how often"); ax.set_yticks([])
ax.set_title("shape only: many short bursts, a few long ones", fontsize=11, loc="left", color="#555555")
fig.tight_layout()
HPNG = ASSETS / "unit2_bursts.png"
fig.savefig(HPNG); plt.close(fig)
s = slide("CPU-I/O burst cycle: CPU-bound and I/O-bound processes",
          notes="Silberschatz Fig 6.1 and 6.2 (the curve shows the typical shape, not measured data). A good mix of "
                "CPU-bound and I/O-bound jobs keeps both the CPU and the devices busy: this is the job of the long-term "
                "scheduler.")
with d.region(s, 0.5, TOP, W - 1.0, 1.9):
    burst(d, s)
d.bullet_block(s, ["A process alternates **CPU bursts** and **I/O bursts**",
                   "!!CPU-bound!!: few, **long** CPU bursts (video encoding, compiling)",
                   "!!I/O-bound!!: many **short** CPU bursts (text editor, web server)",
                   "Most bursts are short, so the scheduler should let short bursts through quickly",
                   "Only CPU-bound jobs: devices idle.  Only I/O-bound jobs: CPU idle"], 0.5, 3.3, 6.5, 3.5, size=15)
d.picture(s, HPNG, 7.2, 3.25, 5.6, 3.2)

stack("Schedulers: where the three schedulers act", sched3, 3.7, [
    "!!Long-term!! (job scheduler): job pool -> memory; controls the **degree of multiprogramming**; aims for a "
    "good mix; runs **rarely**",
    "!!Short-term!! (CPU scheduler): ready queue -> CPU; runs **very often** (~100 ms), must be **fast**",
], [
    "!!Medium-term!!: **swaps out** a partly-run process and later swaps it in; **reduces** multiprogramming",
    "Time-sharing systems (UNIX, Windows) have almost no long-term scheduler",
], notes="Teacher slides 13-17. If the short-term scheduler takes 10 ms to pick a 100 ms process, 10/110 = 9 % of the "
         "CPU is lost.")

s = slide("Scheduling queues; comparing the three schedulers",
          notes="Silberschatz Fig 3.6 (rectangles = queues, ovals = resources); teacher slide 12: job queue, ready queue, "
                "device queues. 10-mark question: explain the three schedulers with a diagram and compare them.")
with d.region(s, 0.4, TOP, 6.7, 4.3):
    queues(d, s)
d.bullet_block(s, ["**Job queue**: all processes.  **Ready queue**: in memory, ready",
                   "**Device queues**: waiting for an I/O device; a process **migrates** between queues"],
               0.4, 5.6, 6.7, 1.3, size=14, gap=2)
tbl(s, [["", "Long-term", "Short-term", "Medium-term"],
        ["also called", "job scheduler", "CPU scheduler", "swapper"],
        ["moves", "new -> ready", "ready -> running", "memory <-> disk"],
        ["speed", "slowest", "fastest", "medium"],
        ["runs", "rarely", "very often", "sometimes"],
        ["multi-programming", "controls it", "little control", "reduces it"],
        ["time-sharing OS", "minimal", "always", "often"]], 7.3, TOP + 0.1, [1.5, 1.35, 1.35, 1.35], rh=0.55,
    size=13)

s = slide("Scheduling objectives, criteria and formulas",
          notes="Teacher slide 21. Write the formulas at the top of every scheduling answer. Objectives conflict: a short "
                "quantum improves response time but costs throughput (more switches).")
tbl(s, [["Criterion", "Meaning", "Goal"],
        ["CPU utilisation", "% of time the CPU is busy (40 % light to 90 % heavy load)", "max"],
        ["Throughput", "processes completed per unit time", "max"],
        ["Turnaround time (TAT)", "submission to completion", "min"],
        ["Waiting time (WT)", "total time spent in the ready queue", "min"],
        ["Response time (RT)", "submission to first run", "min"]], 0.5, TOP + 0.05, [2.6, 5.6, 0.8], rh=0.4,
    size=14, align="l")
d.bullet_block(s, ["Other objectives: **fairness** (no starvation), **predictability**, respect **priorities**, "
                   "balance resource use"], 9.7, TOP, 3.2, 2.4, size=14)
busy = sum(b - a for n, a, b in SJF["slots"] if n)
end = SJF["slots"][-1][2]
assert (busy, end) == (30, 31)
d.bullet_block(s, ["**CT** = completion time;  **TAT = CT - AT**;  **WT = TAT - BT**",
                   "**RT** = first run - AT;  for non-pre-emptive algorithms **RT = WT**",
                   "**Throughput** = processes / total time;  **utilisation** = busy / total"], 0.5, 3.75, 6.3, 2.8,
               size=15)
tbl(s, [["Worked: SJF example (next slides)", ""], ["busy time (CPU idle 0-1)", f"{busy}"],
        ["total time", f"{end}"], ["utilisation", f"{busy}/{end} = **{100 * busy / end:.1f} %**"],
        ["throughput", f"5/{end} = **{5 / end:.3f}** per unit"]], 7.1, 3.8, [3.6, 2.2], rh=0.42, size=14)

d.two_col("Pre-emptive vs non-pre-emptive; when the scheduler runs", "Non-pre-emptive", [
    "The process **keeps** the CPU until it ends or blocks",
    "Simple; no extra context switches; a long job can hold up short ones",
    "FCFS, SJF, non-pre-emptive priority, HRRN",
    "Scheduler runs when a process goes **running -> waiting** (1) or **terminates** (4)",
], "Pre-emptive", [
    "The OS can **take the CPU away** (timer, new arrival)",
    "Better response; needed for time-sharing; shared data needs care",
    "SRTF, RR, pre-emptive priority, MLFQ",
    "Also when a process goes **running -> ready** (2) or **waiting -> ready** (3)",
], takeaway="Windows (since 95), Linux and macOS are all **pre-emptive**",
    notes="Silberschatz 6.1.3: the four cases.")

# ---------------- algorithms ----------------
CV1 = schedule([("P1", 0, 24), ("P2", 0, 3), ("P3", 0, 3)], "fcfs")
CV2 = schedule([("P2", 0, 3), ("P3", 0, 3), ("P1", 0, 24)], "fcfs")
assert (CV1["avg_wt"], CV2["avg_wt"]) == (17, 3)
p_q, cr_q = credit_and_path(d, "Ticket Queue - Bharatpur Junction Railway Station - India (4609964299).jpg")
s = slide("First-come, first-served (FCFS) and the convoy effect",
          notes="Ties in arrival: take the lower process number. Silberschatz example: same processes, different order: "
                "average waiting 17 ms vs 3 ms. This is why SJF exists.")
d.bullet_block(s, ["The process that **arrives first** runs first; ready queue = **FIFO**",
                   "**Non-pre-emptive**; simple, easy to program",
                   "Cons: long average waiting time; bad for time-sharing",
                   "!!Convoy effect!!: short processes stuck behind one long one",
                   "In plain words: the **ticket counter** queue"], 0.5, TOP, 4.6, 3.3, size=15)
d.picture(s, p_q, 0.5, 4.5, 4.6, 2.3)
for k, (res, lab) in enumerate([(CV1, "order P1, P2, P3  (P1 = 24 ms, P2 = P3 = 3 ms, all arrive at 0)"),
                                (CV2, "order P2, P3, P1")]):
    y_ = TOP + 0.6 + k * 2.3
    gantt_row(s, res["slots"], 5.4, y_, 7.4, h=0.6, label=lab, size=14, colors={"P1": "pale", "P2": "paleblue",
                                                                                "P3": "paleblue"})
    w_ = [r["wt"] for r in res["rows"]]
    d.text(s, f"WT = {' + '.join(map(str, w_))} -> average = !!{num(sum(w_) / 3)} ms!!", 5.4, y_ + 0.95, 7.4, 0.35,
           size=15)
d.text(s, "same processes, other order: the average waiting time drops from 17 to 3", 5.4, 5.6, 7.4, 0.6,
       size=15, align="c")
d._credit(s, cr_q)

gantt_solution("FCFS example (teacher slide 20): solution", FCFS, ["at", "bt", "ct", "tat", "wt"],
               notes="Teacher slides 20-21. Run in arrival order. Let the class try before showing the Gantt chart.")

tau, alpha, actual = [10], 0.5, [6, 4, 6, 4, 13, 13, 13]
for t_ in actual:
    tau.append(alpha * t_ + (1 - alpha) * tau[-1])
s = slide("Shortest job first (SJF) and predicting the next burst",
          notes="Proof idea for optimality: moving a short job before a long one reduces the short job's wait more than it "
                "increases the long one's. Silberschatz Fig 6.3: a = 0 ignores recent history; a = 1 uses only the "
                "last burst.")
d.bullet_block(s, ["Run the process with the **smallest next CPU burst**; ties: FCFS",
                   "**Non-pre-emptive** (pre-emptive version: SRTF)",
                   "!!Optimal!!: minimum average waiting time",
                   "Problem: the next burst is **not known**; long jobs may **starve**",
                   "In plain words: the **express lane** for shoppers with few items"], 0.5, TOP, 5.4, 4.0, size=15)
tbl(s, [["burst n", *[str(k) for k in range(len(actual) + 1)]], ["actual t(n)", *map(str, actual), ""],
        ["predicted tau(n)", *[num(x) for x in tau]]], 6.1, TOP + 0.3, [1.9] + [0.6] * (len(actual) + 1), rh=0.45,
    size=14, hl={(2, None)})
d.text(s, "**tau(n+1) = a t(n) + (1 - a) tau(n)**  (exponential average)\n"
       f"a = {alpha}, tau(0) = {tau[0]}:  tau(1) = 0.5 x 6 + 0.5 x 10 = !!{num(tau[1])}!!;  "
       f"tau(2) = 0.5 x 4 + 0.5 x {num(tau[1])} = !!{num(tau[2])}!!", 6.1, 2.95, 6.8, 1.0, size=15)
d.text(s, "This is how SJF is approximated in practice.", 6.1, 4.0, 6.8, 0.4, size=14, color=GREY)

gantt_solution("SJF example (teacher slide 22): solution", SJF, ["at", "bt", "ct", "tat", "wt"],
               given="The first process arrives at time 1: the CPU is **idle** from 0 to 1",
               notes="CPU idle from 0 to 1. At 8: ready P2(3), P3(2) -> P3. At 10: P2(3), P4(10), P5(8) -> P2. "
                     "At 13: P5(8) before P4(10).")

ev_rows = [["time", "arrives", "remaining (ready + running)", "runs"]]
for t_, new, remd, chosen in SRTF["events"]:
    ev_rows.append([str(t_), ", ".join(new) or "-", "  ".join(f"{k}={v}" for k, v in remd.items()) or "-",
                    chosen or "idle"])
s = slide("Shortest remaining time first (SRTF): decisions at each event",
          notes="Also called shortest remaining time next. Pick the smallest remaining time; ties go to the earlier arrival "
                "(t=7: P2 and P5 both have 3).")
d.bullet_block(s, ["**Pre-emptive SJF**",
                   "At every **arrival** and every **completion**: compare the new burst with the **remaining time** "
                   "of the running process",
                   "Shorter newcomer: **pre-empt**",
                   "Lower average WT than SJF; more switches"], 0.5, TOP, 4.3, 5.0, size=15)
tbl(s, ev_rows, 5.0, TOP + 0.05, [0.8, 1.1, 5.0, 0.9], rh=min(0.42, 5.5 / len(ev_rows)), size=13,
    hl={(i, 3) for i in range(1, len(ev_rows))})

gantt_solution("SRTF example (teacher slide 23): solution", SRTF, ["at", "bt", "ct", "tat", "wt", "rt"],
               notes="Teacher slide 23. The teacher's Gantt splits P3 at 3 (a decision point); same schedule. Note: the "
                     "teacher's RT column gives the time of first run (0, 1, 2, 4, 10, 5); here RT = first run - arrival, "
                     f"the textbook definition. Average RT = {num(SRTF['avg_rt'])}.")

qs = list(range(1, 13))
qr = [schedule(RR_SET, "rr", q=k) for k in qs]
fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.3), dpi=150)
for a, vals, ttl in [(ax[0], [r["avg_tat"] for r in qr], "average turnaround time"),
                     (ax[1], [r["switches"] for r in qr], "number of context switches")]:
    a.plot(qs, vals, color="#3B6EA8", linewidth=2, marker="o", markersize=6)
    a.set_title(ttl, fontsize=15, loc="left")
    a.set_xlabel("time quantum q")
    a.set_xticks(qs)
    a.grid(axis="y", color="#e5e5e5", linewidth=0.8)
    a.axvline(4, color="#F06E6E", linewidth=1.2, linestyle="--")
    k = vals[3]
    a.annotate(f"q = 4: {num(k)}", (4, k), xytext=(8, 12), textcoords="offset points", fontsize=12)
fig.tight_layout()
QPNG = ASSETS / "unit2_quantum.png"
fig.savefig(QPNG); plt.close(fig)
qbig = schedule(RR_SET, "rr", q=100)
assert ct(qbig) == ct(schedule(RR_SET, "fcfs"))
s = slide("Round robin (RR) and the choice of time quantum",
          notes="Rule used in all our examples: at the same instant, a new arrival enters the queue before the process whose "
                "quantum just ended (same as teacher slide 25). Chart computed for the teacher's RR set; with q >= 6 (the "
                "longest burst) RR gives exactly the FCFS schedule.")
d.bullet_block(s, ["For **time-sharing**: each process gets a **time quantum** q (10-100 ms), then goes to the "
                   "**tail** of the ready queue",
                   "New arrivals join the tail **before** the pre-empted process",
                   "No process waits more than **(n - 1) q**; **no starvation**",
                   "In plain words: children taking **turns** on one swing"], 0.5, TOP, 12.3, 2.0, size=15, gap=2)
d.picture(s, QPNG, 0.8, 2.5, 11.7, 3.8)
d.text(s, "small q: many switches (overhead).  large q: RR becomes !!FCFS!!.  rule of thumb: 80 % of bursts < q",
       0.5, 6.35, W - 1.0, 0.45, size=15, align="c")

tr_rows = [["time", "runs", "queue after dispatch"]]
for t_, n, qu in RR["trace"]:
    tr_rows.append([str(t_), n, " ".join(qu) or "-"])
gantt_solution("RR (q = 4) example (teacher slides 24-25): solution", RR, ["at", "bt", "ct", "tat", "wt", "rt"],
               side=tr_rows, side_w=[0.7, 0.7, 2.4],
               notes=f"Write the queue at each dispatch. At 4: P2-P5 have arrived (P5 exactly at 4), so the queue is "
                     f"P2 P3 P4 P5 and then P1 goes to the tail. Context switches: {RR['switches']}.")

s = slide("Priority scheduling: starvation and aging",
          notes=f"Always state the convention: here a smaller number = higher priority, as in the teacher's notes. Aging "
                f"rule in the simulator: the priority number drops by 1 for every {AGE_EVERY} units of waiting. At t = 9 "
                f"PL has waited 9 units: 5 - 3 = 2, equal to H4, and PL arrived first. Full working: assignment Q.")
d.bullet_block(s, ["The CPU goes to the **highest priority**; here !!smaller number = higher priority!!",
                   "**Non-pre-emptive** or **pre-emptive**; SJF = priority with priority = next burst",
                   "!!Starvation!!: a low-priority process may wait for ever",
                   f"!!Aging!!: raise the priority of a waiting process (here: number - 1 every {AGE_EVERY} units)",
                   "In plain words: hospital **triage**, but nobody waits for ever"], 0.5, TOP, 5.0, 4.6, size=15)
d.text(s, "PL (priority 5, burst 4) and a stream of H jobs (priority 2, burst 3)", 5.8, TOP, 7.0, 0.4, size=14,
       color=GREY)
gantt_row(s, AG0["slots"], 5.8, TOP + 0.9, 7.0, h=0.5, label="without aging", size=13)
gantt_row(s, AG1["slots"], 5.8, TOP + 2.2, 7.0, h=0.5, label=f"with aging (every {AGE_EVERY} units)", size=13)
d.text(s, f"PL waits **{AG0['rows'][0]['wt']}** units without aging, **{AG1['rows'][0]['wt']}** with aging",
       5.8, TOP + 3.1, 7.0, 0.4, size=15, align="c")

gantt_solution("Non-pre-emptive priority (teacher slides 26-27): solution", PRIO,
               ["pr", "at", "bt", "ct", "tat", "wt", "rt"],
               notes="At 3: ready P2(6), P3(3) -> P3. At 7: P2(6), P4(5), P6(4), P5(7), P7(10) -> P6, then P4, P2, P5, P7. "
                     "Teacher's slide 27 shows WT 18 for P7, but TAT 30 - BT 10 = 20; its RT column is the time of first "
                     "run, not first run - AT.")
gantt_solution("Pre-emptive priority (teacher slide 28): solution", PPRIO, ["pr", "at", "bt", "ct", "tat", "wt", "rt"],
               notes="Each arrival with a smaller number pre-empts: P2 at 1, P3 at 2. P5 (4) runs 5-10, then P4 (5), "
                     "P2 (6), P7 (9), P6 (10).")

s = slide("Multilevel queue, multilevel feedback queue, HRRN",
          notes="Silberschatz 6.3.5-6.3.6, Stallings 9.2 (HRRN). Worked MLFQ and HRRN examples with every step: "
                "assignments/unit2.pdf.")
d.text(s, "Multilevel queue", 0.5, TOP, 6.0, 0.35, size=16, bold=True)
mlq_fig(s, 0.6, TOP + 0.85)
d.bullet_block(s, ["Separate queues, **fixed** by process type; each queue has its own algorithm",
                   "Higher queue always first (or time slices, e.g. 80 % / 20 %)"], 0.5, 4.85, 6.0, 1.1, size=14)
d.text(s, "Multilevel feedback queue (MLFQ)", 6.8, TOP, 6.0, 0.35, size=16, bold=True)
mlfq_fig(s, 7.4, TOP + 0.7)
d.bullet_block(s, ["Processes **move** between queues: CPU hogs sink, short and I/O-bound jobs stay on top",
                   "Aging: move a long-waiting process **up**",
                   f"Example A(0, 20), B(3, 6), C(8, 3), D(14, 10): C ends at {MLQ_CT['C']}, B at {MLQ_CT['B']}, "
                   f"D at {MLQ_CT['D']}, A at {MLQ_CT['A']}"], 6.8, 4.45, 6.0, 1.5, size=14, gap=2)
d.text(s, "!!HRRN!! (highest response ratio next): non-pre-emptive; pick the largest **(W + S) / S** (W = waiting so "
       f"far, S = burst). Short jobs go early, long jobs age.  Stallings set: order {', '.join(x[0] for x in HR['slots'])}",
       0.5, 5.95, W - 1.0, 0.9, size=14)

CMP = [("P1", 0, 7), ("P2", 2, 4), ("P3", 4, 1), ("P4", 5, 4)]
algs = [("FCFS", schedule(CMP, "fcfs")), ("SJF", schedule(CMP, "sjf")), ("SRTF", schedule(CMP, "srtf")),
        ("RR q=2", schedule(CMP, "rr", q=2))]
fig, ax = plt.subplots(figsize=(6.4, 4.4), dpi=150)
xs = range(len(algs))
bw = 0.36
for off, key, col, lab in [(-bw / 2 - 0.01, "avg_wt", "#3B6EA8", "average waiting time"),
                           (bw / 2 + 0.01, "avg_tat", "#F06E6E", "average turnaround time")]:
    vals = [r[key] for _, r in algs]
    bars = ax.bar([x + off for x in xs], vals, width=bw, color=col, label=lab)
    for b_, v in zip(bars, vals):
        ax.text(b_.get_x() + b_.get_width() / 2, v + 0.15, num(v), ha="center", fontsize=11)
ax.set_xticks(list(xs)); ax.set_xticklabels([a for a, _ in algs], fontsize=13)
ax.set_ylabel("time units"); ax.grid(axis="y", color="#e5e5e5", linewidth=0.8); ax.set_axisbelow(True)
ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=1, fontsize=11)
fig.tight_layout()
CPNG = ASSETS / "unit2_compare.png"
fig.savefig(CPNG); plt.close(fig)
s = slide("Algorithms compared",
          notes="Values computed by the same simulator for P1 (0, 7), P2 (2, 4), P3 (4, 1), P4 (5, 4). Average WT: " +
                ", ".join(f"{a} {num(r['avg_wt'])}" for a, r in algs) + ". RR trades waiting time for response time.")
d.picture(s, CPNG, 0.4, TOP, 5.2, 4.6)
d.text(s, "P1 (0, 7), P2 (2, 4), P3 (4, 1), P4 (5, 4): !!SRTF!! has the lowest average WT", 0.4, 5.85, 5.2, 0.8,
       size=14, align="c")
tbl(s, [["Algorithm", "Pre-empt?", "Starve?", "Strength", "Weakness"],
        ["FCFS", "no", "no", "simple", "convoy effect"],
        ["SJF", "no", "yes", "optimal average WT", "needs burst length"],
        ["SRTF", "yes", "yes", "lowest average WT", "overhead, needs burst"],
        ["Round robin", "yes", "no", "response, fairness", "depends on q"],
        ["Priority", "either", "yes (aging)", "important jobs first", "starvation"],
        ["HRRN", "no", "no", "short jobs first, ages", "needs burst length"],
        ["MLFQ", "yes", "possible", "adapts to behaviour", "many parameters"]],
    5.8, TOP + 0.1, [1.4, 1.05, 1.2, 1.9, 1.75], rh=0.55, size=13)

d.quiz("Test yourself: scheduling", [
    (1, "Which algorithm gives the minimum average waiting time, and why is it hard to use?"),
    (2, "RR with q = 3: P1 (0, 5), P2 (1, 3), P3 (2, 1). Give the Gantt chart and the average WT."),
    (3, "Why does round robin become FCFS when q is larger than every burst?"),
], notes="1. SJF (SRTF when pre-emptive); the next burst is not known in advance. "
         "2. " + ", ".join(f"{n} {a}-{b}" for n, a, b in schedule([("P1", 0, 5), ("P2", 1, 3), ("P3", 2, 1)], "rr",
                                                                    q=3)["slots"]) +
         f"; average WT = {num(schedule([('P1', 0, 5), ('P2', 1, 3), ('P3', 2, 1)], 'rr', q=3)['avg_wt'])}. "
         "3. No process is ever pre-empted, so each runs to the end in arrival order.")

# ---------------- multiprocessor and real-time ----------------
p_h, cr_h = credit_and_path(d, "Htop on a 48 core computer.png")
s = slide("Multiprocessor scheduling",
          notes="AMP: simple, only one CPU touches kernel data. SMP: each processor is self-scheduling; it must avoid two "
                "CPUs picking the same process. Hard affinity: sched_setaffinity() on Linux. Linux 6.6 (2023) replaced CFS "
                "by EEVDF, which keeps the vruntime idea. Worked CFS example: assignments/unit2.pdf.")
mp_small(s, 0.5, TOP + 0.1)
d.picture(s, p_h, 8.2, TOP, 4.6, 2.9)
d.text(s, "htop: 48 CPUs, each a target for the scheduler", 8.2, 4.1, 4.6, 0.35, size=12, color=GREY, align="c")
d.bullet_block(s, ["!!Processor affinity!!: keep a process on the CPU where it ran (its data is in that "
                   "**cache**); soft or hard",
                   "!!Load balancing!!: **push** (a task moves work off busy CPUs) or **pull** (an idle CPU takes work)",
                   "Balancing works **against** affinity; **NUMA**: memory near a CPU is faster, so stay near it"],
               0.5, 4.55, 7.5, 2.3, size=14, gap=2)
d.bullet_block(s, ["Multicore and **hyper-threading** look like more CPUs to the OS",
                   "Linux **CFS**: run the task with the smallest **virtual runtime**; a higher weight makes "
                   "vruntime grow slower"], 8.2, 4.55, 4.7, 2.3, size=14, gap=2)
d._credit(s, cr_h)

p_pm, cr_pm = credit_and_path(d, "St Jude Medical pacemaker in hand.jpg")
d.explain("Real-time scheduling: late is wrong", "A heart **pacemaker** must send a pulse on time, every time. "
          "A pulse that comes late is as bad as a wrong pulse.\nA video call can drop one frame now and then: annoying, "
          "not dangerous.\nA !!real-time!! scheduler must meet **deadlines**, not just be fast on average.", [
              "!!hard real time!!: a missed deadline is a failure (pacemaker, airbag, ABS brakes)",
              "!!soft real time!!: a missed deadline lowers quality (video, audio, games)",
              "**periodic task**: needs t units of CPU every p units; deadline d",
              "**admission control**: accept a task only if all deadlines can be met",
          ], path=p_pm, credit=cr_pm, notes="Hard vs soft real time was introduced in Unit 1.")

bound = lambda n: n * (2 ** (1 / n) - 1)
p_mars, cr_mars = credit_and_path(d, "Mars Pathfinder Lander preparations.jpg")
s = slide("Periodic tasks and rate monotonic (RM) scheduling",
          notes="Silberschatz Fig 6.15 and 6.16; Liu and Layland 1973. If U is above the bound the test says nothing: "
                "simulate to be sure. Mars Pathfinder 1997: a low-priority task held a lock that the high-priority bus "
                "task needed, a medium task ran instead, the watchdog reset the computer. Fix: priority inheritance, "
                "switched on by a remote update.")
periodic_small(s, 0.7, TOP + 0.2, 7.2)
d.bullet_block(s, ["Each task needs **t** units of CPU every **p** units, before deadline **d**: 0 <= t <= d <= p",
                   "**Utilisation** of a task = t / p; rate = 1 / p; usually d = p"], 0.5, 2.95, 7.6, 1.5, size=14,
               gap=2)
tbl(s, [["n", "1", "2", "3", "4", "10", "inf."],
        ["n (2^(1/n) - 1)", *[f"{bound(n):.3f}" for n in (1, 2, 3, 4, 10)], f"{math.log(2):.3f}"]],
    0.5, 3.9, [2.0] + [0.9] * 6, rh=0.42, size=14, hl={(1, 2)})
d.bullet_block(s, ["!!RM!!: **static priority = rate (1 / p)**: shorter period, higher priority; pre-emptive",
                   "Schedulable if **U = sum(t_i / p_i) <= n (2^(1/n) - 1)** (sufficient, not necessary); RM is "
                   "**optimal among fixed-priority** algorithms"], 0.5, 4.8, 7.6, 1.8, size=15, gap=3)
d.picture(s, p_mars, 8.4, TOP, 4.4, 3.0)
d.bullet_block(s, ["!!Priority inversion!! (Mars Pathfinder, 1997): a low-priority task holds a lock the "
                   "high-priority task needs; a medium task runs instead",
                   "Fix: **priority inheritance**: the lock holder borrows the high priority"], 8.4, 4.25, 4.5, 2.6,
               size=14)
d._credit(s, cr_mars)

RM1_T = [("P1", 20, 50), ("P2", 35, 100)]
RM1, M1 = rt_schedule(RM1_T, "rm", 100)
assert not M1
U1 = sum(c / p for _, c, p in RM1_T)
RM2_T = [("P1", 25, 50), ("P2", 35, 80)]
RM2, M2 = rt_schedule(RM2_T, "rm", 80)
U2 = sum(c / p for _, c, p in RM2_T)
assert M2 and M2[0][0] == "P2" and M2[0][1] == 80
s = slide("RM examples: one set fits, one misses a deadline",
          notes="Silberschatz Fig 6.17 and 6.18. Example 1: P1 has the shorter period, so higher priority; at 50 P1 pre-empts "
                "P2; P2 finishes at 75, before its deadline 100. Example 2: P2 runs 25-50, is pre-empted at 50, resumes at "
                "75 and still needs 5 units at its deadline 80.")
gantt_row(s, RM1, 0.8, TOP + 0.75, W - 1.6, h=0.65, label="Example 1:  P1 (t = 20, p = 50),  P2 (t = 35, p = 100)",
          size=15)
d.text(s, f"U = 20/50 + 35/100 = **{num(U1)}**  <=  2(2^(1/2) - 1) = **{bound(2):.3f}**  ->  !!all deadlines met!!",
       0.8, TOP + 1.75, W - 1.6, 0.4, size=15, align="c")
gantt_row(s, RM2, 0.8, TOP + 3.0, W - 1.6, h=0.65, label="Example 2:  P1 (t = 25, p = 50),  P2 (t = 35, p = 80)",
          size=15)
d.line(s, W - 0.8, TOP + 2.75, W - 0.8, TOP + 3.75, color="accent", width=2.5, dash=True)
d.text(s, "deadline P2", W - 2.4, TOP + 2.55, 1.55, 0.3, size=13, color=ACCENT, bold=True, align="r")
d.text(s, f"U = 25/50 + 35/80 = **{num(U2)}**  >  {bound(2):.3f}: the test fails, and the simulation agrees: "
          f"!!P2 misses its deadline at 80!! ({M2[0][2]} units left)", 0.8, TOP + 4.0, W - 1.6, 0.7, size=15,
       align="c")
unwrap_narrow(s)

EDF, ME = rt_schedule(RM2_T, "edf", 150)
assert not ME
s = slide("Earliest deadline first (EDF); RM vs EDF",
          notes="Silberschatz Fig 6.19. At 50 P1's new deadline is 100, P2's is 80, so P2 keeps the CPU. At 100 P1 "
                "(deadline 150) pre-empts P2 (deadline 160). EDF in Linux: SCHED_DEADLINE; RM is common in RTOS with fixed "
                "priorities. Three more RM/EDF sets with full working: assignments/unit2.pdf.")
gantt_row(s, EDF, 0.8, TOP + 0.75, W - 1.6, h=0.65, label="EDF, the set of example 2:  P1 (25, 50),  P2 (35, 80)",
          size=15)
unwrap_narrow(s)
d.text(s, f"U = **{num(U2)}** <= 1 -> !!all deadlines met!!.  At 50, P2 (deadline 80) beats P1 (deadline 100)",
       0.8, TOP + 1.75, W - 1.6, 0.4, size=15, align="c")
d.bullet_block(s, ["!!EDF!!: **dynamic priority**: the job with the **earliest deadline** runs; pre-emptive",
                   "Schedulable if **U <= 1** (d = p): EDF is **optimal** on one CPU, up to 100 % use",
                   "Tasks need not be periodic; cost: more run-time work, overload is hard to predict"],
               0.5, TOP + 2.35, 5.6, 3.3, size=14)
tbl(s, [["", "Rate monotonic", "Earliest deadline first"],
        ["priority", "static: shorter period", "dynamic: earlier deadline"],
        ["test", "U <= n (2^(1/n) - 1)", "U <= 1"],
        ["guaranteed use", "about 69 % (large n)", "100 %"],
        ["optimal among", "fixed-priority", "all (one CPU)"],
        ["run-time cost", "low", "higher"],
        ["example 2", "P2 misses", "all met"]], 6.3, TOP + 2.4, [1.9, 2.3, 2.3], rh=0.4, size=13)
d.text(s, "Test yourself:  T1 (t=1, p=4), T2 (2, 6), T3 (3, 12): does the RM test pass? Is the set schedulable?",
       0.5, 6.35, W - 1.0, 0.5, size=15, color=ACCENT)
_, m_rm = rt_schedule([("T1", 1, 4), ("T2", 2, 6), ("T3", 3, 12)], "rm", 12)
assert not m_rm
s.notes_slide.notes_text_frame.text += (f"  Answer: U = 1/4 + 2/6 + 3/12 = 0.833 > {bound(3):.3f}, test inconclusive; "
                                        "simulating RM over 12 units meets all deadlines; EDF works since U <= 1.")

# ---------------- lab ----------------
FORK_LOOP = fork_run(lambda f, o: ([f() for _ in range(3)], o("hi")))
FORK_TWO = fork_run(lambda f, o: (f(), f(), o("hi")))
FORK_AND_OR = fork_run(lambda f, o: ((f() and f()) or f(), o("hi")))
assert FORK_LOOP[:2] == (8, 8) and FORK_TWO[:2] == (4, 4) and FORK_AND_OR[:2] == (5, 5)
s = slide("From the lab: fork(), getpid(), getppid(), wait()",
          notes="Lab assignment 3 (programs 1 and 3) and the lab sheet 'Assignment No-4'. PIDs in the output are examples. "
                "If the parent ends before the child prints, the child shows PPID 1 (or the PID of systemd --user): an "
                "orphan. More fork puzzles, exec() family, zombie and orphan demos: assignments/unit2.pdf.")
codebox(s, r"""int status;
pid_t pid = fork();
if (pid < 0) { perror("fork"); exit(1); }
if (pid == 0) {                       /* child  */
  printf("child: PID=%d PPID=%d\n",
         getpid(), getppid());
  exit(42);
} else {                              /* parent */
  printf("parent: PID=%d child=%d\n",
         getpid(), pid);
  wait(&status);
  printf("exit status %d\n",
         WEXITSTATUS(status));
}""", 0.5, TOP, 6.4, size=13)
codebox(s, "parent: PID=4210 child=4211\nchild: PID=4211 PPID=4210\nexit status 42", 0.5, 4.75, 6.4, size=13)
d.text(s, "the first two lines may come in either order: the **scheduler** decides", 0.5, 5.65, 6.4, 0.35, size=14)
d.text(s, "How many times is \"hi\" printed?", 7.2, TOP, 5.7, 0.35, size=16, bold=True)
d.text(s, "`for (i=0; i<3; i++) fork(); printf(\"hi\\n\");`", 7.2, TOP + 0.4, 5.7, 0.35, size=13)
fork_tree(s, 7.7, TOP + 0.9)
d.bullet_block(s, [f"**{FORK_LOOP[0]}** processes, so **{FORK_LOOP[1]}** lines: n forks in a row give **2^n**",
                   f"`fork(); fork();` -> **{FORK_TWO[1]}**.   `fork() && fork() || fork();` -> **{FORK_AND_OR[1]}**",
                   "Lab programs 4.1-4.4 simulate FCFS, SJF, RR and priority: check them against these slides"],
               7.2, 4.85, 5.7, 2.0, size=14, gap=2)

d.summary([
    "A **process** is a program in execution: 5 states (7 with suspend), kept in a **PCB**",
    "A **context switch** saves one PCB and loads another: pure overhead; the dispatcher does it",
    "**Threads** share code, data and files; ULT vs KLT; models many-to-one, one-to-one, many-to-many",
    "Schedulers: **long** (admit), **short** (CPU), **medium** (swap)",
    "TAT = CT - AT;  WT = TAT - BT;  RT = first run - AT",
    "FCFS (convoy), SJF (optimal), SRTF, RR (quantum), priority (aging), MLFQ, HRRN",
    "Multiprocessor: affinity vs load balancing.  Real time: **RM** U <= n(2^(1/n) - 1);  **EDF** U <= 1",
], notes="Next unit: inter-process communication and synchronisation. Practice: assignments/unit2.pdf.")

d.references(extra=["Liu, Layland: Scheduling Algorithms for Multiprogramming in a Hard-Real-Time Environment, "
                    "JACM 20(1), 1973", "Course lab sheets: PCC-IT593 Operating System Lab, assignments 3 and 4"])
assert len(d.prs.slides) <= 50, len(d.prs.slides)
d.save()
