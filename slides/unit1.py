"""Unit 1: Introduction to operating systems. Build: ~/.venvs/os-sem3/bin/python slides/unit1.py
Compact deck (at most 50 slides); questions, numericals and solutions are in assignments/unit1.py."""
# Gap check (old 54-slide deck vs syllabus, teacher's unit1.pdf + Assignment 1, Silberschatz ch. 1-2 and 16,
# Tanenbaum ch. 1, lab sheets 1, 2 and the PCC-IT593 list). Missing or thin, and where it is covered now:
#  - computer-system organisation, interrupts, interrupt vs trap, timer ........ slides "Hardware basics", "Dual mode"
#  - booting: firmware, bootstrap program, GRUB, kernel, init/systemd .......... slide "Booting"
#  - kernel space vs user space; kernel features (teacher slide 9) ............. slide "Kernel and shell"
#  - extended machine vs resource manager; system vs application software ...... slide "Two views"
#  - journey of a command execution (teacher's outline) ........................ lab slides (ls, strace)
#  - design and implementation, policy vs mechanism ............................ slide "Design and implementation"
#  - simple (MS-DOS), modular (Linux modules), hybrid (macOS, NT), Linux structure  structure slides
#  - mobile, embedded, clustered OS; multiprogramming vs multiprocessing ........ types slides
#  - API vs system call, real Linux call numbers, system programs ............... system-call slides
#  - trap-and-emulate, kinds of virtualisation, containers vs VMs, JVM .......... VM slides
#  - UNIX process + file model, POSIX, Windows NT layers (HAL, executive) ...... case-study slides
#  - lab: shell, commands -> system calls, strace ls, a tiny script ............ "From the lab" slides
#  - more worked numericals, quizzes, glossary, assignment + key ............... assignments/unit1.md
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from oslides import Deck, credit_and_path, W, TOP, GREY, BLUE, ACCENT, ASSETS, CODEBG, MONO, BLACK
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

d = Deck(1, "Introduction to Operating Systems")


# ---------------- helpers (local; the kit is shared) ----------------
def stack(d, s, x, y, w, layers, h=0.5, size=13):
    """Boxes stacked top to bottom: layers = [(text, fill), ...]."""
    for i, (t, f) in enumerate(layers):
        d.box(s, x, y + i * h, w, h, t, fill=f, size=size)


def tbl(rows, col_w, size=13, hl=(), align="c"):
    """Draw callback: a table at (0, 0) whose row heights follow the wrapped text (so panels reserve the right room)."""
    from oslides import plain

    def draw(d, s):
        hs = []
        for row in rows:
            lines = max(max(1, math.ceil(len(plain(str(v))) * size * 0.55 / 72 / (cw - 0.14))) for v, cw in zip(row, col_w))
            hs.append(lines * size * 1.2 / 72 + 0.1)
        gt = d.table_at(s, rows, 0, 0, sum(col_w), sum(hs), size=size, hl=hl, col_w=col_w, align=align)
        for r, h in zip(gt.table.rows, hs):
            r.height = Inches(h)
        gt.height = Inches(sum(hs))
    return draw


def codebox(text, size=13):
    """Draw callback: a monospace block at (0, 0); '!!' anywhere in a line highlights it."""
    lines = text.strip("\n").split("\n")

    def draw(d, s):
        w = max(len(l) for l in lines) * size * 0.6 / 72 + 0.45
        h = len(lines) * size * 1.22 / 72 + 0.3
        b = d.box(s, 0, 0, w, h, fill=CODEBG, line="light", lw=1)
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
    return draw


def short(cr):
    """'Image: File: Artist, Licence, Wikimedia Commons' -> 'Artist, Licence' (full credit is on the references slide)."""
    artist_lic = cr.split(": ", 2)[-1].replace(", Wikimedia Commons", "")
    a, _, lic = artist_lic.rpartition(", ")
    h = len(a) // 2
    if h and a[:h] == a[h:]:
        a = a[:h]
    return f"{a[:40]}, {lic}"


def P(title, cols, size=17, **kw):
    return d.panels(title, cols, size=size, **kw)


def full(title, draw, caption=None, notes=None, credit=None):
    """One drawing, centred under the compact title."""
    s = d.new(notes)
    d.heading(s, title)
    with d.region(s, 0.6, TOP + 0.05, W - 1.2, 5.05 if caption else 5.65):
        draw(d, s)
    if caption:
        d.text(s, caption, 0.8, 6.3, W - 1.6, 0.5, size=17, align="c", anchor="m")
    d._credit(s, credit)
    return s


# ---------------- opening ----------------
d.cover(["Generations and types of OS", "OS services and system calls",
         "OS structure: layered, monolithic, microkernel", "Virtual machines; UNIX and Windows"],
        notes="Unit 1 sets the vocabulary for the whole course. Four lectures. Questions and worked solutions: "
              "assignments/unit1.pdf.")

d.two_col("Agenda and learning outcomes", "Agenda (4 lectures)", [
    "L1: what an OS is; kernel and shell; hardware basics; booting; **generations**",
    "L2: **types** of OS; **OS services**; **system calls**",
    "L3: **structure**: simple, monolithic, layered, microkernel, modular, hybrid",
    "L4: **virtual machines**; case study **UNIX** and **Windows**; from the lab",
], "After this unit you can", [
    "**Define** an OS and state its goals and functions",
    "**Trace** the generations and **compare** the types of OS",
    "**Explain** how a system call moves a program into kernel mode",
    "**Draw and compare** OS structures",
    "**Explain** a VM, a hypervisor and a container",
    "**Compare** UNIX and Windows",
], size=19, notes="Maps to CO1: explain basic concepts and structures of modern operating systems (Understand, L2).")

# ---------------- what is an OS ----------------
p, cr = credit_and_path(d, "Kernel Layout.svg")
d.explain("What does an operating system do?", "Think of a **hotel manager**. Guests (programs) never walk into the "
          "kitchen or the boiler room. They ask the front desk, and the manager shares rooms, staff and hot water "
          "fairly and safely.", [
              "!!Operating system (OS)!!: system software that manages the hardware and gives programs an "
              "interface to it",
              "!!Kernel!!: the part of the OS that is always in memory",
              "!!Resource!!: CPU time, memory, disk, devices",
              "Your program never touches the disk or the timer itself: the **OS** does",
          ], path=p, credit="Image: " + short(cr),
          notes="Ask the class: what happens between double-clicking an icon and the window opening? "
                "The image shows the kernel between applications and the CPU, memory and devices.")


def components(d, s):
    for i, u in enumerate(["user 1", "user 2", "user 3", "user n"]):
        d.box(s, 0.25 + i * 1.5, 0, 1.2, 0.42, u, fill="none", size=13)
        d.arrow(s, 0.85 + i * 1.5, 0.42, 0.85 + i * 1.5, 0.7, width=1.25)
    d.box(s, 0, 0.7, 6.0, 0.6, "application programs: compiler, editor, browser, database", fill="paleblue",
          line="blue", size=13)
    d.box(s, 0, 1.6, 6.0, 0.6, "operating system", fill="pale", line="accent", size=16, bold=True)
    d.box(s, 0, 2.5, 6.0, 0.6, "hardware: CPU, memory, I/O devices", fill="light", size=14)
    d.arrow(s, 3.0, 1.3, 3.0, 1.6, width=1.75, both=True)
    d.arrow(s, 3.0, 2.2, 3.0, 2.5, width=1.75, both=True)


P("Definition, goals and the four components", [
    dict(head="An OS is ...", items=[
        "a program that acts as an !!interface between the user and the hardware!!",
        "a **resource manager**: CPU, memory, files, I/O devices",
        "a **control program**: stops errors and misuse",
        "Goal 1, **convenience**: easy to use",
        "Goal 2, **efficiency**: use the hardware well",
        "Goal 3: run user programs; make problems easier to solve",
        "**User view**: ease of use.  **System view**: resource allocator",
    ]),
    dict(head="Four components of a computer system", draw=components, vh=3.3,
         items=["The OS **controls and coordinates** hardware use among programs and users",
                "Only the OS talks to the hardware directly"]),
], notes="Exam definition: an OS is system software that manages hardware and provides an interface between user "
         "programs and hardware. Silberschatz Fig 1.1.")

P("Two views of the OS; system vs application software", [
    dict(head="Extended machine and resource manager", items=[
        "Top-down, **extended machine**: hides ugly hardware behind clean !!abstractions!!",
        "A **file** instead of disk sectors; a **process** instead of registers and timers",
        "Bottom-up, **resource manager**: shares CPU, memory, disk, printer",
        "!!Time multiplexing!!: CPU and printer take turns",
        "!!Space multiplexing!!: memory and disk are split",
        "Both are true at once: a **better machine** and a **fair referee**",
    ]),
    dict(head="System vs application software", vh=4.2, draw=tbl([
        ["", "System software", "Application software"],
        ["purpose", "runs and manages the computer", "does a task for the user"],
        ["examples", "OS, drivers, compilers, shells", "browser, editor, games"],
        ["hardware", "OS and drivers: directly", "only through the OS"],
        ["runs", "from boot to shutdown", "when the user starts it"],
        ["language", "C, assembly", "any (Java, Python, C#)"],
    ], [1.3, 2.35, 2.35], size=13, hl={(3, 1)}),
         items=["An application runs only **on top of** system software"]),
], notes="Tanenbaum 1.1 (two views). Teacher's 'try to think' list: compare application and system software.")


def kspace(d, s):
    d.box(s, 0, 0, 2.3, 0.9, "kernel space\n(kernel mode only)", fill="pale", line="accent", size=13)
    stack(d, s, 0, 0.9, 2.3, [("stack", "white"), ("(free)", "white"), ("heap", "white"), ("data", "white"),
                              ("code (text)", "white")], h=0.4, size=12)
    d.text(s, "user\nspace", 2.4, 1.6, 1.2, 0.6, size=13, color=BLUE, bold=True)
    d.text(s, "one process's memory", 0, 2.95, 2.3, 0.3, size=12, color=GREY, align="c")


P("Two parts of an OS: kernel and shell", [
    dict(head="Kernel", items=[
        "Core of the OS; **always running** in memory",
        "Talks to the hardware directly",
        "Features: low-level **scheduling**, **IPC** (inter-process communication), **synchronisation**, "
        "**context switching**",
        "Device drivers, system files",
    ]),
    dict(head="Shell", items=[
        "The !!command interpreter!!",
        "Reads a command and asks the kernel to run it",
        "**CLI** (command-line interface): `bash`, `cmd`, PowerShell",
        "**GUI** (graphical user interface): desktop, Explorer",
        "In plain words: the shell is the **waiter**, the kernel is the **kitchen**",
        "user -> shell -> !!kernel!! -> hardware",
    ]),
    dict(head="Kernel space and user space", draw=kspace, vh=3.3, items=[
        "User code **cannot touch** kernel space",
        "Only a **system call** or an **interrupt** enters the kernel",
    ]),
], notes="Kernel = active part of the OS running at all times. Shell = interface to the kernel; you can change "
         "the waiter (bash -> zsh) without changing the kitchen. Teacher slide 9 lists the kernel features.")


