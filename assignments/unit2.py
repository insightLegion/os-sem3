"""Unit 2 assignment: processes, threads and CPU scheduling. Run from the repo root:
    ~/.venvs/os-sem3/bin/python assignments/unit2.py   -> assignments/unit2.md and assignments/unit2.pdf

Every number comes from the simulator in slides/unit2.py (the part above its DECK line), and the key ones are asserted.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "assignments"))
sys.path.insert(0, str(ROOT / "slides"))
# shortcut: run only the simulator part of the deck script (everything above its DECK marker), so both files share it
_src = (ROOT / "slides" / "unit2.py").read_text().split("\n# DECK (")[0]
exec(compile(_src, "slides/unit2.py", "exec"))
from doc import render  # noqa: E402

bound = lambda n: n * (2 ** (1 / n) - 1)   # RM (Liu-Layland) bound

OUT = ROOT / "assignments" / "unit2.md"
E, M, Hd = '<span class="lvl">Easy</span>', '<span class="lvl m">Medium</span>', '<span class="lvl h">Hard</span>'


def table(rows):
    out = ["| " + " | ".join(map(str, rows[0])) + " |", "|" + "---|" * len(rows[0])]
    out += ["| " + " | ".join(map(str, r)) + " |" for r in rows[1:]]
    return "\n".join(out)


def gantt(slots):
    return table([["slot"] + [n or "idle" for n, _, _ in slots], ["time"] + [f"{a}-{b}" for _, a, b in slots]])


def result(res, prio=False, rt=True):
    head = ["Process"] + (["Priority"] if prio else []) + ["AT", "BT", "CT", "TAT = CT - AT", "WT = TAT - BT"] + \
           (["RT"] if rt else [])
    rows = [head]
    for r in res["rows"]:
        rows.append([r["n"]] + ([r["pr"]] if prio else []) + [r["at"], r["bt"], r["ct"], f"{r['ct']} - {r['at']} = {r['tat']}",
                                                              f"{r['tat']} - {r['bt']} = {r['wt']}"] + ([r["rt"]] if rt else []))
    rows.append(["**Average**"] + ([""] if prio else []) + ["", "", "", f"**{num(res['avg_tat'])}**",
                                                            f"**{num(res['avg_wt'])}**"] + ([f"**{num(res['avg_rt'])}**"] if rt else []))
    return table(rows)


def avgs(res):
    w = [r["wt"] for r in res["rows"]]; t = [r["tat"] for r in res["rows"]]
    return (f"Average TAT = ({' + '.join(map(str, t))}) / {len(t)} = **{num(res['avg_tat'])}**; "
            f"average WT = ({' + '.join(map(str, w))}) / {len(w)} = **{num(res['avg_wt'])}**.")


def q(level, text, answer):
    return f"{text} {level}\n\n<div class=\"ans\" markdown=\"1\">\n\n{answer.strip()}\n\n</div>\n"


md = ["# Unit 2 Assignment: Processes, Threads and CPU Scheduling",
      "PCC-IT503 Operating Systems | B.Tech IT, Semester 3 | 19 questions, with worked solutions. "
      "Conventions: AT = arrival time, BT = burst time, CT = completion time, TAT = turnaround time, WT = waiting time, "
      "RT = response time (first run - AT). Ties go to the earlier arrival, then the lower process number. In round "
      "robin, a new arrival joins the ready queue before the process whose quantum just ended.", ""]

# ======================================================================
md.append("## Part A: concepts")
md.append("### A1. Program and process")
md.append(q(E, "Define a *process*. Give four differences between a program and a process.", """
A *process* is a program in execution: the code plus its current activity (program counter, registers, stack, data,
heap, open files). It is the unit of work that the OS creates, schedules and ends.

| Program | Process |
|---|---|
| passive: a set of instructions in a file | active: the instructions being executed |
| static | dynamic: its state changes all the time |
| on disk (secondary storage) | in main memory |
| exists until deleted | limited life: created, then ends |
| needs no resources | needs CPU time, memory, files, I/O |

