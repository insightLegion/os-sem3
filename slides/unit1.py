"""Unit 1: Introduction to operating systems. Build: ~/.venvs/os-sem3/bin/python slides/unit1.py"""
from oslides import Deck, credit_and_path, W, MONO, GREY, BLUE, ACCENT

d = Deck(1, "Introduction to Operating Systems")


def stack(d, s, x, y, w, layers, h=0.7, size=20, gap=0.0):
    """Boxes stacked top to bottom: layers = [(text, fill), ...]."""
    for i, (t, f) in enumerate(layers):
        d.box(s, x, y + i * (h + gap), w, h, t, fill=f, size=size)


# ---------------- opening ----------------
d.cover(["Generations and types of OS", "OS services and system calls",
         "OS structure: layered, monolithic, microkernel", "Virtual machines; UNIX and Windows"],
        notes="Unit 1 sets the vocabulary for the whole course. Four lectures.")

d.bullets("Agenda", [
    "What an operating system is; kernel and shell",
    "**Generations** of operating systems",
    "**Types** of OS: batch, multiprogramming, time-sharing, multiprocessor, real-time, distributed, network, mobile",
    "**OS services** and **system calls**",
    "**Structure**: simple, layered, monolithic, microkernel, hybrid",
    "**Virtual machines**",
    "Case study: **UNIX** and **Windows**",
], numbered=True, size=26, notes="Lecture 1: intro + generations. L2: types, services, system calls. "
                                  "L3: structure. L4: virtual machines and the case study.")

d.bullets("Learning outcomes", [
    "**Define** an operating system and state its goals and functions",
    "**Trace** the generations of OS and the idea each one added",
    "**Compare** the types of OS with examples",
    "**Explain** how a system call moves a program from user mode to kernel mode",
    "**Draw and compare** layered, monolithic and microkernel structures",
    "**Explain** a virtual machine and the role of the hypervisor",
    "**Compare** UNIX and Windows",
], size=26, notes="Maps to CO1: explain the structure of different operating systems and their functions.")

# ---------------- what is an OS ----------------
d.statement("what does an operating system do?",
            "Your program never touches the disk, the screen or the CPU timer directly. Who does?",
            notes="Ask the class: what happens between double-clicking an icon and the window opening?")

d.bullets("What is an operating system?", [
    "An **operating system (OS)** is a program that acts as an !!interface between the user and the hardware!!",
    "It **manages resources**: CPU, memory, files, I/O devices",
    ("Goals", ["**Convenience**: make the computer easy to use",
               "**Efficiency**: use the hardware well",
               "Execute user programs and make solving problems easier"]),
    "Two views: **user view** (ease of use) and **system view** (resource allocator, control program)",
], notes="Exam definition: an OS is system software that manages hardware and provides an interface "
         "between user programs and hardware.")


def components(d, s):
    for i, u in enumerate(["user 1", "user 2", "user 3", "user n"]):
        d.box(s, 2.0 + i * 2.5, 1.7, 1.7, 0.6, u, fill="none", size=18)
        d.arrow(s, 2.85 + i * 2.5, 2.3, 2.85 + i * 2.5, 2.7, width=1.5)
    d.box(s, 1.5, 2.7, 10.3, 1.0, "", fill="paleblue", line="blue")
    for i, a in enumerate(["compiler", "text editor", "browser", "database"]):
        d.box(s, 1.8 + i * 2.55, 2.85, 2.2, 0.7, a, fill="white", size=18)
    d.text(s, "application programs", 1.5, 3.72, 10.3, 0.35, size=16, color=BLUE)
    d.box(s, 1.5, 4.15, 10.3, 0.9, "operating system", fill="pale", line="accent", size=24, bold=True)
    d.box(s, 1.5, 5.3, 10.3, 0.9, "hardware: CPU, memory, I/O devices", fill="light", size=22)
    d.arrow(s, 6.65, 3.7, 6.65, 4.15, width=2, both=True)
    d.arrow(s, 6.65, 5.05, 6.65, 5.3, width=2, both=True)


d.diagram("Four components of a computer system", components,
          caption="the OS **controls and coordinates** hardware use among programs and users",
          notes="Silberschatz Fig 1.1. Users -> applications -> OS -> hardware. The OS is the only layer "
                "that talks to hardware directly.")

d.two_col("Two parts of an OS: kernel and shell", "Kernel", [
    "Core of the OS; **always running** in memory",
    "Talks to the hardware directly",
    "Does scheduling, IPC, synchronisation, context switching",
    "Device drivers, system files",
], "Shell", [
    "The **command interpreter**",
    "Reads a command and asks the kernel to run it",
    "CLI: `bash`, `cmd`, PowerShell",
    "GUI shell: desktop, Explorer",
], takeaway="user -> **shell** -> !!kernel!! -> hardware",
    notes="Kernel = active part of the OS running at all times. Shell = interface to the kernel.")


def functions(d, s):
    d.box(s, 5.2, 3.3, 2.9, 1.3, "functions\nof the OS", fill="accent", shape="oval", size=22, bold=True)
    left = ["process management", "memory management", "file management", "device (I/O) management", "security and protection"]
    right = ["secondary storage mgmt", "networking", "job accounting", "error detection", "user interface"]
    for i, (a, b) in enumerate(zip(left, right)):
        y = 1.75 + i * 0.95
        d.box(s, 0.8, y, 3.4, 0.7, a, fill="paleblue", size=18)
        d.box(s, 9.1, y, 3.4, 0.7, b, fill="pale", size=18)
        d.line(s, 4.2, y + 0.35, 5.2 + 0.2, 3.95, color="grey")
        d.line(s, 9.1, y + 0.35, 8.1 - 0.2, 3.95, color="grey")


