"""Unit 3: Inter-process communication. Run: ~/.venvs/os-sem3/bin/python slides/unit3.py

Gap check (syllabus, teacher's Unit 2 slides 29-52, Silberschatz ch. 3 + 5, Tanenbaum 2.3, lab sheet) and where each item went:
- IPC models with real APIs (pipe, FIFO, shm_open/mmap, shmget, message queues, sockets, signals; Windows)  -> slides 5-7
- teacher: FIFO called "full duplex" (a Unix FIFO is half duplex)                                     -> exam trap on slide 6
- teacher: "shared memory does not use the kernel" (only after setup by system calls)                 -> slide 6 note
- race condition: all 20 interleavings counted; real failures (Therac-25, 2003 blackout, Dirty COW)    -> slides 8-9
- which requirement fails -> what goes wrong (race, no progress, starvation)                          -> slide 11
- flags-first attempt, Dekker's algorithm, a machine check of every attempt                           -> slide 15
- Bakery algorithm for n processes, worked ticket trace                                               -> slide 16
- atomic variables (C11, Java, Linux), mutex locks (teacher slide 48), spinlock vs mutex               -> slides 19-21
- semaphore queue trace, tracing exercises ("what can be printed?")                                   -> slides 26, 28
- priority inversion (Mars Pathfinder), priority inheritance, livelock vs deadlock vs starvation       -> slides 29-30
- teacher: critical region, conditional critical region, barrier                                      -> slide 33
- monitors in Java (synchronized, wait/notifyAll), Hoare vs Mesa semantics                             -> slide 36
- message passing in real systems (Mach, Binder, ALPC, MPI, Go)                                      -> slide 40
- readers-writers second variant, timeline of both variants, starvation                               -> slide 42
- dining philosophers solutions compared; cigarette smokers                                           -> slides 44, 46
- lab: pipe() + fork() program, POSIX semaphore + pthread mutex producer-consumer (both compiled, run)  -> slides 47-48
Exercises, numericals and full solutions: assignments/unit3.md (same numbers, from slides/unit3_calc.py).
"""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from oslides import *
from unit3_calc import (RACE, MC, EX1, EX2a, EX2b, EX2c, TRACE, BK_T, BK_ORDER, PI_NO, PI_YES, PI_NO_DONE,
                        PI_YES_DONE, RW1, RW2, sem_value, sem_trace, EC, EC_N)

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#888888", "axes.labelcolor": "#222222"})
d = Deck(3, "Inter-process Communication")
CODEBG = RGBColor(0xF6, 0xF6, 0xF6)
SAL, BLU, PAL, PBL = "#F06E6E", "#3B6EA8", "#FDE4E4", "#DDE8F4"


# ---------- local helpers (the kit stays untouched) ----------
def code_box(d, s, code, x, y, w, h, size=18, head=None):
    """Monospace block at (x, y); '!!' in a line highlights it (same rule as Deck.code)."""
    if head:
        d.text(s, head, x, y, w, 0.4, size=16, bold=True, align="c")
        y, h = y + 0.45, h - 0.45
    lines = code.strip("\n").split("\n")
    longest = max(len(l.replace("!!", "")) for l in lines)
    size = min(size, int((h - 0.3) * 72 / 1.22 / len(lines)), int((w - 0.35) * 72 / 0.6 / longest))
    b = d.box(s, x, y, w, min(h, len(lines) * size * 1.2 / 72 + 0.3), fill=CODEBG, line="light", lw=1)
    tf = b.text_frame
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = Inches(0.15); tf.margin_top = Inches(0.1)
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run(); r.text = ln.replace("!!", "") or " "
        r.font.name, r.font.size, r.font.color.rgb = MONO, Pt(size), BLACK
        if "!!" in ln:
            r.font.color.rgb = ACCENT; r.font.bold = True
    return b


def below(b, gap=0.12):
    """y just under a shape (inches): put the notes right after a code box."""
    return (b.top + b.height) / 914400 + gap


def circle(d, s, cx, cy, r, text="", fill="white", size=16, line="black"):
    return d.box(s, cx - r, cy - r, 2 * r, 2 * r, text, fill=fill, shape="oval", size=size, line=line)


def S(title, notes=None):
    s = d.new(notes); d.heading(s, title); return s


def bul(s, items, x, y, w, h, size=16, gap=4, numbered=False):
    return d.bullet_block(s, items, x, y, w, h, size=size, gap=gap, numbered=numbered)


def head(s, t, x, y, w, color=BLACK):
    d.text(s, t, x, y, w, 0.4, size=17, bold=True, align="c", color=color)


def line_at(s, t, y=6.4, size=16):
    d.text(s, t, 0.6, y, W - 1.2, 0.5, size=size, align="c", anchor="m")


def vis(s, draw, x, y, w, h, src=None):
    with d.region(s, x, y, w, h, src=src):
        draw(d, s)


def tab(s, rows, x, y, w, h=None, size=14, col_w=None, hl=(), align="c"):
    return d.table_at(s, rows, x, y, w, h, size=size, col_w=col_w, hl=hl, align=align)


def img(s, path, x, y, w, h, caption=None):
    d.picture(s, path, x, y, w, h)
    if caption:
        d.text(s, caption, x, y + h + 0.03, w, 0.35, size=12, color=GREY, align="c")


# ---------- charts (numbers from unit3_calc, asserted there) ----------
def chart_race():
    fig, ax = plt.subplots(figsize=(4.4, 3.3), dpi=150)
    ks = sorted(RACE)
    ax.bar([str(k) for k in ks], [RACE[k] for k in ks], color=[BLU if k == 5 else SAL for k in ks], width=0.6)
    for i, k in enumerate(ks):
        ax.text(i, RACE[k] + 0.2, str(RACE[k]), ha="center", fontsize=13)
    ax.set_xlabel("final value of count"); ax.set_ylabel("interleavings")
    ax.set_title(f"all {sum(RACE.values())} orders, start count = 5", fontsize=13, loc="left")
    fig.tight_layout(); p = ASSETS / "unit3_race.png"; fig.savefig(p); plt.close(fig)
    return p


def gantt_rows(ax, rows, colors, end):
    """rows: {name: [(start, end), ...]} drawn top to bottom."""
    names = list(rows)
    for k, nm in enumerate(names):
        for a, b in rows[nm]:
            ax.broken_barh([(a, b - a)], (len(names) - 1 - k - 0.35, 0.7), color=colors[nm], edgecolor="black", lw=0.8)
    ax.set_yticks(range(len(names))); ax.set_yticklabels(names[::-1])
    ax.set_xlim(0, end); ax.set_xticks(range(0, end + 1))
    ax.grid(axis="x", color="#e5e5e5", lw=0.8); ax.set_axisbelow(True)


def runs_of(slots, name):
    out = []
    for t, k in enumerate(slots):
        if k == name:
            if out and out[-1][1] == t: out[-1] = (out[-1][0], t + 1)
            else: out.append((t, t + 1))
    return out


def chart_prio():
    fig, axs = plt.subplots(2, 1, figsize=(7.6, 3.9), dpi=150, sharex=True)
    col = {"H": SAL, "M": "#BBBBBB", "L": BLU}
    for ax, slots, done, ttl in [(axs[0], PI_NO, PI_NO_DONE, "plain mutex: M runs while H waits"),
                                 (axs[1], PI_YES, PI_YES_DONE, "priority inheritance: L runs at H's priority")]:
        gantt_rows(ax, {k: runs_of(slots, k) for k in "HML"}, col, len(slots))
        ax.set_title(f"{ttl}  ->  H done at t = {done['H']}", fontsize=12, loc="left")
        ax.axvline(3, color="black", lw=1, ls="--")
    axs[1].set_xlabel("time; H asks for the lock at t = 3 (dashed); L holds it")
    fig.tight_layout(); p = ASSETS / "unit3_prio.png"; fig.savefig(p); plt.close(fig)
    return p


def chart_rw():
    fig, axs = plt.subplots(2, 1, figsize=(4.6, 4.6), dpi=150, sharex=True)
    col = {"R1": PBL, "R2": PBL, "R3": PBL, "R4": PBL, "W1": SAL}
    end = max(e for r in (RW1, RW2) for _, e in r.values())
    for ax, res, ttl in [(axs[0], RW1, "first: readers first"), (axs[1], RW2, "second: writers first")]:
        gantt_rows(ax, {k: [res[k]] for k in ["R1", "R2", "W1", "R3", "R4"]}, col, end)
        ax.set_title(f"{ttl}; W1 waits {res['W1'][0] - 2}", fontsize=12, loc="left")
        ax.set_xticks(range(0, end + 1, 2))
    axs[1].set_xlabel("time (W1 arrives at t = 2)")
    fig.tight_layout(); p = ASSETS / "unit3_rw.png"; fig.savefig(p); plt.close(fig)
    return p


P_RACE, P_PRIO, P_RW = chart_race(), chart_prio(), chart_rw()

# ---------- images ----------
p_tab, cr_tab = credit_and_path(d, "Tablet exchange, Coleraine station - geograph.org.uk - 2760218.jpg")
p_pipe, cr_pipe = credit_and_path(d, "Pipeline.svg")
p_lam, cr_lam = credit_and_path(d, "Leslie Lamport.jpg")
p_turn, cr_turn = credit_and_path(d, "47 50 Streets turnstiles vc.jpg")
p_sem, cr_sem = credit_and_path(d, "Semaphore Railway Signal - geograph.org.uk - 285124.jpg")
p_dij, cr_dij = credit_and_path(d, "Edsger Wybe Dijkstra.jpg")
p_mpf, cr_mpf = credit_and_path(d, "Mars Pathfinder Lander preparations.jpg")
p_hoare, cr_hoare = credit_and_path(d, "Sir Tony Hoare IMG 5125.jpg")
p_po, cr_po = credit_and_path(d, "USPS Post office boxes 1.jpg")
p_dp, cr_dp = credit_and_path(d, "An illustration of the dining philosophers problem.png")
p_barb, cr_barb = credit_and_path(d, "Barber's pole, Drummond Street - geograph.org.uk - 1352847.jpg")


def credits(s, *crs):
    d._credit(s, "Images: " + "; ".join(c.replace("Image: ", "") for c in crs))


# ======================================================================
# opening
# ======================================================================
d.cover(["Race conditions, critical sections", "Peterson, Bakery, TestAndSet, semaphores",
         "Event counters, monitors, messages", "Classical IPC problems, lab programs"],
        notes="Unit 3 of PCC-IT503. About 5 lecture hours (lessons 12 to 15). Exercises: assignments/unit3.pdf.")

d.two_col("Agenda and learning outcomes", "Agenda", [
    "Cooperating processes, **IPC models**, real system calls",
    "**Race conditions** and the **critical-section problem**",
    "Software: strict alternation, **Peterson**, Dekker, **Bakery**",
    "Hardware: interrupts, **TestAndSet**, Swap, CAS, mutex locks",
    "**Producer-consumer**, **semaphores**, priority inversion",
    "**Event counters**, critical regions, **monitors**",
    "**Message passing**",
    "Classical problems: **readers-writers**, **dining philosophers**, sleeping barber, smokers",
    "From the lab: `pipe()`, POSIX semaphores, pthreads",
], "You will be able to", [
    "**Define** race condition, critical section, mutual exclusion",
    "**State** the three requirements of a critical-section solution",
    "**Check** a proposed solution against them (find the bad interleaving)",
    "**Trace** semaphore code: which outputs are possible?",
    "**Write** semaphore and monitor code for the classical problems",
    "**Compare** busy waiting with blocking, semaphores with monitors",
    "**Use** pipes, semaphores and mutexes in C on Linux",
], takeaway="course outcome CO3: !!solve classical synchronization problems using IPC and semaphores!!",
    notes="Road map for lessons 12 to 15 of the lesson plan. Each outcome is a typical exam question.")