def functions(d, s):
    d.box(s, 2.05, 1.85, 1.9, 1.0, "functions\nof the OS", fill="accent", shape="oval", size=14, bold=True)
    left = ["process management", "memory management", "file management", "device (I/O) management",
            "security, protection"]
    right = ["secondary storage", "networking", "job accounting", "error detection", "user interface"]
    for i, (a, b) in enumerate(zip(left, right)):
        y = i * 0.95
        d.box(s, 0, y, 1.85, 0.7, a, fill="paleblue", size=12)
        d.box(s, 4.15, y, 1.85, 0.7, b, fill="pale", size=12)
        d.line(s, 1.85, y + 0.35, 2.2, 2.35, color="grey", width=1)
        d.line(s, 4.15, y + 0.35, 3.8, 2.35, color="grey", width=1)


P("Functions of an OS; advantages and disadvantages", [
    dict(head="Functions", draw=functions, vh=4.9, caption="5-mark answers list these ten"),
    dict(head="Advantages and disadvantages", items=[
        "!!+!! **Hides hardware details** (abstraction)",
        "!!+!! Easy to use, often with a GUI",
        "!!+!! Shares resources among many programs and users",
        "!!+!! Protects programs and data from each other",
        "**-** An OS failure can stop the whole system and lose data",
        "**-** Commercial OS licences cost money",
        "**-** Never fully secure: new threats appear",
        "**-** The OS itself uses CPU time and memory (**overhead**)",
    ]),
], notes="Teacher's slides 12, 28-29.")


def organisation(d, s):
    d.box(s, 0, 0, 1.4, 0.65, "CPU", fill="accent", size=16, bold=True)
    d.box(s, 4.6, 0, 1.4, 0.65, "memory", fill="light", size=14)
    d.line(s, 0, 1.05, 6.0, 1.05, width=4)
    d.text(s, "system bus", 2.2, 0.65, 1.6, 0.35, size=12, color=GREY, align="c")
    d.line(s, 0.7, 0.65, 0.7, 1.05, width=2.5)
    d.line(s, 5.3, 0.65, 5.3, 1.05, width=2.5)
    for i, (c, dev) in enumerate([("disk\ncontroller", "disk"), ("USB\ncontroller", "keyboard"),
                                  ("graphics\nadapter", "monitor"), ("network\ncontroller", "Wi-Fi")]):
        x = i * 1.55
        d.line(s, x + 0.67, 1.05, x + 0.67, 1.35, width=2.5)
        d.box(s, x, 1.35, 1.35, 0.65, c, fill="paleblue", size=12)
        d.line(s, x + 0.67, 2.0, x + 0.67, 2.25, width=1.25)
        d.box(s, x + 0.1, 2.25, 1.15, 0.38, dev, fill="white", size=12)
    d.arrow(s, 1.2, 1.35, 1.1, 0.65, color="accent", width=1.75, dash=True)
    d.text(s, "interrupt", 1.2, 0.75, 1.0, 0.3, size=12, color=ACCENT, bold=True)


def irq_steps(d, s):
    steps = ["device finishes and raises an **interrupt**", "CPU finishes the current instruction",
             "CPU **saves** PC and state; kernel mode", "**interrupt vector** -> address of the ISR",
             "the **ISR** runs (copy data, wake a process)", "state **restored**; the program goes on"]
    for i, t in enumerate(steps):
        d.box(s, 0, i * 0.5, 0.4, 0.4, str(i + 1), fill="accent" if i in (0, 4) else "light", shape="oval", size=12,
              bold=True)
        d.text(s, t, 0.5, i * 0.5 - 0.02, 5.5, 0.44, size=13, anchor="m")


P("Hardware basics: controllers, interrupts and traps", [
    dict(head="Computer-system organisation", draw=organisation, items=[
        "CPU and **device controllers** run in parallel on a shared bus",
        "Each controller has a small buffer; the OS has a **device driver** for it",
        "In plain words: you do not wait at the door for a parcel (**polling**); the **doorbell** rings (!!interrupt!!)",
    ]),
    dict(head="Interrupt handling, step by step", draw=irq_steps, items=[
        "!!ISR!! = interrupt service routine; the saved state makes the interrupt invisible",
        "!!Interrupt!!: from a **device**, at any time (asynchronous)",
        "!!Trap!! (exception): from the **running program**: system call, divide by zero, page fault",
    ]),
], notes="Silberschatz 1.2. Exam trap: a system call is a trap the program makes on purpose, not a hardware "
         "interrupt. On x86-64 Linux the trap instruction is `syscall`; old 32-bit Linux used `int 0x80`.")


def boot(d, s):
    steps = [("power on", "CPU starts at a fixed ROM address", "light"),
             ("firmware: BIOS / UEFI", "**POST** self-test; finds the boot disk", "paleblue"),
             ("boot loader: GRUB", "**bootstrap**: loads the kernel into RAM", "paleblue"),
             ("kernel", "starts drivers, memory, scheduler; mounts /", "pale"),
             ("init / systemd", "first process, **PID 1**, starts services", "pale"),
             ("login and shell", "you can type commands", "white")]
    for i, (a, b, f) in enumerate(steps):
        y = i * 0.52
        d.box(s, 0, y, 2.2, 0.44, a, fill=f, size=12, shape="chevron" if i else "rect")
        d.text(s, b, 2.3, y - 0.02, 3.7, 0.48, size=13, anchor="m")


p, cr = credit_and_path(d, "GRUB screenshot.png")
P("Booting: from power-on to the shell", [
    dict(head="The boot sequence", draw=boot, vh=3.2, items=[
        "!!Bootstrap program!!: the first small program; it loads the kernel",
        "It lives in **ROM / flash**, because RAM is empty at power-on",
        "**UEFI** = Unified Extensible Firmware Interface (replaces BIOS)",
    ]),
    dict(head="The boot loader you see in the lab", path=p, vh=3.2, caption="GRUB menu (GRand Unified Bootloader)",
         credit=short(cr), items=["Choose a kernel or another OS (**dual boot**)",
                           "Lab: `dmesg | head` (first kernel messages), `ps -p 1 -o comm=` (PID 1)"]),
], notes="Windows: UEFI -> Windows Boot Manager -> ntoskrnl.exe -> smss.exe. On Linux, systemctl list-units "
         "shows what PID 1 started.")

# ---------------- generations ----------------
gens = [("Two women operating ENIAC.gif", "1  (1945-55): vacuum tubes", "ENIAC",
         ["Programmed by **plugboards**", "One user books the machine", "!!No OS!!; machine language"]),
        ("Punched card program deck.agr.jpg", "2  (1955-65): transistors", "a punched-card deck",
         ["Jobs on **punched cards**", "Operator makes a **batch**", "**Resident monitor** loads the next job"]),
        ("IBM System 360 model 30 profile.agr.jpg", "3  (1965-80): ICs", "IBM System/360 Model 30",
         ["!!Multiprogramming!!", "**Spooling** via disk", "**Time-sharing**: CTSS, MULTICS, UNIX"]),
        ("IBM PC 5150.jpg", "4  (1980-now): microprocessors", "IBM PC (1981)",
         ["PCs; MS-DOS, then **GUI**", "**Network**, distributed OS", "Linux 1991; Windows NT 1993"])]
cols = []
for f, head, cap, items in gens:
    p, cr = credit_and_path(d, f)
    cols.append(dict(head=head, path=p, vh=2.6, caption=cap, credit=short(cr), items=items))
P("Four generations: each new hardware brought a new OS idea", cols, size=14,
         notes="Gen 1: the programmer was the operator; CPU idle while setting up. Gen 2: control cards (JCL) told "
               "the resident monitor what to run. Gen 3: keep the CPU busy by switching jobs on I/O. Some books call "
               "mobile and cloud a fifth generation; accept either.")

MILESTONES = [(1945, "ENIAC", 0), (1956, "GM-NAA I/O:\nfirst batch OS", 1), (1964, "IBM OS/360", 0),
              (1969, "UNIX", 1), (1981, "MS-DOS", 0), (1984, "Mac OS GUI", 1), (1991, "Linux", 0),
              (1993, "Windows NT", 1), (2007, "iOS", 0), (2008, "Android", 1), (2013, "Docker\ncontainers", 0)]
assert [y for y, _, _ in MILESTONES] == sorted(y for y, _, _ in MILESTONES)


def timeline(d, s):
    X = lambda yr: 0.6 + (yr - 1945) / 70 * 11.0
    for a, b, lab, f in [(1945, 1955, "gen 1", "light"), (1955, 1965, "gen 2", "paleblue"),
                         (1965, 1980, "gen 3", "pale"), (1980, 2015, "gen 4, mobile, cloud", "light")]:
        d.box(s, X(a), 1.0, X(b) - X(a), 0.32, lab, fill=f, line="none", size=12)
    for yr, name, up in MILESTONES:
        x = X(yr)
        if up:
            d.line(s, x, 1.0, x, 0.7, color="grey", width=1)
            d.text(s, f"**{yr}** {name}", x - 0.68, 0, 1.36, 0.7, size=12, align="c", anchor="b")
        else:
            d.line(s, x, 1.32, x, 1.62, color="grey", width=1)
            d.text(s, f"**{yr}** {name}", x - 0.68, 1.62, 1.36, 0.7, size=12, align="c")


s = d.new(notes="Assignment 1, Q2: prepare this table. GM-NAA I/O (1956, for the IBM 704) is usually named the "
                "first batch OS.")
d.heading(s, "Generations at a glance")
with d.region(s, 0.6, TOP, W - 1.2, 2.55):
    tbl([["Generation", "Hardware", "OS idea", "Example"],
         ["1  (1945-55)", "vacuum tubes", "no OS; plugboards", "ENIAC"],
         ["2  (1955-65)", "transistors", "batch, resident monitor", "IBM 7094, FMS"],
         ["3  (1965-80)", "integrated circuits", "multiprogramming, spooling, time-sharing", "OS/360, MULTICS, UNIX"],
         ["4  (1980-now)", "microprocessors", "GUI, PC, network, distributed", "MS-DOS, Windows, Linux"],
         ["mobile / cloud", "SoC, data centres", "touch UI, VMs, containers", "Android, iOS"]],
        [2.0, 2.4, 4.6, 3.1], size=14, hl={(3, 2)})(d, s)
with d.region(s, 0.6, 3.85, W - 1.2, 2.35):
    timeline(d, s)
d.text(s, "hardware got cheaper, so the OS moved from **saving machine time** to **saving people's time**",
       0.8, 6.3, W - 1.6, 0.45, size=16, align="c")

# ---------------- types ----------------


def batch(d, s):
    for i in range(3):
        y = i * 0.95
        d.box(s, 0, y, 0.95, 0.5, f"job {i + 1}" if i < 2 else "job n", fill="paleblue", size=12)
        d.arrow(s, 0.95, y + 0.25, 1.4, 1.2, width=1)
        d.box(s, 3.4, y, 1.0, 0.5, "batch", fill="pale", size=12)
        d.arrow(s, 3.2, 1.2, 3.4, y + 0.25, width=1)
        d.arrow(s, 4.4, y + 0.25, 4.9, 1.2, width=1)
    d.box(s, 1.4, 0.65, 1.8, 1.1, "operator +\nbatch monitor", fill="light", shape="oval", size=12)
    d.box(s, 4.9, 0.85, 1.1, 0.7, "CPU", fill="accent", size=15, bold=True)