d.diagram("Functions of an operating system", functions,
          notes="Teacher's slide 12. Students list these in 5-mark answers: process, memory, file, device, "
                "storage, security, networking, accounting, error detection, UI.")

d.two_col("Advantages and disadvantages of an OS", "Advantages", [
    "**Hides hardware details** (abstraction)",
    "Easy to use, often with a GUI",
    "Shares resources among many programs and users",
    "Protects programs and data from each other",
], "Disadvantages", [
    "An OS failure can stop the whole system and lose data",
    "Commercial OS licences cost money",
    "Never fully secure: new threats appear",
    "The OS itself uses CPU time and memory (**overhead**)",
], notes="Teacher's slides 28-29.")

# ---------------- generations ----------------
d.statement("how did we get here?", "Each generation of hardware brought a new idea in the OS",
            notes="Generations follow the hardware: tubes, transistors, ICs, microprocessors, mobile.")

p, cr = credit_and_path(d, "Two women operating ENIAC.gif")
d.split("Generation 1 (1945-55): vacuum tubes, no OS", [
    "Machines like **ENIAC** filled a room",
    "Programmed by **plugboards** and switches",
    "One user books the whole machine",
    "!!No operating system!!",
    "Machine language only",
], path=p, caption="ENIAC, U.S. Army photo", credit=cr,
    notes="No OS at all: the programmer was the operator. CPU idle while the programmer set up.")

p, cr = credit_and_path(d, "Punched card program deck.agr.jpg")
d.split("Generation 2 (1955-65): transistors, batch systems", [
    "Jobs on **punched cards**",
    "An operator groups similar jobs into a **batch**",
    "A **resident monitor** loads the next job automatically",
    "Languages: FORTRAN, COBOL",
    "Problem: CPU idle while I/O runs",
], path=p, caption="a program deck of punched cards", credit=cr,
    notes="First OS = the resident monitor. Control cards (JCL) told it what to run.")

p, cr = credit_and_path(d, "IBM System 360 model 30 profile.agr.jpg")
d.split("Generation 3 (1965-80): ICs, multiprogramming", [
    "**Integrated circuits**; IBM System/360 family",
    "**Multiprogramming**: several jobs in memory",
    "**Spooling**: disk as a buffer for card reader and printer",
    "**Time-sharing**: CTSS, MULTICS, then **UNIX** (1969)",
], path=p, caption="IBM System/360 Model 30", credit=cr,
    notes="Key idea: keep the CPU busy by switching to another job when one waits for I/O.")

p, cr = credit_and_path(d, "IBM PC 5150.jpg")
d.split("Generation 4 (1980-now): personal computers", [
    "**Microprocessors** (VLSI); one computer per person",
    "MS-DOS, then **GUI**: Mac OS, Windows",
    "**Network** and **distributed** OS",
    "Linux (1991); Windows NT (1993)",
    "Today: **mobile** (Android, iOS) and **cloud** VMs",
], path=p, caption="IBM PC (1981)", credit=cr,
    notes="Some books call mobile/cloud a fifth generation. Accept either in answers.")

d.table("Generations at a glance", [
    ["Generation", "Hardware", "OS idea", "Example"],
    ["1  (1945-55)", "vacuum tubes", "no OS; plugboards", "ENIAC"],
    ["2  (1955-65)", "transistors", "batch, resident monitor", "IBM 7094, FMS"],
    ["3  (1965-80)", "integrated circuits", "multiprogramming, spooling, time-sharing", "OS/360, MULTICS, UNIX"],
    ["4  (1980-now)", "microprocessors", "GUI, PC, network, distributed", "MS-DOS, Windows, Linux"],
    ["mobile / cloud", "SoC, data centres", "touch UI, VMs, containers", "Android, iOS"],
], col_w=[2.3, 2.6, 4.6, 2.9], size=19, hl={(3, 2)},
    note="the jump that matters for exams: !!multiprogramming!! in generation 3",
    notes="Assignment 1, Q2: prepare this table.")

# ---------------- types ----------------
d.statement("one OS does not fit every job", "Batch, interactive, real-time, many CPUs, many machines, a phone",
            notes="Now the types of OS. For each: idea, example, advantage, disadvantage.")


def batch(d, s):
    for i in range(3):
        y = 1.9 + i * 1.3
        d.box(s, 0.9, y, 1.6, 0.7, f"job {i + 1}" if i < 2 else "job n", fill="paleblue", size=18)
        d.arrow(s, 2.5, y + 0.35, 4.0, 3.55, width=1.5)
        d.box(s, 7.1, y, 1.8, 0.7, "batch", fill="pale", size=18)
        d.arrow(s, 6.6, 3.55, 7.1, y + 0.35, width=1.5)
        d.arrow(s, 8.9, y + 0.35, 10.2, 3.55, width=1.5)
    d.box(s, 4.0, 2.6, 2.6, 1.9, "operator +\nbatch monitor", fill="light", shape="oval", size=18)
    d.box(s, 10.2, 2.9, 2.2, 1.3, "CPU", fill="accent", size=26, bold=True)


