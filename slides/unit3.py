"""Unit 3: Inter-process communication. Run: ~/.venvs/os-sem3/bin/python slides/unit3.py"""
import math
from oslides import *

d = Deck(3, "Inter-process Communication")
CODEBG = RGBColor(0xF6, 0xF6, 0xF6)


# ---------- local helpers (the kit stays untouched) ----------
def code_box(d, s, code, x, y, w, h, size=20, head=None):
    """Monospace block at (x, y); '!!' in a line highlights it (same rule as Deck.code)."""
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


def circle(d, s, cx, cy, r, text="", fill="white", size=16, line="black"):
    return d.box(s, cx - r, cy - r, 2 * r, 2 * r, text, fill=fill, shape="oval", size=size, line=line)


# ---------- opening ----------
d.cover(["Race conditions, critical sections", "Peterson, TestAndSet, semaphores",
         "Event counters, monitors, messages", "Classical IPC problems"],
        notes="Unit 3 of PCC-IT503. About 5 lecture hours.")

d.bullets("Agenda", [
    "Cooperating processes and **IPC models**",
    "**Race conditions** and the **critical-section problem**",
    "Software solutions: strict alternation, **Peterson**",
    "Hardware solutions: interrupts, **TestAndSet**, **Swap**",
    "The **producer-consumer** problem",
    "**Semaphores**, **event counters**, **monitors**",
    "**Message passing**",
    "Classical problems: **readers-writers**, **dining philosophers**, sleeping barber",
], numbered=True, size=26, notes="Road map for the unit. Lessons 12 to 15 of the lesson plan.")

d.bullets("Learning outcomes", [
    "**Define** race condition, critical section, mutual exclusion",
    "**State** the three requirements of a critical-section solution",
    "**Check** a proposed solution against those requirements",
    "**Write** semaphore code for bounded buffer, readers-writers, dining philosophers",
    "**Explain** event counters, monitors and message passing",
    "**Compare** busy waiting with blocking",
], size=26, takeaway="course outcome CO3: !!solve classical synchronization problems!!",
    notes="These map to CO3 in the lesson plan. Each outcome is a typical exam question.")

# ---------- IPC basics ----------
d.statement("two processes share one variable.\nwhat can go wrong?",
            "Today: how processes talk to each other, and how they take turns.",
            notes="Ask the class first. Let them guess before the race-condition example.")

d.bullets("Cooperating processes", [
    "**Independent** process: shares no data, cannot affect others",
    "**Cooperating** process: shares data, can affect or be affected by others",
    ("Why let processes cooperate?", ["**information sharing**: many users read one file",
                                      "**speed-up**: split a task into parallel sub-tasks",
                                      "**modularity** and **convenience**",
                                      "**privilege separation**: a small process keeps the secret key"]),
], size=26, takeaway="**IPC:** mechanisms that let cooperating processes !!exchange data!!",
    notes="Definition from Silberschatz. The teacher's slide lists speedup, modularity, information sharing, privilege separation.")


def ipc_models(d, s):
    x, w = 1.4, 4.0
    d.text(s, "(a) Shared memory", x, 1.65, w, 0.5, size=24, bold=True, align="c")
    for i, (t, f) in enumerate([("process A", "white"), ("shared memory", "pale"), ("process B", "white")]):
        d.box(s, x, 2.25 + 0.75 * i, w, 0.75, t, fill=f, size=20)
    d.box(s, x, 4.5, w, 0.5, "", fill="none", line="light")
    d.box(s, x, 5.0, w, 0.75, "kernel", fill="light", size=20)
    d.line(s, x + w, 2.62, x + w + 0.4, 2.62, width=2)
    d.arrow(s, x + w + 0.4, 2.62, x + w + 0.4, 3.3, width=2)
    d.arrow(s, x - 0.4, 4.12, x - 0.4, 3.45, width=2)
    d.line(s, x, 4.12, x - 0.4, 4.12, width=2)
    d.text(s, "write", x + w + 0.45, 2.75, 1, 0.4, size=16, color=GREY)
    d.text(s, "read", x - 1.15, 3.6, 0.7, 0.4, size=16, color=GREY)
    x = 7.9
    d.text(s, "(b) Message passing", x, 1.65, w, 0.5, size=24, bold=True, align="c")
    d.box(s, x, 2.25, w, 0.75, "process A", size=20)
    d.box(s, x, 3.0, w, 0.75, "process B", size=20)
    d.box(s, x, 3.75, w, 0.75, "", fill="none", line="light")
    for i, m in enumerate(["m0", "m1", "m2", "...", "mn"]):
        d.box(s, x + i * w / 5, 4.5, w / 5, 0.5, m, fill="pale", size=16)
    d.box(s, x, 5.0, w, 0.75, "kernel (message queue)", fill="light", size=20)
    d.line(s, x, 2.62, x - 0.4, 2.62, width=2)
    d.arrow(s, x - 0.4, 2.62, x - 0.4, 4.75, width=2)
    d.line(s, x - 0.4, 4.75, x, 4.75, width=2)
    d.line(s, x + w, 4.75, x + w + 0.4, 4.75, width=2)
    d.arrow(s, x + w + 0.4, 4.75, x + w + 0.4, 3.38, width=2)
    d.text(s, "send", x - 1.2, 3.4, 0.75, 0.4, size=16, color=GREY)
    d.text(s, "receive", x + w + 0.45, 3.9, 1.2, 0.4, size=16, color=GREY)