def multiprog(d, s):
    for i, (t, f) in enumerate([("OS", "light"), ("job 1", "paleblue"), ("job 2", "pale"), ("job 3", "paleblue")]):
        d.box(s, 0, i * 0.55, 1.1, 0.55, t, fill=f, size=12)
    d.text(s, "memory", 0, 2.25, 1.1, 0.3, size=12, color=GREY, align="c")
    x0, u = 1.95, 0.21
    for r, (name, segs) in enumerate([("job 1", [("CPU", 0, 4), ("I/O", 4, 12), ("CPU", 12, 16)]),
                                      ("job 2", [("CPU", 4, 9), ("I/O", 9, 18)]),
                                      ("job 3", [("CPU", 9, 12), ("CPU", 16, 19)])]):
        y = r * 0.65
        d.text(s, name, 1.25, y, 0.7, 0.45, size=12, anchor="m")
        for t, a, b in segs:
            d.box(s, x0 + a * u, y, (b - a) * u, 0.45, t, fill="accent" if t == "CPU" else "light", size=12)
    d.text(s, "time ->", 4.9, 2.0, 1.0, 0.3, size=12, color=GREY)


P("Batch and multiprogramming", [
    dict(head="Batch OS", draw=batch, vh=2.5, items=[
        "Similar jobs grouped into a **batch** by the operator; run **one at a time**",
        "No user interaction; long turnaround; CPU **idle during I/O**",
        "Example: payroll, bank statements",
        "In plain words: a cook makes one dish start to end and **waits** while the rice boils",
    ]),
    dict(head="Multiprogramming", draw=multiprog, vh=2.5, items=[
        "Several jobs in memory (from the **job pool** on disk)",
        "When a job waits for I/O, the OS **switches the CPU** to another job",
        "Needs **job scheduling** and **CPU scheduling**; goal: maximise CPU use",
        "In plain words: while the rice boils, the cook **chops** for the next dish",
    ]),
], notes="Teacher slides 15-17. Degree of multiprogramming = number of jobs in memory.")


def simulate(jobs, multi):
    """jobs: {name: [cpu, io, cpu, ...]}. One CPU, FCFS, each job has its own I/O device.
    Returns (cpu_slots, io_slots, finish_time). multi=False runs the jobs one after another."""
    if not multi:
        t, cpu, io = 0, [], []
        for n, bursts in jobs.items():
            for k, b in enumerate(bursts):
                (cpu if k % 2 == 0 else io).append((n, t, t + b)); t += b
        return cpu, io, t
    left = {n: list(b) for n, b in jobs.items()}
    ready, busy_io, cpu, io = list(jobs), {}, [], []
    t, running = 0, None
    while True:
        for n, end in list(busy_io.items()):          # I/O finished -> back to the ready queue
            if end == t:
                del busy_io[n]; left[n].pop(0)
                if left[n]:
                    ready.append(n)
        if running and running[1] == t:
            n = running[0]; running = None; left[n].pop(0)
            if left[n]:
                io.append((n, t, t + left[n][0])); busy_io[n] = t + left[n][0]
        if running is None and ready:
            n = ready.pop(0); running = (n, t + left[n][0]); cpu.append((n, t, t + left[n][0]))
        if not (running or busy_io or ready):
            return cpu, io, t
        t += 1


JOBS = {"A": [10, 20, 10], "B": [10, 20, 10]}
cpu1, io1, T1 = simulate(JOBS, False)
cpu2, io2, T2 = simulate(JOBS, True)
busy = sum(b - a for _, a, b in cpu2)
assert (T1, T2, busy) == (80, 50, 40)
assert cpu2 == [("A", 0, 10), ("B", 10, 20), ("A", 30, 40), ("B", 40, 50)]


def mp_example(d, s):
    u = 10.0 / 80
    for k, (lab, cpu, io, T) in enumerate([("one at a time (batch)", cpu1, io1, T1),
                                           ("multiprogramming", cpu2, io2, T2)]):
        y = k * 2.55
        d.text(s, f"**{lab}**: finishes at t = {T} ms;  CPU busy {busy} of {T} ms = !!{100 * busy / T:.0f} %!!",
               0, y, 12, 0.45, size=17)
        rows_ = [("CPU", cpu)] + [(f"I/O {j}", [x for x in io if x[0] == j]) for j in "AB"]
        for row, (name, slots) in enumerate(rows_):
            yy = y + 0.5 + row * 0.55
            d.text(s, name, 0, yy, 1.0, 0.48, size=15, bold=True, anchor="m")
            for n, a, b in slots:
                d.box(s, 1.1 + a * u, yy, (b - a) * u, 0.48, n, fill="pale" if n == "A" else "paleblue", size=15)
        for t in range(0, T + 1, 10):
            d.text(s, str(t), 1.1 + t * u - 0.3, y + 2.17, 0.6, 0.3, size=12, align="c", color=GREY)


full("Worked example: batch vs multiprogramming", mp_example,
     caption=f"jobs A and B: CPU 10, I/O 20, CPU 10 ms.  time saved = {T1} - {T2} = !!{T1 - T2} ms!!; "
             f"CPU use {100 * 40 / T1:.0f} % -> {100 * busy / T2:.0f} %",
     notes=f"Batch: A then B, 40 + 40 = {T1} ms, CPU busy 40 ms. Multiprogramming: A on the CPU 0-10, A does I/O "
           f"10-30 while B uses the CPU 10-20; CPU idle 20-30 (both in I/O); A 30-40; B 40-50. Total {T2} ms. "
           "Each job has its own I/O device. Same method: assignment Q8.")

U = lambda p, n: 1 - p ** n
assert f"{100 * U(0.4, 5):.2f}" == "98.98"
fig, ax = plt.subplots(figsize=(6.0, 4.6), dpi=150)
ns = list(range(1, 13))
for p_, c in [(0.2, "#3B6EA8"), (0.5, "#888888"), (0.8, "#F06E6E")]:
    ax.plot(ns, [100 * U(p_, n) for n in ns], "o-", color=c, lw=2.5, ms=5, label=f"p = {p_}")
ax.axhline(90, color="#bbbbbb", ls="--", lw=1)
ax.set_xlabel("processes in memory  n", fontsize=13); ax.set_ylabel("CPU utilisation  U  (%)", fontsize=13)
ax.set_ylim(0, 102); ax.set_xticks(ns); ax.legend(fontsize=12, frameon=False, loc="lower right")
ax.spines[["top", "right"]].set_visible(False); ax.tick_params(labelsize=11)
fig.tight_layout(); fig.savefig(ASSETS / "unit1_util.png"); plt.close(fig)

rows = [["n", "1", "2", "3", "4", "5"]]
for p_ in (0.4, 0.8):
    rows.append([f"p = {p_}"] + [f"{100 * U(p_, n):.1f} %" for n in range(1, 6)])
p_, target = 0.8, 0.90
n_need = math.ceil(math.log(1 - target) / math.log(p_))
assert n_need == 11 and U(p_, 11) >= target > U(p_, 10)
P("Worked example: CPU utilisation  U = 1 - p^n", [
    dict(head="p = time a process waits for I/O; n = processes", draw=tbl(rows, [1.0] + [1.0] * 5, size=13,
                                                                         hl={(1, 5)}), vh=1.3, items=[
        "CPU idle only when **all n** wait at once: probability p^n",
        f"p = 0.4, n = 5: U = 1 - 0.4^5 = 1 - {0.4 ** 5:.5f} = !!{100 * U(0.4, 5):.2f} %!!",
        f"How many for U >= 90 % if p = {p_}?  {p_}^n <= 0.1",
        f"n >= log 0.1 / log 0.8 = {math.log(0.1) / math.log(0.8):.2f}  ->  round **up**: n = !!{n_need}!!",
        f"check: n = 10: {100 * U(p_, 10):.2f} %;  n = 11: {100 * U(p_, 11):.2f} %",
    ]),
    dict(head="U rises with n; I/O-heavy jobs need more", path=ASSETS / "unit1_util.png", vh=5.3),
], notes="Assignment 1, Q7 (p = 0.4, n = 5 -> 98.98 %). The model assumes jobs wait independently, so it is an "
         "estimate. More practice: assignment Q6.")

N_USERS, SW = 10, 10
ts = [["q (ms)", "useful q/(q+s)", "worst wait", "verdict"]]
for q, verdict in [(10, "too much overhead"), (50, "good"), (100, "good"), (400, "feels slow")]:
    ts.append([str(q), f"{100 * q / (q + SW):.1f} %", f"{(N_USERS - 1) * (q + SW)} ms", verdict])
assert ts[3][1:3] == ["90.9 %", "990 ms"] and ts[1][1] == "50.0 %"
P("Multiprogramming vs time-sharing (multitasking)", [
    dict(head="Two ways to share one CPU", items=[
        "**Multiprogramming**: switch when a job **waits for I/O**; goal: **maximise CPU use**; little interaction",
        "**Time-sharing**: switch also when the !!time slice (quantum)!! ends; goal: **short response time**",
        "Time-sharing serves many interactive users; uses CPU scheduling and **virtual memory**",
        "Time-sharing examples: CTSS, MULTICS, **UNIX**",
        "In plain words: a teacher gives each of 30 students **two minutes**, in turn",
    ]),
    dict(head=f"Choosing the slice: n = {N_USERS} users, switch s = {SW} ms", draw=tbl(ts, [1.0, 1.7, 1.5, 1.8],
                                                                                          size=13, hl={(3, None)}),
         vh=2.2, items=["q = 100: useful 100 / 110 = **90.9 %**;  worst wait 9 x 110 = !!990 ms!!",
                        "Small q: quick turns but much **context-switch** overhead",
                        "Big q: little overhead but slow turns (back to batch)"]),
], notes="Frequent exam question. Time-sharing is the logical extension of multiprogramming. The same trade-off "
         "returns in Unit 2 (Round Robin).")


def smp(d, s):
    d.text(s, "Symmetric (SMP)", 0, 0, 2.9, 0.35, size=13, bold=True, align="c")
    for i in range(3):
        d.box(s, 0.05 + i * 0.97, 0.45, 0.85, 0.6, f"CPU {i}\n+ OS", fill="pale", size=12)
        d.line(s, 0.47 + i * 0.97, 1.05, 0.47 + i * 0.97, 1.35)
    d.line(s, 0, 1.35, 2.9, 1.35, width=2.5)
    d.line(s, 1.45, 1.35, 1.45, 1.6)
    d.box(s, 0.6, 1.6, 1.7, 0.45, "shared memory", fill="light", size=12)
    d.text(s, "Asymmetric (AMP)", 3.1, 0, 2.9, 0.35, size=13, bold=True, align="c")
    d.box(s, 3.95, 0.45, 1.2, 0.6, "master\nCPU + OS", fill="accent", size=12)
    for i in range(3):
        x = 3.15 + i * 0.97
        d.box(s, x, 1.55, 0.85, 0.5, "slave", fill="paleblue", size=12)
        d.arrow(s, 4.55, 1.05, x + 0.42, 1.55, width=1)