# ======================================================================
# IPC basics
# ======================================================================
d.statement("two processes share one variable.\nwhat can go wrong?",
            "Today: how processes talk to each other, and how they take turns.",
            notes="Ask the class first. Let them guess before the race-condition example.")

d.explain("Inter-process communication (IPC) in plain words",
          "Two cooks work in one kitchen.\n"
          "They can write orders on one !!shared whiteboard!!: fast, but two cooks must not write on the same line at the "
          "same moment.\n"
          "Or they can pass !!notes!! through a waiter: slower, but nobody overwrites anybody.\n"
          "The whiteboard is **shared memory**. The notes are **message passing**. Agreeing who writes when is "
          "**synchronization**.",
          ["!!independent!! process: shares no data with others",
           "!!cooperating!! process: shares data; can affect others",
           "why cooperate: **information sharing**, **speed-up**, **modularity**, **privilege separation**",
           "!!IPC!! = Inter-Process Communication: ways to **exchange data**",
           "!!synchronization!!: keep a correct **order of actions**"],
          notes="Definition from Silberschatz; the teacher's slides list speed-up, modularity, information sharing, "
                "privilege separation.")


def ipc_models(d, s):
    x, w = 1.4, 4.0
    d.text(s, "(a) Shared memory", x, 1.65, w, 0.5, size=22, bold=True, align="c")
    for i, (t, f) in enumerate([("process A", "white"), ("shared memory", "pale"), ("process B", "white")]):
        d.box(s, x, 2.25 + 0.75 * i, w, 0.75, t, fill=f, size=20)
    d.box(s, x, 4.5, w, 0.5, "", fill="none", line="light")
    d.box(s, x, 5.0, w, 0.75, "kernel", fill="light", size=20)
    d.line(s, x + w, 2.62, x + w + 0.4, 2.62, width=2)
    d.arrow(s, x + w + 0.4, 2.62, x + w + 0.4, 3.3, width=2)
    d.arrow(s, x - 0.4, 4.12, x - 0.4, 3.45, width=2)
    d.line(s, x, 4.12, x - 0.4, 4.12, width=2)
    d.text(s, "write", x + w + 0.45, 2.75, 1, 0.4, size=18, color=GREY)
    d.text(s, "read", x - 1.15, 3.6, 0.75, 0.4, size=18, color=GREY)
    x = 7.9
    d.text(s, "(b) Message passing", x, 1.65, w, 0.5, size=22, bold=True, align="c")
    d.box(s, x, 2.25, w, 0.75, "process A", size=20)
    d.box(s, x, 3.0, w, 0.75, "process B", size=20)
    d.box(s, x, 3.75, w, 0.75, "", fill="none", line="light")
    for i, m in enumerate(["m0", "m1", "m2", "...", "mn"]):
        d.box(s, x + i * w / 5, 4.5, w / 5, 0.5, m, fill="pale", size=18)
    d.box(s, x, 5.0, w, 0.75, "kernel (message queue)", fill="light", size=20)
    d.line(s, x, 2.62, x - 0.4, 2.62, width=2)
    d.arrow(s, x - 0.4, 2.62, x - 0.4, 4.75, width=2)
    d.line(s, x - 0.4, 4.75, x, 4.75, width=2)
    d.line(s, x + w, 4.75, x + w + 0.4, 4.75, width=2)
    d.arrow(s, x + w + 0.4, 4.75, x + w + 0.4, 3.38, width=2)
    d.text(s, "send", x - 1.2, 3.4, 0.75, 0.4, size=18, color=GREY)
    d.text(s, "receive", x + w + 0.45, 3.9, 1.3, 0.4, size=18, color=GREY)


s = S("Two models of IPC", notes="Silberschatz fig. 3.12. Shared memory needs synchronization by the processes themselves.")
vis(s, ipc_models, 0.5, TOP, W - 1.0, 3.3)
head(s, "Shared memory", 0.6, 4.55, 5.9)
bul(s, ["Kernel **maps** one region into both address spaces, once",
        "Then plain loads and stores: !!fastest!! IPC",
        "Processes must **synchronize** themselves (rest of this unit)"], 0.6, 4.95, 5.9, 1.9)
head(s, "Message passing", 6.8, 4.55, 5.9, color=ACCENT)
bul(s, ["`send()` / `receive()`: the **kernel copies** each message",
        "Slower (a system call per message), but no shared variables",
        "Works **across machines**; gives synchronization for free"], 6.8, 4.95, 5.9, 1.9)

d.table("IPC mechanisms and their real system calls", [
    ["Mechanism", "Direction, between whom", "POSIX / Linux calls", "Windows"],
    ["Pipe", "one way; related processes", "`pipe(fd)`, then `fork()`", "`CreatePipe()`"],
    ["FIFO (named pipe)", "one way; unrelated, by file name", "`mkfifo(\"/tmp/f\", 0666)`, `open()`",
     "`CreateNamedPipe()` (two-way allowed)"],
    ["Message queue", "both ways; any, by name or key", "`mq_open`, `mq_send`, `mq_receive`; System V `msgget`, `msgsnd`",
     "mailslots; ALPC inside Windows"],
    ["Shared memory", "both ways; any, by name or key", "`shm_open` + `mmap`; System V `shmget`, `shmat`",
     "`CreateFileMapping` + `MapViewOfFile`"],
    ["Socket", "both ways; same or other machine", "`socket`, `bind`, `connect`; `AF_UNIX`, `AF_INET`", "Winsock `socket()`"],
    ["Signal", "one way; a number only", "`kill(pid, SIGTERM)`, `sigaction()`", "console events (Ctrl+C)"],
], col_w=[2.2, 3.1, 4.6, 2.6], size=14, hl={(4, None)},
    note="the kernel copies every transfer except shared memory, where it only !!sets up!! the region (system calls)\n"
         "exam trap: a Unix **FIFO is half duplex**; for two-way talk open two FIFOs (Windows named pipes can be full duplex)",
    notes="Teacher's slides 33-38: pipes, FIFO, message queues, shared memory, direct and indirect links. The teacher's "
          "slide calls FIFO full duplex: true for Windows named pipes, not for Unix FIFOs (Silberschatz 3.6.3).")

s = S("Pipes and signals in practice", notes="Linux pipe capacity: 16 pages = 64 KiB since 2.6.11 (man 7 pipe). "
      "Signal numbers are those of Linux on x86 and ARM.")
img(s, p_pipe, 0.5, TOP, 4.2, 3.1, "the shell joins programs with pipes")
bul(s, ["`ls | wc -l`: the shell calls `pipe()`, then `fork()` twice",
        "Kernel keeps a **buffer** (64 KiB on Linux)",
        "`read()` **blocks** when empty; `write()` blocks when full",
        "Teacher's picture: a tap filling a bucket"], 0.5, 4.7, 5.8, 2.2, size=15)
head(s, "Signals: the smallest message (a number)", 6.6, TOP, 6.2)
tab(s, [["Signal", "No.", "Sent when", "Default action"],
        ["SIGINT", "2", "user presses Ctrl+C", "terminate"],
        ["SIGKILL", "9", "`kill -9 pid`", "terminate; cannot be caught"],
        ["SIGSEGV", "11", "bad memory access", "terminate + core dump"],
        ["SIGTERM", "15", "`kill pid`", "terminate"],
        ["SIGCHLD", "17", "a child stops or ends", "ignore"]], 6.6, TOP + 0.5, 6.2, 2.6, size=14,
    col_w=[1.3, 0.6, 2.2, 2.1])
bul(s, ["`sigaction()` installs a **handler** for most signals",
        "SIGKILL and SIGSTOP cannot be caught or ignored",
        "Lab link: the `kill` command of assignment 1 sends signals"], 6.6, 4.45, 6.2, 2.4, size=15)
credits(s, cr_pipe)

# ======================================================================
# race condition
# ======================================================================
s = S("Race condition: count++ is not one instruction",
      notes="Silberschatz 5.1. Each statement becomes load, modify, store. If T4 and T5 swap, count = 6. "
            "Either way the answer is wrong.")
code_box(d, s, """
/* count++ */
r1 = count;
r1 = r1 + 1;
count = r1;
""", 0.5, TOP, 2.95, 2.2, size=20, head="producer")
b = code_box(d, s, """
/* count-- */
r2 = count;
r2 = r2 - 1;
count = r2;
""", 3.6, TOP, 2.95, 2.2, size=20, head="consumer")
bul(s, ["`r1`, `r2` are **CPU registers**: one per process",
        "The CPU can switch processes **between any two** machine instructions",
        "Start: `count = 5`; one item produced, one consumed: the answer must be **5**",
        "The table shows one order that gives !!4!!; swap T4 and T5 and you get **6**"], 0.5, below(b, 0.25), 6.0, 2.6,
    size=17)
head(s, "One bad interleaving (count = 5 at start)", 6.8, TOP, 6.0)
tab(s, [["Time", "Process", "Instruction", "Result"],
        ["T0", "producer", "r1 = count", "r1 = 5"],
        ["T1", "producer", "r1 = r1 + 1", "r1 = 6"],
        ["T2", "consumer", "r2 = count", "r2 = 5"],
        ["T3", "consumer", "r2 = r2 - 1", "r2 = 4"],
        ["T4", "producer", "count = r1", "count = 6"],
        ["T5", "consumer", "count = r2", "count = 4"]], 6.8, TOP + 0.5, 6.0, 3.3, size=15,
    col_w=[0.8, 1.5, 2.1, 1.6], hl={(6, None)})
d.text(s, "the result depends on the !!order of access!!: that is a **race condition**", 6.8, 4.75, 6.0, 0.8, size=17,
       align="c")

s = S("Race condition: definition, odds, real failures",
      notes="Counts from unit3_calc.race_outcomes: all C(6,3) = 20 orders of the six instructions. "
            "Therac-25: Leveson and Turner, IEEE Computer 1993. 2003 blackout: US-Canada task force report, 2004. "
            "Dirty COW: CVE-2016-5195.")
head(s, "Definition", 0.5, TOP, 4.1)
bul(s, ["Two or more processes **read and write shared data** at the same time",
        "The result **depends on the order** in which they run",
        "Bugs are **rare** and hard to reproduce",
        "Cure: only !!one process at a time!! in the code that touches shared data",
        "**In plain words:** two clerks update one passbook at the same moment; one update is lost"],
    0.5, TOP + 0.45, 4.1, 5.2, size=15)
head(s, "How often does it go wrong?", 4.8, TOP, 4.0)
img(s, P_RACE, 4.8, TOP + 0.45, 4.0, 3.0)
bul(s, [f"6 instructions, 3 each: C(6,3) = **{sum(RACE.values())}** orders",
        f"only **{RACE[5]}** give the right 5; **{RACE[4]}** give 4, **{RACE[6]}** give 6"], 4.8, 4.6, 4.0, 2.2, size=15)