d.diagram("Two models of IPC", ipc_models,
          caption="shared memory: **fast**, kernel only sets it up | message passing: **kernel copies** each message",
          notes="Silberschatz. Shared memory needs synchronization by the processes themselves.")

d.table("IPC mechanisms in Unix-like systems", [
    ["Mechanism", "Direction", "Between", "Kernel per transfer?"],
    ["Pipe", "one way (half duplex)", "related processes", "yes"],
    ["FIFO (named pipe)", "one way per FIFO", "unrelated processes", "yes"],
    ["Message queue", "both ways", "any, by queue id", "yes"],
    ["Shared memory", "both ways", "any, by segment id", "!!no!!"],
    ["Socket", "both ways", "same or other machine", "yes"],
], col_w=[3.0, 3.2, 3.4, 2.6], size=20,
    note="shared memory is the fastest, but the processes must **synchronize** themselves",
    notes="Teacher's slides: pipes, FIFO, message queues, shared memory, direct and indirect links.")

# ---------- race condition ----------
code2("count++ is not one instruction", """
/* producer */
count++;

/* compiles to */
register1 = count;
register1 = register1 + 1;
count = register1;
""", """
/* consumer */
count--;

/* compiles to */
register2 = count;
register2 = register2 - 1;
count = register2;
""", caption="the CPU can switch processes **between any two** machine instructions",
      notes="Each high-level statement becomes load, modify, store. A context switch can come between them.")

d.table("One bad interleaving (count = 5 at start)", [
    ["Time", "Process", "Instruction", "Result"],
    ["T0", "producer", "register1 = count", "register1 = 5"],
    ["T1", "producer", "register1 = register1 + 1", "register1 = 6"],
    ["T2", "consumer", "register2 = count", "register2 = 5"],
    ["T3", "consumer", "register2 = register2 - 1", "register2 = 4"],
    ["T4", "producer", "count = register1", "count = 6"],
    ["T5", "consumer", "count = register2", "!!count = 4!!"],
], hl={(6, None)}, col_w=[1.2, 2.2, 5.0, 3.2], size=20, mono=False,
    note="correct answer is **5**; we can get 4 or 6. The result depends on the !!order of access!!",
    notes="Silberschatz. If T4 and T5 swap, count = 6. Either way the answer is wrong.")

d.bullets("Race condition: definition", [
    "Two or more processes **read and write shared data** at the same time",
    "The final result **depends on the order** in which they run",
    "Example: two ATMs withdraw from one account at once",
    "Bugs are **rare and hard to reproduce**",
], takeaway="cure: allow !!only one process at a time!! in the code that touches shared data",
    notes="Exam definition: a situation where several processes access and manipulate the same data concurrently and the outcome depends on the order of access.")

# ---------- critical section ----------


def cs_structure(d, s):
    code_box(d, s, """
do {
   !!entry section
      critical section
   !!exit section
      remainder section
} while (true);
""", 0.7, 1.9, 5.6, 3.6, size=26)
    x, w = 7.6, 3.0
    items = [("entry section", "pale", "ask permission"), ("critical section", "accent", "use shared data"),
             ("exit section", "pale", "give permission back"), ("remainder section", "white", "other work")]
    for i, (t, f, why) in enumerate(items):
        y = 1.8 + i * 1.15
        d.box(s, x, y, w, 0.7, t, fill=f, size=20, bold=(f == "accent"))
        d.text(s, why, x + w + 0.15, y + 0.15, 2.4, 0.45, size=16, color=GREY)
        if i < 3:
            d.arrow(s, x + w / 2, y + 0.7, x + w / 2, y + 1.15, width=2)
    d.line(s, x, 5.6 - 0.25, x - 0.4, 5.6 - 0.25, width=2)
    d.line(s, x - 0.4, 5.35, x - 0.4, 2.15, width=2)
    d.arrow(s, x - 0.4, 2.15, x, 2.15, width=2)


d.diagram("Structure of a process with a critical section", cs_structure,
          caption="**critical section (CS):** the code segment that !!accesses shared data!!",
          notes="General structure from Silberschatz. Teacher's slide 42 shows the same do-while loop.")

d.bullets("Three requirements of a correct solution", [
    ("**1. Mutual exclusion**", ["If one process is in its CS, no other process is in its CS"]),
    ("**2. Progress**", ["If the CS is free, only processes in entry/exit sections decide who enters next",
                         "The decision cannot wait forever"]),
    ("**3. Bounded waiting**", ["A limit exists on how many times others enter before a waiting process gets in"]),
], size=26, takeaway="assume: !!no assumption!! about speed or number of CPUs",
    notes="Learn these three by heart. Every solution in this unit is checked against them.")


def taxonomy(d, s):
    cols = [("Software", ["lock variable (wrong)", "strict alternation", "Peterson's solution"]),
            ("Hardware", ["disable interrupts", "TestAndSet", "Swap / CAS"]),
            ("OS and language", ["semaphores, mutex", "event counters", "monitors"]),
            ("No shared memory", ["message passing"])]
    for i, (h, items) in enumerate(cols):
        x = 0.7 + i * 3.05
        d.box(s, x, 1.8, 2.8, 0.75, h, fill="black", size=22, bold=True)
        for k, t in enumerate(items):
            d.box(s, x, 2.75 + k * 0.95, 2.8, 0.8, t, fill="paleblue" if i < 2 else "pale", size=18)
    d.arrow(s, 0.9, 5.9, 12.4, 5.9, label="", width=2, color="grey")
    d.text(s, "low level, busy waiting", 0.7, 5.95, 4, 0.4, size=16, color=GREY)
    d.text(s, "high level, blocking", 8.6, 5.95, 4, 0.4, size=16, color=GREY, align="r")