f_par = 0.8
amdahl = lambda f, n: 1 / ((1 - f) + f / n)
am = [["N", "1", "2", "4", "8", "16", "inf"],
      ["S"] + [f"{amdahl(f_par, n):.2f}" for n in (1, 2, 4, 8, 16)] + [f"{1 / (1 - f_par):.2f}"]]
assert am[1][3] == "2.50" and am[1][-1] == "5.00"
P("Multiprocessor (parallel, tightly coupled) systems", [
    dict(head="SMP and AMP", draw=smp, vh=2.1, items=[
        "CPUs share **bus, clock, memory**; SMP: every CPU runs the OS",
        "Gains: **throughput**, **economy of scale**, **reliability** (graceful degradation)",
        "!!Multiprogramming!!: one CPU takes turns.  !!Multiprocessing!!: CPUs run **at the same time**",
        "Concurrency (turns) is not parallelism (same instant)",
    ]),
    dict(head="Why N CPUs give less than N times", draw=tbl(am, [0.9] + [0.85] * 6, size=14, hl={(1, 3)}),
         vh=0.9, items=[
        "!!Amdahl's law!!: S = 1 / ((1 - f) + f / N); f = part that can run in parallel",
        f"f = {f_par}, N = 4: S = 1 / (0.2 + 0.8 / 4) = 1 / 0.4 = !!2.50!!  (not 4)",
        "The serial 20 % never gets faster: S can never pass 1 / 0.2 = **5**",
        "Locks and bus contention lower S further",
    ]),
], notes="Teacher slides 19-21: 'the speed-up ratio with N processors is less than N'. A multi-core laptop does "
         "both: multiprogramming on each core, multiprocessing across cores.")

p, cr = credit_and_path(d, "Raspberry Pi 4 Model B - Top.jpg")
P("Real-time and embedded operating systems", [
    dict(head="Hard real-time", items=[
        "A missed deadline = **system failure**",
        "Bounded, predictable response",
        "Air-bag control, pacemaker, missile guidance",
        "VxWorks, QNX, FreeRTOS",
        "Correctness = right result **and** right time",
    ]),
    dict(head="Soft real-time", items=[
        "A missed deadline = **lower quality**",
        "Real-time tasks get priority",
        "Video streaming, online games, VoIP",
        "Linux with real-time priorities",
        "Scheduling (RM, EDF): Unit 2",
    ]),
    dict(head="Embedded OS", path=p, vh=2.2, caption="Raspberry Pi 4 runs Linux", credit=short(cr), items=[
        "Built into a device for **one job**: washing machine, router, car",
        "Small memory, low power, often no disk",
        "Often real-time: FreeRTOS, Zephyr",
    ]),
], notes="Teacher slide 22: real-time OS responds within a very small time interval (military, space systems). "
         "A modern car has 50 to 100 small computers.")


def distributed(d, s):
    d.box(s, 0, 0, 6.0, 0.45, "distributed applications", fill="paleblue", size=13)
    d.box(s, 0, 0.55, 6.0, 0.5, "distributed OS services: one system image", fill="pale", size=13, bold=True)
    for i, m in enumerate("ABC"):
        x = 0.1 + i * 2.0
        d.box(s, x, 1.2, 1.8, 0.45, f"kernel, machine {m}", fill="light", size=12)
        d.line(s, x + 0.9, 1.65, x + 0.9, 2.0, width=1.5)
    d.line(s, 0, 2.0, 6.0, 2.0, width=2.5)
    d.text(s, "network (LAN / WAN)", 4.0, 2.05, 2.0, 0.3, size=12)


P("Distributed and network operating systems", [
    dict(head="Distributed OS (loosely coupled)", draw=distributed, vh=2.4, items=[
        "Many machines, each with **own CPU and memory**, look like **one computer**",
        "Gains: resource sharing, **speed-up** (load sharing), reliability, communication",
        "Models: **client-server** and **peer-to-peer**",
        "**Clustered** systems: computers on a LAN share storage; a node takes over if one fails",
    ]),
    dict(head="Network OS vs distributed OS", vh=3.6, draw=tbl([
        ["", "Network OS", "Distributed OS"],
        ["user sees", "many computers", "one computer"],
        ["OS per node", "own OS, may differ", "same OS, cooperating"],
        ["remote access", "explicit: log in, copy", "transparent"],
        ["examples", "Windows Server, NetWare", "Amoeba, Plan 9"],
    ], [1.5, 2.25, 2.25], size=13), items=[
        "A **network OS** runs on a server: users, groups, security, files, printers",
    ]),
], notes="Teacher slides 23-26. Clustered systems: Silberschatz 1.3.3 (high availability).")

p, cr = credit_and_path(d, "Android-System-Architecture.svg")
P("Mobile OS; all types at a glance", [
    dict(head="Android: Linux at the bottom", path=p, vh=3.0, credit=short(cr), items=[
        "Linux kernel; libraries and **ART** (Android Runtime) above",
        "Each app runs as its **own Linux user** in a sandbox",
        "Saves **battery**: kills idle apps, sleeps the CPU",
        "**iOS**: XNU kernel, like macOS",
    ]),
    dict(head="Types of OS: summary", vh=5.3, draw=tbl([
        ["Type", "Key idea", "Example"],
        ["Batch", "similar jobs, no interaction", "IBM FMS"],
        ["Multiprogramming", "many jobs; CPU never idle", "OS/360"],
        ["Time-sharing", "time slices; interactive", "UNIX, MULTICS"],
        ["Multiprocessor", "many CPUs, shared memory", "Linux SMP"],
        ["Real-time", "results within deadlines", "VxWorks, QNX"],
        ["Distributed", "many machines, one system", "Amoeba, Plan 9"],
        ["Network", "server shares resources", "Windows Server"],
        ["Clustered", "LAN nodes; failover", "HPC clusters"],
        ["Embedded", "one job in a device", "FreeRTOS"],
        ["Mobile", "touch, battery, sandbox", "Android, iOS"],
    ], [1.75, 2.45, 1.8], size=13)),
], notes="Teacher's list of types: batch, multiprogramming, multitasking, multiprocessing, real-time, distributed, "
         "network, mobile.")

d.quiz("Test yourself", [
    (1, "Your laptop plays music while you type. Which OS idea from generation 3 makes that possible?"),
    (2, "Why does an I/O-heavy workload (p near 1) need many processes in memory to keep the CPU busy?"),
    (3, "A phone, a pacemaker and a bank server: which type of OS fits each, and what matters most to each?"),
], notes="1) multiprogramming / time-sharing (plus multiprocessing on a multi-core CPU). 2) U = 1 - p^n: the CPU "
         "is idle when all n wait; with p near 1 that stays likely unless n is large. 3) phone: mobile OS, battery "
         "and sandbox; pacemaker: hard RTOS, deadlines; bank server: multiprocessor / network or clustered OS, "
         "throughput and reliability. More: assignments/unit1.pdf.")

# ---------------- services and system calls ----------------
d.statement("how does a program ask the kernel for help?",
            "A user program cannot touch the disk. It must make a !!system call!!",
            notes="System calls = the programming interface to OS services.")


