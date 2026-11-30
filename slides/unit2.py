"""Unit 2: Processes, threads and CPU scheduling. Build: ~/.venvs/os-sem3/bin/python slides/unit2.py

Every number on a scheduling slide comes from schedule() / rt_schedule() below; the asserts check the
simulator against the worked answers in the teacher's notes (unit2,3,4/unit 2.pdf, slides 20-28).
"""
import math
from oslides import Deck, credit_and_path, W, H, MONO, GREY, ACCENT, BLUE, ASSETS

# ======================================================================
# scheduling simulator (1 time unit per step; all inputs are integers)
# ======================================================================
KEYS = {
    "fcfs": lambda p, rem: (p["at"], p["i"]),
    "sjf": lambda p, rem: (p["bt"], p["at"], p["i"]),
    "srtf": lambda p, rem: (rem[p["n"]], p["at"], p["i"]),
    "prio": lambda p, rem: (p["pr"], p["at"], p["i"]),      # lower number = higher priority
    "prio_p": lambda p, rem: (p["pr"], p["at"], p["i"]),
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
            cur = queue.pop(0) if key is None else min(queue, key=lambda p: key(p, rem))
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

# ======================================================================
d = Deck(2, "Processes, Threads and CPU Scheduling")


def gantt_solution(title, res, cols, formula, notes, caption_y=6.47):
    """Gantt (kit) on top, full result table and the average calculation below."""
    s = d.gantt(title, res["slots"], y=2.0, notes=notes)
    unwrap_narrow(s)
    head = {"pr": "Priority", "at": "AT", "bt": "BT", "ct": "CT", "tat": "TAT = CT - AT", "wt": "WT = TAT - BT",
            "rt": "RT"}
    rows = [["Process"] + [head[c] for c in cols]]
    for r in res["rows"]:
        rows.append([r["n"]] + [str(r[c]) for c in cols])
    avg = {"tat": num(res["avg_tat"]), "wt": num(res["avg_wt"]), "rt": num(res["avg_rt"])}
    rows.append(["Average"] + [avg.get(c, "") for c in cols])
    widths = {"pr": 1.3, "at": 1.0, "bt": 1.0, "ct": 1.0, "tat": 2.3, "wt": 2.3, "rt": 1.0}
    cw = [1.5] + [widths[c] for c in cols]
    rh = min(0.4, 3.0 / len(rows))
    d.table_at(s, rows, (W - sum(cw)) / 2, 3.42, sum(cw), rh * len(rows), size=16 if len(rows) > 8 else 18,
               col_w=cw, hl={(len(rows) - 1, None)})
    d.text(s, formula, 0.6, caption_y, W - 1.2, 0.5, size=18, align="c", anchor="m")
    return s


def input_table(title, procs, extra=None, prio=False, q=None, notes=None):
    head = ["Process", "Arrival time", "Burst time"] + (["Priority"] if prio else [])
    rows = [head] + [[p[0], str(p[1]), str(p[2])] + ([str(p[3])] if prio else []) for p in procs]
    task = "Draw the Gantt chart. Find CT, TAT, WT for each process and the **averages**."
    if q:
        task = f"Time quantum **q = {q}**. " + task
    d.table(title, rows, col_w=[2.2, 2.6, 2.6] + ([2.2] if prio else []), size=20,
            note=(extra + "\n" if extra else "") + task, notes=notes)


def tall_table(title, rows, col_w, size=17, hl=(), notes=None):
    s = d.new(notes)
    d.heading(s, title)
    d.table_at(s, rows, (W - sum(col_w)) / 2, 1.7, sum(col_w), min(0.5 * len(rows), 5.0), size=size, col_w=col_w,
               hl=hl)
    return s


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
                    r.font.size = Pt(11)


def avg_line(res, key="wt"):
    vals = [r[key] for r in res["rows"]]
    total = sum(vals)
    name = {"wt": "waiting", "tat": "turnaround", "rt": "response"}[key]
    return f"average {name} time = ({' + '.join(map(str, vals))}) / {len(vals)} = {total}/{len(vals)} = !!{num(total / len(vals))}!!"


# ---------------- opening ----------------
d.cover(["Processes: states, PCB, context switch", "Threads and multithreading models",
         "CPU scheduling: FCFS, SJF, SRTF, RR, priority", "Multiprocessor and real-time scheduling (RM, EDF)"],
        notes="Unit 2: the largest unit, 10 lectures. Numericals on scheduling are certain in the exam.")

d.bullets("Agenda (10 lectures)", [
    "**L5** Process: definition, states, state transitions",
    "**L6** PCB, context switching, process relationship",
    "**L7** Threads: states, benefits, types, multithreading models",
    "**L8** Scheduling objectives; long, short and medium-term schedulers",
    "**L9** Scheduling criteria; pre-emptive vs non-pre-emptive; FCFS",
    "**L10** SJF, SRTF, round robin, priority: worked examples",
    "**L11** Multiprocessor scheduling; real-time: **RM** and **EDF**",
], size=24, notes="Lecture numbers follow the lesson plan (lectures 5-11 plus extra problem sessions).")

d.bullets("Learning outcomes", [
    "**Define** a process and draw its state diagram with every transition",
    "**Explain** the PCB and the steps of a context switch",
    "**Compare** processes and threads; user and kernel threads; the three multithreading models",
    "**Distinguish** long, short and medium-term schedulers",
    "**Solve** FCFS, SJF, SRTF, RR and priority problems: Gantt chart, TAT, WT, RT",
    "**Test** a real-time task set with the RM bound and EDF",
], size=25, notes="CO2: illustrate process management and multithreading. CO3: analyse CPU scheduling algorithms.")

# ======================================================================
# L5 processes
# ======================================================================
d.statement("what is a process?", "A program on disk does nothing. Something must run it.",
            notes="Open the Task Manager or run `ps aux`: each line is a process.")

d.bullets("Process", [
    "A **process** is a !!program in execution!!",
    "The **unit of work** in a system; the OS creates, schedules and ends it",
    "It has: program code, **program counter**, registers, stack, data, heap, open files",
    "One program can run as **many processes** (three browser windows)",
    "The words **job**, **task** and **process** mean the same here",
], notes="Exam definition: a process is a program in execution; it is an active entity with a program "
         "counter and a set of resources.")

d.table("Program vs process", [
    ["Program", "Process"],
    ["a set of instructions", "a sequence of instruction executions"],
    ["**passive** entity", "**active** entity"],
    ["static object", "dynamic object"],
    ["stored on disk (secondary storage)", "lives in main memory"],
    ["exists until deleted", "limited life: created, then ends"],
    ["needs no resources", "needs CPU, memory, I/O, files"],
], col_w=[5.6, 5.6], size=21, notes="Teacher slide 4. Common 3-mark question.")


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


d.diagram("A process in memory", memory,
          caption="the program is only the **text** section; the process is all of it plus the CPU state",
          notes="Silberschatz Fig 3.1. Stack grows down, heap grows up.")

d.bullets("Process states", [
    "**New**: the process is being created",
    "**Ready**: waiting to be assigned the CPU",
    "**Running**: its instructions are executing",
    "**Waiting** (blocked): waiting for an event, e.g. I/O completion",
    "**Terminated**: it has finished execution",
], numbered=True, takeaway="on one CPU only !!one process is running!! at a time; many can be ready or waiting",
    notes="Five-state model. Names vary: waiting = blocked; terminated = exit.")


p_top, cr_top = credit_and_path(d, "Output of the command line tool named top.png")
d.split("Process states on a real system", [
    "`top` on Linux lists every process",
    "**Tasks** line: total, **running**, **sleeping** (= waiting), stopped, **zombie**",
    "Column **S**: state of each process (R = running/ready, S = sleeping)",
    "**PID**: the process ID from the PCB",
], path=p_top, credit=cr_top, ratio=0.45, size=22,
    notes="Linux shows ready and running both as R. Try `top` or `ps -eo pid,stat,cmd` in the lab "
          "(Assignment 1, Q5).")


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


d.diagram("Process state diagram", five_state,
          caption="the only way to **running** is from **ready**, by the dispatcher",
          notes="Silberschatz Fig 3.2. Draw this in every answer about process states.")

d.table("Process state transitions", [
    ["Transition", "When it happens", "Who does it"],
    ["new -> ready", "process created and admitted", "long-term scheduler"],
    ["ready -> running", "chosen to run", "short-term scheduler (dispatcher)"],
    ["running -> ready", "time slice over, or a higher-priority process arrives", "interrupt, scheduler"],
    ["running -> waiting", "asks for I/O or waits for an event", "the process (system call)"],
    ["waiting -> ready", "I/O done or event occurs", "interrupt handler"],
    ["running -> terminated", "finishes (`exit()`) or is killed", "process / OS"],
], col_w=[3.0, 5.6, 3.9], size=18, align="l",
    notes="Note: waiting -> running is NOT allowed. A process must go through ready.")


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


d.diagram("Suspended states (seven-state model)", seven_state,
          notes="Stallings Fig 3.9b. Grey states are on disk. The medium-term scheduler suspends (swaps out) "
                "and activates (swaps in) processes.")

# ---------------- process relationship ----------------
d.statement("where do processes come from?", "Every process is created by another process: its !!parent!!",
            notes="Process relationship: parent, child, sibling; the process tree.")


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


d.diagram("Process relationship: the process tree", tree,
          caption="**parent** creates **child**; children of one parent are **siblings**",
          notes="Linux: `pstree -p` shows this. Every process has a PID and a PPID (parent PID). "
                "Some ids here are examples.")

d.two_col("Process creation", "Resources and execution", [
    "Child **shares all, some or none** of the parent's resources",
    "Parent and child run **concurrently**, or",
    "Parent **waits** until the child ends",
    "Child is a **duplicate** of the parent, or loads a **new program**",
], "UNIX system calls", [
    "`fork()`: copy of the parent; child continues at the instruction **after** fork",
    "`exec()`: **replaces** the child's memory image with a new program",
    "`wait()`: parent blocks until a child ends",
    "Windows: `CreateProcess()` does fork + exec in one call",
], size=22, notes="Teacher slide 7: fork copies the parent PCB into a new child PCB; exec replaces the child "
                  "image and starts from the first instruction.")

d.code("fork(), exec() and wait() together", r"""pid_t pid = fork();
if (pid < 0) {           /* error */
  perror("fork");
} else if (pid == 0) {   /* child */
!!  execlp("ls", "ls", "-l", NULL);
} else {                 /* parent */
  wait(NULL);
  printf("child %d done\n", pid);
}""", side=["`fork()` returns **0** to the child and the **child's PID** to the parent",
            "The child becomes `ls -l`",
            "This is how a **shell** runs every command"],
    notes="Silberschatz Fig 3.8. If exec succeeds it never returns.")

d.bullets("Process termination", [
    "Normal end: the process calls `exit(status)`; the parent collects it with `wait()`",
    "The OS frees memory, open files, I/O buffers",
    "A parent may **abort** a child: it used too much, or its task is no longer needed",
    "**Zombie**: child has ended, parent has not called `wait()` yet",
    "**Orphan**: parent ended first; `init`/`systemd` adopts the child",
    "**Cascading termination**: some systems end all children when the parent ends",
], notes="Zombie keeps only its PCB entry (PID, exit status).")

d.two_col("Independent and cooperating processes", "Independent", [
    "Cannot affect or be affected by other processes",
    "Shares no data",
    "Example: two unrelated programs",
], "Cooperating", [
    "Can affect or be affected by others",
    "**Shares data** or sends messages",
    "Reasons: information sharing, speed-up, modularity, convenience",
    "Needs **IPC** and synchronisation (Unit 3)",
], notes="Teacher slide 29. Bridge to Unit 3: inter-process communication.")

# ======================================================================
# L6 PCB and context switch
# ======================================================================
d.statement("how does the OS remember where a process stopped?",
            "Everything about a process is kept in its !!process control block!!",
            notes="Teacher slide 8: program counter, CPU registers, stack pointer tell the OS what a process is doing.")

d.bullets("Process control block (PCB)", [
    "A **data structure** the OS keeps for **every** process",
    "Also called the **task control block**",
    "Identified by the **process ID (PID)**",
    "**Created** with the process and **deleted** when it ends",
    "Some fields change often (program counter), some rarely (PID)",
    "The OS keeps all PCBs in a **process table**; queues link PCBs",
], notes="Teacher slide 9.")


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


d.diagram("PCB: the fields", pcb,
          notes="Teacher slides 10-11. In a 5-mark answer draw this box and write one line for each field. "
                "Process privileges (what resources it may use) is sometimes listed too.")

d.code("A real PCB: Linux task_struct (simplified)", r"""struct task_struct {
  long state;            /* runnable? */
  pid_t pid;             /* process id */
  struct task_struct *parent;
  struct list_head children;
  int prio;              /* scheduling */
  struct mm_struct *mm;  /* memory */
  struct files_struct *files;
  struct thread_struct thread;
  u64 utime, stime;      /* accounting */
};""", side=["Each field maps to a box on the previous slide",
             "`thread` holds the saved **registers**; `files` the open files",
             "Linux keeps all of them in a **doubly linked list**",
             "Defined in `<linux/sched.h>`"],
    notes="Field names are real but the struct is shortened. Newer kernels use __state instead of state.")

d.bullets("Context switch", [
    "Switching the CPU from one process to another",
    "**Save** the state of the old process into **its PCB**",
    "**Load** the saved state of the new process from **its PCB**",
    "Caused by an **interrupt**, a **system call** or the end of a time slice",
    "Lets many processes **share one CPU**: the basis of multitasking",
], takeaway="context-switch time is !!pure overhead!!: no useful work is done",
    notes="Teacher slide 18. Typical time: a few microseconds; depends on memory speed, number of registers, "
          "and hardware support (e.g. multiple register sets).")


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


d.diagram("Context switch from process to process", ctx,
          notes="Silberschatz Fig 3.4 / teacher slide 19. The two boxes in each pair are the switch: "
                "save the old context, load the new one.")

qn, sw = 10, 1
d.bullets("Worked example: context-switch overhead", [
    f"Time slice q = **{qn} ms**, context switch = **{sw} ms**",
    f"Each cycle: {qn} ms useful + {sw} ms switch = **{qn + sw} ms**",
    f"Overhead = {sw} / {qn + sw} = !!{100 * sw / (qn + sw):.2f} %!! of CPU time",
    f"With q = 2 ms: {sw} / {2 + sw} = **{100 * sw / (2 + sw):.2f} %**",
    "Small q -> better response but **more overhead**",
], numbered=True, notes="Leads into the choice of time quantum in round robin.")

# ======================================================================
# L7 threads
# ======================================================================
d.statement("can one process do two things at once?",
            "A word processor checks spelling while you type. One process, several !!threads!!",
            notes="Lecture 7: threads.")

d.bullets("Thread", [
    "A **thread** is the **basic unit of CPU utilisation**: a single flow of control in a process",
    "Called a **lightweight process (LWP)**",
    ("Each thread has its own", ["thread ID, **program counter**, **register set**, **stack**"]),
    ("Threads of one process **share**", ["**code**, **data**, open **files**, signals"]),
    "A traditional (heavyweight) process has **one** thread",
], notes="Each thread has a thread control block (TCB) like a small PCB.")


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


d.diagram("Single-threaded and multithreaded processes", threads_fig,
          caption="threads share **code, data, files**; each has its own **registers and stack**",
          notes="Silberschatz Fig 4.1. Draw this for any 'what is a thread' question.")

d.table("Process vs thread", [
    ["Process", "Thread"],
    ["heavyweight; own address space", "lightweight; shares the address space"],
    ["creation and context switch are **slow**", "creation and switch are **fast**"],
    ["processes are **isolated**", "threads of a process share data"],
    ["communicate by IPC (pipes, messages)", "communicate through shared memory"],
    ["one process blocked: others continue", "kernel thread blocked: others continue"],
    ["a crash affects that process only", "a crash can kill the whole process"],
], col_w=[5.6, 5.6], size=20, notes="Solaris figure: creating a process ~30x slower than a thread; switch ~5x.")


def tstates(d, s):
    O = dict(shape="oval", size=20, fill="paleblue")
    d.box(s, 0.8, 3.2, 2.0, 0.85, "new", **O)
    d.box(s, 3.8, 3.2, 2.2, 0.85, "ready", **O)
    d.box(s, 7.6, 3.2, 2.2, 0.85, "running", fill="pale", shape="oval", size=20)
    d.box(s, 10.7, 3.2, 2.0, 0.85, "finished", **O)
    d.box(s, 5.7, 5.1, 2.2, 0.85, "blocked", **O)
    a = dict(width=2, size=16)
    d.arrow(s, 2.8, 3.62, 3.8, 3.62, "spawn", **a)
    d.arrow(s, 6.0, 3.45, 7.6, 3.45, "dispatch", label_dy=-0.45, **a)
    d.arrow(s, 7.6, 3.85, 6.0, 3.85, "preempt", label_dy=0.05, **a)
    d.arrow(s, 9.8, 3.62, 10.7, 3.62, "finish", label_dy=-0.45, **a)
    d.arrow(s, 8.3, 4.05, 7.4, 5.1, "block", label_dx=0.9, label_dy=-0.2, **a)
    d.arrow(s, 6.1, 5.1, 5.2, 4.05, "unblock", label_dx=-1.0, label_dy=-0.2, **a)
    d.text(s, "thread operations: spawn, block, unblock, finish", 0.8, 1.9, 11.7, 0.5, size=22, align="c")


d.diagram("Thread states", tstates,
          caption="the same states as a process; there is **no suspend** state for one thread",
          notes="Stallings 4.1: if a process is swapped out, all its threads go with it, because they share "
                "the address space.")


def benefits(d, s):
    items = [("Responsiveness", "the program keeps running while one thread blocks (UI stays live)"),
             ("Resource sharing", "threads share memory and files by default; no IPC needed"),
             ("Economy", "creating and switching threads is much cheaper than processes"),
             ("Scalability", "threads run in parallel on multicore CPUs")]
    for i, (h, t) in enumerate(items):
        x, y = 0.9 + (i % 2) * 6.0, 1.85 + (i // 2) * 2.25
        d.box(s, x, y, 5.6, 2.0, "", fill="paleblue" if i % 3 == 0 else "pale", line="none")
        d.text(s, h, x + 0.2, y + 0.15, 5.2, 0.55, size=26, bold=True)
        d.text(s, t, x + 0.2, y + 0.8, 5.2, 1.1, size=20)


d.diagram("Benefits of threads", benefits,
          notes="Silberschatz 4.1.2: the four benefits. Exam: list and explain (4 marks).")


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


d.diagram("Example: a multithreaded web server", server,
          caption="one thread per request: the server never stops accepting clients",
          notes="Silberschatz Fig 4.2. Creating a process per request would be much slower.")

d.two_col("Types of threads", "User-level threads (ULT)", [
    "Managed by a **thread library** in user space",
    "The kernel does not know they exist",
    "Fast to create and switch: **no kernel call**",
    "One thread blocks -> **whole process blocks**",
    "Cannot use many CPUs at once",
    "POSIX Pthreads (some systems), Java green threads",
], "Kernel-level threads (KLT)", [
    "Managed by the **OS kernel**",
    "Kernel schedules each thread",
    "Slower: each operation is a **system call**",
    "One thread blocks -> **others run**",
    "Threads run in parallel on many CPUs",
    "Windows, Linux, macOS",
], size=21, notes="The link between user threads and kernel threads is the multithreading model.")

d.table("User-level vs kernel-level threads", [
    ["Basis", "User-level", "Kernel-level"],
    ["managed by", "thread library", "operating system"],
    ["kernel aware?", "no", "yes"],
    ["create / switch", "fast", "slower (mode switch)"],
    ["blocking system call", "blocks all threads", "blocks only that thread"],
    ["multiprocessor use", "no", "yes"],
    ["portability", "runs on any OS", "OS-specific"],
], col_w=[3.6, 4.2, 4.2], size=20, notes="3-mark or 5-mark comparison question.")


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


d.split("Many-to-one model", [
    "**Many** user threads -> **one** kernel thread",
    "Thread management in user space: **fast**",
    "One blocking call **blocks the whole process**",
    "No parallelism on multicore",
    "Example: Solaris **green threads**, early Java",
], right=model(4, 1, [(0, 0), (1, 0), (2, 0), (3, 0)]),
    notes="Few systems use it now because it cannot use multiple cores.")

d.split("One-to-one model", [
    "**Each** user thread -> **its own** kernel thread",
    "More **concurrency**: a blocked thread does not stop others",
    "Runs in **parallel** on multicore",
    "Cost: a kernel thread for every user thread; OS may limit the number",
    "Example: **Linux**, **Windows**",
], right=model(4, 4, [(0, 0), (1, 1), (2, 2), (3, 3)]),
    notes="The most common model today.")

d.split("Many-to-many model", [
    "**Many** user threads -> **same or fewer** kernel threads",
    "Programmer creates as many threads as needed",
    "Kernel threads run in **parallel**; a block does not stop all",
    "**Two-level** variant: also lets one user thread bind to one kernel thread",
    "Example: Solaris before v9, Windows ThreadFiber",
], right=model(4, 3, [(0, 0), (1, 0), (1, 1), (2, 1), (2, 2), (3, 2)]),
    notes="Best of both in theory, but hard to build; most OS moved to one-to-one.")

d.table("Multithreading models compared", [
    ["", "Many-to-one", "One-to-one", "Many-to-many"],
    ["mapping (user : kernel)", "n : 1", "1 : 1", "n : m  (m <= n)"],
    ["parallel on multicore", "no", "yes", "yes"],
    ["blocking call", "blocks all", "blocks one", "blocks one"],
    ["overhead", "lowest", "highest", "medium"],
    ["examples", "green threads", "Linux, Windows", "old Solaris"],
], col_w=[3.4, 3.0, 3.0, 3.0], size=20, notes="Revision table for the three models.")

d.code("Creating threads with Pthreads", r"""#include <pthread.h>
#include <stdio.h>

void *work(void *arg) {
  printf("thread %ld\n", (long)arg);
  return NULL;
}

int main(void) {
  pthread_t t[3];
  for (long i = 0; i < 3; i++)
!!    pthread_create(&t[i], NULL, work, (void *)i);
  for (int i = 0; i < 3; i++)
    pthread_join(t[i], NULL);
  return 0;
}""", side=["`pthread_create()`: start a thread running `work`",
            "`pthread_join()`: wait for it (like `wait()`)",
            "Compile: `gcc t.c -pthread`",
            "Output order **varies**: the scheduler decides"],
    notes="On Linux each pthread is a kernel thread (one-to-one).")

# ======================================================================
# L8 scheduling foundations
# ======================================================================
d.statement("who gets the CPU next?", "Many processes are ready. The !!scheduler!! decides.",
            notes="Lecture 8: process scheduling. Goal of multiprogramming: keep the CPU busy.")


def burst(d, s):
    seq = [("CPU burst", "load, store,\nadd, read file"), ("I/O burst", "wait for I/O"),
           ("CPU burst", "store, increment,\nwrite file"), ("I/O burst", "wait for I/O"), ("CPU burst", "...")]
    for i, (k, t) in enumerate(seq):
        x = 0.8 + i * 2.4
        d.box(s, x, 2.0, 2.2, 1.2, t, fill="pale" if k.startswith("CPU") else "light", size=15)
        d.text(s, k, x, 3.25, 2.2, 0.4, size=16, bold=True, align="c")
        if i:
            d.arrow(s, x - 0.2, 2.6, x, 2.6, width=1.5)
    d.bullet_block(s, ["A process alternates **CPU bursts** and **I/O bursts**",
                       "**CPU-bound**: few, long CPU bursts (video encoding)",
                       "**I/O-bound**: many short CPU bursts (text editor)"], 0.9, 4.0, 11.5, 2.4, size=24)


d.diagram("CPU-I/O burst cycle", burst,
          notes="Most CPU bursts are short. A good mix of CPU-bound and I/O-bound jobs keeps both the CPU and "
                "the devices busy.")

d.bullets("Scheduling objectives", [
    "**Maximise CPU utilisation**: keep the CPU busy",
    "**Maximise throughput**: finish more processes per unit time",
    "**Minimise turnaround, waiting and response time**",
    "**Fairness**: each process gets a fair share; **no starvation**",
    "**Predictability**: similar jobs take similar time",
    "**Balance** resource use; respect **priorities**",
], notes="Objectives conflict: e.g. short response time (small quantum) costs throughput (more switches).")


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
    d.bullet_block(s, ["**Job queue**: all processes in the system",
                       "**Ready queue**: in memory, ready, waiting for the CPU",
                       "**Device queues**: waiting for an I/O device",
                       "A process **migrates** between queues"], 8.6, 1.8, 4.5, 4.6, size=20)


d.diagram("Scheduling queues", queues,
          notes="Silberschatz Fig 3.6, queueing diagram. Rectangles = queues, ovals = resources. "
                "Teacher slide 12: job queue, ready queue, device queues.")

d.bullets("Schedulers", [
    "**Schedulers** are system software that choose which process moves next",
    ("Three types", ["**Long-term** (job scheduler): disk -> memory",
                     "**Short-term** (CPU scheduler): ready queue -> CPU",
                     "**Medium-term**: swap out / swap in"]),
    "They differ in **how often** they run and **what** they control",
], notes="Teacher slide 13.")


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


d.diagram("Where the three schedulers act", sched3,
          notes="Teacher slide 17. Long-term: job pool -> ready queue. Short-term: ready queue -> CPU. "
                "Medium-term: removes partly-run processes from memory and brings them back later.")

d.bullets("Long-term scheduler (job scheduler)", [
    "Chooses **which jobs are admitted** from the job pool into memory",
    "Controls the **degree of multiprogramming** (processes in memory)",
    "Aims for a **good mix** of I/O-bound and CPU-bound jobs",
    "Runs **rarely** (seconds or minutes): may be slow",
    "Absent or minimal in time-sharing systems (UNIX, Windows)",
], notes="Teacher slide 14. Transition new -> ready.")

d.bullets("Short-term scheduler (CPU scheduler)", [
    "Chooses **which ready process gets the CPU** next",
    "Runs **very often** (every ~100 ms or less): must be **fast**",
    ("The **dispatcher** gives the CPU to the chosen process:", [
        "switch context, switch to user mode, jump to the right instruction"]),
    "**Dispatch latency**: time to stop one process and start another",
], notes="Teacher slide 15. Transition ready -> running. If the scheduler takes 10 ms to pick a 100 ms "
         "process, 10/110 = 9 % of CPU is lost.")

d.bullets("Medium-term scheduler", [
    "Part of **swapping**",
    "**Swaps out** a partly-run process from memory to disk",
    "Later **swaps it in** and it continues where it stopped",
    "**Reduces** the degree of multiprogramming",
    "Used when memory is over-committed or to improve the job mix",
], notes="Teacher slide 16. Gives the suspended states in the seven-state model.")

d.table("Comparing the three schedulers", [
    ["", "Long-term", "Short-term", "Medium-term"],
    ["also called", "job scheduler", "CPU scheduler", "swapper"],
    ["moves process", "new -> ready", "ready -> running", "memory <-> disk"],
    ["speed", "slowest", "fastest", "medium"],
    ["runs", "rarely", "very often", "sometimes"],
    ["multiprogramming", "controls it", "little control", "reduces it"],
    ["in time-sharing OS", "minimal or absent", "always present", "often present"],
], col_w=[3.0, 3.1, 3.1, 3.1], size=20, notes="10-mark question: explain the three schedulers with a diagram "
                                              "and compare them.")

# ======================================================================
# L9 criteria, pre-emption
# ======================================================================
d.table("Scheduling criteria", [
    ["Criterion", "Meaning", "Goal"],
    ["CPU utilisation", "% of time the CPU is busy (40 % light load to 90 % heavy)", "maximise"],
    ["Throughput", "processes completed per unit time", "maximise"],
    ["Turnaround time (TAT)", "submission to completion", "minimise"],
    ["Waiting time (WT)", "total time spent in the ready queue", "minimise"],
    ["Response time (RT)", "submission to first response (first run)", "minimise"],
], col_w=[3.3, 7.0, 1.8], size=19, align="l",
    notes="Scheduling algorithms only affect waiting time directly; they do not change burst time.")


def formulas(d, s):
    lines = ["**Completion time (CT)**: time at which the process finishes",
             "**Turnaround time**   TAT = CT - AT",
             "**Waiting time**   WT = TAT - BT",
             "**Response time**   RT = (time of first run) - AT",
             "**Throughput** = number of processes / total time",
             "**CPU utilisation** = busy time / total time x 100"]
    d.bullet_block(s, lines, 1.5, 1.8, 10.5, 3.6, size=26)
    d.text(s, "AT = arrival time,  BT = burst time.  For non-pre-emptive algorithms !!RT = WT!!",
           0.8, 5.6, W - 1.6, 0.6, size=22, align="c")


d.diagram("Formulas for every numerical", formulas,
          notes="Teacher slide 21. Write these at the top of every scheduling answer.")

d.two_col("Pre-emptive vs non-pre-emptive", "Non-pre-emptive", [
    "Once a process has the CPU it **keeps it** until it ends or blocks",
    "Simple; no extra context switches",
    "A long job can hold up short ones",
    "FCFS, SJF, non-pre-emptive priority",
], "Pre-emptive", [
    "The OS can **take the CPU away** (timer, new arrival)",
    "Better response time; needed for time-sharing",
    "More context switches; shared data needs care",
    "SRTF, RR, pre-emptive priority",
], notes="Windows 95 onward, Linux, macOS are all pre-emptive.")

d.bullets("When does the scheduler run?", [
    "A process goes **running -> waiting** (I/O request, `wait()`)",
    "A process goes **running -> ready** (interrupt, time slice over)",
    "A process goes **waiting -> ready** (I/O completion)",
    "A process **terminates**",
], numbered=True, takeaway="only cases 1 and 4: !!non-pre-emptive!!.  cases 2 and 3 as well: !!pre-emptive!!",
    size=28, notes="Silberschatz 6.1.3.")

# ======================================================================
# L9-10 algorithms
# ======================================================================
d.statement("FCFS: first come, first served", "The simplest rule: a queue at a ticket counter",
            notes="Lecture 9, second half.")

d.bullets("First-come, first-served (FCFS)", [
    "The process that **arrives first** gets the CPU first",
    "Ready queue is a **FIFO** queue",
    "**Non-pre-emptive**",
    "Pros: simple, easy to program, fair in order",
    "Cons: long average waiting time; **convoy effect**",
    "Bad for time-sharing systems",
], notes="Ties in arrival: take the lower process number.")

input_table("FCFS example: the problem", FCFS_SET, notes="Teacher slide 20. Let the class try before the next slide.")
gantt_solution("FCFS example: solution", FCFS, ["at", "bt", "ct", "tat", "wt"], avg_line(FCFS),
               notes="Teacher slide 21. Run in arrival order. TAT = CT - AT, WT = TAT - BT. "
                     f"Average TAT = {num(FCFS['avg_tat'])}.")

CV1 = schedule([("P1", 0, 24), ("P2", 0, 3), ("P3", 0, 3)], "fcfs")
CV2 = schedule([("P2", 0, 3), ("P3", 0, 3), ("P1", 0, 24)], "fcfs")


def convoy(d, s):
    def g(res, y, label):
        u = 10.5 / 30
        d.text(s, label, 0.8, y - 0.5, 11, 0.4, size=18, bold=True)
        for n, a, b in res["slots"]:
            d.box(s, 1.4 + a * u, y, (b - a) * u, 0.7, n, fill="pale" if n == "P1" else "paleblue", size=18)
        for t_ in sorted({t for _, a, b in res["slots"] for t in (a, b)}):
            d.text(s, str(t_), 1.4 + t_ * u - 0.4, y + 0.72, 0.8, 0.35, size=14, align="c")
        w = [r["wt"] for r in res["rows"]]
        d.text(s, f"WT = {' + '.join(map(str, w))} -> average = !!{num(sum(w) / 3)} ms!!", 1.4, y + 1.05, 10.5, 0.4,
               size=18)
    g(CV1, 2.3, "order P1, P2, P3  (P1 = 24 ms, P2 = P3 = 3 ms, all arrive at 0)")
    g(CV2, 4.6, "order P2, P3, P1")


d.diagram("Convoy effect", convoy,
          caption="short processes stuck behind one long process: **convoy effect**",
          notes="Silberschatz example. Same processes, different order: average waiting 17 ms vs 3 ms. "
                "This is why SJF exists.")

d.bullets("Shortest job first (SJF)", [
    "Run the process with the **smallest next CPU burst**",
    "Ties: FCFS",
    "**Non-pre-emptive** (pre-emptive version = SRTF)",
    "!!Optimal!!: gives the minimum average waiting time",
    "Problem: the next burst length is **not known** in advance",
    "Long jobs may **starve**",
], notes="Proof idea: moving a short job before a long one reduces the short job's wait more than it "
         "increases the long job's wait.")

input_table("SJF example: the problem", SJF_SET,
            extra="Note: the first process arrives at time 1", notes="Teacher slide 22.")
gantt_solution("SJF example: solution", SJF, ["at", "bt", "ct", "tat", "wt"], avg_line(SJF),
               notes="CPU idle from 0 to 1. At 8: ready P2(3), P3(2) -> P3. At 10: P2(3), P4(10), P5(8) -> P2. "
                     f"At 13: P5(8) before P4(10). Average TAT = {num(SJF['avg_tat'])}.")

tau, alpha, actual = [10], 0.5, [6, 4, 6, 4, 13, 13, 13]
for t_ in actual:
    tau.append(alpha * t_ + (1 - alpha) * tau[-1])
d.table("Predicting the next CPU burst", [
    ["burst n", *[str(k) for k in range(len(actual) + 1)]],
    ["actual  t(n)", *map(str, actual), ""],
    ["predicted  tau(n)", *[num(x) for x in tau]],
], col_w=[3.0] + [1.15] * (len(actual) + 1), size=20, hl={(2, None)},
    note="**tau(n+1) = a t(n) + (1 - a) tau(n)**  exponential average\n"
         f"a = {alpha}, tau(0) = {tau[0]}:  tau(1) = 0.5 x 6 + 0.5 x 10 = !!{num(tau[1])}!!",
    notes="Silberschatz Fig 6.3. a = 0 ignores recent history; a = 1 uses only the last burst. "
          "This is how SJF is approximated in practice.")

d.bullets("Shortest remaining time first (SRTF)", [
    "**Pre-emptive SJF**",
    "When a process arrives, compare its burst with the **remaining time** of the running one",
    "If the new one is shorter: **pre-empt**",
    "Check at every **arrival** and every **completion**",
    "Lower average waiting time than SJF; more context switches",
], notes="Also called shortest remaining time next (SRTN).")

input_table("SRTF example: the problem", SRTF_SET, extra="Also find the **response time** of each process",
            notes="Teacher slide 23.")

ev_rows = [["time", "arrives", "remaining times (ready + running)", "runs"]]
for t_, new, remd, chosen in SRTF["events"]:
    ev_rows.append([str(t_), ", ".join(new) or "-", "   ".join(f"{k}={v}" for k, v in remd.items()) or "-",
                    chosen or "idle"])
tall_table("SRTF: decision at each event", ev_rows, col_w=[1.3, 1.8, 7.4, 1.6], size=17,
        hl={(i, 3) for i in range(1, len(ev_rows))},
        notes="Pick the smallest remaining time; ties go to the earlier arrival (t=7: P2 and P5 both have 3).")
gantt_solution("SRTF example: solution", SRTF, ["at", "bt", "ct", "tat", "wt", "rt"], avg_line(SRTF),
               notes=f"Teacher slide 23. Average TAT = {num(SRTF['avg_tat'])}, average RT = {num(SRTF['avg_rt'])}. "
                     "The teacher's Gantt splits P3 at 3 (a decision point); same schedule. Note: the teacher's RT column gives the time of first run (0, 1, 2, 4, 10, 5); here RT = first run - arrival, the textbook definition.")

d.bullets("Round robin (RR)", [
    "Designed for **time-sharing**",
    "Each process gets a small **time quantum** q (10-100 ms)",
    "After q the process is **pre-empted** and goes to the **tail** of the ready queue",
    "New arrivals join the tail **before** the pre-empted process",
    "No process waits more than **(n - 1) q** for its next turn",
    "Pre-emptive; **no starvation**; good response time",
], notes="Rule used in all our examples: at the same instant, a new arrival enters the queue before the "
         "process whose quantum just ended (same as the teacher's slide 25).")

input_table("RR example: the problem", RR_SET, q=4, notes="Teacher slides 24-25.")

tr_rows = [["time", "runs", "ready queue after dispatch"]]
for t_, n, qu in RR["trace"]:
    tr_rows.append([str(t_), n, "  ".join(qu) or "(empty)"])
tall_table("RR (q = 4): ready-queue trace", tr_rows, col_w=[1.6, 1.6, 6.0], size=18,
        hl={(i, 1) for i in range(1, len(tr_rows))},
        notes="Write the queue at each dispatch. At 4: P2-P5 have arrived (P5 exactly at 4), so the queue is "
              "P2 P3 P4 P5 and then P1 goes to the tail.")
gantt_solution("RR (q = 4) example: solution", RR, ["at", "bt", "ct", "tat", "wt", "rt"], avg_line(RR),
               notes=f"Teacher slide 25. Average TAT = {num(RR['avg_tat'])}. Context switches: {RR['switches']}.")

# --- quantum size chart ---
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#888888", "axes.labelcolor": "#222222"})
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
d.image("Choosing the time quantum", QPNG,
        caption="small q: many switches (overhead).  large q: RR becomes !!FCFS!!.  rule: 80 % of bursts < q",
        notes="Computed for the example set above. With q >= 6 (the longest burst) RR gives exactly the FCFS "
              "schedule. Quantum should be large compared with the context-switch time.")

d.bullets("Priority scheduling", [
    "Each process has a **priority number**; the CPU goes to the **highest priority**",
    "Here: !!smaller number = higher priority!! (as in the teacher's notes)",
    "**Non-pre-emptive**: a new high-priority process waits for the current one",
    "**Pre-emptive**: it takes the CPU at once",
    "SJF is priority scheduling with priority = next burst",
    "Problem: **starvation**.  Fix: **aging** (raise priority while waiting)",
], notes="Always state the convention in your answer: low number = high priority, or the reverse. "
         "Aging example: raise priority by 1 every 15 minutes of waiting.")

gantt_solution("Non-pre-emptive priority: solution", PRIO, ["pr", "at", "bt", "ct", "tat", "wt", "rt"],
               avg_line(PRIO),
               notes="Teacher slides 26-27. At 3: ready P2(6), P3(3) -> P3. At 7: P2(6), P4(5), P6(4), P5(7), "
                     f"P7(10) -> P6, then P4, P2, P5, P7. Average TAT = {num(PRIO['avg_tat'])}. Teacher's slide 27 shows WT 18 for P7, but TAT 30 - BT 10 = 20; its RT column is the time of first run, not first run - AT.")
gantt_solution("Pre-emptive priority: solution", PPRIO, ["pr", "at", "bt", "ct", "tat", "wt", "rt"],
               avg_line(PPRIO),
               notes="Teacher slide 28. Each arrival with a smaller number pre-empts: P2 at 1, P3 at 2. P5 (4) "
                     f"runs 5-10, then P4 (5), P2 (6), P7 (9), P6 (10). Average TAT = {num(PPRIO['avg_tat'])}.")

# --- one set, all algorithms ---
CMP = [("P1", 0, 7), ("P2", 2, 4), ("P3", 4, 1), ("P4", 5, 4)]
algs = [("FCFS", schedule(CMP, "fcfs")), ("SJF", schedule(CMP, "sjf")), ("SRTF", schedule(CMP, "srtf")),
        ("RR q=2", schedule(CMP, "rr", q=2))]
fig, ax = plt.subplots(figsize=(10.5, 4.4), dpi=150)
xs = range(len(algs))
bw = 0.36
for off, key, col, lab in [(-bw / 2 - 0.01, "avg_wt", "#3B6EA8", "average waiting time"),
                           (bw / 2 + 0.01, "avg_tat", "#F06E6E", "average turnaround time")]:
    vals = [r[key] for _, r in algs]
    bars = ax.bar([x + off for x in xs], vals, width=bw, color=col, label=lab)
    for b_, v in zip(bars, vals):
        ax.text(b_.get_x() + b_.get_width() / 2, v + 0.15, num(v), ha="center", fontsize=12)
ax.set_xticks(list(xs)); ax.set_xticklabels([a for a, _ in algs], fontsize=14)
ax.set_ylabel("time units"); ax.grid(axis="y", color="#e5e5e5", linewidth=0.8); ax.set_axisbelow(True)
ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2)
fig.tight_layout()
CPNG = ASSETS / "unit2_compare.png"
fig.savefig(CPNG); plt.close(fig)
d.image("One process set, four algorithms", CPNG,
        caption="P1 (0, 7), P2 (2, 4), P3 (4, 1), P4 (5, 4):  !!SRTF!! has the lowest average waiting time",
        notes="Values computed by the same simulator. Average WT: " +
              ", ".join(f"{a} {num(r['avg_wt'])}" for a, r in algs) + ". RR trades waiting time for response "
              "time.")

d.table("Algorithms at a glance", [
    ["Algorithm", "Pre-emptive?", "Starvation?", "Strength", "Weakness"],
    ["FCFS", "no", "no", "simple", "convoy effect"],
    ["SJF", "no", "yes", "optimal average WT", "needs burst length"],
    ["SRTF", "yes", "yes", "lowest average WT", "overhead, needs burst"],
    ["Round robin", "yes", "no", "good response, fair", "depends on q"],
    ["Priority", "either", "yes (fix: aging)", "important jobs first", "starvation"],
], col_w=[2.4, 2.0, 2.4, 3.0, 3.0], size=19, notes="Revision table.")

# ======================================================================
# L11 multiprocessor and real-time
# ======================================================================
d.statement("what changes when there are many CPUs?", "Now the scheduler must also decide !!which CPU!!",
            notes="Lecture 11. Assume identical (homogeneous) processors.")


def mp(d, s):
    d.text(s, "Asymmetric", 0.8, 1.7, 5.6, 0.45, size=22, bold=True, align="c")
    d.box(s, 2.4, 2.3, 2.4, 0.8, "master CPU\nruns scheduler", fill="accent", size=16)
    for k in range(3):
        d.box(s, 0.9 + k * 1.85, 4.2, 1.6, 0.7, f"CPU {k + 1}", fill="paleblue", size=16)
        d.arrow(s, 3.6, 3.1, 1.7 + k * 1.85, 4.2, width=1.5)
    d.text(s, "one CPU does all scheduling and I/O; others run user code", 0.8, 5.2, 5.6, 0.8, size=16, align="c")
    d.text(s, "Symmetric (SMP)", 6.9, 1.7, 5.6, 0.45, size=22, bold=True, align="c")
    d.box(s, 7.3, 2.3, 4.8, 0.6, "common ready queue", fill="paleblue", size=16)
    for k in range(4):
        x = 7.1 + k * 1.35
        d.box(s, x, 3.3, 1.2, 0.6, f"CPU {k}", fill="pale", size=15)
        d.arrow(s, x + 0.6, 2.9, x + 0.6, 3.3, width=1.5)
        d.box(s, x, 4.3, 1.2, 0.5, "queue", fill="white", size=13)
        d.arrow(s, x + 0.6, 4.3, x + 0.6, 3.9, width=1.5)
    d.text(s, "or a private queue per CPU (below); each CPU schedules itself", 6.9, 5.2, 5.6, 0.8, size=16,
           align="c")


d.diagram("Multiprocessor scheduling: two approaches", mp,
          caption="SMP is used by Windows, Linux and macOS",
          notes="AMP: simple, only one CPU touches kernel data. SMP: each processor is self-scheduling; "
                "must avoid two CPUs picking the same process.")

p_h, cr_h = credit_and_path(d, "Htop on a 48 core computer.png")
d.split("Multiprocessor scheduling issues", [
    "**Processor affinity**: keep a process on the CPU where it ran (its data is in that **cache**); soft or hard",
    "**Load balancing**: keep all CPUs busy: **push** or **pull** migration",
    "Balancing works **against** affinity: a trade-off",
    "Multicore and hyper-threading look like more CPUs",
], path=p_h, caption="htop: 48 CPUs, each a target for the scheduler", credit=cr_h, ratio=0.5, size=21,
    notes="Hard affinity: sched_setaffinity() on Linux. Linux CFS does both push and pull migration. "
          "In the picture some CPUs are at 100 % and others idle: the balancer's job.")

d.statement("real-time scheduling", "A correct answer that comes !!too late!! is a wrong answer",
            notes="Hard vs soft real-time was in Unit 1. Now: how to schedule periodic real-time tasks.")


def periodic(d, s):
    x0, u, y = 1.0, 0.105, 3.2
    p, t_, dl = 30, 10, 25
    d.line(s, x0, y + 0.8, x0 + 100 * u, y + 0.8, width=2)
    for k in range(4):
        st = x0 + k * p * u
        d.box(s, st + 3 * u, y + 0.1, t_ * u, 0.7, "t", fill="pale", size=18)
        d.line(s, st, y - 0.4, st, y + 1.0, width=1.5)
        if k * p + dl <= 100:
            d.line(s, st + dl * u, y - 0.1, st + dl * u, y + 0.8, color="accent", width=2, dash=True)
    d.text(s, "d", x0 + dl * u - 0.2, y - 0.5, 0.4, 0.4, size=18, color=ACCENT, bold=True, align="c")
    d.arrow(s, x0, y - 0.55, x0 + p * u, y - 0.55, width=1.5, both=True)
    d.text(s, "period p", x0 + 0.6, y - 1.05, 2.0, 0.4, size=18)
    d.text(s, "time ->", 11.9, y + 0.85, 1.2, 0.4, size=16, color=GREY)
    d.bullet_block(s, ["Each task needs **t** units of CPU every **p** units, before deadline **d**:  0 <= t <= d <= p",
                       "**Utilisation** of a task = t / p;  rate = 1 / p",
                       "Usually d = p (deadline = start of next period)"], 0.9, 4.6, 11.6, 1.8, size=22)


d.diagram("Periodic real-time tasks", periodic,
          notes="Silberschatz Fig 6.15. Admission control: the scheduler admits a task only if it can "
                "guarantee its deadline.")

bound = lambda n: n * (2 ** (1 / n) - 1)
d.table("Rate monotonic (RM) scheduling", [
    ["n (tasks)", "1", "2", "3", "4", "5", "10", "infinity"],
    ["n (2^(1/n) - 1)", *[f"{bound(n):.3f}" for n in (1, 2, 3, 4, 5, 10)], f"ln 2 = {math.log(2):.3f}"],
], col_w=[2.6] + [1.15] * 6 + [2.3], size=20, hl={(1, 2)},
    note="**static priority = rate (1 / p)**: shorter period -> higher priority; pre-emptive\n"
         "schedulable if  **U = sum(t_i / p_i) <= n (2^(1/n) - 1)**  (sufficient, not necessary)\n"
         "RM is **optimal among fixed-priority** algorithms",
    notes="Liu and Layland, 1973. If U is above the bound the test says nothing: simulate to be sure.")

RM1_T = [("P1", 20, 50), ("P2", 35, 100)]
RM1, M1 = rt_schedule(RM1_T, "rm", 100)
assert not M1
U1 = sum(c / p for _, c, p in RM1_T)
s = d.gantt("RM example 1: schedulable", RM1, y=2.4,
            caption=f"U = 20/50 + 35/100 = **{num(U1)}**  <=  2(2^(1/2) - 1) = **{bound(2):.3f}**  ->  !!all deadlines met!!",
            notes="Silberschatz Fig 6.17. P1 (p=50, t=20) has the shorter period, so higher priority. "
                  "At 50 P1 pre-empts P2; P2 finishes at 75, before its deadline 100.")
unwrap_narrow(s)
d.text(s, "P1: t = 20, p = 50 (higher priority)     P2: t = 35, p = 100", 0.9, 4.2, W - 1.8, 0.5, size=20,
       align="c")
d.text(s, "releases: P1 at 0, 50;  P2 at 0", 0.9, 4.75, W - 1.8, 0.5, size=18, align="c", color=GREY)

RM2_T = [("P1", 25, 50), ("P2", 35, 80)]
RM2, M2 = rt_schedule(RM2_T, "rm", 80)
U2 = sum(c / p for _, c, p in RM2_T)
assert M2 and M2[0][0] == "P2" and M2[0][1] == 80
s = d.gantt("RM example 2: a deadline is missed", RM2, y=2.4,
            caption=f"U = 25/50 + 35/80 = **{num(U2)}**  >  {bound(2):.3f}:  test fails.  "
                    f"!!P2 misses its deadline at 80!! ({M2[0][2]} units left)",
            notes="Silberschatz Fig 6.18. P2 runs 25-50, is pre-empted by P1 at 50, resumes at 75 and still needs "
                  "5 units at its deadline 80.")
unwrap_narrow(s)
d.text(s, "P1: t = 25, p = 50     P2: t = 35, p = 80", 0.9, 4.2, W - 1.8, 0.5, size=20, align="c")
d.box(s, 0.9 + 80 * (W - 1.8) / 80 - 1.6, 1.55, 1.7, 0.45, "deadline P2", fill="white", line="none", size=14,
      color=ACCENT, bold=True)
d.line(s, W - 0.9, 1.95, W - 0.9, 3.4, color="accent", width=2.5, dash=True)

d.bullets("Earliest deadline first (EDF)", [
    "**Dynamic priority**: the job with the **earliest deadline** runs first",
    "Priorities change as new jobs are released; pre-emptive",
    "Schedulable if  **U = sum(t_i / p_i) <= 1**  (necessary and sufficient, d = p)",
    "!!Optimal!!: can use the CPU up to 100 %",
    "Tasks need not be periodic or have constant bursts",
    "Cost: more run-time work; overload behaviour is hard to predict",
], notes="Practical systems: EDF in Linux SCHED_DEADLINE; RM common in RTOS with fixed priorities.")

EDF, ME = rt_schedule(RM2_T, "edf", 150)
assert not ME
s = d.gantt("EDF example: the same tasks now fit", EDF, y=2.4,
            caption=f"U = **{num(U2)}** <= 1  ->  !!all deadlines met!!",
            notes="Silberschatz Fig 6.19. At 50 P1's new deadline is 100, P2's is 80, so P2 keeps the CPU. "
                  "At 100 P1 (deadline 150) pre-empts P2 (deadline 160).")
unwrap_narrow(s)
d.text(s, "deadlines: P1 at 50, 100, 150;  P2 at 80, 160", 0.9, 4.2, W - 1.8, 0.5, size=20, align="c")
d.text(s, "at 50 P2 (deadline 80) beats P1 (deadline 100): no pre-emption", 0.9, 4.75, W - 1.8, 0.5, size=18,
       align="c", color=GREY)

d.table("RM vs EDF", [
    ["", "Rate monotonic", "Earliest deadline first"],
    ["priority", "static: shorter period", "dynamic: earlier deadline"],
    ["schedulability test", "U <= n (2^(1/n) - 1)", "U <= 1"],
    ["max CPU use (guaranteed)", "about 69 % for large n", "100 %"],
    ["optimal among", "fixed-priority algorithms", "all algorithms (one CPU)"],
    ["run-time cost", "low", "higher"],
    ["example above", "P2 misses deadline", "all deadlines met"],
], col_w=[3.6, 4.2, 4.4], size=19, notes="10-mark question: explain RM and EDF with an example.")

# ======================================================================
# close
# ======================================================================
d.bullets("Practice questions (theory)", [
    "Draw the process state diagram and explain each transition. **(6)**",
    "What is a PCB? Explain its fields with a diagram. **(5)**",
    "What is a context switch? Why is it an overhead? **(3)**",
    "Compare user-level and kernel-level threads. **(5)**",
    "Explain the multithreading models with diagrams. **(6)**",
    "Compare long, short and medium-term schedulers. **(6)**",
    "Define CPU utilisation, throughput, TAT, WT and RT. **(5)**",
], numbered=True, size=23, notes="Marks in brackets are typical.")

EX = [("P1", 0, 5), ("P2", 1, 3), ("P3", 2, 1), ("P4", 3, 2), ("P5", 4, 3)]
ex_ans = {a: schedule(EX, k, q=2) for a, k in [("FCFS", "fcfs"), ("SJF", "sjf"), ("SRTF", "srtf"), ("RR", "rr")]}
RT_EX = [("T1", 1, 4), ("T2", 2, 6), ("T3", 3, 12)]
u_ex = sum(c / p for _, c, p in RT_EX)
_, m_rm = rt_schedule(RT_EX, "rm", 12)
d.bullets("Practice questions (numericals)", [
    "P1 (0, 5), P2 (1, 3), P3 (2, 1), P4 (3, 2), P5 (4, 3) as (arrival, burst). Draw Gantt charts and find "
    "average WT and TAT for **FCFS, SJF, SRTF, RR (q = 2)**. **(10)**",
    "Why is SJF optimal? Show it with three jobs of burst 8, 4, 2 arriving at 0. **(4)**",
    "Tasks T1 (t=1, p=4), T2 (t=2, p=6), T3 (t=3, p=12). Apply the RM test. Is the set RM-schedulable? "
    "Is it EDF-schedulable? **(6)**",
    "a = 0.5, tau(0) = 10, bursts 6, 4, 6. Predict the next burst. **(3)**",
], numbered=True, size=22,
    notes="Answers (from the simulator): average WT " +
          ", ".join(f"{a} {num(r['avg_wt'])}" for a, r in ex_ans.items()) + "; average TAT " +
          ", ".join(f"{a} {num(r['avg_tat'])}" for a, r in ex_ans.items()) +
          f". Q2: order 2, 4, 8 gives WT (0 + 2 + 6)/3 = 2.67 vs 8, 4, 2 gives (0 + 8 + 12)/3 = 6.67. "
          f"Q3: U = {u_ex:.3f} > {bound(3):.3f}, test inconclusive; simulation over one hyperperiod (12) "
          f"{'misses a deadline' if m_rm else 'meets all deadlines'}, so RM {'fails' if m_rm else 'works'}; "
          f"EDF works because U <= 1. Q4: tau = 10, 8, 6, 6 -> next = 6.")

d.summary([
    "A **process** is a program in execution: 5 states, kept in a **PCB**",
    "A **context switch** saves one PCB and loads another: pure overhead",
    "**Threads** share code, data and files; models: many-to-one, one-to-one, many-to-many",
    "Schedulers: **long** (admit), **short** (CPU), **medium** (swap)",
    "TAT = CT - AT;  WT = TAT - BT;  RT = first run - AT",
    "FCFS (convoy), SJF (optimal), SRTF, RR (quantum), priority (aging)",
    "Real-time: **RM** U <= n(2^(1/n) - 1);  **EDF** U <= 1",
], notes="Next unit: inter-process communication and synchronisation.")

d.references(extra=["Liu, Layland: Scheduling Algorithms for Multiprogramming in a Hard-Real-Time Environment, "
                    "JACM 20(1), 1973"])
d.save()