d.diagram("Ways to build the entry and exit sections", taxonomy,
          notes="Road map of solutions. We go left to right.")

# ---------- software solutions ----------
d.code("Attempt 1: a lock variable", """
int lock = 0;   /* 0 = free */

while (true) {
    while (lock != 0) ;   /* wait */
    lock = 1;
    critical_section();
    lock = 0;
    remainder_section();
}
""", side=["P0 reads `lock = 0`", "**switch** before it writes 1", "P1 reads `lock = 0` too",
           "Both enter the CS", "!!Mutual exclusion fails!!"], size=22,
       notes="Tanenbaum. Test and set of lock are two separate steps, so the same race happens on lock.")

code2("Attempt 2: strict alternation", """
int turn = 0;  /* shared */

/* process P0 */
while (true) {
  while (turn != 0) ;
  critical_section();
  !!turn = 1;
  remainder_section();
}
""", """
 
 
/* process P1 */
while (true) {
  while (turn != 1) ;
  critical_section();
  !!turn = 0;
  remainder_section();
}
""", caption="`turn` says whose turn it is; the two processes **must alternate**", notes="Tanenbaum / Silberschatz algorithm 1. turn alternates strictly 0,1,0,1.")

d.table("Why strict alternation fails", [
    ["Step", "Event", "turn"],
    ["1", "P0 enters CS, leaves, sets turn = 1", "1"],
    ["2", "P1 enters CS, leaves, sets turn = 0", "0"],
    ["3", "P0 enters CS, leaves, sets turn = 1", "1"],
    ["4", "P1 is in a **long** remainder section", "1"],
    ["5", "P0 wants the CS again: **waits** for turn = 0", "1"],
], hl={(5, None)}, col_w=[1.2, 8.2, 1.6], size=20,
    note="mutual exclusion: **yes** | !!progress: no!! (a process outside its CS blocks P0) | busy waiting",
    notes="The classic exam answer: strict alternation satisfies mutual exclusion but violates progress.")

d.code("Peterson's solution (two processes)", """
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
""", side=["`flag[i] = true`: I want to enter", "`turn = j`: but **you go first**",
           "Wait only if j wants in **and** it is j's turn", "Gary Peterson, 1981"], size=22,
       notes="Silberschatz. Software only. Works for two processes; relies on loads and stores being atomic.")

d.table("Both want in at the same time", [
    ["Step", "P0", "P1", "flag[0]", "flag[1]", "turn"],
    ["1", "flag[0] = true", "", "T", "F", "-"],
    ["2", "", "flag[1] = true", "T", "T", "-"],
    ["3", "turn = 1", "", "T", "T", "1"],
    ["4", "", "turn = 0", "T", "T", "0"],
    ["5", "test: turn == 1? no", "", "T", "T", "0"],
    ["6", "!!enters CS!!", "test: turn == 0? yes, waits", "T", "T", "0"],
], col_w=[1.0, 3.6, 4.0, 1.2, 1.2, 1.2], size=18,
    note="the process that writes `turn` **last** waits; the other one enters",
    notes="turn holds only one value, so exactly one of the two while-conditions is true.")

d.bullets("Why Peterson's solution is correct", [
    ("**Mutual exclusion**", ["Both in CS needs flag[0] = flag[1] = true and turn = 0 and turn = 1",
                              "`turn` has one value only, so this cannot happen"]),
    ("**Progress**", ["If Pj does not want in, flag[j] = false, so Pi enters at once"]),
    ("**Bounded waiting**", ["On exit Pj sets flag[j] = false; if it comes back it sets turn = i",
                             "So Pi waits for **at most one** entry of Pj"]),
], size=24, takeaway="limits: !!2 processes only!!, busy waiting, modern CPUs may reorder memory",
    notes="Proof sketch from Silberschatz. The memory reordering point: real code needs memory barriers.")

# ---------- hardware ----------
d.two_col("Hardware solution 1: disable interrupts", "How", [
    "`disable_interrupts();`",
    "critical section",
    "`enable_interrupts();`",
    "No interrupt, so **no context switch** inside the CS",
], "Problems", [
    "Unsafe to give this power to **user** processes",
    "A bug or loop **hangs** the whole system",
    "Does not work on **multiprocessors**: other CPUs still run",
    "Used only **inside the kernel**, for a few instructions",
], notes="Teacher's slide 47: feasible on one CPU, not on a multiprocessor.")

code2("Hardware solution 2: TestAndSet (TSL)", """
boolean test_and_set(
            boolean *target)
{
    boolean rv = *target;
    *target = true;
    return rv;
}
/* ONE atomic instruction */
""", """
boolean lock = false;

do {
    !!while (test_and_set(&lock)) ;
        /* critical section */
    lock = false;
        /* remainder section */
} while (true);
""", lhead="the instruction", rhead="the lock",
      caption="returns the **old** value and sets lock to true, in one step | mutual exclusion: yes | !!bounded waiting: no!!",
      notes="Silberschatz. Tanenbaum calls it TSL. The first caller sees false and enters; others see true and spin.")