d.diagram("Batch operating system", batch,
          caption="jobs with similar needs run together, **one at a time**, with no user interaction",
          notes="Pros: little idle time between jobs. Cons: no interaction, long turnaround, CPU idle on I/O, "
                "a stuck job holds up the batch. Example: payroll, bank statements.")


def multiprog(d, s):
    d.box(s, 0.9, 1.8, 2.6, 4.0, "", fill="none")
    for i, (t, f) in enumerate([("OS", "light"), ("job 1", "paleblue"), ("job 2", "pale"), ("job 3", "paleblue"), ("job 4", "pale")]):
        d.box(s, 0.9, 1.8 + i * 0.8, 2.6, 0.8, t, fill=f, size=18)
    d.text(s, "main memory", 0.9, 5.85, 2.6, 0.35, size=16, align="c", color=GREY)
    x0, u = 4.6, 0.42
    d.text(s, "time ->", 11.0, 4.8, 1.5, 0.4, size=16)
    rows = [("job 1", [("CPU", 0, 4), ("I/O", 4, 12), ("CPU", 12, 16)]),
            ("job 2", [("", 0, 4), ("CPU", 4, 9), ("I/O", 9, 18)]),
            ("job 3", [("", 0, 9), ("CPU", 9, 12), ("", 12, 16), ("CPU", 16, 18)])]
    for r, (name, segs) in enumerate(rows):
        y = 2.0 + r * 0.9
        d.text(s, name, 3.7, y + 0.1, 0.9, 0.4, size=16)
        for t, a, b in segs:
            if t:
                d.box(s, x0 + a * u, y, (b - a) * u, 0.6, t, fill="accent" if t == "CPU" else "light", size=16)
    d.text(s, "the CPU always has a job: when job 1 waits for I/O, job 2 runs", 3.7, 4.8, 7.2, 0.8, size=18)


d.diagram("Multiprogramming", multiprog,
          caption="several jobs in memory; the OS **switches the CPU** when a job waits for I/O",
          notes="Needs job scheduling (which jobs enter memory) and CPU scheduling (which job runs). "
                "Goal: maximise CPU utilisation.")

U = lambda p, n: 1 - p ** n
rows = [["processes in memory  n", "1", "2", "3", "4", "5"]]
for p_ in (0.4, 0.8):
    rows.append([f"CPU use when p = {p_}"] + [f"{100 * U(p_, n):.2f} %" for n in range(1, 6)])
d.table("Worked example: CPU utilisation", rows, col_w=[3.8] + [1.7] * 5, size=20, hl={(1, 5)},
        note=f"**U = 1 - p^n**  (p = fraction of time a process waits for I/O)\n"
             f"p = 0.4, n = 5:  U = 1 - 0.4^5 = 1 - {0.4 ** 5:.5f} = !!{100 * U(0.4, 5):.2f} %!!\n"
             "more processes in memory -> the CPU is idle less often",
        notes="Assignment 1, Q7. p = fraction of time a process waits for I/O. The CPU is idle only when "
              "all n processes wait at once: probability p^n. More processes -> higher utilisation.")

d.two_col("Multiprogramming vs multitasking", "Multiprogramming", [
    "Many jobs in memory",
    "Switch when a job **waits for I/O**",
    "Goal: **maximise CPU use**",
    "Little or no user interaction",
], "Multitasking (time-sharing)", [
    "Many jobs in memory",
    "Switch when the **time slice ends** (or I/O)",
    "Goal: **short response time**",
    "Many interactive users",
], takeaway="time-sharing examples: CTSS, MULTICS, **UNIX**; uses CPU scheduling and virtual memory",
    notes="Frequent exam question. Also: multiprocessing = more than one CPU.")


def smp(d, s):
    d.text(s, "Symmetric (SMP)", 0.8, 1.7, 5.6, 0.5, size=24, bold=True, align="c")
    for i in range(3):
        d.box(s, 1.0 + i * 1.8, 2.5, 1.5, 1.2, f"CPU {i}\n+ OS", fill="pale", size=18)
        d.line(s, 1.75 + i * 1.8, 3.7, 1.75 + i * 1.8, 4.3)
    d.line(s, 1.0, 4.3, 6.2, 4.3, width=3)
    d.box(s, 2.3, 4.7, 2.6, 0.8, "shared memory", fill="light", size=18)
    d.line(s, 3.6, 4.3, 3.6, 4.7)
    d.text(s, "every CPU runs the OS; all are peers", 0.8, 5.6, 5.6, 0.5, size=18, align="c")
    d.text(s, "Asymmetric (AMP)", 7.0, 1.7, 5.6, 0.5, size=24, bold=True, align="c")
    d.box(s, 8.9, 2.5, 1.8, 1.0, "master\nCPU + OS", fill="accent", size=18)
    for i in range(3):
        x = 7.3 + i * 1.8
        d.box(s, x, 4.5, 1.5, 0.9, "slave\nCPU", fill="paleblue", size=18)
        d.arrow(s, 9.8, 3.5, x + 0.75, 4.5, width=1.5)
    d.text(s, "master schedules work for the slaves", 7.0, 5.6, 5.6, 0.5, size=18, align="c")


d.diagram("Multiprocessor (parallel, tightly coupled) OS", smp,
          caption="advantages: **throughput** (N CPUs < N times faster), **economy of scale**, **reliability**",
          notes="Teacher slides 19-21. Tightly coupled = CPUs share bus, clock, memory. "
                "Graceful degradation: one CPU fails, the system slows down but runs.")