head(s, "Real failures", 9.0, TOP, 3.8)
bul(s, ["**Therac-25** (1985-87): race between operator edits and machine set-up; radiation overdoses",
        "**2003 North America blackout**: race in the alarm software; operators got no alarms",
        "**Dirty COW** (2016): race in Linux copy-on-write; any user could write read-only files"],
    9.0, TOP + 0.45, 3.8, 5.2, size=15)

# ======================================================================
# critical section
# ======================================================================
d.explain("Critical section in plain words",
          "On a single-track railway only one train may use the line between two stations. "
          "The driver must hold the !!token!! for that section. At the next station he hands it back.\n"
          "No token, no entry: two trains can never meet on the single line.",
          ["!!critical section (CS)!!: code that **accesses shared data**",
           "**entry section**: ask for the token (permission)",
           "**exit section**: give the token back",
           "**remainder section**: all other code",
           "!!mutual exclusion!!: at most **one** process in its CS"],
          path=p_tab, credit=cr_tab,
          notes="Photo: a driver and a signaller exchange the single-line token at Coleraine. Teacher's slides 42-43.")


def cs_structure(d, s):
    code_box(d, s, """
do {
   !!entry section
      critical section
   !!exit section
      remainder section
} while (true);
""", 0.7, 1.9, 5.6, 3.6, size=24)
    x, w = 7.6, 3.0
    items = [("entry section", "pale", "ask permission"), ("critical section", "accent", "use shared data"),
             ("exit section", "pale", "give permission back"), ("remainder section", "white", "other work")]
    for i, (t, f, why) in enumerate(items):
        y = 1.8 + i * 1.15
        d.box(s, x, y, w, 0.7, t, fill=f, size=20, bold=(f == "accent"))
        d.text(s, why, x + w + 0.15, y + 0.15, 2.4, 0.45, size=18, color=GREY)
        if i < 3:
            d.arrow(s, x + w / 2, y + 0.7, x + w / 2, y + 1.15, width=2)
    d.line(s, x, 5.6 - 0.25, x - 0.4, 5.6 - 0.25, width=2)
    d.line(s, x - 0.4, 5.35, x - 0.4, 2.15, width=2)
    d.arrow(s, x - 0.4, 2.15, x, 2.15, width=2)


s = S("Critical-section structure and the three requirements",
      notes="General structure from Silberschatz; teacher's slide 44. Learn the three requirements by heart: "
            "every solution in this unit is checked against them.")
vis(s, cs_structure, 0.5, TOP, W - 1.0, 2.75)
bul(s, ["!!1. Mutual exclusion!!: if one process is in its CS, no other process is in its CS",
        "!!2. Progress!!: if the CS is free, only processes in their entry/exit sections decide who goes next, "
        "and the decision cannot wait forever",
        "!!3. Bounded waiting!!: a limit on how often others enter before a waiting process gets in",
        "Assume **nothing** about speed or number of CPUs"], 0.5, 4.0, 6.6, 2.9, size=15, gap=2)
tab(s, [["If this fails ...", "... this happens"],
        ["mutual exclusion", "**race condition**: corrupted data"],
        ["progress", "CS is free, yet nobody may enter"],
        ["bounded waiting", "one process waits forever: **starvation**"]], 7.4, 4.1, 5.4, 1.9, size=15,
    col_w=[2.1, 3.3])

# ======================================================================
# software solutions
# ======================================================================
s = S("Ways to build the entry section; attempt 1: a lock variable",
      notes="Road map of solutions, left to right. The lock variable: Tanenbaum 2.3.3. Test and set of lock are two "
            "separate steps, so the same race happens on lock itself.")
tab(s, [["Software", "Hardware", "OS and language", "No shared memory"],
        ["lock variable (wrong)", "disable interrupts", "mutex, semaphores", "message passing"],
        ["strict alternation", "TestAndSet", "event counters", "pipes, sockets"],
        ["Peterson, Dekker, Bakery", "Swap, CAS, atomics", "monitors, critical regions", ""]],
    0.5, TOP, W - 1.0, 1.6, size=15)
d.text(s, "<- low level, busy waiting  ...  high level, blocking ->", 0.5, 2.8, W - 1.0, 0.35, size=13,
       color=GREY, align="c")
code_box(d, s, """
int lock = 0;   /* 0 = free */

while (true) {
    while (lock != 0) ;   /* wait */
    lock = 1;
    critical_section();
    lock = 0;
    remainder_section();
}
""", 0.5, 3.3, 6.2, 3.5)
bul(s, ["P0 reads `lock = 0`", "**switch** before P0 writes 1", "P1 reads `lock = 0` too", "Both enter the CS",
        "!!Mutual exclusion fails!!: testing and setting `lock` are two steps"], 7.0, 3.3, 5.8, 3.5, size=17)

s = S("Attempt 2: strict alternation",
      notes="Tanenbaum / Silberschatz algorithm 1. Classic exam answer: strict alternation satisfies mutual "
            "exclusion but violates progress.")
d.text(s, "`int turn = 0;`  /* shared by P0 and P1 */", 0.5, TOP, 6.6, 0.4, size=16, align="c")
code_box(d, s, """
/* process P0 */
while (true) {
  while (turn != 0) ;
  critical_section();
  !!turn = 1;
  remainder_section();
}
""", 0.5, TOP + 0.45, 3.25, 3.0, size=17)
b = code_box(d, s, """
/* process P1 */
while (true) {
  while (turn != 1) ;
  critical_section();
  !!turn = 0;
  remainder_section();
}
""", 3.85, TOP + 0.45, 3.25, 3.0, size=17)
bul(s, ["`turn` says **whose turn** it is", "The two processes must **alternate**: 0, 1, 0, 1 ...",
        "A waiting process **spins** (busy waiting)"], 0.5, below(b, 0.25), 6.6, 2.0, size=17)
head(s, "Why it fails", 7.3, TOP, 5.5)
tab(s, [["Step", "Event", "turn"],
        ["1", "P0 enters CS, leaves, sets turn = 1", "1"],
        ["2", "P1 enters CS, leaves, sets turn = 0", "0"],
        ["3", "P0 enters CS, leaves, sets turn = 1", "1"],
        ["4", "P1 is in a **long** remainder section", "1"],
        ["5", "P0 wants the CS again: **waits**", "1"]], 7.3, TOP + 0.5, 5.5, 2.9, size=14,
    col_w=[0.7, 4.0, 0.8], hl={(5, None)})
bul(s, ["mutual exclusion: **yes**", "!!progress: no!!: a process outside its CS blocks P0"], 7.3, 4.7, 5.5, 1.5,
    size=16)

s = S("Peterson's solution (two processes, Gary Peterson 1981)",
      notes="Silberschatz 5.3. Software only; relies on atomic loads and stores. turn holds only one value, so exactly "
            "one of the two while-conditions is true.")
code_box(d, s, """
int turn;          /* shared */
boolean flag[2];   /* shared */

do {    /* process Pi; j = 1 - i */
    flag[i] = true;
    turn = j;
    !!while (flag[j] && turn == j) ;
        /* critical section */
    flag[i] = false;
        /* remainder section */
} while (true);
""", 0.5, TOP, 5.3, 3.9)
bul(s, ["`flag[i] = true`: I want to enter", "`turn = j`: but **you go first**",
        "Wait only if j wants in **and** it is j's turn"], 0.5, 5.15, 5.3, 1.3, size=15)
head(s, "Both want in at the same time", 6.1, TOP, 6.7)
tab(s, [["Step", "P0", "P1", "flag[0]", "flag[1]", "turn"],
        ["1", "flag[0] = true", "", "T", "F", "-"],
        ["2", "", "flag[1] = true", "T", "T", "-"],
        ["3", "turn = 1", "", "T", "T", "1"],
        ["4", "", "turn = 0", "T", "T", "0"],
        ["5", "turn == 1? no", "", "T", "T", "0"],
        ["6", "enters CS", "turn == 0? yes: waits", "T", "T", "0"]], 6.1, TOP + 0.45, 6.7, 2.8, size=13,
    col_w=[0.6, 1.7, 2.3, 0.7, 0.7, 0.7], hl={(6, 1)})
bul(s, ["!!Mutual exclusion!!: both inside needs turn = 0 **and** turn = 1: impossible",
        "!!Progress!!: if Pj does not want in, flag[j] = false and Pi enters at once",
        "!!Bounded waiting!!: Pi waits for **at most one** entry of Pj",
        "Limits: 2 processes, busy waiting; modern CPUs reorder memory, so real code needs **memory barriers**"],
    6.1, 4.45, 6.7, 2.45, size=15, gap=2)
line_at(s, "**In plain words:** two polite people at a door both say \"after you\"; whoever said it last waits.",
        y=6.45, size=15)

s = S("Attempt 3, Dekker's algorithm, and a machine check",
      notes="Dekker (1965, published by Dijkstra) was the first correct two-process software solution. "
            "The table comes from slides/unit3_calc.py: it explores every interleaving of the two processes and "
            "looks for a state with both in the CS, and for a reachable state from which nobody can ever enter.")
code_box(d, s, """
/* Dekker, process Pi, j = 1 - i */
flag[i] = true;
while (flag[j]) {
    if (turn == j) {
        flag[i] = false;   /* back off */
        while (turn == j) ;
        flag[i] = true;
    }
}
    /* critical section */
turn = j;
flag[i] = false;
""", 0.5, TOP, 5.6, 4.1)
bul(s, ["**Attempt 3 (flags first):** `flag[i] = true; while (flag[j]);`",
        "Both set the flag, both wait: **stuck forever**",
        "Dekker adds `turn` to decide who **backs off**"], 0.5, 5.35, 5.6, 1.5, size=15)
yn = lambda b: "yes" if b else "!!no!!"
rows = [["Algorithm (2 processes)", "Mutual exclusion?", "Can get stuck?"]]
for name, key in [("lock variable", "lockvar"), ("check flag[j], then set flag[i]", "check_first"),
                  ("flags first (attempt 3)", "flag_first"), ("Peterson with turn = i (a bug)", "turn_self"),
                  ("Peterson", "peterson"), ("Dekker", "dekker")]:
    me, stuck = MC[key]
    rows.append([name, yn(me), "!!yes!!" if stuck else "no"])
head(s, "Every interleaving checked by a program", 6.4, TOP, 6.4)
tab(s, rows, 6.4, TOP + 0.5, 6.4, 3.2, size=14, col_w=[3.4, 1.6, 1.4], hl={(5, None), (6, None)})
bul(s, ["A correct solution: mutual exclusion **yes**, stuck **no**",
        "One wrong line (`turn = i`) breaks Peterson: always **check** a solution, never trust it"],
    6.4, 5.0, 6.4, 1.8, size=15)

s = S("Bakery algorithm (Leslie Lamport, 1974): n processes",
      notes="Silberschatz (older editions) and Lamport, CACM 17(8), 1974. Numbers from unit3_calc.bakery: "
            "P1 and P3 read max = 1 at the same moment and both get ticket 2.")
img(s, p_lam, 0.5, TOP, 2.9, 3.2, "Leslie Lamport")
bul(s, ["**In plain words:** take a ticket at the bakery; the smallest number is served first",
        "Same ticket? the **smaller process id** goes first",
        "Works for **n** processes; needs only reads and writes"], 0.5, 4.75, 2.9, 2.15, size=14, gap=2)