One program can give many processes: opening the same app twice gives one program and two processes.
"""))

md.append("### A2. States and transitions")
md.append(q(E, "Draw the five-state process diagram. Why can a process not go from *waiting* straight to *running*?", """
States: **new -> ready -> running -> terminated**, with **running -> waiting -> ready** for I/O and
**running -> ready** when the time slice ends or a higher-priority process arrives.

| Transition | Cause |
|---|---|
| new -> ready | admitted by the long-term scheduler |
| ready -> running | *dispatch* by the short-term scheduler |
| running -> ready | timer interrupt (quantum over) or pre-emption |
| running -> waiting | I/O request or wait for an event (system call) |
| waiting -> ready | I/O completion or event (interrupt) |
| running -> terminated | `exit()` or killed |

A waiting process cannot use the CPU even if it is free: it needs an event. When the event comes, the CPU may be
busy with another process, so the process must queue for the CPU like every other ready process. Only the
*dispatcher* moves a process to running, and it picks only from the **ready queue**.
"""))

md.append("### A3. PCB and context switch")
md.append(q(M, "List the fields of a *PCB*. Explain the steps of a context switch, and the difference between a "
               "context switch and a mode switch.", """
*PCB* (process control block) fields: process state, PID (and parent PID), program counter, CPU registers,
CPU-scheduling information (priority, queue pointers), memory-management information (base/limit, page table),
accounting information (CPU time used), I/O status (open files, devices), pointer to the next PCB in a queue.

Steps of a context switch from P0 to P1:

1. A timer interrupt or a system call puts the CPU in *kernel mode*.
2. The kernel saves P0's PC, registers and stack pointer in PCB0 and sets P0's state (ready or waiting).
3. The scheduler picks P1; the *dispatcher* loads P1's saved state from PCB1 and switches the memory map.
4. The CPU returns to user mode and continues at P1's PC.

A *mode switch* (user -> kernel -> user) happens on every system call and keeps the same process. A context switch
changes the process. Context-switch time is pure overhead. *Dispatch latency* is the time from stopping one process
to starting the next.
"""))

md.append("### A4. Threads")
md.append(q(M, "Compare user-level and kernel-level threads. In the many-to-one model, one thread calls a blocking "
               "`read()`. What happens to the other threads of the process, and why?", """
| | User-level threads | Kernel-level threads |
|---|---|---|
| managed by | thread library in user space | the kernel |
| kernel knows them? | no | yes |
| create / switch | fast, no system call | slower, system call |
| blocking call | blocks the whole process | blocks only that thread |
| several CPUs | no | yes |

In the *many-to-one* model all user threads share one kernel thread. The kernel sees only that one thread. When it
blocks in `read()`, the kernel has nothing else of this process to run, so **all** the threads stop until the read
completes. The one-to-one model (Linux, Windows) does not have this problem.
"""))

md.append("### A5. Schedulers")
md.append(q(M, "Compare the long-term, short-term and medium-term schedulers (role, speed, effect on the degree of "
               "multiprogramming).", """
| | Long-term | Short-term | Medium-term |
|---|---|---|---|
| also called | job scheduler | CPU scheduler | swapper |
| moves a process | new -> ready (disk -> memory) | ready -> running | memory <-> disk (suspend / resume) |
| runs | rarely (seconds, minutes) | very often (about every 100 ms) | sometimes |
| speed | may be slow | must be fast | medium |
| multiprogramming | controls it | little control | reduces it |

The long-term scheduler aims for a good mix of *CPU-bound* and *I/O-bound* jobs. Time-sharing systems (UNIX,
Windows) have almost no long-term scheduler.
"""))

md.append("### A6. Zombie and orphan; the exec() family")
md.append(q(M, "What are a *zombie* and an *orphan* process? Write a short C program that makes a zombie for 30 "
               "seconds. What do the letters l, v, p and e mean in the names of the exec() functions?", """
A *zombie* has ended, but its parent has not called `wait()`. Only its PCB entry (PID and exit status) is left;
`ps` shows state `Z` and `<defunct>`. An *orphan* is a running process whose parent has ended; `init`/`systemd`
adopts it, so `getppid()` returns 1 (or the PID of `systemd --user`).