d.two_col("Real-time operating system (RTOS)", "Hard real-time", [
    "A missed deadline = **system failure**",
    "Bounded, predictable response",
    "Air-bag control, pacemaker, missile guidance",
    "VxWorks, QNX, FreeRTOS",
], "Soft real-time", [
    "A missed deadline = **lower quality**",
    "Real-time tasks get priority",
    "Video streaming, online games, VoIP",
    "Linux with RT priorities",
], takeaway="correctness depends on the result **and on the time** it is produced",
    notes="Scheduling for RTOS (RM and EDF) is in Unit 2.")


def distributed(d, s):
    for i, m in enumerate("ABC"):
        x = 1.3 + i * 3.8
        d.text(s, f"machine {m}", x, 1.7, 3.2, 0.4, size=18, align="c")
        d.box(s, x, 4.2, 3.2, 0.8, "kernel", fill="light", size=18)
        d.line(s, x + 1.6, 5.0, x + 1.6, 5.6, width=2)
    d.box(s, 1.3, 2.2, 10.8, 0.8, "distributed applications", fill="paleblue", size=20)
    d.box(s, 1.3, 3.15, 10.8, 0.85, "distributed OS services: one system image", fill="pale", size=20, bold=True)
    d.line(s, 1.0, 5.6, 12.3, 5.6, width=3)
    d.text(s, "network (LAN / WAN)", 9.6, 5.65, 2.8, 0.4, size=16)


d.diagram("Distributed operating system", distributed,
          caption="many machines, each with **own CPU and memory**, look like **one computer** to the user",
          notes="Loosely coupled. Advantages: resource sharing, computation speed-up (load sharing), "
                "reliability, communication. Models: client-server, peer-to-peer.")

d.table("Network OS vs distributed OS", [
    ["", "Network OS", "Distributed OS"],
    ["user sees", "many separate computers", "one single computer"],
    ["OS on each node", "own OS, may differ", "same OS, works together"],
    ["remote access", "explicit: log in, copy files", "transparent"],
    ["coupling", "loose", "loose, but tightly integrated software"],
    ["examples", "Windows Server, Novell NetWare", "Amoeba, Plan 9, LOCUS"],
], col_w=[2.6, 4.7, 4.7], size=20,
    notes="NOS runs on a server and manages users, groups, security, files and printers for clients.")

d.table("Types of OS: summary", [
    ["Type", "Key idea", "Example"],
    ["Batch", "group similar jobs, no interaction", "IBM FMS, early mainframes"],
    ["Multiprogramming", "many jobs in memory, CPU never idle", "OS/360"],
    ["Time-sharing", "time slices, interactive users", "UNIX, MULTICS"],
    ["Multiprocessor", "many CPUs, shared memory", "Linux SMP, Windows"],
    ["Real-time", "results within deadlines", "VxWorks, QNX"],
    ["Distributed", "many machines, one system", "Amoeba, Plan 9"],
    ["Network", "server manages shared resources", "Windows Server"],
    ["Mobile", "touch, battery, sandboxed apps", "Android, iOS"],
], col_w=[3.0, 5.6, 3.6], size=18, notes="Revision table.")

# ---------------- services ----------------
def services(d, s):
    d.box(s, 0.8, 1.7, 11.7, 0.6, "user and other system programs", fill="light", size=18)
    d.box(s, 0.8, 2.45, 11.7, 0.6, "GUI  |  batch  |  command line   (user interfaces)", fill="white", size=18)
    d.box(s, 0.8, 3.2, 11.7, 0.6, "system calls", fill="pale", line="accent", size=20, bold=True)
    names = ["program\nexecution", "I/O\noperations", "file\nsystems", "communi-\ncation", "error\ndetection",
             "resource\nallocation", "accounting", "protection,\nsecurity"]
    for i, n in enumerate(names):
        d.box(s, 0.8 + i * 1.475, 3.95, 1.4, 1.1, n, fill="paleblue" if i < 5 else "pale", size=15)
    d.box(s, 0.8, 5.2, 11.7, 0.6, "operating system  ->  hardware", fill="light", size=18)
    d.text(s, "for the user", 0.8, 5.85, 7.3, 0.35, size=16, align="c")
    d.text(s, "for the system", 8.2, 5.85, 4.3, 0.35, size=16, align="c")


d.diagram("A view of OS services", services,
          notes="Silberschatz Fig 2.1. Blue: services that help the user. Pink: services that keep the system "
                "efficient and safe.")

# ---------------- system calls ----------------
d.statement("how does a program ask the kernel for help?",
            "A user program cannot touch the disk. It must make a !!system call!!",
            notes="System calls = the programming interface to OS services.")

d.bullets("System call", [
    "A **system call** is the interface between a running program and the OS",
    "A program uses it to request a service it **may not do itself** (I/O, create a process)",
    "Usually reached through an **API**: POSIX, Win32, Java API",
    "API function -> system call: `printf()` -> `write()`",
    "Each call has a **number**; the kernel keeps a **system-call table**",
], notes="Teacher slide 30. Programs use the API because it is portable and easier than raw system calls.")