code2("Hardware solution 3: Swap", """
void swap(boolean *a, boolean *b)
{
    boolean temp = *a;
    *a = *b;
    *b = temp;
}
/* ONE atomic instruction */
""", """
boolean lock = false; /* shared */
boolean key;          /* local  */

do {
    key = true;
    !!while (key == true)
    !!    swap(&lock, &key);
        /* critical section */
    lock = false;
        /* remainder section */
} while (true);
""", lhead="the instruction", rhead="the lock",
      caption="the process that swaps out `false` enters; on Intel x86 this is `XCHG`",
      notes="Older Silberschatz editions. Same properties as TestAndSet: mutual exclusion, but no bounded waiting.")

code2("compare_and_swap (CAS)", """
int compare_and_swap(int *value,
        int expected, int new_value)
{
    int temp = *value;
    if (*value == expected)
        *value = new_value;
    return temp;
}
""", """
int lock = 0;

do {
    !!while (compare_and_swap(
    !!         &lock, 0, 1) != 0)
        ;
        /* critical section */
    lock = 0;
        /* remainder section */
} while (true);
""", lhead="the instruction", rhead="the lock",
      caption="set to `new_value` **only if** it still equals `expected` | x86: `CMPXCHG`",
      notes="Newer Silberschatz editions replace Swap by compare_and_swap. Basis of lock-free code.")

d.code("TestAndSet with bounded waiting", """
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
""", side=["`waiting[n]`, `lock`: shared, all false", "On exit, scan **in cyclic order** i+1, i+2, ...",
           "Hand the CS **directly** to the next waiter", "Waits at most **n - 1** turns"], size=20,
       notes="Silberschatz. Satisfies all three requirements.")

# ---------- producer consumer ----------
d.statement("busy waiting wastes the CPU.\ncan a waiting process sleep instead?",
            "Yes, but first: the problem that needs it.",
            notes="All solutions so far spin. We now move to blocking: sleep and wakeup, semaphores.")


def buffer_draw(d, s):
    d.box(s, 0.6, 2.7, 2.2, 1.0, "Producer", fill="paleblue", size=22)
    d.box(s, 10.5, 2.7, 2.2, 1.0, "Consumer", fill="paleblue", size=22)
    x0, cw, n = 3.6, 0.8, 8
    full = {2, 3, 4, 5}
    for k in range(n):
        d.box(s, x0 + k * cw, 2.8, cw, 0.8, "item" if k in full else "", fill="pale" if k in full else "white", size=13)
        d.text(s, str(k), x0 + k * cw, 3.62, cw, 0.3, size=13, align="c", color=GREY)
    d.arrow(s, 2.8, 3.2, 3.6, 3.2, width=2)
    d.arrow(s, x0 + n * cw, 3.2, 10.5, 3.2, width=2)
    d.arrow(s, x0 + 6.5 * cw, 4.7, x0 + 6.5 * cw, 4.0, color="accent", width=2.5)
    d.text(s, "in = 6  (next free slot)", x0 + 5.0 * cw, 4.75, 3.4, 0.4, size=18, color=ACCENT)
    d.arrow(s, x0 + 2.5 * cw, 1.95, x0 + 2.5 * cw, 2.75, color="blue", width=2.5)
    d.text(s, "out = 2  (first full slot)", x0 + 0.4 * cw, 1.55, 3.6, 0.4, size=18, color=BLUE)
    d.bullet_block(s, ["Producer **waits** when the buffer is full", "Consumer **waits** when the buffer is empty",
                       "`in = (in + 1) % n` and `out = (out + 1) % n`"], 1.5, 5.0, 10.5, 1.5, size=22, gap=4)


d.diagram("Producer-consumer (bounded buffer) problem", buffer_draw,
          notes="Circular buffer with n slots. Shared variables: buffer, in, out and a count.")

code2("Bounded buffer with a shared counter", """
/* producer */
while (true) {
    item = produce_item();
    while (count == n) ; /*full*/
    buffer[in] = item;
    in = (in + 1) % n;
    !!count = count + 1;
}
""", """
/* consumer */
while (true) {
    while (count == 0) ; /*empty*/
    item = buffer[out];
    out = (out + 1) % n;
    !!count = count - 1;
    consume_item(item);
}
""", caption="each part is correct alone; run together, `count` has a !!race condition!!",
      notes="Teacher's slide 51 shows this code. The race on count is the one in the interleaving table.")

d.bullets("Sleep and wakeup: the lost wake-up", [
    "Idea: `sleep()` when you cannot go on, `wakeup(p)` the partner",
    "Consumer reads `count == 0` ...",
    "... **switch** ... producer adds an item, calls `wakeup(consumer)`",
    "Consumer is not asleep yet: the **wake-up is lost**",
    "Consumer sleeps; producer fills the buffer and sleeps: **both sleep forever**",
], size=26, takeaway="fix: a counter that !!remembers wake-ups!! -> the semaphore",
    notes="Tanenbaum. This motivates Dijkstra's semaphore.")