```c
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
int main(void) {
    pid_t pid = fork();
    if (pid == 0) exit(0);          /* child ends at once */
    printf("child %d is a zombie now\\n", pid);
    sleep(30);         /* no wait(): run  ps -o pid,ppid,stat,cmd  now */
    return 0;                       /* parent ends; init reaps the zombie */
}
```

exec() family: `l` = arguments as a **list** (`execl`, `execlp`), `v` = arguments as a **vector** (array)
(`execv`, `execvp`), `p` = search the **PATH** for the program, `e` = pass a new **environment** (`execle`,
`execve`). All of them replace the process image; they return only on error.
"""))

# ======================================================================
md.append("## Part B: numericals and tracing")

L = LAB
md.append("### B1. The lab set: FCFS, SJF and RR")
md.append(q(E, "Lab sheet data: three processes arrive at time 0 with bursts P1 = 10, P2 = 5, P3 = 8. Find the "
               "average WT and TAT for FCFS, SJF and RR (q = 4).", f"""
**FCFS** (order P1, P2, P3). WT of a process = sum of the bursts before it: 0, 10, 10 + 5 = 15.

{gantt(L['fcfs']['slots'])}

{result(L['fcfs'], rt=False)}

{avgs(L['fcfs'])}

**SJF** (order by burst: P2 (5), P3 (8), P1 (10)).

{gantt(L['sjf']['slots'])}

{result(L['sjf'], rt=False)}

{avgs(L['sjf'])}

**RR, q = 4.**

{gantt(L['rr']['slots'])}

{result(L['rr'])}

{avgs(L['rr'])} SJF gives the lowest average WT; RR gives the best response time (average RT
{num(L['rr']['avg_rt'])}).
"""))

busy = sum(b - a for n, a, b in IDLE["slots"] if n)
end_ = IDLE["slots"][-1][2]
assert (busy, end_) == (13, 15)
md.append("### B2. FCFS with an idle CPU; utilisation and throughput")
md.append(q(M, "FCFS: P1 (AT 0, BT 4), P2 (2, 3), P3 (9, 2), P4 (10, 4). Draw the Gantt chart. Find the average WT, "
               "the CPU utilisation and the throughput.", f"""
P1 runs 0-4, P2 4-7. Nothing has arrived at 7, so the CPU is **idle** from 7 to 9. P3 runs 9-11, P4 11-15.

{gantt(IDLE['slots'])}

{result(IDLE, rt=False)}

{avgs(IDLE)}

CPU *utilisation* = busy time / total time = {busy} / {end_} = **{100 * busy / end_:.1f} %**.
*Throughput* = 4 processes / {end_} units = **{4 / end_:.3f}** processes per unit time.
"""))

md.append("### B3. One set, four algorithms")
ex_q = ", ".join(f"{n} ({a}, {b})" for n, a, b in EX)
parts = []
for k, name in [("fcfs", "FCFS"), ("sjf", "SJF (non-pre-emptive)"), ("srtf", "SRTF"), ("rr", "RR, q = 2")]:
    r = EXR[k]
    parts.append(f"**{name}**\n\n{gantt(r['slots'])}\n\n{result(r)}\n\n{avgs(r)}")
rr_trace = table([["time", "runs", "ready queue after dispatch"]] +
                 [[t_, n, " ".join(qu) or "-"] for t_, n, qu in EXR["rr"]["trace"]])
md.append(q(M, f"Processes (AT, BT): {ex_q}. Draw the Gantt chart and find average WT and TAT for FCFS, SJF, SRTF "
               "and RR (q = 2). Which is best for waiting time, which for response time?", "\n\n".join(parts) + f"""

SRTF decisions: at 1, P2 (3) is shorter than P1's remaining 4, so P2 pre-empts; at 2, P3 (1) pre-empts P2 (2 left);
P1 waits until every shorter job is done.

RR ready-queue trace:

{rr_trace}