def dual_mode(d, s):
    d.box(s, 0.8, 1.8, 11.7, 1.6, "", fill="paleblue", line="blue")
    d.text(s, "user mode   (mode bit = 1)", 1.0, 1.85, 5, 0.4, size=18, bold=True)
    d.box(s, 1.3, 2.4, 2.6, 0.75, "user process\nexecuting", fill="white", size=16)
    d.box(s, 4.6, 2.4, 2.6, 0.75, "calls system call", fill="white", size=16)
    d.box(s, 9.5, 2.4, 2.6, 0.75, "return from\nsystem call", fill="white", size=16)
    d.arrow(s, 3.9, 2.78, 4.6, 2.78, width=2)
    d.box(s, 0.8, 4.2, 11.7, 1.6, "", fill="pale", line="accent")
    d.text(s, "kernel mode   (mode bit = 0)", 1.0, 5.35, 5, 0.4, size=18, bold=True)
    d.box(s, 6.6, 4.5, 2.6, 0.75, "execute\nsystem call", fill="white", size=16)
    d.arrow(s, 5.9, 3.15, 6.9, 4.5, color="accent", width=2.5)
    d.arrow(s, 8.9, 4.5, 10.3, 3.15, color="accent", width=2.5)
    d.text(s, "trap: mode bit = 0", 2.5, 3.55, 3.0, 0.4, size=16, color=ACCENT, bold=True, align="r")
    d.text(s, "return: mode bit = 1", 10.1, 3.55, 3.0, 0.4, size=16, color=ACCENT, bold=True)


d.diagram("Dual-mode operation", dual_mode,
          caption="**privileged instructions** run only in kernel mode; a **trap** switches modes",
          notes="Mode bit in hardware: 0 = kernel, 1 = user. A program that tries a privileged instruction in "
                "user mode causes a trap to the OS. Protects the OS from user programs.")


def syscall_flow(d, s):
    d.box(s, 0.8, 1.8, 3.0, 0.8, "user application", fill="paleblue", size=18)
    d.box(s, 0.8, 2.85, 3.0, 0.8, "open()  (C library)", fill="white", size=18)
    d.arrow(s, 2.3, 2.6, 2.3, 2.85, width=2)
    d.line(s, 0.5, 4.0, 12.8, 4.0, color="accent", width=2, dash=True)
    d.text(s, "user mode", 8.2, 3.5, 2.2, 0.4, size=16)
    d.text(s, "kernel mode", 8.2, 4.05, 2.2, 0.4, size=16, bold=True)
    d.box(s, 0.8, 4.7, 3.6, 0.8, "system-call interface", fill="pale", size=18)
    d.arrow(s, 2.3, 3.65, 2.3, 4.7, color="accent", width=2.5)
    d.box(s, 2.5, 3.8, 1.9, 0.4, "trap, n = 2", fill="white", line="none", size=16, color=ACCENT, bold=True)
    d.text(s, "system-call table", 5.2, 4.05, 2.6, 0.4, size=16, align="c")
    for i, v in enumerate(["0", "1", "2", "...", "n"]):
        d.box(s, 5.3, 4.5 + i * 0.32, 2.4, 0.32, v, fill="pale" if v == "2" else "white", size=13, font=MONO)
    d.arrow(s, 4.4, 5.1, 5.3, 5.3, width=2)
    d.box(s, 9.0, 4.9, 3.4, 0.9, "kernel code for open()", fill="light", size=18)
    d.arrow(s, 7.7, 5.3, 9.0, 5.35, width=2)
    d.line(s, 11.6, 4.9, 11.6, 2.2, width=2, dash=True)
    d.arrow(s, 11.6, 2.2, 3.8, 2.2, width=2, dash=True)
    d.text(s, "return to user mode with the result (a file descriptor)", 4.2, 1.7, 7.2, 0.4, size=16, align="c")


d.diagram("System call flow: open()", syscall_flow,
          caption="the trap carries the **call number**; the kernel looks it up in the table",
          notes="1) app calls open() in the C library. 2) the library puts the number in a register and traps. "
                "3) kernel indexes the system-call table. 4) runs the handler. 5) returns to user mode.")

d.bullets("Passing parameters to a system call", [
    "**In registers**: fastest; limited number of values",
    "**In a block (table) in memory**; the address goes in a register (Linux, Solaris)",
    "**On the stack**: the program pushes, the OS pops",
    "Block and stack methods have **no limit** on the number of parameters",
], notes="x86-64 Linux: syscall number in rax; arguments in rdi, rsi, rdx, r10, r8, r9.")

d.table("Types of system calls", [
    ["Type", "Purpose", "UNIX", "Windows"],
    ["Process control", "create, end, wait, load", "fork(), exit(), wait()", "CreateProcess(), ExitProcess()"],
    ["File management", "create, open, read, write", "open(), read(), write()", "CreateFile(), ReadFile()"],
    ["Device management", "request, release, control", "ioctl(), read()", "SetConsoleMode(), ReadConsole()"],
    ["Information maintenance", "time, date, attributes", "getpid(), alarm(), sleep()", "GetCurrentProcessId(), Sleep()"],
    ["Communication", "messages, shared memory", "pipe(), shmget(), mmap()", "CreatePipe(), MapViewOfFile()"],
    ["Protection", "access control", "chmod(), umask(), chown()", "SetFileSecurity()"],
], col_w=[2.7, 3.0, 3.3, 3.6], size=16, align="l",
    notes="Teacher lists five types; Silberschatz adds protection as a sixth. Learn two examples of each.")