code_box(d, s, """
/* shared: choosing[n], number[n] = 0 */
/* process Pi */
choosing[i] = true;
number[i] = 1 + max(number[0..n-1]);
choosing[i] = false;
for (j = 0; j < n; j++) {
    while (choosing[j]) ;
    !!while (number[j] != 0 &&
    !!   (number[j], j) < (number[i], i)) ;
}
    /* critical section */
number[i] = 0;
""", 3.6, TOP, 5.3, 4.3)
bul(s, ["`(a, b) < (c, d)`: a < c, or a = c and b < d", "`choosing[]` stops a reader seeing a half-set ticket"],
    3.6, 5.55, 5.3, 1.3, size=14, gap=2)
head(s, "Worked example", 9.1, TOP, 3.7)
mx = {0: 0, 3: 1, 1: 1, 2: 2}
tab(s, [["Process", "max seen", "ticket", "order"]] +
    [[f"P{p}", str(mx[p]), str(BK_T[p]), str(BK_ORDER.index(p) + 1)] for p in [0, 1, 2, 3]],
    9.1, TOP + 0.45, 3.7, 2.1, size=14, col_w=[1.0, 1.0, 0.8, 0.9])
bul(s, ["P0 comes alone: ticket 1", "P1 and P3 read max = 1 **together**: both get 2",
        "P2 reads later: ticket 3", "Order: " + ", ".join(f"P{p}" for p in BK_ORDER)], 9.1, 3.85, 3.7, 3.0,
    size=14, gap=2)
credits(s, cr_lam)

s = d.quiz("Test yourself: critical sections", [
    (1, "Name the three requirements. Which one does strict alternation break, and how?"),
    (2, "In Peterson's code, swap the two lines `flag[i] = true;` and `turn = j;`. Find an order that puts both "
        "processes in the CS."),
    (3, "In the Bakery algorithm, why is `choosing[]` needed? Give an order of steps that fails without it."),
], notes="1: mutual exclusion, progress, bounded waiting; strict alternation breaks progress (a process in its "
         "remainder section blocks the other). 2: P0 sets turn = 1; P1 sets turn = 0, flag[1] = true, tests "
         "flag[0] = false and enters; P0 sets flag[0] = true, tests turn == 1? no (turn = 0) and enters: both inside. "
         "3: Pi computes max but has not stored its ticket; Pj with a larger id sees number[i] = 0 and enters; "
         "then Pi stores the same ticket, has the smaller id, and also enters. Full solutions: assignment Part A.")
code_box(d, s, """
do {    /* Pi, j = 1 - i */
    !!turn = j;         /* swapped */
    !!flag[i] = true;
    while (flag[j] && turn == j) ;
        /* critical section */
    flag[i] = false;
} while (true);
""", 0.7, 4.0, 5.8, 2.85, size=17, head="for question 2: Peterson, two lines swapped")
code_box(d, s, """
number[i] = 1 + max(number[0..n-1]);
for (j = 0; j < n; j++)
    while (number[j] != 0 &&
       (number[j], j) < (number[i], i)) ;
    /* critical section */
number[i] = 0;
""", 6.8, 4.0, 5.9, 2.85, size=17, head="for question 3: Bakery without choosing[]")

# ======================================================================
# hardware
# ======================================================================
s = S("Hardware support: disable interrupts, TestAndSet",
      notes="Teacher's slide 47: disabling interrupts is feasible on one CPU only. Silberschatz 5.4; Tanenbaum calls "
            "the instruction TSL. The first caller sees false and enters; the others see true and spin.")
head(s, "1. Disable interrupts", 0.5, TOP, 3.9)
bul(s, ["`disable_interrupts();` CS `enable_interrupts();`", "No interrupt, so **no context switch** in the CS",
        "Problem: unsafe for **user** processes; a bug **hangs** the system",
        "Problem: useless on **multiprocessors**: other CPUs still run",
        "Used only **inside the kernel**, for a few instructions"], 0.5, TOP + 0.45, 3.9, 5.2, size=15)
head(s, "2. TestAndSet (TSL)", 4.6, TOP, 4.3)
code_box(d, s, """
boolean test_and_set(boolean *t) {
    boolean rv = *t;
    *t = true;
    return rv;
}   /* ONE atomic instruction */
""", 4.6, TOP + 0.45, 4.3, 1.9)
code_box(d, s, """
boolean lock = false;
do {
    !!while (test_and_set(&lock)) ;
        /* critical section */
    lock = false;
        /* remainder section */
} while (true);
""", 4.6, 3.75, 4.3, 2.3)
d.text(s, "returns the **old** value and sets lock = true, in one step", 4.6, 6.15, 4.3, 0.6, size=14, align="c")
img(s, p_turn, 9.1, TOP, 3.7, 2.6)
bul(s, ["**In plain words:** a turnstile checks your ticket and lets one person through in **one push**; "
        "it cannot be split in two", "!!atomic!!: done as one step that cannot be interrupted"],
    9.1, 3.95, 3.7, 2.9, size=15)
credits(s, cr_turn)

s = S("Swap, compare-and-swap and atomic variables",
      notes="Older Silberschatz editions use Swap; newer ones compare_and_swap. CAS is the basis of lock-free code. "
            "Same properties as TestAndSet: mutual exclusion, but no bounded waiting.")
code_box(d, s, """
void swap(bool *a, bool *b) {
  bool t = *a;
  *a = *b; *b = t;
}  /* atomic: x86 XCHG */

bool lock = false;  /* shared */
bool key = true;    /* local */
!!while (key == true)
!!    swap(&lock, &key);
    /* critical section */
lock = false;
""", 0.5, TOP, 3.95, 4.6, head="Swap")
code_box(d, s, """
int cas(int *v, int expected,
        int new_value) {
  int t = *v;
  if (*v == expected)
      *v = new_value;
  return t;
}  /* atomic: x86 CMPXCHG */

!!while (cas(&lock, 0, 1) != 0)
    ;
    /* critical section */
lock = 0;
""", 4.7, TOP, 3.95, 4.6, head="compare_and_swap (CAS)")
code_box(d, s, """
/* C11 */
atomic_int count = 0;
atomic_fetch_add(&count, 1);

// Java
var c = new AtomicInteger();
c.incrementAndGet();

/* Linux kernel */
atomic_t v;
atomic_inc(&v);
""", 8.9, TOP, 3.95, 4.6, head="atomic variables")
bul(s, ["Swap: the process that swaps out `false` enters",
        "CAS: write the new value **only if** the old one is still `expected`",
        "!!atomic variable!!: `count++` as one instruction: the race of slide 8 disappears",
        "All three: mutual exclusion **yes**, bounded waiting !!no!!"], 0.5, 5.75, W - 1.0, 1.2, size=15, gap=1)

s = S("Bounded waiting with TestAndSet; mutex locks",
      notes="Silberschatz 5.4 (bounded TSL) and 5.5 (mutex locks). Teacher's slide 48: a lock is acquired in the "
            "entry section and released in the exit section.")
code_box(d, s, """
do {
    waiting[i] = true;
    key = true;
    while (waiting[i] && key)
        key = test_and_set(&lock);
    waiting[i] = false;
        /* critical section */
    !!j = (i + 1) % n;
    !!while ((j != i) && !waiting[j])
    !!    j = (j + 1) % n;
    if (j == i) lock = false;
    else        waiting[j] = false;
        /* remainder section */
} while (true);
""", 0.5, TOP, 6.0, 4.5, head="TestAndSet with bounded waiting")
bul(s, ["On exit, scan **in cyclic order** i+1, i+2, ...", "Hand the CS **directly** to the next waiter",
        "Any process waits at most **n - 1** turns"], 0.5, 5.75, 6.0, 1.2, size=15, gap=1)
code_box(d, s, """
acquire() {
    while (!available)
        ;   /* busy wait */
    available = false;
}
release() {
    available = true;
}
""", 6.8, TOP, 6.0, 2.6, head="Mutex lock (both calls atomic)")
code_box(d, s, """
pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER;
pthread_mutex_lock(&m);
    /* critical section */
pthread_mutex_unlock(&m);
""", 6.8, 3.9, 6.0, 1.6, head="The same in C (POSIX threads)")
bul(s, ["!!mutex!! = **mut**ual **ex**clusion lock: `acquire()` before the CS, `release()` after",
        "Simplest tool; the lab uses it"], 6.8, 5.6, 6.0, 1.3, size=15, gap=1)

s = S("Spinlock or mutex? Busy waiting vs blocking",
      notes="Exam point: compare the two implementations of a semaphore. Teacher's slide 39 lists spinlock as a "
            "synchronization method.")
tab(s, [
    ["", "Spinlock (busy waiting)", "Mutex / blocking semaphore"],
    ["Waiting process", "**loops** on the CPU", "**sleeps** in a queue"],
    ["Cost of waiting", "wasted CPU cycles", "two context switches"],
    ["Best for", "**short** CS on a multiprocessor", "**long** CS, any machine"],
    ["On one CPU", "useless: the holder cannot run while we spin", "fine"],
    ["Sleep inside the CS?", "never", "allowed"],
    ["Linux example", "`spin_lock()` in the kernel, interrupt handlers", "`mutex_lock()`, `pthread_mutex_lock()`"],
], 0.6, TOP + 0.1, W - 1.2, 4.3, col_w=[2.7, 4.7, 4.7], size=18)
line_at(s, "real mutexes are **adaptive**: they spin a short time, then sleep (Linux **futex**)\n"
           "a semaphore whose `wait()` spins is also called a !!spinlock!!", y=6.1, size=18)

# ======================================================================
# producer-consumer, semaphores
# ======================================================================
d.statement("busy waiting wastes the CPU.\ncan a waiting process sleep instead?",
            "Yes, but first: the problem that needs it.",
            notes="All solutions so far spin. We now move to blocking: sleep and wakeup, semaphores.")


def buffer_draw(d, s):
    d.box(s, 0.6, 2.7, 2.2, 1.0, "Producer", fill="paleblue", size=22)
    d.box(s, 10.5, 2.7, 2.2, 1.0, "Consumer", fill="paleblue", size=22)
    x0, cw, n = 3.6, 0.8, 8
    full = {2, 3, 4, 5}
    for k in range(n):
        d.box(s, x0 + k * cw, 2.8, cw, 0.8, "item" if k in full else "", fill="pale" if k in full else "white", size=16)
        d.text(s, str(k), x0 + k * cw, 3.62, cw, 0.3, size=16, align="c", color=GREY)
    d.arrow(s, 2.8, 3.2, 3.6, 3.2, width=2)
    d.arrow(s, x0 + n * cw, 3.2, 10.5, 3.2, width=2)
    d.arrow(s, x0 + 6.5 * cw, 4.7, x0 + 6.5 * cw, 4.0, color="accent", width=2.5)
    d.text(s, "in = 6  (next free slot)", x0 + 5.0 * cw, 4.75, 3.4, 0.4, size=18, color=ACCENT)
    d.arrow(s, x0 + 2.5 * cw, 1.95, x0 + 2.5 * cw, 2.75, color="blue", width=2.5)
    d.text(s, "out = 2  (first full slot)", x0 + 0.4 * cw, 1.55, 3.6, 0.4, size=18, color=BLUE)


s = S("Producer-consumer (bounded buffer) and the lost wake-up",
      notes="Circular buffer with n slots (teacher's slides 50-51). Tanenbaum 2.3.4: the lost wake-up motivates "
            "Dijkstra's semaphore.")