Best average WT: **SRTF** ({num(EXR['srtf']['avg_wt'])}). Best average RT: **SRTF** here
({num(EXR['srtf']['avg_rt'])}), then RR ({num(EXR['rr']['avg_rt'])}). RR has the most context switches
({EXR['rr']['switches']}).
"""))

md.append("### B4. Round robin with context-switch cost")
rows_cs = [["q", "switches", "useful time", "total = useful + switches x 1", "useful share"]]
cs_data = {}
for qq in (1, 2, 4, 10):
    r = schedule(LAB_SET, "rr", q=qq)
    use = sum(b - a for n, a, b in r["slots"] if n)
    tot = use + r["switches"]
    cs_data[qq] = (r["switches"], tot)
    rows_cs.append([qq, r["switches"], use, tot, f"{100 * use / tot:.1f} %"])
assert cs_data[4] == (6, 29)
md.append(q(M, "Lab set (P1 = 10, P2 = 5, P3 = 8, all at 0). Each switch between two different processes costs 1 "
               "time unit. Find the total time and the share of useful CPU time for q = 1, 2, 4, 10.", f"""
Count the switches in the Gantt chart: every boundary between two different processes is one switch (a process that
continues after its own quantum needs no switch). Total time = 23 units of work + the switch time.

{table(rows_cs)}

For q = 4 the Gantt chart is {', '.join(f'{n} {a}-{b}' for n, a, b in LAB['rr']['slots'])}: 6 switches, so the last
process ends at 23 + 6 = **29** and only 23 / 29 = **79.3 %** of the time is useful. A small quantum improves response
but wastes CPU time; with q >= 10 RR becomes FCFS (2 switches).
"""))

tau2 = [10]
for t_ in [6, 4, 6]:
    tau2.append(0.5 * t_ + 0.5 * tau2[-1])
assert tau2 == [10, 8, 6, 6]
md.append("### B5. Predicting the next CPU burst")
md.append(q(E, "Exponential averaging with a = 0.5 and tau(0) = 10. The measured bursts are 6, 4, 6. Predict the next "
               "burst. What do a = 0 and a = 1 mean?", f"""
Formula: tau(n+1) = a t(n) + (1 - a) tau(n).

- tau(1) = 0.5 x 6 + 0.5 x 10 = **{num(tau2[1])}**
- tau(2) = 0.5 x 4 + 0.5 x {num(tau2[1])} = **{num(tau2[2])}**
- tau(3) = 0.5 x 6 + 0.5 x {num(tau2[2])} = **{num(tau2[3])}**  (the prediction for the next burst)

a = 0: the prediction never changes (history only). a = 1: the prediction is the last burst (no history).
"""))

md.append("### B6. Priority, starvation and aging")
dec = []
start = {n_: a_ for n_, a_, _ in AG1["slots"]}  # non-pre-emptive: one slot per process
for n_, a_, b_ in AG1["slots"]:
    cands = [p for p in AG_SET if p[1] <= a_ and start[p[0]] >= a_]
    dec.append([a_, ", ".join(f"{p[0]}: {p[3]} - ({a_} - {p[1]}) // {AGE_EVERY} = {max(0, p[3] - (a_ - p[1]) // AGE_EVERY)}"
                              for p in cands), n_])
md.append(q(Hd, "Non-pre-emptive priority (smaller number = higher priority). PL arrives at 0 with priority 5, burst 4. "
                "Jobs H1-H6 have priority 2 and burst 3 and arrive at 0, 2, 5, 8, 11, 14. (a) When does PL run without "
                f"aging? (b) With aging (the priority number drops by 1 for every {AGE_EVERY} units of waiting)?", f"""
(a) Without aging an H job is always ready when the CPU becomes free, so PL waits for all of them:

{gantt(AG0['slots'])}

PL waits **{AG0['rows'][0]['wt']}** units. With a stream that never ends, PL would *starve*.

(b) With *aging*, the effective priority at time t is priority - (t - AT) // {AGE_EVERY} (not below 0). At every
decision:

{table([["time", "effective priorities of the waiting processes", "runs"]] + dec)}

At 9 PL has priority 5 - 3 = 2, the same as H4, and PL arrived first, so PL runs 9-13:

{gantt(AG1['slots'])}