def services(d, s):
    d.box(s, 0, 0, 6.0, 0.4, "user and other system programs", fill="light", size=12)
    d.box(s, 0, 0.45, 6.0, 0.4, "user interfaces: GUI | batch | command line", fill="white", size=12)
    d.box(s, 0, 0.9, 6.0, 0.4, "system calls", fill="pale", line="accent", size=13, bold=True)
    names = ["program execution", "I/O operations", "file systems", "communication", "error detection",
             "resource allocation", "accounting", "protection, security"]
    for i, n in enumerate(names):
        d.box(s, (i % 4) * 1.5, 1.4 + (i // 4) * 0.55, 1.45, 0.5, n, fill="paleblue" if i < 5 else "pale", size=12)
    d.box(s, 0, 2.55, 6.0, 0.4, "operating system  ->  hardware", fill="light", size=12)


P("OS services and system programs", [
    dict(head="A view of OS services", draw=services, vh=3.0, items=[
        "Blue: services that **help the user**",
        "Pink: services that keep the system **efficient and safe**",
        "Teacher's list: protected mode, program execution, I/O, file system, error handling, "
        "resource allocation, protection",
    ]),
    dict(head="System programs: services you can see", vh=4.1, draw=tbl([
        ["Kind", "What it does", "Linux"],
        ["file manipulation", "copy, rename, delete", "`cp mv rm`"],
        ["status information", "date, memory, disk", "`date free df`"],
        ["file modification", "edit, search text", "`nano grep`"],
        ["language support", "compile, debug", "`gcc gdb`"],
        ["program loading", "load and link", "`ld ld.so`"],
        ["communication", "remote login, transfer", "`ssh curl`"],
        ["background services", "run from boot", "`systemd cron`"],
    ], [2.0, 2.2, 1.8], size=13), items=["Each one uses **system calls** inside; lab sheet 1 is a tour of them"]),
], notes="Silberschatz Fig 2.1 and 2.5. Most users see the OS through system programs, not system calls.")

d.explain("A system call in plain words", "At a bank you cannot walk into the **vault**. You fill in a slip and hand "
          "it over the **counter**. A clerk with the key checks the slip, goes into the vault, and brings back your "
          "cash or a refusal.", [
              "!!System call!!: the interface between a running program and the OS; used for things a program "
              "**may not do itself** (I/O, create a process)",
              "Slip = the **call number** + parameters; counter = the !!trap!! into kernel mode",
              "Clerk = the kernel's **handler**; it checks every argument",
              "Refusal = an **error code** (`errno`)",
              "Programs reach calls through an !!API!! (application programming interface): POSIX, Win32, Java",
          ], notes="Teacher slide 30. Programs use the API because it is portable and easier than raw system calls. "
                   "Each call has a number; the kernel keeps a system-call table.")


def syscall_flow(d, s):
    d.box(s, 0, 0.4, 2.0, 0.45, "user application", fill="paleblue", size=12)
    d.box(s, 0, 1.0, 2.0, 0.45, "open()  (C library)", fill="white", size=12)
    d.arrow(s, 1.0, 0.85, 1.0, 1.0, width=1.5)
    d.line(s, 0, 1.75, 6.0, 1.75, color="accent", width=1.5, dash=True)
    d.text(s, "user mode", 4.4, 1.4, 1.5, 0.3, size=12)
    d.text(s, "kernel mode", 4.4, 1.78, 1.5, 0.3, size=12, bold=True)
    d.box(s, 0, 2.2, 1.9, 0.5, "system-call interface", fill="pale", size=12)
    d.arrow(s, 1.0, 1.45, 1.0, 2.2, color="accent", width=2)
    d.text(s, "trap, n = 2", 1.05, 1.42, 1.2, 0.3, size=12, color=ACCENT, bold=True)
    d.text(s, "call table", 2.2, 1.78, 1.2, 0.3, size=12, align="c")
    for i, v in enumerate(["0", "1", "2", "...", "n"]):
        d.box(s, 2.3, 2.1 + i * 0.22, 1.0, 0.22, v, fill="pale" if v == "2" else "white", size=12, font=MONO)
    d.arrow(s, 1.9, 2.45, 2.3, 2.6, width=1.5)
    d.box(s, 3.8, 2.3, 1.9, 0.6, "kernel code for open()", fill="light", size=12)
    d.arrow(s, 3.3, 2.6, 3.8, 2.6, width=1.5)
    d.line(s, 5.5, 2.3, 5.5, 0.62, width=1.5, dash=True)
    d.arrow(s, 5.5, 0.62, 2.0, 0.62, width=1.5, dash=True)
    d.text(s, "return to user mode with a file descriptor", 1.5, 0.0, 4.5, 0.35, size=12, align="c")


p, cr = credit_and_path(d, "Linux kernel System Call Interface and glibc.svg")
P("API vs system call: from printf() to the kernel", [
    dict(head="The C library wraps the calls", path=p, vh=2.7, credit=short(cr), items=[
        "`printf(\"hi\\n\")` -> **glibc** formats and buffers -> `write(1, \"hi\\n\", 3)`",
        "The wrapper puts **1** (write) in `rax` and runs `syscall`",
        "Not every API call is a system call: `strlen()` never enters the kernel",
    ]),
    dict(head="System call flow: open()", draw=syscall_flow, vh=3.3, items=[
        "1) app calls `open()`  2) library puts the number in a register and **traps**",
        "3) kernel indexes the **system-call table**  4) runs the handler  5) returns to user mode",
    ]),
], notes="POSIX and Win32 are APIs; the system calls are underneath. On x86-64 Linux, open is call number 2.")


def dual_mode(d, s):
    d.box(s, 0, 0, 3.9, 1.15, "", fill="paleblue", line="blue")
    d.text(s, "user mode (mode bit = 1)", 0.05, 0.02, 3.8, 0.3, size=12, bold=True)
    for i, t in enumerate(["user process", "calls system call", "return from call"]):
        d.box(s, 0.1 + i * 1.27, 0.45, 1.17, 0.55, t, fill="white", size=12)
    d.box(s, 0, 1.75, 3.9, 1.15, "", fill="pale", line="accent")
    d.text(s, "kernel mode (mode bit = 0)", 0.05, 2.57, 3.8, 0.3, size=12, bold=True)
    d.box(s, 1.35, 1.9, 1.2, 0.5, "execute call", fill="white", size=12)
    d.arrow(s, 1.68, 1.0, 1.75, 1.9, color="accent", width=2)
    d.arrow(s, 2.2, 1.9, 2.9, 1.0, color="accent", width=2)
    d.text(s, "trap", 1.0, 1.3, 0.7, 0.3, size=12, color=ACCENT, bold=True)
    d.text(s, "return", 2.65, 1.3, 0.8, 0.3, size=12, color=ACCENT, bold=True)


p, cr = credit_and_path(d, "Priv rings.svg")
P("Dual-mode operation and hardware protection", [
    dict(head="Two modes, one bit", draw=dual_mode, vh=2.9, items=[
        "!!Privileged instructions!! (I/O, timer, halt) run only in **kernel mode**",
        "A privileged instruction in user mode -> **trap** to the OS",
    ]),
    dict(head="x86 protection rings", path=p, vh=2.9, credit=short(cr), items=[
        "Kernel in **ring 0**, apps in **ring 3**",
        "In plain words: visitors may sit in the ward; only **surgeons** enter the theatre",
    ]),
    dict(head="Three hardware tools", items=[
        "**Dual mode**: the CPU knows who runs",
        "!!Timer!!: the kernel sets it before giving the CPU away; the timer interrupt brings control back",
        "Without the timer, `while(1);` would keep the CPU forever",
        "Setting the timer is itself **privileged**",
        "**Memory protection**: base and limit registers (Unit 5)",
    ]),
], notes="Silberschatz 1.5. Mode bit: 0 = kernel, 1 = user. Rings 1 and 2 are mostly unused by Linux and Windows.")


def param_block(d, s):
    d.text(s, "user program", 0, 0, 2.2, 0.3, size=12, color=GREY)
    d.box(s, 0, 0.35, 2.2, 1.05, "block X:\nparameters\nfor the call", fill="paleblue", size=12)
    d.box(s, 2.9, 0.35, 2.1, 0.45, "register: X", fill="pale", size=12, font=MONO)
    d.arrow(s, 2.9, 0.58, 2.2, 0.75, width=1.5)
    d.box(s, 2.9, 0.95, 2.1, 0.45, "system call 13", fill="white", size=12)
    d.line(s, 0, 1.75, 6.0, 1.75, color="accent", width=1.5, dash=True)
    d.text(s, "kernel mode", 0, 1.8, 1.6, 0.3, size=12, bold=True)
    d.box(s, 1.6, 2.2, 2.7, 0.6, "kernel reads the block\nat address X", fill="light", size=12)
    d.arrow(s, 3.95, 1.4, 3.4, 2.2, color="accent", width=2)


NR = {"read": 0, "write": 1, "open": 2, "close": 3, "getpid": 39, "fork": 57, "execve": 59, "exit": 60,
      "wait4": 61, "kill": 62, "mkdir": 83, "chmod": 90}  # /usr/include/x86_64-linux-gnu/asm/unistd_64.h
assert NR["write"] == 1 and NR["fork"] == 57
it = list(NR.items())
P("Passing parameters; real system-call numbers", [
    dict(head="Three ways to pass parameters", draw=param_block, vh=2.9, items=[
        "**In registers**: fastest; few values",
        "**In a block in memory**; its address in a register (Linux, Solaris)",
        "**On the stack**: the program pushes, the OS pops",
        "Block and stack: **no limit** on the number of parameters",
    ]),
    dict(head="Linux on x86-64", draw=tbl([["call", "no.", "call", "no."]] +
                                         [[f"`{a}`", str(na), f"`{b}`", str(nb)] for (a, na), (b, nb)
                                          in zip(it[:6], it[6:])], [1.6, 1.0, 1.6, 1.0], size=14, hl={(2, None)}),
         vh=2.9, items=[
        "Number in `rax`; arguments in `rdi, rsi, rdx, r10, r8, r9`; then the `syscall` instruction",
        "About **360** calls; numbers differ per CPU (32-bit x86: write = 4), so programs use the **API**",
    ]),
], notes="Silberschatz Fig 2.7 shows the block method. Numbers checked against unistd_64.h on Ubuntu 24.04.")

d.table("Types of system calls", [
    ["Type", "Purpose", "UNIX", "Windows"],
    ["Process control", "create, end, wait, load, allocate memory", "fork(), exit(), wait()", "CreateProcess(), ExitProcess()"],
    ["File management", "create, open, read, write, attributes", "open(), read(), write()", "CreateFile(), ReadFile()"],
    ["Device management", "request, release, read, attach", "ioctl(), read()", "SetConsoleMode(), ReadConsole()"],
    ["Information maintenance", "time, date, system data, attributes", "getpid(), alarm(), sleep()", "GetCurrentProcessId(), Sleep()"],
    ["Communication", "connections, messages, shared memory", "pipe(), shmget(), mmap()", "CreatePipe(), MapViewOfFile()"],
    ["Protection", "access control", "chmod(), umask(), chown()", "SetFileSecurity()"],
], col_w=[2.6, 3.6, 3.0, 3.4], size=16, align="l",
    note="the teacher lists five types; Silberschatz adds **protection** as a sixth.  learn two examples of each",
    notes="Teacher slides 33-37 list the operations under each type.")

sc, cs, n, run = 2, 1, 50, 200
over = n * (sc + cs)
assert (over, run + over, f"{100 * over / (run + over):.2f}") == (150, 350, "42.86")
FILE, BUF = 1 << 20, 4096
calls1, callsb = FILE, FILE // BUF
assert (calls1, callsb) == (1048576, 256)
P("Worked examples: what system calls cost", [
    dict(head="Assignment 1, Q6", draw=tbl([
        ["step", "working", "result"],
        ["given", f"call {sc} ms, switch {cs} ms, {n} calls, run {run} ms", ""],
        ["per call", f"{sc} + {cs}", f"{sc + cs} ms"],
        ["total overhead", f"{n} x {sc + cs}", f"**{over} ms**"],
        ["total time", f"{run} + {over}", f"{run + over} ms"],
        ["overhead share", f"{over} / {run + over} x 100", f"**{100 * over / (run + over):.2f} %**"],
    ], [1.6, 3.0, 1.4], size=14, hl={(5, 2)}), vh=3.0, items=[
        "Each system call costs time: a **trap**, checks, and a mode switch back",
    ]),
    dict(head="Write 1 MiB: 1 byte per call vs a 4 KiB buffer", draw=tbl([
        ["", "1 byte per call", "4096 bytes per call"],
        ["calls", f"{calls1:,}", f"{callsb}"],
        ["at 1 us per call", f"{calls1 / 1e6:.2f} s", f"{callsb / 1000:.3f} ms"],
    ], [1.7, 2.1, 2.2], size=14, hl={(2, 2)}), vh=3.0, items=[
        f"1 048 576 / 4096 = 256: !!{calls1 // callsb}x!! fewer calls",
        "This is why `printf()` and `fwrite()` **buffer** in user space and call `write()` rarely",
    ]),
], notes="us = microseconds; 1 MiB = 2^20 bytes. Lesson: batch small I/O into fewer calls. Similar numericals: "
         "assignment Q9 and Q11.")

# ---------------- structure ----------------
d.statement("how is the OS itself organised?", "Simple, monolithic, layered, microkernel, modules, hybrid",
            notes="Trade-off: speed (fewer boundaries) vs reliability and ease of change (more boundaries).")

d.explain("OS structures in plain words", "**Monolithic**: one big open-plan office; everybody shouts across the "
          "room. Fast, but one fire burns everything.\n**Layered**: a building where each floor talks only to the "
          "floor below.\n**Microkernel**: a tiny reception desk passes notes to outside **contractors** in separate "
          "rooms. Safe, but every note takes time.", [
              "!!Address space!!: the memory a piece of code can see",
              "Code in **kernel mode** can crash the whole machine",
              "**User-mode** servers crash alone and restart",
              "More boundaries = **safer** but **slower**",
          ], notes="Keep this picture in mind for the next slides.")


def msdos(d, s):
    d.box(s, 0, 0, 5.0, 0.55, "application program", fill="paleblue", size=13)
    for i, (t, f) in enumerate([("resident system program", "white"), ("MS-DOS device drivers", "white"),
                                ("ROM BIOS device drivers", "light")]):
        y = 0.75 + i * 0.75
        d.box(s, 1.0, y, 4.0, 0.55, t, fill=f, size=13)
        d.arrow(s, 0.4, 0.55, 1.0, y + 0.27, color="accent", width=1.5)
    d.text(s, "apps skip layers", 0, 2.85, 2.5, 0.3, size=12, color=ACCENT, bold=True)


def monolithic(d, s):
    stack(d, s, 0, 0, 5.0, [("users and applications", "paleblue"), ("system-call interface", "white")], h=0.45)
    d.box(s, 0, 0.9, 5.0, 1.35, "kernel: file system, CPU scheduling,\nmemory management, drivers, networking\n"
          "(all in one address space)", fill="pale", line="accent", size=13)
    d.box(s, 0, 2.25, 5.0, 0.45, "hardware", fill="light", size=13)


P("Simple and monolithic structures", [
    dict(head="Simple: MS-DOS", draw=msdos, vh=3.1, items=[
        "Written for the **8088**: no dual mode, no memory protection",
        "Levels **not separated**; a buggy program could crash the system",
        "Small and fast: fit in **640 KB**",
    ]),
    dict(head="Monolithic", draw=monolithic, vh=3.1, items=[
        "All services in **one large kernel**, in kernel mode",
        "Pros: **fast**: services call each other directly",
        "Cons: one bug can **crash** all; hard to change",
        "Examples: early UNIX, **Linux**, MS-DOS",
    ]),
], notes="Silberschatz Fig 2.11 (MS-DOS). Teacher slide 10: a monolithic kernel is one block of code that gives all "
         "OS services.")


def layered(d, s):
    for r, (t, f) in enumerate([("layer N: user interface", "paleblue"), ("layer 3: I/O management", "white"),
                                ("layer 2: device drivers", "white"), ("layer 1: memory management", "white"),
                                ("layer 0: hardware", "light")]):
        d.box(s, 0, r * 0.55, 4.2, 0.55, t, fill=f, size=13)
    d.arrow(s, 4.45, 0.1, 4.45, 2.65, width=2, color="accent")
    d.text(s, "calls go\ndown only", 4.6, 1.0, 1.4, 0.6, size=13, color=ACCENT, bold=True)


def micro(d, s):
    d.text(s, "user mode", 0, 0, 1.5, 0.3, size=12, bold=True)
    for i, t in enumerate(["application", "file server", "device driver", "network server"]):
        d.box(s, i * 1.52, 0.35, 1.42, 0.55, t, fill="paleblue" if i == 0 else "white", size=12)
    d.line(s, 0, 1.45, 6.0, 1.45, color="accent", width=1.5, dash=True)
    d.text(s, "kernel mode", 4.5, 1.48, 1.5, 0.3, size=12, bold=True, align="r")
    d.box(s, 0, 1.85, 6.0, 0.5, "microkernel: IPC, basic scheduling, memory", fill="pale", line="accent", size=13,
          bold=True)
    d.box(s, 0, 2.4, 6.0, 0.4, "hardware", fill="light", size=12)
    d.arrow(s, 0.9, 0.9, 0.9, 1.85, width=1.5)
    d.arrow(s, 2.1, 1.85, 2.1, 0.9, width=1.5)
    d.text(s, "messages", 2.2, 1.1, 1.2, 0.3, size=12, color=GREY)


P("Layered and microkernel structures", [
    dict(head="Layered", draw=layered, vh=2.9, items=[
        "Layer 0 = hardware, layer N = UI; a layer uses **only lower layers**",
        "Pros: build and **debug** one layer at a time",
        "Cons: hard to order layers; **slow** (each call crosses layers)",
        "Examples: THE (Dijkstra), MULTICS rings",
    ]),
    dict(head="Microkernel", draw=micro, vh=2.9, items=[
        "Move all you can **out of the kernel** into user-mode servers",
        "Servers talk by **message passing** through the microkernel",
        "Pros: reliable, secure, easy to extend.  Cons: !!slower!!",
        "Examples: Mach, QNX, MINIX 3, L4",
    ]),
], notes="Layered: the memory manager needs the disk driver and the driver needs memory: ordering is hard. "
         "Teacher slide 10: microkernel keeps user services and kernel services in different address spaces.")

p, cr = credit_and_path(d, "OS-structure2.svg")
s = d.new(notes="Common 10-mark question: draw and compare. Read the picture left to right: how much of the OS runs "
                "in kernel mode. Also mention modular kernels (Linux) and hybrids (Windows NT, macOS XNU).")
d.heading(s, "Comparing OS structures")
d.picture(s, p, 0.6, TOP, W - 1.2, 2.75)
with d.region(s, 0.6, TOP + 2.9, W - 1.2, 2.2):
    tbl([["", "kernel size", "speed", "reliability", "extend", "parts talk by", "examples"],
         ["Monolithic", "large", "fast", "one bug crashes all", "hard", "function calls", "Linux, early UNIX"],
         ["Layered", "large, in levels", "slower", "better", "medium", "calls to the layer below", "THE, MULTICS"],
         ["Microkernel", "small", "slowest", "best: a crash is local", "easy: add a server", "messages",
          "Mach, QNX, MINIX 3"]],
        [1.7, 1.6, 1.1, 2.2, 1.8, 2.0, 1.7], size=14, hl={(1, 2), (3, 3), (3, 4)})(d, s)
d.text(s, "monolithic -> microkernel (left to right); !!hybrid!! kernels (Windows NT, macOS XNU) keep some servers "
          "inside the kernel for speed", 0.8, 6.25, W - 1.6, 0.55, size=16, align="c", anchor="m")
d._credit(s, "Image: " + short(cr))


def linux_struct(d, s):
    d.box(s, 0, 0, 6.0, 0.42, "user space: apps, shells, glibc", fill="paleblue", size=12)
    d.box(s, 0, 0.47, 6.0, 0.38, "system-call interface (about 360 calls)", fill="white", size=12)
    for i, t in enumerate(["process scheduler", "memory manager", "VFS + file systems", "network stack"]):
        d.box(s, i * 1.52, 0.92, 1.44, 0.6, t, fill="pale", size=12)
    d.box(s, 0, 1.58, 6.0, 0.4, "device drivers: most of the code; many are modules", fill="pale", size=12)
    d.box(s, 0, 2.04, 6.0, 0.36, "hardware", fill="light", size=12)


P("Modular kernels: Linux", [
    dict(head="Loadable kernel modules", draw=codebox(r"""$ lsmod | head -3
Module          Size  Used by
snd_hda_intel  61440  3
!!$ sudo modprobe vfat   # load FAT
$ lsmod | grep vfat
vfat           20480  0
$ sudo modprobe -r vfat  # unload"""), vh=2.5, items=[
        "Core kernel small; drivers and file systems are **modules**, linked in **while it runs**",
        "Modules run in **kernel mode**: fast like monolithic, clean interfaces like layered",
        "Linux is **monolithic + modules**, not a microkernel",
    ]),
    dict(head="Structure of the Linux kernel", draw=linux_struct, vh=2.5, items=[
        "All parts share **one address space** in kernel mode",
        "!!VFS!! = virtual file system: one interface for ext4, FAT, NFS",
        "About 30 million lines of C (now some Rust); Linus Torvalds, 1991",
    ]),
], notes="Silberschatz 2.7.4: modules are the modern approach (Linux, Solaris, macOS kernel extensions). "
         "lsmod output trimmed; sizes differ per machine.")


def macos(d, s):
    stack(d, s, 0, 0, 6.0, [("Aqua GUI", "paleblue"), ("Cocoa application frameworks", "white"),
                            ("core frameworks (graphics, media)", "white")], h=0.4, size=12)
    d.box(s, 0, 1.3, 6.0, 1.05, "", fill="pale", line="accent")
    d.text(s, "kernel environment (XNU)", 0.1, 1.32, 5.8, 0.3, size=12, bold=True, align="c")
    d.box(s, 0.3, 1.7, 2.5, 0.5, "Mach microkernel", fill="white", size=12)
    d.box(s, 3.2, 1.7, 2.5, 0.5, "BSD UNIX layer", fill="white", size=12)
    d.box(s, 0, 2.4, 6.0, 0.4, "I/O Kit drivers + kernel extensions", fill="light", size=12)


CROSS, T_CROSS = {"monolithic": 2, "microkernel": 8}, 0.2  # mode crossings for one read(); us per crossing
assert {k: round(v * T_CROSS, 1) for k, v in CROSS.items()} == {"monolithic": 0.4, "microkernel": 1.6}
P("Hybrid kernels; the cost of a microkernel", [
    dict(head="macOS / iOS: a hybrid", draw=macos, vh=2.8, items=[
        "A !!hybrid!! mixes ideas to balance speed and safety",
        "macOS: Mach + BSD in **one** kernel address space",
        "Windows NT: microkernel ideas, but the Executive runs in **kernel mode**",
    ]),
    dict(head="Worked example: one read()", draw=tbl([["", "crossings", f"at {T_CROSS} us each"],
                                                     ["monolithic", "2", f"{2 * T_CROSS:.1f} us"],
                                                     ["microkernel", "8", f"{8 * T_CROSS:.1f} us"]],
                                                    [2.0, 1.8, 2.2], size=14, hl={(2, None)}), vh=1.3, items=[
        "Path: **app -> file server -> disk driver** and back",
        "Monolithic: enter kernel, leave kernel = **2** user/kernel crossings",
        "Microkernel: app->k, k->FS, FS->k, k->driver, driver->k, k->FS, FS->k, k->app = **8**",
        f"8 x {T_CROSS} = !!{8 * T_CROSS:.1f} us!! vs 2 x {T_CROSS} = {2 * T_CROSS:.1f} us: **4x**, plus message copies",
    ]),
], notes="XNU = 'X is Not Unix'. Numbers are illustrative; the ratio is the point. L4 kernels cut the cost with fast "
         "IPC.")

d.two_col("Design and implementation of an OS", "Design goals; policy vs mechanism", [
    "**User goals**: easy to use, reliable, safe, fast",
    "**System goals**: easy to design, maintain, extend; efficient",
    "Goals conflict: choose by the **type** of system",
    "!!Mechanism!!: **how** to do it (timer, priority queue)",
    "!!Policy!!: **what** to do (slice length, who goes first)",
    "Keep them **separate**: change policy without rewriting the kernel",
], "Implementation", [
    "Early OS: **assembly** language; MULTICS: PL/I",
    "Now: mostly **C / C++**; small parts in assembly (boot, context switch)",
    "**Rust** now accepted in the Linux (6.1, 2022) and Windows kernels",
    "High-level language: faster to write, **portable**, easier to debug",
    "UNIX in C (1973) was the first portable OS",
], size=19, takeaway="in plain words: the **traffic light** is the mechanism; how long green lasts at 9 a.m. is the policy",
    notes="Teacher's unit outline: 'Design and implementation of OS'. Silberschatz 2.6.")

d.quiz("Test yourself", [
    (1, "Why does printf() not make a write() system call for every character?"),
    (2, "Linux loads drivers as modules. Does that make it a microkernel? Why or why not?"),
    (3, "You design the OS of a pacemaker. Monolithic, layered or microkernel? Give one reason for and one against."),
], notes="1) each system call costs a trap and a mode switch; glibc buffers and writes in large pieces. 2) No: "
         "modules run inside the kernel, in kernel mode, in one address space; a microkernel runs services as "
         "user-mode servers. 3) e.g. microkernel: a crashed driver cannot kill the timing core (for); message "
         "passing adds latency (against). A small layered or monolithic RTOS is also defensible.")

# ---------------- virtual machines ----------------


def vm(d, s):
    d.text(s, "(a) no VM", 0, 0, 1.9, 0.3, size=13, bold=True, align="c")
    stack(d, s, 0, 0.4, 1.9, [("processes", "paleblue"), ("kernel", "pale"), ("hardware", "light")], h=0.6, size=12)
    d.text(s, "(b) virtual machines", 2.2, 0, 3.8, 0.3, size=13, bold=True, align="c")
    for i in range(3):
        x = 2.2 + i * 1.27
        stack(d, s, x, 0.4, 1.2, [("processes", "paleblue"), (f"kernel {i + 1}", "pale"), (f"VM {i + 1}", "white")],
              h=0.42, size=12)
    d.box(s, 2.2, 1.75, 3.8, 0.45, "hypervisor (VMM)", fill="accent", size=12, bold=True)
    d.box(s, 2.2, 2.2, 3.8, 0.4, "hardware", fill="light", size=12)


def hyper(d, s):
    for k, (title, layers, ex) in enumerate([
        ("Type 1: bare metal", [("guest OS 1 | guest OS 2", "pale"), ("hypervisor", "accent"), ("hardware", "light")],
         "ESXi, Hyper-V, Xen, KVM"),
        ("Type 2: hosted", [("guest OS 1 | guest OS 2", "pale"), ("hypervisor (an app)", "accent"),
                            ("host OS", "paleblue"), ("hardware", "light")], "VirtualBox, VMware Workstation")]):
        x = k * 3.1
        d.text(s, title, x, 0, 2.9, 0.3, size=13, bold=True, align="c")
        stack(d, s, x, 0.4, 2.9, layers, h=0.45, size=12)
        d.text(s, ex, x, 2.3, 2.9, 0.3, size=12, align="c")


P("Virtual machines and hypervisors", [
    dict(head="Concept of a virtual machine", draw=vm, vh=2.7, items=[
        "The !!hypervisor!! (VMM = virtual machine monitor) gives each guest OS its **own virtual hardware**",
        "In plain words: a house split into **flats**; each family thinks it has a whole house",
        "IBM VM/370 (1972): the first commercial VM system",
    ]),
    dict(head="Types of hypervisor", draw=hyper, vh=2.7, items=[
        "**Type 1** runs on the hardware: faster; data centres",
        "**Type 2** runs as an app on a host OS: easy on a laptop",
        "KVM turns Linux itself into a type 1 hypervisor",
    ]),
], notes="Silberschatz Fig 16.1. Popek and Goldberg (1974): fidelity, performance, safety.")


def trap_emulate(d, s):
    d.box(s, 0, 0, 6.0, 1.15, "", fill="paleblue", line="blue")
    d.text(s, "guest kernel runs in **user mode**", 0.1, 0.02, 5, 0.3, size=12)
    d.box(s, 0.15, 0.45, 1.9, 0.5, "normal instructions", fill="white", size=12)
    d.text(s, "run directly: full speed", 2.1, 0.45, 1.75, 0.5, size=12, color=BLUE, anchor="m")
    d.box(s, 3.9, 0.45, 1.95, 0.5, "privileged instruction", fill="pale", size=12)
    d.box(s, 0, 1.75, 6.0, 1.15, "", fill="pale", line="accent")
    d.text(s, "hypervisor in **real kernel mode**", 0.1, 2.55, 4, 0.3, size=12)
    d.box(s, 2.9, 1.9, 1.8, 0.55, "emulate it for\nthis guest", fill="white", size=12)
    d.arrow(s, 4.9, 0.95, 4.4, 1.9, color="accent", width=2)
    d.text(s, "trap", 4.75, 1.3, 0.6, 0.3, size=12, color=ACCENT, bold=True)
    d.arrow(s, 3.1, 1.9, 2.0, 0.95, color="accent", width=2, dash=True)
    d.text(s, "resume", 1.85, 1.3, 0.9, 0.3, size=12, color=ACCENT, bold=True)


P("How a hypervisor runs a guest; kinds of virtualisation", [
    dict(head="Trap and emulate", draw=trap_emulate, vh=2.9, items=[
        "The guest **thinks** it is in kernel mode; its privileged instructions **trap** to the VMM",
        "The VMM changes the guest's **virtual** state, not the real one",
        "Intel **VT-x**, AMD-V add a guest mode so this is fast",
    ]),
    dict(head="Kinds of virtualisation", vh=4.6, draw=tbl([
        ["Kind", "Idea", "Example"],
        ["full", "unmodified guest; VMM catches privileged instructions", "VMware, VirtualBox"],
        ["hardware-assisted", "CPU has a guest mode", "KVM, Hyper-V"],
        ["paravirtualisation", "guest changed to call the VMM", "Xen (early)"],
        ["OS-level", "containers: one shared kernel", "Docker, LXC"],
        ["process VM", "virtual instruction set for one program", "JVM, .NET CLR"],
        ["emulation", "another CPU in software (slow)", "QEMU, SIMH"],
    ], [1.75, 2.55, 1.7], size=13, align="l", hl={(4, None)})),
], notes="Silberschatz 16.4-16.5. The JVM virtualises an instruction set, not a whole machine.")


def containers(d, s):
    for k, (title, x) in enumerate([("virtual machines", 0), ("containers", 3.15)]):
        d.text(s, title, x, 0, 2.85, 0.3, size=13, bold=True, align="c")
        for i in range(3):
            xx = x + i * 0.97
            d.box(s, xx, 0.4, 0.9, 0.4, f"app {i + 1}", fill="paleblue", size=12)
            d.box(s, xx, 0.8, 0.9, 0.35, "libs", fill="white", size=12)
            if k == 0:
                d.box(s, xx, 1.15, 0.9, 0.5, "guest\nOS", fill="pale", size=12)
        if k == 0:
            stack(d, s, x, 1.75, 2.84, [("hypervisor", "accent"), ("hardware", "light")], h=0.4, size=12)
        else:
            stack(d, s, x, 1.25, 2.84, [("engine (Docker)", "white"), ("one host kernel", "pale"),
                                        ("hardware", "light")], h=0.4, size=12)
    d.text(s, "own kernel each: GBs, minutes", 0, 2.6, 2.85, 0.3, size=12, align="c")
    d.text(s, "shared kernel: MBs, seconds", 3.15, 2.6, 2.85, 0.3, size=12, align="c")


p, cr = credit_and_path(d, "BalticServers data center.jpg")
P("Containers, VM benefits, and where VMs live", [
    dict(head="Containers vs virtual machines", draw=containers, vh=2.9, items=[
        "A !!container!! is an **isolated group of processes**, not a machine",
        "Linux builds it from **namespaces** (what it sees) and **cgroups** (how much it uses)",
        "Weaker isolation: a kernel bug can affect all containers",
    ]),
    dict(head="The data centre", path=p, vh=2.3, credit=short(cr), items=[
        "!!+!! **Isolation**; several OS on one computer; safe OS testing",
        "!!+!! **Consolidation**, snapshots, **live migration**, cloud (AWS EC2, Azure)",
        "**-** **Overhead**; much memory and disk; best with VT-x / AMD-V",
    ]),
], notes="This course box itself is an Incus container. IaaS = infrastructure as a service: you rent VMs; most "
         "containers in the cloud run inside VMs.")

# ---------------- case study ----------------
p1, cr1 = credit_and_path(d, "Version 5 Unix SIMH PDP11 Emulation.png")
p2, cr2 = credit_and_path(d, "Ken Thompson and Dennis Ritchie--1973.jpg")
P("Case study, UNIX: history, philosophy and POSIX", [
    dict(head="History", path=p1, vh=2.4, caption="Version 5 UNIX (1974) in a PDP-11 emulator", credit=short(cr1), items=[
        "1969: **Ken Thompson and Dennis Ritchie**, Bell Labs, PDP-7",
        "1973: rewritten in **C**: the first portable OS",
        "Branches: **BSD** (Berkeley), **System V** (AT&T)",
    ]),
    dict(head="Philosophy", path=p2, vh=2.4, caption="Thompson (left) and Ritchie, 1973", credit=short(cr2), items=[
        "Programs that **do one thing well**",
        "Output of one = input of the next (**pipes**)",
        "**Text** as the common format",
    ]),
    dict(head="POSIX", items=[
        "!!POSIX!! = Portable Operating System Interface (IEEE 1003)",
        "Defines C calls (`fork, open, pthread_create`), the shell and tools",
        "Write once, recompile on Linux, macOS, BSD",
        "macOS is certified UNIX; Linux is **mostly** compliant; Linux is UNIX-**like** (a rewrite, not the code)",
        "In plain words: an agreed **plug shape** for programs",
    ]),
], notes="Writing the OS in C was the big idea: UNIX moved to new hardware with little work. Thompson and Ritchie "
         "received the Turing Award in 1983. Windows: WSL runs Linux programs.")


def unix(d, s):
    stack(d, s, 0, 0, 6.0, [("users", "white"), ("shells, commands, compilers, libraries", "paleblue"),
                            ("system-call interface to the kernel", "white")], h=0.4, size=12)
    d.box(s, 0, 1.2, 6.0, 0.95, "kernel: signals, terminals | file system, swapping, block I/O |\n"
          "CPU scheduling, paging, virtual memory", fill="pale", line="accent", size=12)
    stack(d, s, 0, 2.15, 6.0, [("kernel interface to the hardware", "white"),
                               ("terminals, disks, memory controllers", "light")], h=0.38, size=12)


def proc_model(d, s):
    tree = [("systemd (PID 1)", 2.1, 0, "accent"), ("sshd", 0.2, 0.85, "light"), ("login", 2.1, 0.85, "light"),
            ("cron", 4.0, 0.85, "light"), ("bash", 2.1, 1.7, "paleblue"), ("ls", 1.15, 2.55, "pale"),
            ("gcc", 3.05, 2.55, "pale")]
    for t, x, y, f in tree:
        d.box(s, x, y, 1.8, 0.45, t, fill=f, size=12, font=MONO)
    for (x1, y1), (x2, y2) in [((3.0, 0.45), (1.1, 0.85)), ((3.0, 0.45), (3.0, 0.85)), ((3.0, 0.45), (4.9, 0.85)),
                               ((3.0, 1.3), (3.0, 1.7)), ((3.0, 2.15), (2.05, 2.55)), ((3.0, 2.15), (3.95, 2.55))]:
        d.line(s, x1, y1, x2, y2, width=1.5)


P("UNIX structure and process model", [
    dict(head="Traditional UNIX structure", draw=unix, vh=2.9, items=[
        "**Two parts**: kernel and system programs; the kernel is **monolithic**",
        "Multi-user, multitasking, portable",
    ]),
    dict(head="Every process has a parent", draw=proc_model, vh=2.9, items=[
        "`fork()` copies the parent; `exec()` loads a new program into the copy",
        "`wait()`: parent waits; `exit()`: child ends and returns a status",
        "See it: `pstree`, `ps -ef`.  Windows does both in one call: `CreateProcess()`",
    ]),
], notes="Silberschatz Fig 2.12. Separate fork and exec let the shell set up redirection between the two calls.")


def file_model(d, s):
    d.box(s, 2.6, 0, 0.8, 0.4, "/", fill="accent", size=14, bold=True, font=MONO)
    for i, k in enumerate(["bin", "etc", "home", "dev", "proc", "tmp"]):
        x = i * 1.02
        d.line(s, 3.0, 0.4, x + 0.45, 0.75, color="grey", width=1)
        d.box(s, x, 0.75, 0.9, 0.4, k, fill="paleblue" if k in ("dev", "proc") else "white", size=12, font=MONO)
    d.text(s, "`/dev/sda` = a disk;  `/proc/1` = a process", 0, 1.25, 6.0, 0.35, size=12, align="c")
    for i, (n, name) in enumerate([(0, "stdin (keyboard)"), (1, "stdout (screen)"), (2, "stderr (screen)")]):
        x = i * 2.02
        d.box(s, x, 1.8, 0.4, 0.5, str(n), fill="pale", size=14, bold=True, font=MONO)
        d.box(s, x + 0.4, 1.8, 1.5, 0.5, name, fill="white", size=12)


P("UNIX file model; fork() in C", [
    dict(head="Everything is a file", draw=file_model, vh=2.4, items=[
        "**One tree** from `/`; devices and kernel data look like files",
        "Same calls for files and devices: `open, read, write, close`",
        "Each process starts with three !!file descriptors!!: 0, 1, 2",
        "`ls > out.txt` points fd 1 at a file; `ls | wc -l` joins fd 1 to fd 0 with a **pipe**",
    ]),
    dict(head="Assignment 1, Q3", draw=codebox(r"""#include <stdio.h>
#include <unistd.h>
#include <sys/wait.h>
int main(void) {
  pid_t pid = fork();  /* new child */
  if (pid == 0) {
    printf("child %d\n", getpid());
  } else {
    wait(NULL);        /* wait for child */
!!    printf("parent %d\n", getpid());
  }
  return 0;
}"""), vh=3.4, items=[
        "`fork()` returns **0** in the child, the **child's PID** in the parent",
        "`wait()` blocks the parent, so the child's line prints first",
    ]),
], notes="This is why one write() call can print to the screen, a file or a pipe. Compile: gcc fork.c -o fork.")


def nt_layers(d, s):
    d.text(s, "user mode", 0, 0, 2, 0.3, size=12, bold=True, color=BLUE)
    for i, t in enumerate(["user apps (Word, games)", "services (print spooler)", "environment subsystems (Win32)",
                           "system processes (smss, csrss)"]):
        d.box(s, (i % 2) * 3.05, 0.35 + (i // 2) * 0.6, 2.95, 0.55, t, fill="paleblue", size=12)
    d.box(s, 0, 1.6, 6.0, 0.45, "kernel32.dll -> ntdll.dll (system-call stubs)", fill="white", size=12)
    d.line(s, 0, 2.25, 6.0, 2.25, color="accent", width=1.5, dash=True)
    d.text(s, "kernel mode", 0, 2.28, 2, 0.3, size=12, bold=True, color=ACCENT)
    d.box(s, 0, 2.65, 6.0, 0.7, "Executive: I/O manager, memory manager, process manager, security monitor, "
          "object manager", fill="pale", size=12)
    d.box(s, 0, 3.4, 3.2, 0.45, "kernel: scheduling, interrupts", fill="pale", size=12)
    d.box(s, 3.3, 3.4, 2.7, 0.45, "device drivers", fill="pale", size=12)
    d.box(s, 0, 3.9, 6.0, 0.45, "HAL: hardware abstraction layer", fill="accent", size=13, bold=True)
    d.box(s, 0, 4.4, 6.0, 0.4, "hardware", fill="light", size=12)


p, cr = credit_and_path(d, "Windows 2000 architecture.svg")
P("Case study, Windows NT: history and layers", [
    dict(head="Windows NT (1993)", path=p, vh=2.9, credit=short(cr), items=[
        "By **Dave Cutler**; XP, 7, 10, 11 are all NT",
        "Goals: portability, security, reliability, compatibility",
        "!!HAL!! hides hardware differences, so NT ports to new CPUs",
        "Microkernel-style design, but the **Executive** runs in kernel mode: a !!hybrid!!",
    ]),
    dict(head="The layers", draw=nt_layers, vh=4.9,
         caption="Win32 call: app -> kernel32 -> ntdll -> syscall -> Executive"),
], notes="ntoskrnl.exe holds the Executive and kernel; hal.dll the HAL. The Win32 API is documented; the native Nt "
         "calls are not. Windows 1.0 (1985) was a GUI on MS-DOS; the DOS line (95/98/ME) ended in 2000.")

P("UNIX/Linux vs Windows", [
    dict(head="Compare (Assignment 1, Q4)", vh=5.3, draw=tbl([
        ["Feature", "UNIX / Linux", "Windows"],
        ["kernel", "monolithic + modules", "hybrid (NT)"],
        ["source", "open (Linux, BSD) or closed", "closed, commercial"],
        ["interface", "CLI first; many GUIs", "GUI first; PowerShell"],
        ["file system", "ext4, XFS; one tree from /", "NTFS; drive letters C:\\"],
        ["file names", "case-sensitive", "case-insensitive"],
        ["new process", "fork() + exec()", "CreateProcess()"],
        ["users", "multi-user from the start", "multi-user since NT"],
        ["main use", "servers, Android, supercomputers", "desktops, offices, games"],
    ], [1.4, 2.4, 2.2], size=13)),
    dict(head="Same task, two systems (Q1, Q5)", vh=5.3, draw=tbl([
        ["Task", "Linux", "Windows"],
        ["OS, kernel version", "`uname -a`", "`ver`, `systeminfo`"],
        ["architecture", "`uname -m`", "`echo %PROCESSOR_ARCHITECTURE%`"],
        ["list files", "`ls -l`", "`dir`, `Get-ChildItem`"],
        ["copy a file", "`cp a b`", "`copy a b`"],
        ["list processes", "`ps aux`, `top`", "`tasklist`, `Get-Process`"],
        ["end a process", "`kill PID`", "`taskkill /PID n`"],
    ], [1.6, 1.6, 2.8], size=13, align="l")),
], notes="10-mark question: compare UNIX and Windows. Try the commands in the lab; Task Manager shows the same "
         "information as top.")

# ---------------- from the lab ----------------


def journey(d, s):
    steps = [("you type `ls` + Enter", "keyboard interrupt; tty driver"),
             ("bash: `read(0, ...)`", "gets the line"),
             ("bash: `fork()`", "child copy of bash"),
             ("child: `execve(\"/bin/ls\")`", "becomes ls"),
             ("ls: `openat(\".\")`, `getdents64()`", "reads the directory"),
             ("ls: `write(1, \"a.txt ...\")`", "driver draws the text"),
             ("ls: `exit_group(0)`; bash: `wait4()`", "prompt again")]
    for i, (a, b) in enumerate(steps):
        y = i * 0.62
        d.box(s, 0, y, 0.4, 0.4, str(i + 1), fill="accent", shape="oval", size=12, bold=True)
        d.box(s, 0.5, y - 0.03, 3.4, 0.46, a, fill="pale" if i >= 3 else "paleblue", size=12, align="l")
        d.text(s, b, 4.0, y - 0.03, 2.0, 0.46, size=12, anchor="m")


P("From the lab: the shell and the journey of a command", [
    dict(head="The shell: your door to the kernel", draw=codebox(r"""$ echo $SHELL
/bin/bash
$ type cd ls
cd is a shell builtin
ls is /usr/bin/ls"""), vh=1.6, items=[
        "Reads a line, **parses** it, runs the program, **waits**",
        "Shells: `sh` Bourne, `bash` Bourne Again, `csh` C, `ksh` Korn, `zsh` Z",
        "**Built-ins** (`cd`, `echo`) run inside the shell; others are programs",
        "`cd` must be built in: a child cannot change its parent's directory",
        "Lab sheet 1: `pwd ls cd mkdir cp mv rm cat grep ps kill chmod`",
    ]),
    dict(head="Journey of a command: ls", draw=journey, vh=4.4, items=[
        "Every step that touches keyboard, disk or screen is a **system call**",
    ]),
], notes="Teacher's unit outline: 'journey of a command execution'. PCC-IT593 assignments 1 and 2.")

P("From the lab: watch the system calls; a tiny script", [
    dict(head="strace ls (Ubuntu 24.04)", draw=codebox(r"""$ strace -c ls
% time calls syscall
  23.4    7  openat
  19.4    5  read
!!  12.9    2  getdents64
   4.8    1  write
   0.0    1  execve
 100.0   73  total
$ strace -e trace=write ls
write(1, "a.txt\nb.txt\n", 12)"""), vh=2.9, items=[
        "`ls` of 2 files: **73** calls; most load libraries",
        "Real work: `getdents64` + **one** `write`",
    ]),
    dict(head="Commands -> system calls", vh=4.0, draw=tbl([
        ["Command", "Main system calls"],
        ["`cat f`", "`openat read write`"],
        ["`mkdir d`", "`mkdir`"],
        ["`rm f`", "`unlinkat`"],
        ["`chmod +x s`", "`fchmodat`"],
        ["`kill 1234`", "`kill`"],
        ["`ps aux`", "`read` on `/proc`"],
        ["`./s.sh`", "`clone execve wait4`"],
    ], [1.5, 2.35], size=12, align="l"), items=["`ps` has no special call: it reads **/proc**"]),
    dict(head="sysinfo.sh (lab sheet 2)", draw=codebox(r"""#!/bin/bash
echo "User: $(whoami)"
echo "Kernel: $(uname -r)"
n=$(ls | wc -l)
if [ $n -gt 10 ]
then
  echo "Many files"
else
  echo "Few files"
fi"""), vh=2.9, items=[
        "`#!/bin/bash`: the **shebang**",
        "`chmod +x sysinfo.sh; ./sysinfo.sh`",
        "Each command = **fork + exec**",
    ]),
], size=14, notes="strace output captured on Ubuntu 24.04 in a folder with a.txt and b.txt; trimmed. Install with "
                  "sudo apt install strace. On modern glibc fork() is built on clone().")

d.quiz("Test yourself", [
    (1, "Run `strace -c cat /etc/hostname`. Which system call does the real work of printing?"),
    (2, "Why can one program run unchanged on Linux in a VM, but not in a container on a Windows kernel?"),
    (3, "Trace a Win32 ReadFile() from the app to the disk through the NT layers."),
], notes="1) write (after openat and read). 2) a VM brings its own kernel; a container shares the host kernel, so a "
         "Linux program needs a Linux kernel underneath. 3) app -> kernel32.dll -> ntdll.dll (NtReadFile) -> "
         "syscall -> I/O manager -> file-system driver -> disk driver -> HAL -> disk.")

d.summary([
    "The OS is an **extended machine** and a **resource manager**; kernel + shell",
    "Interrupts (devices) and traps (programs) are the only ways into the kernel; booting loads the kernel",
    "Generations: no OS -> batch -> !!multiprogramming!!, time-sharing -> PC, network, mobile, cloud",
    "Types: batch, multiprogramming, time-sharing, multiprocessor, real-time, distributed, network, embedded, mobile",
    "Programs get services through **system calls** (trap: user -> kernel mode), usually via an API",
    "Structures: simple, monolithic (fast), layered (clean), microkernel (reliable), modular, hybrid",
    "A **hypervisor** runs many OS on one machine; a **container** shares one kernel",
    "UNIX: monolithic, C, fork/exec, files; Windows NT: hybrid, Executive, HAL",
], notes="Next unit: processes, threads and CPU scheduling. Practice: assignments/unit1.pdf.")

d.references(extra=["Lab: PCC-IT593 assignment sheets 1 (Linux commands) and 2 (shell programming)"])
d.save()