vis(s, buffer_draw, 0.5, TOP, W - 1.0, 2.45)
code_box(d, s, """
/* producer */
while (true) {
  item = produce();
  while (count == n) ;
  buffer[in] = item;
  in = (in + 1) % n;
  !!count = count + 1;
}
""", 0.5, 3.7, 3.3, 3.2)
code_box(d, s, """
/* consumer */
while (true) {
  while (count == 0) ;
  item = buffer[out];
  out = (out + 1) % n;
  !!count = count - 1;
  consume(item);
}
""", 3.95, 3.7, 3.3, 3.2)
head(s, "Sleep and wakeup: the lost wake-up", 7.5, 3.7, 5.3)
bul(s, ["Each part is right alone; together `count` has a **race**",
        "Idea: `sleep()` instead of spinning; `wakeup(p)` the partner",
        "Consumer reads `count == 0`, then **switch**",
        "Producer adds an item, calls `wakeup(consumer)`: consumer is not asleep yet, the wake-up is **lost**",
        "Both end up asleep **forever**",
        "Fix: a counter that !!remembers wake-ups!!: the semaphore"], 7.5, 4.1, 5.3, 2.8, size=14, gap=2)

d.explain("Semaphore in plain words",
          "A car park shows a sign: \"12 places free\". Each car that enters takes one place: the number goes "
          "down. Each car that leaves gives one back: the number goes up. At 0 the next car !!waits!! at the gate "
          "until a car leaves.\nThe sign is the semaphore. The name comes from the railway signal (photo) that tells "
          "a train to stop or go.",
          ["!!semaphore S!!: an integer, changed only by two **atomic** calls",
           "**wait(S)** (P, Dutch proberen, to test): take one, or sleep",
           "**signal(S)** (V, verhogen, to increment): give one back, wake a sleeper",
           "!!counting!! semaphore: any value >= 0, for a pool of n resources",
           "!!binary!! semaphore: 0 or 1, works like a **mutex**"],
          path=p_sem, credit=cr_sem,
          notes="Dijkstra introduced semaphores in 1965. P and V are the original Dutch names.")

s = S("Semaphore: definition and two uses",
      notes="Classical busy-waiting definition from Silberschatz 5.6. The initial value decides the use: 1 for a lock, "
            "0 for an event, n for a pool. A counting semaphore can be built from binary ones: equal power.")
img(s, p_dij, 0.5, TOP, 3.2, 3.6, "Edsger W. Dijkstra (1930-2002), 1965")
bul(s, ["Remembers wake-ups, so none is lost", "Initial value: **1** lock, **0** event, **n** pool"],
    0.5, 5.15, 3.2, 1.7, size=15)
code_box(d, s, """
wait(S) {
    while (S <= 0)
        ;     /* busy wait */
    S--;
}

signal(S) {
    S++;
}
""", 3.95, TOP, 4.2, 3.4, head="wait() and signal()")
bul(s, ["Test and decrement: **one atomic step**", "This version **spins**: a spinlock",
        "Counting: `empty`, `full`; binary: `mutex`"], 3.95, 4.85, 4.2, 2.0, size=15)
code_box(d, s, """
/* 1. mutual exclusion */
semaphore mutex = 1;
!!wait(mutex);
    /* critical section */
!!signal(mutex);

/* 2. ordering: S1 before S2 */
semaphore synch = 0;
/* P1 */  S1; !!signal(synch);
/* P2 */  !!wait(synch); S2;
""", 8.4, TOP, 4.4, 4.3, head="Two uses")
bul(s, ["P2 cannot run S2 until P1 has run S1"], 8.4, 5.75, 4.4, 1.1, size=15)
credits(s, cr_dij)

s = S("Semaphore without busy waiting: a worked trace",
      notes="Silberschatz 5.6.2. The list is usually FIFO, which gives bounded waiting. Trace from unit3_calc.sem_trace "
            "with S = 2 and four processes.")
code_box(d, s, """
typedef struct {
    int value;
    struct process *list;
} semaphore;

wait(semaphore *S) {
    S->value--;
    if (S->value < 0) {
        add me to S->list;
        !!block();
    }
}
""", 0.5, TOP, 4.0, 4.5)
code_box(d, s, """
signal(semaphore *S) {
    S->value++;
    if (S->value <= 0) {
        remove a process P
          from S->list;
        !!wakeup(P);
    }
}
/* value < 0: |value| =
   number of waiters */
""", 4.65, TOP, 4.0, 4.5)
bul(s, ["**block()** moves the caller to the waiting queue; **wakeup(P)** makes P ready",
        "Teacher's \"queuing implementation of semaphores\""], 0.5, 5.75, 8.1, 1.1, size=15, gap=1)
head(s, "S = 2, four processes", 8.85, TOP, 4.0)
tab(s, [["Call", "S", "Queue", "Effect"]] + [[f"{p} {op}", str(v), q, n] for p, op, v, q, n in TRACE],
    8.85, TOP + 0.45, 4.0, 3.6, size=13, col_w=[1.55, 0.45, 0.85, 1.15])
bul(s, ["S < 0: **|S|** processes wait", "S = 2: at most **2** inside together"], 8.85, 5.4, 4.0, 1.4, size=15)

s = S("Bounded buffer with semaphores, and how to get it wrong",
      notes="Silberschatz 5.7.1; the standard exam answer: two counting semaphores and one binary. Swapping the "
            "producer's two waits gives the deadlock on the right (Tanenbaum). The table shows a second misuse: "
            "two processes take S and Q in opposite order.")
code_box(d, s, """
/* producer */
do {
  item = produce();
  !!wait(empty);
  wait(mutex);
   /* add to buffer */
  signal(mutex);
  !!signal(full);
} while (true);
""", 0.5, TOP, 3.2, 3.7)
code_box(d, s, """
/* consumer */
do {
  !!wait(full);
  wait(mutex);
   /* take from buffer */
  signal(mutex);
  !!signal(empty);
  consume(item);
} while (true);
""", 3.85, TOP, 3.2, 3.7)
d.text(s, "`mutex = 1`  |  `empty = n` (free slots)  |  `full = 0` (full slots)", 0.5, 4.95, 6.55, 0.4, size=15,
       align="c")
bul(s, ["Swap the producer's waits: `wait(mutex); wait(empty);`",
        "Buffer **full**: producer holds `mutex`, sleeps on `empty`",
        "Consumer sleeps on `mutex`: nobody can signal: !!deadlock!!",
        "Rule: wait on the **counting** semaphore first"], 0.5, 5.35, 6.55, 1.55, size=14, gap=1)
head(s, "Wrong order of waits: deadlock (S = Q = 1)", 7.3, TOP, 5.5)
tab(s, [["Time", "P0", "P1", "S", "Q"],
        ["start", "", "", "1", "1"],
        ["T1", "wait(S)", "", "0", "1"],
        ["T2", "", "wait(Q)", "0", "0"],
        ["T3", "wait(Q): blocks", "", "0", "-1"],
        ["T4", "", "wait(S): blocks", "-1", "-1"]], 7.3, TOP + 0.5, 5.5, 2.6, size=14,
    col_w=[0.9, 1.8, 1.8, 0.5, 0.5], hl={(4, 1), (5, 2)})
bul(s, ["Each waits for a signal only the other can send (Unit 4: deadlock)",
        "Swap `wait` and `signal`: **no mutual exclusion**",
        "Forget a `signal`: everyone blocks later",
        "LIFO wait queue: a process can **starve**"], 7.3, 4.4, 5.5, 2.5, size=15, gap=2)

s = S("Tracing semaphores: what can be printed?",
      notes="Every output set comes from unit3_calc.outputs, which runs all interleavings. Counting rule: final value = "
            "initial - waits + signals (if no process is still blocked, it is >= 0).")
code_box(d, s, """
/* exercise 1: s = 0, t = 0 */
P1: print("A"); signal(s);
    wait(t);    print("C");
P2: wait(s);    print("B");
    signal(t);  print("D");
""", 0.5, TOP, 5.6, 2.1)
code_box(d, s, """
/* exercise 2: a = ?, b = ? */
P1: repeat 2 times {
      wait(a); print("X"); signal(b); }
P2: repeat 2 times {
      wait(b); print("Y"); signal(a); }
""", 0.5, 3.4, 5.6, 2.1)
bul(s, ["Method: each `wait()` adds an **order rule**; every order that keeps all rules is possible",
        "Ex. 1: A < B (s), B < C (t); D only after B"], 0.5, 5.65, 5.6, 1.25, size=14, gap=1)
fmt = lambda xs: ", ".join(sorted(xs))
tab(s, [["Exercise", "Start values", "Possible outputs"],
        ["1", "s = 0, t = 0", fmt(EX1)],
        ["2", "a = 1, b = 0", fmt(EX2a) + "  (strict alternation)"],
        ["2", "a = 1, b = 1", fmt(EX2b)],
        ["2", "a = 0, b = 0", "nothing: both block (deadlock)"],
        ["3", "S = 10; 6 waits, 4 signals", f"S = {sem_value(10, 6, 4)}"],
        ["3", "S = 7; 20 waits, 15 signals", f"S = {sem_value(7, 20, 15)}"]], 6.4, TOP, 6.4, 3.6, size=14,
    col_w=[1.1, 2.4, 2.9])
bul(s, ["Exercise 3 (counting): final S = initial - waits + signals",
        "S = 10 - 6 + 4 = 8;  S = 7 - 20 + 15 = 2",
        "More tracing questions with full answers: assignment Part B"], 6.4, 5.0, 6.4, 1.85, size=15, gap=2)

s = S("Priority inversion: the Mars Pathfinder story (1997)",
      notes="Glenn Reeves (JPL) described the fault in 1997. VxWorks was the real-time OS. The fix was to turn on the "
            "priority-inheritance option of the mutex, uploaded from Earth. The chart comes from unit3_calc.prio_sim "
            "(unit time steps, highest priority runs).")
img(s, p_mpf, 0.5, TOP, 4.3, 2.3, "the Pathfinder lander before launch (NASA)")
bul(s, ["July 1997: the lander on Mars **reset itself** again and again",
        "Low-priority weather task **held a mutex** on the data bus",
        "High-priority bus task **waited** for that mutex",
        "Medium-priority tasks ran and **pre-empted** the low task",
        "A watchdog saw the bus task late and **reset** the computer",
        "Fix from Earth: turn on !!priority inheritance!!"], 0.5, 3.85, 4.3, 3.05, size=14, gap=1)
img(s, P_PRIO, 5.0, TOP, 7.8, 4.0)
bul(s, ["!!Priority inversion!!: a high-priority task waits for a low one, and a **medium** task runs instead",
        "!!Priority inheritance!!: the lock holder runs at the priority of its highest waiter until it unlocks",
        f"Here: H finishes at t = **{PI_NO_DONE['H']}** without, at t = **{PI_YES_DONE['H']}** with inheritance"],
    5.0, 5.25, 7.8, 1.65, size=15, gap=1)
credits(s, cr_mpf)

s = S("Deadlock, livelock, starvation",
      notes="Silberschatz 5.6.3 (deadlock and starvation) and the deadlocks chapter of the 10th edition (livelock).")