# ---------- semaphores ----------
p_dij, cr_dij = credit_and_path(d, "Edsger Wybe Dijkstra.jpg")
d.split("Semaphore: Dijkstra, 1965", [
    "An **integer variable** S, shared",
    "Accessed only by two **atomic** operations",
    "`wait(S)` also called **P** (Dutch proberen, to test)",
    "`signal(S)` also called **V** (verhogen, to increment)",
    "Remembers wake-ups, so none is lost",
], path=p_dij, caption="Edsger W. Dijkstra (1930-2002)", credit=cr_dij, ratio=0.6, size=24,
    notes="Dijkstra introduced semaphores in 1965. P and V are the original names.")

p_sem, cr_sem = credit_and_path(d, "Semaphore Railway Signal - geograph.org.uk - 285124.jpg")
d.split("Why the name \"semaphore\"?", [
    "A **railway signal** with a moving arm",
    "The arm tells the train to **stop** or to **proceed**",
    "One train at a time on a section of track",
    "Same job as `wait()` and `signal()` on a critical section",
], path=p_sem, caption="semaphore signal on a railway line", credit=cr_sem, ratio=0.6, size=26,
    notes="The railway semaphore guards one track section: the origin of the name.")

d.code("wait() and signal(): busy-waiting version", """
wait(S) {
    while (S <= 0)
        ;     /* busy wait */
    S--;
}

signal(S) {
    S++;
}
""", side=["Test and decrement are **one atomic step**", "S counts free resources",
           "Simple, but the waiting process **spins**", "Such a semaphore is a **spinlock**"], size=24,
       notes="Classical definition, Silberschatz. All changes to S must be indivisible.")

d.two_col("Counting vs binary semaphore", "Counting", [
    "Value: **any integer** >= 0",
    "Initial value = number of instances",
    "Controls a pool, e.g. 5 printers",
    "Example: `empty`, `full` in bounded buffer",
], "Binary", [
    "Value: only **0 or 1**",
    "Initial value 1",
    "Same as a **mutex lock**",
    "Example: `mutex` for one critical section",
], notes="A counting semaphore can be built from binary semaphores, so they have equal power.")

code2("Two uses of a semaphore", """
/* 1. mutual exclusion */
semaphore mutex = 1;

do {
    !!wait(mutex);
        /* critical section */
    !!signal(mutex);
        /* remainder section */
} while (true);
""", """
/* 2. ordering: S1 before S2 */
semaphore synch = 0;

/* process P1 */
S1;
!!signal(synch);

/* process P2 */
!!wait(synch);
S2;
""", caption="**mutex = 1**: one process in the CS | **synch = 0**: P2 waits until P1 signals",
      notes="Silberschatz. Initial value decides the use: 1 for a lock, 0 for an event, n for a pool.")

code2("Semaphore without busy waiting", """
typedef struct {
    int value;
    struct process *list;
} semaphore;

wait(semaphore *S) {
    S->value--;
    if (S->value < 0) {
        add process to S->list;
        !!block();
    }
}
""", """
signal(semaphore *S) {
    S->value++;
    if (S->value <= 0) {
        remove a process P
            from S->list;
        !!wakeup(P);
    }
}

/* value < 0: |value| = number
   of waiting processes */
""", caption="**block()** moves the process to a waiting queue; **wakeup(P)** makes it ready",
      notes="Silberschatz. The list is usually FIFO, which gives bounded waiting.")

d.two_col("Busy waiting vs blocking", "Busy waiting (spinlock)", [
    "Waiting process **loops** on the CPU",
    "Wastes CPU cycles",
    "No context switch",
    "Good for **short** waits on multiprocessors",
], "Blocking (sleep queue)", [
    "Waiting process **sleeps** in a queue",
    "CPU runs other processes",
    "Costs two context switches",
    "Good for **long** waits",
], notes="Exam point: compare the two implementations of a semaphore.")

d.table("Misuse of semaphores: deadlock", [
    ["Time", "P0", "P1", "S", "Q"],
    ["start", "", "", "1", "1"],
    ["T1", "wait(S)", "", "0", "1"],
    ["T2", "", "wait(Q)", "0", "0"],
    ["T3", "wait(Q)  blocks", "", "0", "-1"],
    ["T4", "", "wait(S)  blocks", "-1", "-1"],
], hl={(4, 1), (5, 2)}, col_w=[1.4, 3.6, 3.6, 1.2, 1.2], size=20,
    note="each waits for a signal that only the other can send: !!deadlock!! (Unit 4) | also: starvation with LIFO queues",
    notes="Silberschatz. Wrong order of wait() calls causes deadlock. Swapping wait and signal breaks mutual exclusion.")

code2("Bounded buffer with semaphores", """
/* producer */
do {
    item = produce_item();
    !!wait(empty);
    wait(mutex);
      /* add item to buffer */
    signal(mutex);
    !!signal(full);
} while (true);
""", """
/* consumer */
do {
    !!wait(full);
    wait(mutex);
      /* remove item from buffer */
    signal(mutex);
    !!signal(empty);
    consume_item(item);
} while (true);
""", caption="`mutex = 1`  |  `empty = n` (free slots)  |  `full = 0` (full slots)",
      notes="Silberschatz. The standard exam answer. Two counting semaphores and one binary.")