PL waits **{AG1['rows'][0]['wt']}** units instead of {AG0['rows'][0]['wt']}. The average WT changes from
{num(AG0['avg_wt'])} to {num(AG1['avg_wt'])}: aging costs the H jobs a little and removes starvation.
"""))

md.append("### B7. HRRN (highest response ratio next)")
hr_rows = [["time", "waiting processes: (W + S) / S", "runs"]]
done = set()
for n_, a_, b_ in HR["slots"]:
    cands = [p for p in HR_SET if p[1] <= a_ and p[0] not in done]
    hr_rows.append([a_, ", ".join(f"{p[0]}: ({a_ - p[1]} + {p[2]}) / {p[2]} = {(a_ - p[1] + p[2]) / p[2]:.2f}"
                                  for p in cands), n_])
    done.add(n_)
md.append(q(Hd, "HRRN is non-pre-emptive: when the CPU is free, it picks the process with the largest response ratio "
                "(W + S) / S, where W = time waited so far and S = burst. Schedule A (0, 3), B (2, 6), C (4, 4), "
                "D (6, 5), E (8, 2) (Stallings). Compare with FCFS and SJF.", f"""
{table(hr_rows)}

{gantt(HR['slots'])}

{result(HR, rt=False)}

{avgs(HR)} Compare: FCFS average WT {num(schedule(HR_SET, 'fcfs')['avg_wt'])}, SJF
{num(schedule(HR_SET, 'sjf')['avg_wt'])}. HRRN favours short jobs (small S) but a long job's ratio grows while it
waits, so nothing starves.
"""))

md.append("### B8. Multilevel feedback queue")
ml_rows = [["time", "runs", "queue"]] + [[f"{a_}-{b_}", x[0], f"Q{x[1]}"] for x, a_, b_ in MLQ]
mv = "; ".join(f"t = {t_}: {n_} {'moves down to Q' + str(lv) if lv != 'pre-empted' else 'is pre-empted by a new arrival, stays in its queue'}"
               for t_, n_, lv in MLQ_MV)
mlq_rows = [["Process", "AT", "BT", "CT", "TAT", "WT"]]
for n_, a_, b_ in MLFQ_SET:
    c_ = MLQ_CT[n_]
    mlq_rows.append([n_, a_, b_, c_, c_ - a_, c_ - a_ - b_])
avg_wt_ml = sum(r[5] for r in mlq_rows[1:]) / 4
md.append(q(Hd, "MLFQ with three queues: Q0 round robin q = 4, Q1 round robin q = 8, Q2 FCFS. New processes enter Q0. "
                "A process that uses its whole quantum moves down one queue. A lower queue runs only when the higher "
                "queues are empty; a new arrival in Q0 pre-empts a process from a lower queue, which goes back to the tail "
                "of its own queue. Schedule A (0, 20), B (3, 6), C (8, 3), D (14, 10).", f"""
Events: {mv}.

{table(ml_rows)}

{table(mlq_rows)}

Average WT = ({' + '.join(str(r[5]) for r in mlq_rows[1:])}) / 4 = **{num(avg_wt_ml)}**. The short job C finishes
first ({MLQ_CT['C']}); the long job A sinks to Q2 and finishes last ({MLQ_CT['A']}). MLFQ learns which jobs are
short without knowing the bursts in advance.
"""))

md.append("### B9. Linux CFS idea")
cfs_rows = [["t (ms)", "vruntime A (w 1024)", "vruntime B (w 2048)", "runs"]] + \
           [[t_, num(v['A']), num(v['B']), n_] for t_, v, n_ in CFS_LOG]
md.append(q(M, "CFS runs the task with the smallest *virtual runtime* (vruntime). After a task runs 1 ms, its vruntime "
               "grows by 1 x 1024 / weight. Task A has weight 1024, task B weight 2048, both start at vruntime 0 (ties: "
               "A first). Trace 12 ms. How much CPU time does each task get?", f"""
{table(cfs_rows)}