tab(s, [
    ["", "Deadlock", "Livelock", "Starvation"],
    ["What happens", "all wait for each other; nobody runs", "all keep running and change state; nobody progresses",
     "one process waits forever; others progress"],
    ["CPU use", "none: all blocked", "busy", "others are busy"],
    ["Example here", "`wait(S); wait(Q)` against `wait(Q); wait(S)`",
     "attempt 3 with back-off: both drop the flag, retry in step", "readers-first: a writer waits forever"],
    ["Cure", "take locks in one order (Unit 4)", "random back-off (as in Ethernet)", "FIFO queues, aging"],
], 0.6, TOP + 0.1, W - 1.2, 4.2, col_w=[2.1, 3.3, 3.6, 3.1], size=18)
line_at(s, "**In plain words:** !!livelock!! is two people in a corridor who both step left, then both step right, "
           "forever\nall three break the **progress** or **bounded-waiting** requirement, not mutual exclusion",
        y=6.15, size=17)

s = d.quiz("Test yourself: semaphores", [
    (1, "A counting semaphore starts at 4. Six processes call wait() and nobody signals. What is its value, "
        "and how many processes sleep?"),
    (2, "Bounded buffer: what goes wrong if the consumer calls `wait(mutex)` before `wait(full)`?"),
    (3, "Why can priority inversion not happen with a plain spinlock on one CPU, but a worse thing can?"),
], notes="1: 4 - 6 = -2; two processes sleep (|S| = 2). 2: buffer empty, consumer holds mutex and sleeps on full; "
         "the producer then sleeps on mutex: deadlock. 3: with a spinlock on one CPU, a high-priority task that spins "
         "never lets the low-priority holder run: the system hangs (the holder can never release). Full answers in "
         "the assignment.")
code_box(d, s, """
/* consumer */
do {
    !!wait(mutex);
    !!wait(full);
      /* remove an item */
    signal(mutex);
    signal(empty);
} while (true);
""", 0.7, 3.95, 5.8, 2.9, size=17, head="for question 2: consumer, waits swapped")
Q1 = sem_trace(4, [(f"P{k}", "P") for k in range(1, 7)])
assert Q1[-1][2] == -2 and Q1[-1][3] == "P5 P6"
head(s, "for question 1: fill in the trace (two rows done)", 6.8, 3.95, 5.9)
tab(s, [["Call", "S", "Queue"]] + [[f"{p} wait(S)", str(v) if k < 2 else "?", q if k < 2 else "?"]
                                  for k, (p, _, v, q, _) in enumerate(Q1)], 6.8, 4.4, 5.9, 2.45,
    size=13, col_w=[2.3, 1.0, 2.6])

# ======================================================================
# event counters, critical regions, barriers
# ======================================================================
s = S("Event counters and sequencers (Reed and Kanodia, 1979)",
      notes="Reed and Kanodia, CACM 22(2), 1979; Tanenbaum's producer-consumer. A sequencer orders events, for "
            "example several producers. Item k may be stored once out >= k - N.")
bul(s, ["Event counter E: an integer that **only goes up**, starts at 0",
        "`read(E)`: current value", "`advance(E)`: **atomically** add 1",
        "`await(E, v)`: block until **E >= v**",
        "No decrement, so no race on the counter itself",
        "!!sequencer!! S: `ticket(S)` gives a unique, increasing number",
        "**In plain words:** the token display at a clinic: it only counts up; you wait until it shows your number"],
    0.5, TOP, 4.0, 3.7, size=14, gap=2)
tab(s, [["Item k", f"await(out, k - {EC_N})", "Producer waits?"]] +
    [[str(k), f"out >= {v}", "no" if v <= 0 else f"until {v} taken"] for k, v in EC],
    0.5, 5.0, 4.0, 1.9, size=13, col_w=[0.9, 1.6, 1.5])
code_box(d, s, """
event_counter in = 0, out = 0;

void producer(void) {
  int item, seq = 0;
  while (true) {
    item = produce_item();
    seq = seq + 1;
    !!await(out, seq - N);
    enter_item(item);
    advance(&in);
  }
}
""", 4.75, TOP, 4.0, 4.6)
code_box(d, s, """
void consumer(void) {
  int item, seq = 0;
  while (true) {
    seq = seq + 1;
    !!await(in, seq);
    item = remove_item();
    advance(&out);
    consume_item(item);
  }
}
""", 8.85, TOP, 4.0, 4.6)
bul(s, [f"Producer waits for a **free slot** (N = {EC_N} in the table); consumer waits for **item seq**",
        "One producer, one consumer: !!no mutex needed!!"], 4.75, 5.9, 8.1, 1.0, size=15, gap=1)


def barrier_draw(d, s):
    for k in range(4):
        y = 1.0 + k * 0.7
        L = [2.6, 1.4, 3.1, 2.0][k]
        d.arrow(s, 0.3, y, 0.3 + L, y, width=3, color="blue")
        d.text(s, f"T{k}", -0.6, y - 0.25, 0.75, 0.5, size=26)
        d.arrow(s, 3.7, y, 5.2, y, width=3, color="blue", dash=True)
    d.box(s, 3.4, 0.6, 0.2, 2.9, "", fill="accent", line="none")
    d.text(s, "barrier", 2.7, 3.55, 1.6, 0.5, size=26, color=ACCENT, align="c")


s = S("Critical regions, conditional critical regions, barriers",
      notes="Teacher's slide 2 lists critical region and conditional critical region; slide 39 lists barrier. "
            "Brinch Hansen 1972 and Hoare 1972 proposed regions; the compiler generates the semaphore code.")
code_box(d, s, """
shared struct {
    item pool[n];
    int count, in, out;
} buf;

/* producer */
!!region buf when (count < n) {
    pool[in] = item;
    in = (in + 1) % n;
    count++;
}

/* consumer */
!!region buf when (count > 0) {
    item = pool[out];
    out = (out + 1) % n;
    count--;
}
""", 0.5, TOP, 5.3, 5.7)
head(s, "Regions (Brinch Hansen, Hoare 1972)", 6.1, TOP, 6.7)
bul(s, ["`region v do S`: S runs with **mutual exclusion** on the shared variable v",
        "`region v when B do S`: wait until condition **B** is true, then run S",
        "The **compiler** writes the semaphore code: no forgotten `signal()`",
        "Idea grew into the **monitor** (next)"], 6.1, TOP + 0.45, 6.7, 2.2, size=15, gap=2)
head(s, "Barrier: wait until all have arrived", 6.1, 3.85, 6.7)
vis(s, barrier_draw, 6.1, 4.3, 3.0, 2.0)
code_box(d, s, """
pthread_barrier_t b;
pthread_barrier_init(&b, NULL, 4);
/* each of 4 threads: */
step1();
!!pthread_barrier_wait(&b);
step2();
""", 9.25, 4.3, 3.55, 2.5)
d.text(s, "no thread starts step 2 before all 4 finish step 1", 6.1, 6.35, 3.0, 0.55, size=13, color=GREY, align="c")

# ======================================================================
# monitors
# ======================================================================


def monitor_draw(d, s):
    d.box(s, 4.3, 1.7, 6.2, 4.35, "", shape="round", fill="none", lw=2)
    d.box(s, 4.8, 1.9, 5.2, 0.65, "shared data", fill="pale", size=20)
    d.text(s, "x", 4.8, 2.7, 0.4, 0.5, size=22, bold=True)
    d.text(s, "y", 7.4, 2.7, 0.4, 0.5, size=22, bold=True)
    for k in range(3):
        circle(d, s, 5.45 + k * 0.5, 2.95, 0.2, fill="paleblue")
    for k in range(2):
        circle(d, s, 8.05 + k * 0.5, 2.95, 0.2, fill="paleblue")
    d.text(s, "condition queues", 10.6, 2.7, 2.5, 0.5, size=18, color=BLUE)
    for k, t in enumerate(["operation 1", "operation 2", "..."]):
        d.box(s, 4.8 + k * 1.75, 3.5, 1.6, 0.75, t, size=17)
    d.text(s, "operations (only one runs at a time)", 4.8, 4.3, 5.2, 0.4, size=17, color=GREY, align="c")
    d.box(s, 4.8, 4.95, 5.2, 0.7, "initialization code", fill="light", size=18)
    for k in range(4):
        circle(d, s, 1.0 + k * 0.55, 3.9, 0.22, fill="paleblue")
    d.text(s, "entry queue", 0.6, 4.25, 2.4, 0.4, size=18, color=BLUE, align="c")
    d.arrow(s, 3.3, 3.9, 4.3, 3.9, width=2.5)


s = S("Semaphores are easy to misuse: the monitor",
      notes="Hoare 1974, Brinch Hansen 1973. One swapped wait/signal breaks a program; monitors move the locking into "
            "the language. Waiting processes outside form the entry queue.")
img(s, p_hoare, 0.5, TOP, 3.0, 3.2, "C. A. R. (Tony) Hoare")
bul(s, ["**In plain words:** a doctor's room: one patient inside at a time; others wait outside (entry queue); "
        "a patient sent for a blood test waits on a bench (condition queue) and comes back in later"],
    0.5, 4.75, 3.0, 2.15, size=14)
vis(s, monitor_draw, 3.8, TOP, 9.0, 3.3)
bul(s, ["!!monitor!!: a module of **shared data + operations + initialization**; the language makes the "
        "operations **mutually exclusive**",
        "!!condition variable!! x: `x.wait()` suspends the caller and **leaves** the monitor; `x.signal()` resumes "
        "**one** waiter",
        "Unlike a semaphore, `x.signal()` with no waiter is **lost** (not remembered)"],
    3.8, 4.6, 9.0, 2.3, size=15, gap=3)
credits(s, cr_hoare)

s = S("Monitor code: syntax and the bounded buffer",
      notes="Tanenbaum's bounded buffer in C-like form. With Mesa semantics (next slide) use while instead of if.")
code_box(d, s, """
monitor monitor_name
{
    /* shared variables */
    condition x, y;

    function P1(...) { ... }
    function P2(...) { ... }
    ...
    initialization(...) { ... }
}

x.wait();   /* suspend, leave */
x.signal(); /* resume ONE
               waiter, if any */
""", 0.5, TOP, 4.1, 5.0, head="Syntax")
code_box(d, s, """
monitor ProducerConsumer {
  condition full, empty;
  int count = 0;

  void insert(item x) {
    if (count == N)
      full.wait();
    insert_item(x);
    count = count + 1;
    if (count == 1)
      empty.signal();
  }
""", 4.75, TOP, 4.0, 5.0, head="Bounded buffer")
code_box(d, s, """
  item remove() {
    if (count == 0)
      empty.wait();
    x = remove_item();
    count = count - 1;
    if (count == N - 1)
      full.signal();
    return x;
  }
}  /* end monitor */
""", 8.85, TOP, 4.0, 5.0, head=" ")
line_at(s, "no `mutex` anywhere: the monitor makes `insert` and `remove` !!mutually exclusive!!", y=6.35)

s = S("Monitors in practice: Java, Hoare vs Mesa, monitor vs semaphore",
      notes="Every Java object has a monitor lock; synchronized methods take it. Java uses Mesa semantics, hence "
            "while (...) wait(). A monitor can be built from semaphores (Silberschatz 5.8.3).")