d.code("Process control calls: fork(), getpid(), wait()", r"""#include <stdio.h>
#include <unistd.h>
#include <sys/wait.h>

int main(void) {
  pid_t pid = fork();     /* new child */
  if (pid == 0) {
    printf("child %d\n", getpid());
  } else {
    wait(NULL);           /* wait for child */
!!    printf("parent %d\n", getpid());
  }
  return 0;
}""", side=["`fork()` returns **0** in the child, the **child's PID** in the parent",
            "`wait()` blocks the parent until the child ends",
            "Each line of output comes from a **different process**"],
    notes="Assignment 1, Q3. Compile: gcc fork.c -o fork && ./fork. Child line prints first because the "
          "parent waits.")

sc, cs, n, run = 2, 1, 50, 200
over = n * (sc + cs)
d.bullets("Worked example: system-call overhead", [
    f"System call = **{sc} ms**, context switch = **{cs} ms**, **{n}** calls, useful run time = **{run} ms**",
    f"Overhead per call = {sc} + {cs} = **{sc + cs} ms**",
    f"Total overhead = {n} x {sc + cs} = !!{over} ms!!",
    f"Total time = {run} + {over} = **{run + over} ms**",
    f"Overhead share = {over} / {run + over} x 100 = !!{100 * over / (run + over):.2f} %!!",
], numbered=True, size=26, notes="Assignment 1, Q6. Lesson: each system call has a cost; batch small I/O "
                                 "into fewer calls.")

# ---------------- structure ----------------
d.statement("how is the OS itself organised?", "Simple, monolithic, layered, microkernel, modules, hybrid",
            notes="Trade-off: speed (fewer boundaries) vs reliability and ease of change (more boundaries).")


def monolithic(d, s):
    stack(d, s, 1.0, 1.8, 5.5, [("users and applications", "paleblue"),
                                ("system-call interface", "white")], h=0.65, size=18)
    d.box(s, 1.0, 3.1, 5.5, 2.0, "kernel\nfile system, CPU scheduling,\nmemory management, drivers,\nnetworking\n(all in one address space)",
          fill="pale", line="accent", size=16)
    d.box(s, 1.0, 5.1, 5.5, 0.65, "hardware", fill="light", size=18)
    d.bullet_block(s, ["All services in **one large kernel** in kernel mode",
                       "Pros: **fast**: services call each other directly",
                       "Cons: one bug can **crash** the system; hard to change",
                       "Examples: early UNIX, **Linux**, MS-DOS"], 7.0, 1.8, 5.8, 4.2, size=22)


d.diagram("Monolithic structure", monolithic,
          notes="Teacher slide 10: a monolithic kernel is one block of code that gives all OS services. "
                "Linux is monolithic but uses loadable modules.")


def layered(d, s):
    for r, (t, f) in enumerate([("layer N: user interface", "paleblue"), ("layer 3: I/O management", "white"),
                                ("layer 2: device drivers", "white"), ("layer 1: memory management", "white"),
                                ("layer 0: hardware", "light")]):
        d.box(s, 1.0, 1.75 + r * 0.8, 5.4, 0.8, t, fill=f, size=18)
    d.arrow(s, 6.65, 1.9, 6.65, 5.6, width=2.5, color="accent")
    d.text(s, "calls go\ndown only", 6.85, 3.3, 1.7, 0.9, size=18, color=ACCENT, bold=True)
    d.bullet_block(s, ["OS split into **levels**; layer 0 = hardware, layer N = UI",
                       "A layer uses **only lower layers**",
                       "Pros: easy to **build and debug** one layer at a time",
                       "Cons: hard to order layers; **slow** (each call crosses layers)",
                       "Example: THE (Dijkstra), MULTICS rings"], 8.7, 1.75, 4.3, 4.6, size=20)


d.diagram("Layered structure", layered,
          notes="Debug layer 1 first, then layer 2 on top, etc. Hard part: what goes below what "
                "(e.g. memory manager needs the disk driver, and the driver needs memory).")


def micro(d, s):
    d.text(s, "user mode", 0.8, 1.75, 2, 0.4, size=16, bold=True)
    for i, t in enumerate(["application", "file server", "device driver", "network server"]):
        d.box(s, 0.8 + i * 3.0, 2.2, 2.6, 0.9, t, fill="paleblue" if i == 0 else "white", size=18)
    d.line(s, 0.5, 3.6, 12.8, 3.6, color="accent", width=2, dash=True)
    d.text(s, "kernel mode", 10.4, 3.65, 2, 0.4, size=16, bold=True, align="r")
    d.box(s, 0.8, 4.2, 11.6, 0.9, "microkernel: IPC (message passing), basic scheduling, memory", fill="pale",
          line="accent", size=20, bold=True)
    d.box(s, 0.8, 5.3, 11.6, 0.6, "hardware", fill="light", size=18)
    d.arrow(s, 2.9, 3.1, 2.9, 4.2, width=2)
    d.arrow(s, 4.3, 4.2, 4.3, 3.1, width=2)
    d.text(s, "messages", 4.45, 3.65, 1.6, 0.4, size=16, color=GREY)


d.diagram("Microkernel structure", micro,
          caption="pros: **reliable, secure, easy to extend**.  cons: !!slower!!: message passing costs",
          notes="Move everything possible out of the kernel into user-space servers. Communication by message "
                "passing through the microkernel. Examples: Mach, QNX, MINIX 3, L4.")

p, cr = credit_and_path(d, "OS-structure2.svg")
d.image("Monolithic vs microkernel vs hybrid", p, credit=cr,
        caption="hybrid kernels (Windows NT, macOS XNU) keep some servers inside the kernel for speed",
        notes="Read the picture left to right: how much of the OS runs in kernel mode.")