A runs {CFS_TL.count('A')} ms and B {CFS_TL.count('B')} ms: B gets **twice** the CPU because its weight is twice as
large. At the end both vruntimes are equal ({num(CFS_VR['A'])}): CFS keeps the vruntimes level, which is its idea of
fairness. (Real weights: nice 0 = 1024, nice 5 = 335, nice -5 = 3121. Since Linux 6.6 the EEVDF scheduler replaces
CFS but keeps the vruntime idea.)
"""))

md.append("### B10. fork() puzzles")
puzzles = [
    ("fork(); fork(); printf(\"hi\\n\");", lambda f, o: (f(), f(), o(1)),
     "Each fork doubles the processes: 1 -> 2 -> 4. Each prints once."),
    ("for (i = 0; i < 3; i++) fork();\nprintf(\"hi\\n\");", lambda f, o: ([f() for _ in range(3)], o(1)),
     "Three forks in a row: 2^3 = 8 processes, each prints once."),
    ("if (fork() == 0) fork();\nprintf(\"hi\\n\");", lambda f, o: ((f() == 0 and f()), o(1)),
     "The parent skips the inner fork; the child forks once more: parent, child, grandchild = 3."),
    ("fork() && fork() || fork();\nprintf(\"hi\\n\");", lambda f, o: ((f() and f()) or f(), o(1)),
     "Parent: first fork != 0, so it runs the second fork; in the parent that is != 0, so `||` stops. "
     "First child: 0, so `&&` stops and it runs the third fork (2 processes). Second child: second fork = 0, so it runs "
     "the third fork (2 processes). Total 1 + 2 + 2 = 5."),
    ("for (i = 0; i < 3; i++) {\n    fork();\n    printf(\"x\\n\");\n}", lambda f, o: [(f(), o(1)) for _ in range(3)],
     "After the k-th fork there are 2^k processes and each prints one line: 2 + 4 + 8 = 14."),
    ("for (i = 0; i < 2; i++)\n    if (fork() == 0) printf(\"child\\n\");", lambda f, o: [(f() == 0 and o(1)) for _ in range(2)],
     "Every new child prints once when it is created. 2 forks in a row make 3 children (1 + 2), so 3 lines."),
]
expect = [(4, 4), (8, 8), (3, 3), (5, 5), (8, 14), (4, 3)]
ans = []
for k, ((code, prog, why), ex_) in enumerate(zip(puzzles, expect)):
    procs, lines, buf = fork_run(prog)
    assert (procs, lines) == ex_, (k, procs, lines)
    ans.append(f"**({chr(97 + k)})**\n\n```c\n{code}\n```\n\n{procs} processes, **{lines}** lines. {why}")
_, l5, b5 = fork_run(puzzles[4][1])
assert (l5, b5) == (14, 24)
md.append(q(Hd, "For each fragment (inside `main`, all forks succeed, output to a terminal), how many processes exist "
                "at the end and how many lines are printed? Then: fragment (e) with `printf(\"x\")` (no newline) and "
                "output sent to a file prints 24 x's, not 14. Why?", "\n\n".join(ans) + f"""

Rule for loops: n forks in a row (no condition) make 2^n processes, so 2^n - 1 children.

Buffer trap: without `\\n`, or with output sent to a file, `printf` keeps the text in a user-space **buffer**.
`fork()` copies the whole memory, buffer included, so each child inherits the unprinted x's. Every one of the 8
final processes flushes its buffer at exit: the process that went through 3 prints holds 3 x's, so the total is
8 x 3 = **{b5}**. Fix: `fflush(stdout)` before `fork()`.
"""))

md.append("### B11. Real-time: RM and EDF")
sets = [("Set 1", [("T1", 1, 4), ("T2", 2, 6), ("T3", 3, 12)], 12),
        ("Set 2", [("T1", 2, 4), ("T2", 2, 8), ("T3", 4, 16)], 16),
        ("Set 3", [("T1", 2, 5), ("T2", 4, 7)], 35)]
rt_ans = []
summary = []
for name, ts, hp in sets:
    n_ = len(ts)
    U = sum(c / p for _, c, p in ts)
    terms = " + ".join(f"{c}/{p}" for _, c, p in ts)
    rm, mr = rt_schedule(ts, "rm", hp)
    ed, me = rt_schedule(ts, "edf", hp)
    summary.append((name, round(U, 3), bool(mr), bool(me)))
    rt_ans.append(f"**{name}**: {', '.join(f'{a} (t = {c}, p = {p})' for a, c, p in ts)}. "
                  f"U = {terms} = **{U:.3f}**; RM bound for n = {n_}: {bound(n_):.3f}. "
                  f"{'U <= bound: RM is guaranteed.' if U <= bound(n_) else 'U > bound: the RM test says nothing; simulate one hyperperiod (' + str(hp) + ').'}\n\n"
                  f"RM schedule:\n\n{gantt(rm)}\n\n"
                  + (f"RM **misses**: {mr[0][0]} at its deadline {mr[0][1]} with {mr[0][2]} unit(s) left. " if mr else "RM meets every deadline. ")
                  + f"EDF ({'U <= 1, so guaranteed' if U <= 1 else 'U > 1'}): "
                  + ("meets every deadline" if not me else "misses") + (":\n\n" + gantt(ed) if mr else "."))
assert summary == [("Set 1", 0.833, False, False), ("Set 2", 1.0, False, False), ("Set 3", 0.971, True, False)]
md.append(q(Hd, "Periodic tasks with deadline = period. For each set apply the RM test, then check by simulating RM "
                "and EDF over one hyperperiod. Set 1: T1 (1, 4), T2 (2, 6), T3 (3, 12). Set 2: T1 (2, 4), T2 (2, 8), "
                "T3 (4, 16). Set 3: T1 (2, 5), T2 (4, 7).", "\n\n".join(rt_ans) + f"""