d.bullets("Why the order of wait() matters", [
    "Swap the producer's first two lines: `wait(mutex); wait(empty);`",
    "Buffer is **full**, producer holds `mutex`, then blocks on `empty`",
    "Consumer calls `wait(mutex)` and **blocks**",
    "Nobody can signal: !!deadlock!!",
], size=28, takeaway="rule: wait on the **counting** semaphore first, then on **mutex**",
    notes="Tanenbaum. A favourite viva and exam question.")

# ---------- event counters ----------
d.bullets("Event counters (Reed and Kanodia, 1979)", [
    "Event counter E: an integer that **only goes up**, starts at 0",
    "`read(E)`: return the current value of E",
    "`advance(E)`: **atomically** add 1 to E",
    "`await(E, v)`: block until **E >= v**",
    "No decrement, so no race on the counter itself",
], size=28, takeaway="**sequencer** S: `ticket(S)` gives a !!unique, increasing number!!",
    notes="Reed and Kanodia, CACM 1979. A sequencer orders events, for example several producers.")

code2("Producer-consumer with event counters", """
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
""", """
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
""", caption="producer waits for a **free slot**, consumer for **item seq** | one producer, one consumer: !!no mutex!!",
      notes="Tanenbaum. Producer waits until at most N-1 items are unread.")

# ---------- monitors ----------
d.statement("semaphores are easy to misuse.\ncan the compiler help?",
            "A monitor: the language puts the locks in for you.",
            notes="One swapped wait/signal breaks a program. Monitors move the locking into the language.")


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
        d.box(s, 4.8 + k * 1.75, 3.5, 1.6, 0.75, t, size=16)
    d.text(s, "operations (only one runs at a time)", 4.8, 4.3, 5.2, 0.4, size=16, color=GREY, align="c")
    d.box(s, 4.8, 4.95, 5.2, 0.7, "initialization code", fill="light", size=18)
    for k in range(4):
        circle(d, s, 1.0 + k * 0.55, 3.9, 0.22, fill="paleblue")
    d.text(s, "entry queue", 0.6, 4.25, 2.4, 0.4, size=18, color=BLUE, align="c")
    d.arrow(s, 3.3, 3.9, 4.3, 3.9, width=2.5)


d.diagram("Monitor: structure", monitor_draw,
          caption="a process enters only through an operation; the monitor gives !!mutual exclusion!! automatically",
          notes="Hoare 1974, Brinch Hansen 1973. Silberschatz. Waiting processes outside form the entry queue.")

code2("Monitor syntax and condition variables", """
monitor monitor_name
{
    /* shared variables */
    condition x, y;

    function P1(...) { ... }
    function P2(...) { ... }
    ...
    initialization_code(...) { ... }
}
""", """
x.wait();
  /* caller is suspended and
     leaves the monitor        */

x.signal();
  /* resumes ONE process
     waiting on x;
     no waiter: no effect      */
""", caption="unlike a semaphore's signal, `x.signal()` is !!not remembered!! when nobody waits",
      notes="Key difference from semaphores. After signal: Hoare = signal and wait, Mesa = signal and continue.")

code2("Bounded buffer with a monitor", """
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
""", """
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
""", caption="no `mutex` in sight: the monitor makes `insert` and `remove` mutually exclusive",
      notes="Tanenbaum in C-like form. With Mesa semantics, use while instead of if.")

d.two_col("Semaphore vs monitor", "Semaphore", [
    "OS-level **primitive** (an integer)",
    "Programmer places every wait / signal",
    "One mistake: deadlock or race",
    "signal() is **remembered** (counter)",
], "Monitor", [
    "**Language** construct (a module)",
    "Compiler adds the mutual exclusion",
    "Safer, easier to read",
    "x.signal() is **lost** if nobody waits",
], takeaway="monitors need **language support**, e.g. Java `synchronized` methods",
    notes="A monitor can be built from semaphores (Silberschatz).")

# ---------- message passing ----------
d.statement("what if the processes share no memory?",
            "Different machines, or protected address spaces: send messages.",
            notes="Semaphores and monitors need shared memory. Message passing works across a network.")

d.bullets("Message passing", [
    "Two primitives: `send(destination, &message)` and `receive(source, &message)`",
    "No shared variables: works on **distributed systems**",
    "The kernel carries the message: **slower** than shared memory",
    "Gives both **communication** and **synchronization**",
    ("Design questions:", ["naming (direct or indirect)", "synchronous or asynchronous", "buffering"]),
], size=26, notes="Teacher's slide 35. Three design issues follow, one per slide.")

d.two_col("Direct vs indirect communication", "Direct", [
    "Name the partner: `send(P, msg)`, `receive(Q, msg)`",
    "Link set up **automatically**",
    "One link between **exactly two** processes",
    "Hard-coded names: poor modularity",
], "Indirect (mailbox)", [
    "Use a mailbox: `send(A, msg)`, `receive(A, msg)`",
    "Link only if processes **share a mailbox**",
    "A link can join **many** processes",
    "Mailbox owned by a process or by the OS",
], notes="Silberschatz. Symmetric vs asymmetric addressing: receive(id, msg) accepts any sender.")