d.table("Comparing OS structures", [
    ["", "Monolithic", "Layered", "Microkernel"],
    ["kernel size", "large", "large, in levels", "small"],
    ["speed", "fast", "slower", "slowest (messages)"],
    ["reliability", "one bug crashes all", "better", "best: a server crash is local"],
    ["extend / change", "hard", "medium", "easy: add a user server"],
    ["communication", "function calls", "calls to the layer below", "message passing"],
    ["examples", "Linux, early UNIX, MS-DOS", "THE, MULTICS", "Mach, QNX, MINIX 3"],
], col_w=[2.6, 3.4, 3.2, 3.6], size=18, hl={(2, 1), (3, 3), (4, 3)},
    notes="Common 10-mark question: draw and compare. Also mention modular kernels (Linux loadable modules) "
          "and hybrids (Windows).")

# ---------------- virtual machines ----------------
d.statement("can one computer act as many computers?", "A !!virtual machine!! gives each OS its own copy of the hardware",
            notes="IBM VM/370 (1972) was the first commercial VM system.")


def vm(d, s):
    d.text(s, "(a) no VM", 0.8, 1.7, 5.2, 0.4, size=20, bold=True, align="c")
    stack(d, s, 1.3, 2.3, 4.2, [("processes", "paleblue"), ("kernel", "pale"), ("hardware", "light")], h=0.95, size=20)
    d.text(s, "(b) virtual machines", 6.4, 1.7, 6.2, 0.4, size=20, bold=True, align="c")
    for i in range(3):
        x = 6.5 + i * 2.05
        d.box(s, x, 2.3, 1.9, 0.75, "processes", fill="paleblue", size=16)
        d.box(s, x, 3.05, 1.9, 0.75, f"kernel {i + 1}", fill="pale", size=16)
        d.box(s, x, 3.8, 1.9, 0.6, f"VM {i + 1}", fill="white", size=16)
    d.box(s, 6.5, 4.55, 6.0, 0.75, "virtual machine monitor (hypervisor)", fill="accent", size=18, bold=True)
    d.box(s, 6.5, 5.3, 6.0, 0.75, "hardware", fill="light", size=20)


d.diagram("Concept of a virtual machine", vm,
          caption="the **hypervisor** gives each guest OS the illusion of its **own hardware**",
          notes="Silberschatz Fig 16.1. Each VM is isolated. The guest OS thinks it runs on real hardware.")


def hyper(d, s):
    for k, (title, layers) in enumerate([
        ("Type 1: bare metal", [("guest OS 1  |  guest OS 2", "pale"), ("hypervisor", "accent"), ("hardware", "light")]),
        ("Type 2: hosted", [("guest OS 1  |  guest OS 2", "pale"), ("hypervisor (an app)", "accent"),
                            ("host OS", "paleblue"), ("hardware", "light")])]):
        x = 0.9 + k * 6.2
        d.text(s, title, x, 1.7, 5.4, 0.45, size=22, bold=True, align="c")
        stack(d, s, x + 0.3, 2.3, 4.8, layers, h=0.8, size=18)
    d.text(s, "VMware ESXi, Microsoft Hyper-V, Xen, KVM", 0.9, 5.65, 5.4, 0.4, size=18, align="c")
    d.text(s, "VirtualBox, VMware Workstation", 7.1, 5.65, 5.4, 0.4, size=18, align="c")


d.diagram("Types of hypervisor", hyper,
          caption="type 1: faster, used in data centres.  type 2: easy to install on a laptop",
          notes="KVM turns Linux itself into a type-1 hypervisor. The JVM is a process VM, a different idea: "
                "it virtualises an instruction set, not a whole machine.")

d.two_col("Virtual machines: benefits and limits", "Benefits", [
    "**Isolation**: a virus in one VM stays there",
    "Run **several OS** on one computer",
    "Safe for OS **development and testing**",
    "**Consolidation**: fewer servers in data centres",
    "Snapshots, live migration (cloud)",
], "Limits", [
    "**Overhead**: some speed lost",
    "Needs much memory and disk",
    "Sharing between VMs is harder",
    "Needs hardware support for best speed (Intel VT-x, AMD-V)",
], notes="Cloud services (AWS EC2, Azure) are built on VMs.")

# ---------------- case study ----------------
d.statement("case study: UNIX and Windows", "Two families that run most of the world's computers",
            notes="Lecture 4, second half. Compare with the structures we just saw.")

p, cr = credit_and_path(d, "Version 5 Unix SIMH PDP11 Emulation.png")
d.split("UNIX: history", [
    "1969: **Ken Thompson and Dennis Ritchie**, Bell Labs, on a PDP-7",
    "1973: rewritten in **C**: the first portable OS",
    "Branches: **BSD** (Berkeley), **System V** (AT&T)",
    "**POSIX** standard; Linux (1991), macOS are UNIX-like",
], path=p, caption="Version 5 UNIX (1974) running in a PDP-11 emulator", credit=cr,
    notes="Writing the OS in C was the big idea: UNIX moved to new hardware with little work.")