code_box(d, s, """
class Buffer {
  private int[] a = new int[5];
  private int count, in, out;

  synchronized void put(int x)
      throws InterruptedException {
    !!while (count == a.length) wait();
    a[in] = x; in = (in + 1) % a.length;
    count++;
    notifyAll();
  }
  synchronized int take()
      throws InterruptedException {
    !!while (count == 0) wait();
    int x = a[out]; out = (out + 1) % a.length;
    count--;
    notifyAll();
    return x;
  }
}
""", 0.5, TOP, 6.1, 5.75, head="Java: every object is a monitor")
tab(s, [["After x.signal() ...", "Hoare (signal and wait)", "Mesa (signal and continue)"],
        ["who runs next", "the woken waiter, at once", "the signaller goes on"],
        ["condition still true?", "yes, guaranteed", "maybe not: re-check"],
        ["waiter code", "`if (!B) x.wait();`", "`while (!B) x.wait();`"],
        ["used in", "textbooks", "Java, pthreads, C#"]], 6.85, TOP, 5.95, 2.4, size=13, col_w=[1.85, 2.0, 2.1])
tab(s, [["Semaphore", "Monitor"],
        ["OS **primitive** (an integer)", "**language** construct (a module)"],
        ["programmer places every wait / signal", "compiler adds the mutual exclusion"],
        ["one mistake: deadlock or race", "safer, easier to read"],
        ["`signal()` is **remembered**", "`x.signal()` is **lost** if nobody waits"]], 6.85, 3.85, 5.95, 2.4,
    size=13, col_w=[2.95, 3.0])
d.text(s, "in Java: !!synchronized!! = monitor lock; `wait()` / `notifyAll()` = condition variable", 6.85, 6.35, 5.95,
       0.55, size=14, align="c")

# ======================================================================
# message passing
# ======================================================================
d.statement("what if the processes share no memory?",
            "Different machines, or protected address spaces: send messages.",
            notes="Semaphores and monitors need shared memory. Message passing works across a network.")

d.explain("Message passing in plain words",
          "Two offices in different towns cannot share a whiteboard. They post letters.\n"
          "A letter can go to a **person** by name, or to a numbered **post-office box** that several people can "
          "open. If the box is empty, you wait for the next delivery.",
          ["`send(destination, &message)`, `receive(source, &message)`",
           "!!direct!!: name the partner process",
           "!!indirect!!: send to a **mailbox** (port), like the boxes in the photo",
           "no shared variables: works on **distributed systems**; gives **communication + synchronization**"],
          path=p_po, credit=cr_po,
          notes="Teacher's slides 35-38. Three design questions follow: naming, synchronous or not, buffering.")


def mailbox_draw(d, s):
    circle(d, s, 1.8, 2.6, 0.6, "P1", fill="paleblue", size=22)
    circle(d, s, 1.8, 4.6, 0.6, "P2", fill="paleblue", size=22)
    d.box(s, 5.0, 3.0, 3.2, 1.2, "", fill="light", lw=2)
    for k in range(4):
        d.box(s, 5.15 + k * 0.75, 3.2, 0.65, 0.8, "msg" if k < 3 else "", fill="pale" if k < 3 else "white", size=16)
    d.text(s, "mailbox A (port)", 5.0, 4.3, 3.2, 0.4, size=18, align="c", bold=True)
    circle(d, s, 11.3, 3.6, 0.6, "Q", fill="paleblue", size=22)
    d.arrow(s, 2.4, 2.75, 5.0, 3.35, width=2)
    d.arrow(s, 2.4, 4.45, 5.0, 3.85, width=2)
    d.text(s, "send(A, m)", 2.6, 2.3, 2.2, 0.4, size=18, font=MONO)
    d.text(s, "send(A, m)", 2.6, 4.35, 2.2, 0.4, size=18, font=MONO)
    d.arrow(s, 8.2, 3.6, 10.7, 3.6, width=2)
    d.text(s, "receive(A, m)", 8.3, 3.05, 2.6, 0.4, size=18, font=MONO)


s = S("Message passing: naming, synchronization, buffering",
      notes="Silberschatz 3.4.2. Symmetric vs asymmetric addressing: receive(id, msg) accepts any sender. "
            "Blocking send + blocking receive = rendezvous, which makes producer-consumer trivial.")
vis(s, mailbox_draw, 0.5, TOP, W - 1.0, 2.25)
head(s, "Direct vs indirect", 0.5, 3.55, 4.0)
bul(s, ["**Direct:** `send(P, m)`; one link joins **exactly two** processes; hard-coded names",
        "**Indirect:** `send(A, m)` to mailbox A; a link can join **many** processes; owned by a process or the OS"],
    0.5, 3.95, 4.0, 2.95, size=14, gap=2)
head(s, "Blocking or not?", 4.7, 3.55, 4.1)
tab(s, [["", "Blocking", "Non-blocking"],
        ["send", "wait until received", "send and go on"],
        ["receive", "wait for a message", "message or null"]], 4.7, 3.95, 4.1, 1.5, size=13, col_w=[0.9, 1.6, 1.6])
d.text(s, "blocking send + blocking receive = !!rendezvous!!", 4.7, 5.55, 4.1, 0.6, size=14, align="c")
head(s, "Buffering (link capacity)", 9.0, 3.55, 3.8)
bul(s, ["**Zero:** no queue; sender waits for the receiver", "**Bounded:** n messages; sender waits when full",
        "**Unbounded:** sender never waits"], 9.0, 3.95, 3.8, 2.95, size=14, gap=2)

s = S("Producer-consumer with messages; message passing in real systems",
      notes="Tanenbaum 2.3.8: the OS buffers the messages; no shared memory and no semaphores. Real systems: Mach "
            "ports under macOS and iOS, Binder for every Android app, ALPC for Windows subsystems, MPI on clusters.")
code_box(d, s, """
#define N 100  /* slots */

void producer(void) {
  int item; message m;
  while (true) {
    item = produce_item();
    !!receive(consumer, &m);
    build_message(&m, item);
    send(consumer, &m);
  }
}
""", 0.5, TOP, 4.0, 4.6)
code_box(d, s, """
void consumer(void) {
  int item, i; message m;
  for (i = 0; i < N; i++)
    send(producer, &m);
  while (true) {
    !!receive(producer, &m);
    item = extract_item(&m);
    send(producer, &m);
    consume_item(item);
  }
}
""", 4.65, TOP, 4.0, 4.6)
line_at(s, "the N **empty messages** play the role of the N free buffer slots", y=5.85)
head(s, "Where you meet it", 8.85, TOP, 4.0)
bul(s, ["**macOS, iOS:** Mach ports between all system services",
        "**Android:** Binder: every app talks to system services by messages",
        "**Windows:** ALPC (advanced local procedure call)",
        "**Clusters:** MPI `MPI_Send` / `MPI_Recv`",
        "**Go:** channels (`ch <- x`, `x := <-ch`)",
        "**Chrome:** browser and tab processes exchange messages"], 8.85, TOP + 0.45, 4.0, 5.2, size=14, gap=3)

# ======================================================================
# classical problems
# ======================================================================
s = S("Readers-writers problem; first version (readers first)",
      notes="Silberschatz 5.7.2; teacher's slide 52 has the same reader code. Writers can starve if readers keep "
            "arriving. Example: an airline reservation system.")
bul(s, ["A shared database or file", "**Readers** only read: many may read **together**",
        "**Writers** update: a writer needs **exclusive** access",
        "!!First version!!: no reader waits unless a writer is writing (writers may **starve**)",
        "!!Second version!!: once a writer waits, no new reader starts (readers may starve)",
        "**In plain words:** many students may read the notice board together; the clerk who pins a new notice "
        "needs the board alone"], 0.5, TOP, 4.2, 5.7, size=15, gap=3)
code_box(d, s, """
semaphore rw_mutex = 1;
semaphore mutex = 1;
int read_count = 0;

/* writer */
do {
    !!wait(rw_mutex);
      /* writing */
    !!signal(rw_mutex);
} while (true);
""", 4.9, TOP, 3.9, 4.3)
code_box(d, s, """
/* reader */
do {
    wait(mutex);
    read_count++;
    if (read_count == 1)
      !!wait(rw_mutex);
    signal(mutex);
      /* reading */
    wait(mutex);
    read_count--;
    if (read_count == 0)
      !!signal(rw_mutex);
    signal(mutex);
} while (true);
""", 8.95, TOP, 3.9, 5.2)
bul(s, ["**First** reader locks writers out; **last** reader lets them in",
        "`mutex` guards `read_count`"], 4.9, 5.6, 3.9, 1.3, size=14, gap=1)

s = S("Readers-writers, second version (writers first), and a worked timeline",
      notes="Writer-preference solution after Courtois, Heymans and Parnas, CACM 1971. Timelines from "
            "unit3_calc.rw_sim: arrivals R1 0, R2 1, W1 2, R3 3, R4 6; reads take 4, the write takes 3.")
code_box(d, s, """
/* reader */
wait(read_try);
wait(mutex);
read_count++;
if (read_count == 1)
    wait(rw_mutex);
signal(mutex);
signal(read_try);
  /* reading */
wait(mutex);
read_count--;
if (read_count == 0)
    signal(rw_mutex);
signal(mutex);
""", 0.5, TOP, 3.9, 5.1)
code_box(d, s, """
/* writer */
wait(wmutex);
write_count++;
if (write_count == 1)
    !!wait(read_try);
signal(wmutex);
wait(rw_mutex);
  /* writing */
signal(rw_mutex);
wait(wmutex);
write_count--;
if (write_count == 0)
    !!signal(read_try);
signal(wmutex);
""", 4.55, TOP, 3.9, 5.1)
d.text(s, "all semaphores start at 1; the first waiting writer closes `read_try` to new readers", 0.5, 6.35, 7.95, 0.5,
       size=14, align="c")
img(s, P_RW, 8.65, TOP, 4.2, 4.2)
bul(s, [f"Readers first: W1 waits **{RW1['W1'][0] - 2}** units (more readers keep coming)",
        f"Writers first: W1 waits **{RW2['W1'][0] - 2}**; R3 waits instead",
        "Fair: one FIFO queue; Linux `pthread_rwlock`, `rwlock_t`"], 8.65, 5.45, 4.2, 1.45, size=14, gap=1)


def table_draw(d, s):
    cx, cy, R = 3.6, 4.05, 1.35
    circle(d, s, cx, cy, R, "", fill="light")
    d.text(s, "rice", cx - 0.5, cy - 0.2, 1.0, 0.4, size=18, align="c", color=GREY)
    for i in range(5):
        a = math.radians(90 + 72 * i)
        px, py = cx + 2.1 * math.cos(a), cy - 2.1 * math.sin(a)
        circle(d, s, px, py, 0.42, f"P{i}", fill="paleblue", size=18)
        b = math.radians(90 + 72 * i + 36)
        x1, y1 = cx + 0.55 * math.cos(b), cy - 0.55 * math.sin(b)
        x2, y2 = cx + 1.25 * math.cos(b), cy - 1.25 * math.sin(b)
        d.line(s, x1, y1, x2, y2, color="accent", width=5)
        lx, ly = cx + 1.65 * math.cos(b), cy - 1.65 * math.sin(b)
        d.text(s, f"C{(i + 1) % 5}", lx - 0.3, ly - 0.2, 0.6, 0.4, size=17, align="c", color=ACCENT, bold=True)


s = S("Dining philosophers problem",
      notes="Dijkstra 1965, story by Hoare. A model of processes that each need two resources. The naive solution "
            "(Silberschatz 5.7.3) gives mutual exclusion but deadlocks.")