def mailbox_draw(d, s):
    circle(d, s, 1.8, 2.6, 0.6, "P1", fill="paleblue", size=22)
    circle(d, s, 1.8, 4.6, 0.6, "P2", fill="paleblue", size=22)
    d.box(s, 5.0, 3.0, 3.2, 1.2, "", fill="light", lw=2)
    for k in range(4):
        d.box(s, 5.15 + k * 0.75, 3.2, 0.65, 0.8, "msg" if k < 3 else "", fill="pale" if k < 3 else "white", size=13)
    d.text(s, "mailbox A (port)", 5.0, 4.3, 3.2, 0.4, size=18, align="c", bold=True)
    circle(d, s, 11.3, 3.6, 0.6, "Q", fill="paleblue", size=22)
    d.arrow(s, 2.4, 2.75, 5.0, 3.35, width=2)
    d.arrow(s, 2.4, 4.45, 5.0, 3.85, width=2)
    d.text(s, "send(A, m)", 2.6, 2.3, 2.2, 0.4, size=18, font=MONO)
    d.text(s, "send(A, m)", 2.6, 4.35, 2.2, 0.4, size=18, font=MONO)
    d.arrow(s, 8.2, 3.6, 10.7, 3.6, width=2)
    d.text(s, "receive(A, m)", 8.3, 3.05, 2.6, 0.4, size=18, font=MONO)


d.diagram("Indirect communication through a mailbox", mailbox_draw,
          caption="many senders, one mailbox, any receiver that shares it",
          notes="Teacher's slide 38: sender puts the message in the mailbox, receiver takes it out.")

d.table("Synchronous or asynchronous?", [
    ["", "Blocking (synchronous)", "Non-blocking (asynchronous)"],
    ["send", "sender waits until message is received", "sender sends and continues"],
    ["receive", "receiver waits until a message arrives", "returns a message or null"],
], col_w=[1.8, 5.0, 5.0], size=22,
    note="blocking send + blocking receive = !!rendezvous!!",
    notes="Silberschatz. Rendezvous makes producer-consumer trivial.")

d.bullets("Buffering: capacity of the link", [
    ("**Zero capacity**", ["No queue: sender must wait for the receiver (rendezvous)"]),
    ("**Bounded capacity**", ["Queue of n messages: sender waits only when the queue is full"]),
    ("**Unbounded capacity**", ["Infinite queue: sender never waits"]),
], size=26, takeaway="zero capacity = **no buffering** | bounded and unbounded = **automatic buffering**",
    notes="Silberschatz.")

code2("Producer-consumer with messages", """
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
""", """
void consumer(void) {
  int item, i; message m;
  /* send N empty messages */
  for (i = 0; i < N; i++)
    send(producer, &m);
  while (true) {
    !!receive(producer, &m);
    item = extract_item(&m);
    send(producer, &m);
    consume_item(item);
  }
}
""", caption="the N **empty messages** play the role of the N free buffer slots",
      notes="Tanenbaum. The OS buffers the messages; no shared memory and no semaphores.")

# ---------- classical problems ----------
d.bullets("Readers-writers problem", [
    "A shared database or file",
    "**Readers** only read: many may read **together**",
    "**Writers** update: a writer needs **exclusive** access",
    "No reader may read while a writer writes",
    ("Two versions:", ["**first**: no reader waits unless a writer is writing (writers may starve)",
                       "**second**: once a writer is waiting, no new reader starts (readers may starve)"]),
], size=24, notes="Silberschatz. Example: airline reservation system.")

code2("Readers-writers (first version) with semaphores", """
semaphore rw_mutex = 1;
semaphore mutex = 1;
int read_count = 0;

/* writer */
do {
    !!wait(rw_mutex);
      /* writing */
    !!signal(rw_mutex);
} while (true);
""", """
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
""", caption="first reader locks writers out; last reader lets them in | `mutex` guards `read_count`",
      notes="Teacher's slide 52 has the same reader code. Writers can starve if readers keep arriving.")

p_dp, cr_dp = credit_and_path(d, "An illustration of the dining philosophers problem.png")
d.split("Dining philosophers problem", [
    "**Five** philosophers, a round table",
    "**One chopstick** between each pair",
    "A philosopher **thinks**, gets hungry, **eats**",
    "To eat she needs **both** neighbouring chopsticks",
    "Dijkstra, 1965; story by Hoare",
], path=p_dp, caption="five philosophers, five plates, five forks", credit=cr_dp, ratio=0.55, size=24,
    notes="A model of many processes sharing a limited set of resources without deadlock or starvation.")


def table_draw(d, s):
    cx, cy, R = 3.6, 4.05, 1.35
    circle(d, s, cx, cy, R, "", fill="light")
    d.text(s, "rice", cx - 0.5, cy - 0.2, 1.0, 0.4, size=16, align="c", color=GREY)
    for i in range(5):
        a = math.radians(90 + 72 * i)
        px, py = cx + 2.1 * math.cos(a), cy - 2.1 * math.sin(a)
        circle(d, s, px, py, 0.42, f"P{i}", fill="paleblue", size=18)
        b = math.radians(90 + 72 * i + 36)
        x1, y1 = cx + 0.55 * math.cos(b), cy - 0.55 * math.sin(b)
        x2, y2 = cx + 1.25 * math.cos(b), cy - 1.25 * math.sin(b)
        d.line(s, x1, y1, x2, y2, color="accent", width=5)
        lx, ly = cx + 1.65 * math.cos(b), cy - 1.65 * math.sin(b)
        d.text(s, f"C{(i + 1) % 5}", lx - 0.3, ly - 0.2, 0.6, 0.4, size=14, align="c", color=ACCENT, bold=True)
    d.bullet_block(s, ["Philosopher **i** uses chopsticks **i** and **(i + 1) % 5**",
                       "Chopstick = a **binary semaphore**",
                       "Goal: no **deadlock**, no **starvation**",
                       "Real life: processes that each need **two** resources"], 6.9, 1.9, 5.9, 4.5, size=24, gap=10)