def unix(d, s):
    d.box(s, 1.0, 1.75, 6.2, 0.65, "users", fill="white", size=18)
    d.box(s, 1.0, 2.45, 6.2, 0.8, "shells and commands, compilers,\nsystem libraries", fill="paleblue", size=16)
    d.box(s, 1.0, 3.3, 6.2, 0.55, "system-call interface to the kernel", fill="white", size=16)
    d.box(s, 1.0, 3.9, 6.2, 1.2, "kernel: signals, terminal handling | file system,\nswapping, block I/O | CPU scheduling,"
          "\npage replacement, demand paging, virtual memory", fill="pale", line="accent", size=14)
    d.box(s, 1.0, 5.15, 6.2, 0.55, "kernel interface to the hardware", fill="white", size=16)
    d.box(s, 1.0, 5.75, 6.2, 0.55, "terminals, disks, memory controllers", fill="light", size=16)
    d.bullet_block(s, ["**Two parts**: kernel and system programs",
                       "Kernel is **monolithic**",
                       "\"Everything is a **file**\" (devices too)",
                       "Small tools joined by **pipes**: `ls | grep c`",
                       "Multi-user, multitasking, portable"], 7.6, 1.75, 5.4, 4.6, size=22)


d.diagram("UNIX structure", unix, notes="Silberschatz Fig 2.12: traditional UNIX system structure.")

p, cr = credit_and_path(d, "Windows 2000 architecture.svg")
d.split("Windows NT: history and architecture", [
    "1993: **Windows NT** by Dave Cutler; XP, 7, 10, 11 are all NT",
    "**User mode**: environment subsystems (Win32, POSIX), services",
    "**Kernel mode**: Executive (I/O, memory, process, security managers)",
    "Small **microkernel** + **HAL**: a !!hybrid!! kernel",
    "Goals: portability, security, reliability, compatibility",
], path=p, credit=cr, ratio=0.56, size=22,
    notes="HAL = hardware abstraction layer: hides hardware differences so NT ports to new CPUs. "
          "Microkernel-style design, but the Executive runs in kernel mode for speed. Windows 1.0 (1985) was "
          "a GUI on MS-DOS; the DOS line (95/98/ME) ended in 2000.")

d.table("UNIX/Linux vs Windows", [
    ["Feature", "UNIX / Linux", "Windows"],
    ["kernel", "monolithic (with modules)", "hybrid (NT)"],
    ["source", "open (Linux, BSD) or closed", "closed, commercial"],
    ["user interface", "CLI first; many GUIs", "GUI first; PowerShell"],
    ["file system", "ext4, XFS; one tree from /", "NTFS; drive letters C:\\"],
    ["file names", "case-sensitive", "case-insensitive"],
    ["process creation", "fork() + exec()", "CreateProcess()"],
    ["users", "multi-user from the start", "multi-user since NT"],
    ["main use", "servers, phones (Android), supercomputers", "desktops, offices, games"],
], col_w=[2.7, 4.9, 4.4], size=18, notes="Assignment 1, Q4. 10-mark question: compare UNIX and Windows.")

d.table("Same task, two systems", [
    ["Task", "Linux / UNIX", "Windows (cmd / PowerShell)"],
    ["OS and kernel version", "`uname -a, cat /etc/os-release`", "`ver, systeminfo`"],
    ["architecture", "`uname -m, arch`", "`echo %PROCESSOR_ARCHITECTURE%`"],
    ["list files", "`ls -l`", "`dir, Get-ChildItem`"],
    ["copy a file", "`cp a b`", "`copy a b, Copy-Item`"],
    ["list processes", "`ps aux, top`", "`tasklist, Get-Process, Task Manager`"],
    ["end a process", "`kill PID`", "`taskkill /PID n, Stop-Process`"],
], col_w=[3.0, 4.2, 5.4], size=18, align="l",
    notes="Assignment 1, Q1, Q4, Q5. Try these in the lab.")

# ---------------- close ----------------
d.bullets("Practice questions (short answer)", [
    "Define an operating system. State its goals. **(2)**",
    "What is the difference between a kernel and a shell? **(2)**",
    "Differentiate multiprogramming and multitasking. **(3)**",
    "What is a system call? List its types with one example each. **(5)**",
    "Explain dual-mode operation. Why is it needed? **(3)**",
    "Distinguish hard and soft real-time systems. **(3)**",
], numbered=True, size=24, notes="Marks in brackets are typical.")

d.bullets("Practice questions (long answer)", [
    "Trace the generations of OS. What did each generation add? **(8)**",
    "Draw and compare monolithic, layered and microkernel structures. **(10)**",
    "Explain how a system call is executed, with a diagram. **(6)**",
    "What is a virtual machine? Compare type 1 and type 2 hypervisors. **(6)**",
    "Compare UNIX and Windows with their architecture. **(10)**",
    "p = 0.6, n = 4. Find the CPU utilisation of a multiprogrammed system. **(3)**",
], numbered=True, size=24, notes=f"Last question: U = 1 - 0.6^4 = {100 * U(0.6, 4):.2f} %.")

d.summary([
    "The OS is an **interface** and a **resource manager**",
    "Generations: no OS -> batch -> !!multiprogramming!!, time-sharing -> PC, network, mobile",
    "Types: batch, multiprogramming, time-sharing, multiprocessor, real-time, distributed, network, mobile",
    "Programs get OS services through **system calls** (trap: user -> kernel mode)",
    "Structures: monolithic (fast), layered (clean), microkernel (reliable), hybrid",
    "A **hypervisor** runs many OS on one machine",
    "UNIX: monolithic, portable, C; Windows NT: hybrid, HAL",
], notes="Next unit: processes, threads and CPU scheduling.")

d.references()
d.save()