Lessons: the RM bound is *sufficient, not necessary* (sets 1 and 2 pass the simulation although U is above the
bound; set 2 has *harmonic* periods, each period divides the next, and RM can then use 100 %). EDF meets every
deadline whenever U <= 1 (set 3), where RM fails.
"""))

# ======================================================================
md.append("## Part C: long answers and design")
md.append("### C1. Why SJF is optimal")
md.append(q(Hd, "Show that SJF gives the minimum average waiting time when all jobs arrive at 0. Use bursts 8, 4, 2 as "
                "an example. Why is SJF still hard to use?", f"""
Order 8, 4, 2: WT = 0, 8, 8 + 4 = 12; average = 20 / 3 = **6.67**. Order 2, 4, 8: WT = 0, 2, 6; average = 8 / 3 =
**2.67**.

*Exchange argument*: take any order in which a long job L runs just before a short job S. Swap them. S now waits
L less; L now waits S more; since S < L, the total waiting time drops by L - S > 0. Repeat until no long job is
before a short one: that order is SJF, so no order can be better.

Hard to use: the length of the **next** CPU burst is not known. Real systems predict it (exponential averaging,
question B5) or use MLFQ, which learns it from behaviour. Long jobs can starve.
"""))

md.append("### C2. Design a scheduler for a phone")
md.append(q(Hd, "Design a CPU scheduling policy for a phone with 8 cores. The touch screen must react within 16 ms, "
                "music must not stutter, and background downloads and photo processing must still finish. Name the "
                "algorithms you would combine and explain each choice.", """
One good design (other reasoned designs are fine):

1. **Classes of work in a multilevel queue**: real-time class (audio, touch input), interactive class (the app on
   screen), background class (downloads, backups). A higher class always goes first.
2. **Real-time class**: fixed priorities by rate (RM) or EDF with *admission control*, so audio buffers are refilled
   before their deadline. Use a pre-emptive kernel and priority inheritance to keep *dispatch latency* small and
   avoid *priority inversion*.
3. **Interactive and background classes**: a fair scheduler such as CFS/EEVDF or an MLFQ: short, I/O-bound bursts
   (UI events) get the CPU quickly; long CPU-bound jobs sink and get bigger slices. *Aging* or a minimum share stops
   background work from starving.
4. **Multiprocessor**: keep threads on the same core (*affinity*, warm cache); balance load by push/pull migration;
   put background work on the small energy-saving cores and the app on screen on the big cores.
5. **Quantum**: short for interactive work (a few ms) for response time, longer for background work to cut
   context-switch overhead.

Android does a version of this: Linux CFS/EEVDF with cgroups for foreground and background apps, and real-time
priorities for audio.
"""))

OUT.write_text("\n\n".join(md) + "\n")
n_q = sum(1 for line in md if line.startswith("### "))
assert n_q == 19, n_q   # the subtitle says 19
print(f"{OUT.name}: {n_q} questions")
render(OUT)