img(s, p_dp, 0.5, TOP, 3.9, 3.4)
bul(s, ["**Five** philosophers, a round table, **one chopstick** between each pair",
        "Think, get hungry, eat: eating needs **both** neighbouring chopsticks",
        "Goal: no **deadlock**, no **starvation**"], 0.5, 4.7, 3.9, 2.2, size=15, gap=2)
vis(s, table_draw, 4.6, TOP, 3.9, 4.2)
bul(s, ["Philosopher **i** uses chopsticks **i** and **(i + 1) % 5**", "Chopstick = a **binary semaphore**"],
    4.6, 5.5, 3.9, 1.4, size=15, gap=2)
code_box(d, s, """
semaphore chopstick[5]; /* 1 */
/* philosopher i */
do {
  wait(chopstick[i]);
  wait(chopstick[(i+1) % 5]);
    /* eat */
  signal(chopstick[i]);
  signal(chopstick[(i+1) % 5]);
    /* think */
} while (true);
""", 8.7, TOP, 4.1, 3.8)
bul(s, ["All five get hungry together, each takes the **left** chopstick ...",
        "... and waits for the right one **forever**: !!deadlock!!"], 8.7, 5.1, 4.1, 1.8, size=15, gap=2)
credits(s, cr_dp)

s = S("Dining philosophers: a monitor solution, and all remedies compared",
      notes="Silberschatz 5.8.2. A philosopher eats only if neither neighbour eats; both chopsticks are taken "
            "together, so no hold-and-wait. Chandy and Misra (1984) give each fork a clean/dirty state.")
code_box(d, s, """
monitor DiningPhilosophers {
 enum {THINKING, HUNGRY,
       EATING} state[5];
 condition self[5];
 void pickup(int i) {
   state[i] = HUNGRY;
   test(i);
   if (state[i] != EATING)
     !!self[i].wait();
 }
 void putdown(int i) {
   state[i] = THINKING;
   test((i + 4) % 5);
   test((i + 1) % 5);
 }
""", 0.5, TOP, 3.95, 5.75)
code_box(d, s, """
 void test(int i) {
  if (state[(i+4)%5] != EATING
   && state[i] == HUNGRY
   && state[(i+1)%5] != EATING){
    state[i] = EATING;
    !!self[i].signal();
  }
 }
 init() {
  for (i = 0; i < 5; i++)
    state[i] = THINKING;
 }
}
""", 4.6, TOP, 3.95, 5.75)
assert 5 // 2 == 2
tab(s, [["Solution", "No deadlock", "No starvation"],
        ["one semaphore per chopstick", "!!no!!", "!!no!!"],
        ["at most 4 at the table", "yes", "yes*"],
        ["both or none (in a CS)", "yes", "!!no!!"],
        ["odd: left first; even: right first", "yes", "yes*"],
        ["monitor (left)", "yes", "!!no!!"],
        ["Chandy-Misra (clean/dirty forks)", "yes", "yes"]], 8.75, TOP, 4.05, 3.9, size=13, col_w=[2.05, 1.0, 1.0])
bul(s, ["* with FIFO semaphore queues", "At most **5 // 2 = 2** philosophers eat at once",
        "Each remedy breaks **circular wait** (Unit 4)"], 8.75, 5.2, 4.05, 1.7, size=14, gap=1)

s = S("Sleeping barber problem",
      notes="Dijkstra 1965; Tanenbaum 2.5.3. customers = waiting customers, barbers = barber ready; waiting is a "
            "readable copy of customers. Listed as 'etc.' in the syllabus.")
img(s, p_barb, 0.5, TOP, 4.0, 3.4)
bul(s, ["**One barber**, one barber chair, **N waiting chairs**", "No customers: the barber **sleeps**",
        "A customer wakes the barber or **sits and waits**", "All chairs full: the customer **leaves**",
        "Models a **server with a bounded queue** (help desk, print server)",
        "`waiting` is read and changed only under `mutex`"], 0.5, 4.7, 4.0, 2.2, size=14, gap=1)
code_box(d, s, """
#define CHAIRS 5
semaphore customers = 0;
semaphore barbers = 0;
semaphore mutex = 1;
int waiting = 0;

void barber(void) {
  while (true) {
    !!wait(customers);
    wait(mutex);
    waiting = waiting - 1;
    signal(barbers);
    signal(mutex);
    cut_hair();
  }
}
""", 4.7, TOP, 4.0, 5.75)
code_box(d, s, """
void customer(void) {
  wait(mutex);
  if (waiting < CHAIRS) {
    waiting = waiting + 1;
    !!signal(customers);
    signal(mutex);
    wait(barbers);
    get_haircut();
  } else {
    signal(mutex); /* leave */
  }
}
""", 8.85, TOP, 4.0, 5.75)
credits(s, cr_barb)


def smokers_draw(d, s):
    d.box(s, 4.2, 0.3, 3.0, 0.8, "agent", fill="black", size=20, bold=True)
    d.box(s, 3.7, 1.8, 4.0, 0.9, "table: 2 of the 3 items", fill="light", size=18)
    d.arrow(s, 5.7, 1.1, 5.7, 1.8, width=2.5, label="puts 2", label_dx=0.75, label_dy=-0.2, size=16)
    for k, t in enumerate(["has tobacco", "has paper", "has matches"]):
        x = 1.2 + k * 3.6
        circle(d, s, x + 1.25, 4.1, 0.75, f"smoker {k + 1}", fill="paleblue", size=16)
        d.text(s, t, x, 4.9, 2.5, 0.4, size=16, align="c", color=GREY)
        d.arrow(s, 5.7, 2.7, x + 1.25, 3.35, width=1.5, color="grey")


s = S("Cigarette smokers problem (Suhas Patil, 1971)",
      notes="Patil, MIT Project MAC memo, 1971. Patil argued that plain semaphores cannot solve it if the agent code is "
            "fixed and no conditionals are allowed; Parnas (1975) answered with helper processes (pushers).")
vis(s, smokers_draw, 0.5, TOP, 6.6, 4.2)
bul(s, ["A cigarette needs **tobacco, paper, matches**",
        "Each smoker has an endless supply of **one** item",
        "The agent puts **two** different items on the table, then waits",
        "Only the smoker with the **third** item may take them, smoke, and wake the agent",
        "Trap: smokers who grab items one by one **deadlock** (each holds one, waits for another)",
        "Solution: three **pusher** helpers note what is on the table and wake the right smoker",
        "Lesson: when a process needs a **combination** of resources, decide on the combination, not item by item"],
    7.3, TOP, 5.5, 5.7, size=15, gap=3)
line_at(s, "**Test yourself:** which classical problem models a web server with a bounded request queue? "
           "Which one models two-resource jobs?", y=5.55, size=15)

# ======================================================================
# from the lab
# ======================================================================
d.code("From the lab: a pipe between parent and child", """
int fd[2];  char buf[32];
pipe(fd);          /* fd[0] read, fd[1] write */
if (fork() == 0) { /* child = reader */
    close(fd[1]);
    int n = read(fd[0], buf, sizeof buf);
    printf("child got: %.*s\\n", n, buf);
    return 0;
}
close(fd[0]);      /* parent = writer */
write(fd[1], "hello", 5);
close(fd[1]);
wait(NULL);
""", side=["Builds on lab assignment 3 (`fork()`, `wait()`)",
           "Headers: `stdio.h`, `unistd.h`, `sys/wait.h`",
           "`gcc pipe.c -o pipe && ./pipe` prints `child got: hello`",
           "`fork()` copies the descriptors, so **both** ends exist in both processes",
           "Close the end you do not use: else `read()` never sees **end of file**",
           "`read()` **blocks** until the parent writes: the pipe also synchronizes"], size=17,
       notes="Compiled and run with gcc on Linux while making these slides; the output is real.")

s = S("From the lab: producer-consumer with POSIX semaphores and a mutex",
      notes="Compiled with gcc -Wall pc.c -o pc -pthread and run on Linux: it prints got 1 ... got 10 in order. "
            "sem_t = counting semaphore (sem_wait = wait, sem_post = signal); the pthread mutex guards in and out.")
code_box(d, s, """
#include <stdio.h>
#include <pthread.h>
#include <semaphore.h>
#define N 5
int buf[N], in = 0, out = 0;
sem_t empty, full;
pthread_mutex_t m =
    PTHREAD_MUTEX_INITIALIZER;

void *producer(void *a) {
  for (int i = 1; i <= 10; i++) {
    !!sem_wait(&empty);
    pthread_mutex_lock(&m);
    buf[in] = i; in = (in+1) % N;
    pthread_mutex_unlock(&m);
    !!sem_post(&full);
  }
  return NULL;
}
""", 0.5, TOP, 4.1, 5.75)
code_box(d, s, """
void *consumer(void *a) {
  for (int i = 1; i <= 10; i++) {
    !!sem_wait(&full);
    pthread_mutex_lock(&m);
    int x = buf[out];
    out = (out + 1) % N;
    pthread_mutex_unlock(&m);
    !!sem_post(&empty);
    printf("got %d\\n", x);
  }
  return NULL;
}
""", 4.75, TOP, 4.0, 4.2)
b = code_box(d, s, """
int main(void) {
  pthread_t p, c;
  sem_init(&empty, 0, N);
  sem_init(&full, 0, 0);
  pthread_create(&p, NULL,
                 producer, NULL);
  pthread_create(&c, NULL,
                 consumer, NULL);
  pthread_join(p, NULL);
  pthread_join(c, NULL);
}
""", 8.9, TOP, 3.95, 4.2)
bul(s, ["Build: `gcc pc.c -o pc -pthread`;  run: `./pc` prints `got 1` ... `got 10`",
        "`sem_wait` = **wait()**, `sem_post` = **signal()**; the mutex is the binary semaphore",
        "Try: remove the mutex lines and run 1000 items with 2 producers: the race appears"],
    4.75, 4.6, 8.1, 1.6, size=16, gap=3)

# ======================================================================
# wrap-up
# ======================================================================
d.summary([
    "Race condition: the result depends on the **order** of access to shared data",
    "A CS solution needs **mutual exclusion, progress, bounded waiting**; check every proposal",
    "Strict alternation fails progress; **Peterson** and Dekker work for two, **Bakery** for n processes",
    "Hardware: **TestAndSet, Swap, CAS**, atomic variables; disabling interrupts only on one CPU",
    "**Semaphores** block instead of spin; the order of `wait()` matters; beware **priority inversion**",
    "**Event counters**, critical regions, **monitors**, **messages**: higher-level tools",
    "Classical problems: **bounded buffer, readers-writers, dining philosophers, sleeping barber, smokers**",
    "Practice: assignments/unit3.pdf (questions with full solutions)",
], notes="One line per topic. Next unit: deadlocks.")

d.references([
    "Reed, Kanodia: Synchronization with Eventcounts and Sequencers, CACM 22(2), 1979",
    "Lamport: A New Solution of Dijkstra's Concurrent Programming Problem, CACM 17(8), 1974",
    "Courtois, Heymans, Parnas: Concurrent Control with Readers and Writers, CACM 14(10), 1971",
    "Patil: Limitations and Capabilities of Dijkstra's Semaphore Primitives, MIT Project MAC, 1971",
    "Reeves: What really happened on Mars? (Mars Pathfinder priority inversion), 1997",
    "Course teacher's notes: Unit 2 (IPC part), PCC-IT503"])
assert len(d.prs.slides) <= 50, len(d.prs.slides)
d.save()