d.diagram("The table as a resource model", table_draw,
          notes="Chopstick labels follow the code: Pi picks C_i on one side and C_(i+1) on the other.")

d.code("Simple solution: one semaphore per chopstick", """
semaphore chopstick[5]; /* all 1 */

/* philosopher i */
do {
    wait(chopstick[i]);
    wait(chopstick[(i + 1) % 5]);
        /* eat */
    signal(chopstick[i]);
    signal(chopstick[(i + 1) % 5]);
        /* think */
} while (true);
""", side=["No two neighbours eat at once", "All five get hungry together",
           "Each picks up the **left** chopstick", "Each waits for the right one **forever**",
           "!!Deadlock!!"], size=22,
       notes="Silberschatz. Correct for mutual exclusion but deadlocks.")

d.bullets("Deadlock-free remedies", [
    "Allow at most **four** philosophers at the table",
    "Pick up **both** chopsticks only if both are free (in a critical section)",
    "**Asymmetric**: odd philosopher takes left first, even takes right first",
    "Use a **monitor** (next slide)",
], size=26, takeaway="deadlock-free is not enough: also check for !!starvation!!",
    notes="Silberschatz. Each remedy breaks circular wait; Unit 4 explains why that works.")

code2("Dining philosophers with a monitor", """
monitor DiningPhilosophers {
  enum {THINKING, HUNGRY, EATING}
       state[5];
  condition self[5];
  void pickup(int i) {
    state[i] = HUNGRY;
    test(i);
    if (state[i] != EATING)
      !!self[i].wait();
  }
  void putdown(int i) {
    state[i] = THINKING;
    test((i + 4) % 5);   /* left  */
    test((i + 1) % 5);   /* right */
  }
""", """
  void test(int i) {
    if (state[(i + 4) % 5] != EATING &&
        state[i] == HUNGRY &&
        state[(i + 1) % 5] != EATING) {
      state[i] = EATING;
      !!self[i].signal();
    }
  }
  initialization_code() {
    for (int i = 0; i < 5; i++)
      state[i] = THINKING;
  }
}
/* deadlock-free; starvation
   is still possible */
""", notes="Silberschatz. A philosopher eats only if neither neighbour eats. Both chopsticks are taken together, so no hold-and-wait.")

d.bullets("Sleeping barber problem", [
    "A shop: **one barber**, one barber chair, **N waiting chairs**",
    "No customers: the barber **sleeps**",
    "A customer arrives: wakes the barber or **sits and waits**",
    "All chairs full: the customer **leaves**",
], size=28, takeaway="models a **server with a bounded queue** (e.g. a help desk, a print server)",
    notes="Dijkstra 1965; Tanenbaum. Listed as 'etc.' in the syllabus.")

code2("Sleeping barber with semaphores", """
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
""", """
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
""", notes="Tanenbaum. customers = waiting customers, barbers = barber ready, waiting is a readable copy of customers.")

# ---------- wrap-up ----------
d.bullets("Practice questions (1)", [
    "Define **race condition**. Show one with `count++` and `count--`. **[5]**",
    "State the **three requirements** of a critical-section solution. **[3]**",
    "Show that **strict alternation** violates progress. **[4]**",
    "Explain **Peterson's solution** and prove mutual exclusion. **[6]**",
    "What is **TestAndSet**? Use it for mutual exclusion. Does it give bounded waiting? **[6]**",
    "Compare **busy waiting** and **blocking** semaphores. **[4]**",
], numbered=True, size=24, notes="Typical university questions. Marks in brackets are a guide.")

d.bullets("Practice questions (2)", [
    "Solve the **bounded-buffer** problem with semaphores. What if `wait(empty)` and `wait(mutex)` swap? **[8]**",
    "Explain **event counters** and **sequencers**. Write producer-consumer with them. **[6]**",
    "What is a **monitor**? How is it different from a semaphore? **[5]**",
    "Explain **direct / indirect** communication and **buffering** in message passing. **[6]**",
    "Write the **readers-writers** solution. Which process can starve? **[8]**",
    "Show the **deadlock** in the simple dining-philosophers solution. Give a fix. **[6]**",
], numbered=True, size=22, notes="Second set: classical problems and high-level methods.")

d.summary([
    "Race condition: result depends on the **order** of access to shared data",
    "A CS solution needs **mutual exclusion, progress, bounded waiting**",
    "Strict alternation fails progress; **Peterson** works for two processes",
    "Hardware: **TestAndSet, Swap, CAS** are atomic; interrupts only on one CPU",
    "**Semaphores** block instead of spin; order of `wait()` matters",
    "**Event counters**, **monitors**, **messages**: higher-level tools",
    "Classical problems: **bounded buffer, readers-writers, dining philosophers**",
], notes="One line per topic. Next unit: deadlocks.")

d.references([
              "Reed, Kanodia: Synchronization with Eventcounts and Sequencers, CACM 22(2), 1979",
              "Course teacher's notes: Unit 2 (IPC part), PCC-IT503"])
d.save()
