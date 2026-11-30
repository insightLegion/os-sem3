"""Unit 6: I/O, file and disk management. Builds decks/unit6.pptx + .pdf. Every number on a slide is computed here."""
import math, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from oslides import *  # noqa: F401,F403
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

d = Deck(6, "I/O, File and Disk Management")


def img(name):
    for _ in range(8):  # Commons rate-limits the shared IP; retry
        try:
            return credit_and_path(d, name)
        except Exception:
            time.sleep(15)
    raise RuntimeError(name)


# ---------------- disk scheduling ----------------
def order(algo, q, head, lo=0, hi=199, up=True):
    """Service order (with the end cylinders the arm visits) for one request queue."""
    q = list(q)
    if algo == "fcfs":
        return q
    if algo == "sstf":
        out, h = [], head
        while q:
            n = min(q, key=lambda c: (abs(c - h), c)); q.remove(n); out.append(n); h = n
        return out
    below = sorted([c for c in q if c < head], reverse=True)
    above = sorted(c for c in q if c >= head)
    if algo == "scan":
        return (above + [hi] + below) if up else (below + [lo] + above)
    if algo == "look":
        return (above + below) if up else (below + above)
    if algo == "cscan":
        return (above + [hi, lo] + sorted(below)) if up else (below + [lo, hi] + sorted(above, reverse=True))
    if algo == "clook":
        return (above + sorted(below)) if up else (below + sorted(above, reverse=True))


def moves(path, head):
    out, h = [], head
    for c in path:
        out.append(abs(c - h)); h = c
    return out


Q, HEAD = [98, 183, 37, 122, 14, 124, 65, 67], 53
ALGOS = [("fcfs", True), ("sstf", True), ("scan", False), ("cscan", True), ("look", False), ("clook", True)]
PATHS = {a: order(a, Q, HEAD, up=u) for a, u in ALGOS}
TOT = {a: sum(moves(p, HEAD)) for a, p in PATHS.items()}
assert (TOT["sstf"], TOT["scan"], TOT["cscan"]) == (236, 236, 382)  # teacher's answers
assert TOT["fcfs"] == 640  # teacher's sheet prints 532: its sum omits the 122 -> 14 move of 108
Q2, H2 = [98, 137, 122, 183, 14, 133, 65, 78], 54
P2 = order("cscan", Q2, H2, up=False)
assert sum(moves(P2, H2)) == 387  # teacher's C-SCAN example


def chart(name, path, head, queue, jumps=()):
    """Head-movement chart in the textbook style; jumps = indexes of return sweeps (drawn dashed)."""
    fig, ax = plt.subplots(figsize=(10, 3.6), dpi=150)
    pts = [head] + path
    ys = list(range(len(pts)))
    for i in range(len(pts) - 1):
        dash = i + 1 in jumps
        ax.annotate("", xy=(pts[i + 1], ys[i + 1]), xytext=(pts[i], ys[i]),
                    arrowprops=dict(arrowstyle="-|>", lw=1.5 if dash else 2.2, ls="--" if dash else "-",
                                    color="#888888" if dash else "#F06E6E", mutation_scale=16))
    ax.plot(pts, ys, "o", color="black", ms=5)
    ticks = sorted(set([0, 199, head] + list(queue)))
    ax.set_xlim(-4, 203); ax.set_ylim(len(pts) - 0.5, -0.6)
    ax.xaxis.tick_top(); ax.set_xticks(ticks)
    labs, prev = [], -99
    for tk in ticks:  # stagger labels of nearby cylinders so they do not overlap
        close = tk - prev < 9 and not (labs and labs[-1].endswith("\n"))
        labs.append(f"{tk}\n" if close else str(tk)); prev = tk
    ax.set_xticklabels(labs)
    ax.tick_params(axis="x", labelsize=11)
    for lab in ax.get_xticklabels():
        if lab.get_text() == str(head):
            lab.set_fontweight("bold")
    ax.set_yticks([])
    for sp in ("left", "right", "bottom"):
        ax.spines[sp].set_visible(False)
    ax.grid(axis="x", color="#dddddd", lw=0.8)
    fig.tight_layout()
    out = ASSETS / f"unit6_{name}.png"
    fig.savefig(out); plt.close(fig)
    return out


def chart_slide(title, png, lines, notes):
    s = d.new(notes)
    d.heading(s, title)
    d.picture(s, png, 0.7, 1.5, W - 1.4, 3.15)
    d.bullet_block(s, lines, 0.7, 4.7, W - 1.4, 2.3, size=20, gap=3)
    return s


def sum_line(path, head):
    m = moves(path, head)
    return " + ".join(map(str, m)) + f" = !!{sum(m)}!!"


# ---------------- small drawing helpers ----------------
def cells(dd, s, x, y, w, h, labels, fills=None, size=16, font=SANS, vertical=True):
    for i, lab in enumerate(labels):
        f = fills[i] if fills else "white"
        if vertical:
            dd.box(s, x, y + i * h, w, h, lab, fill=f, size=size, font=font)
        else:
            dd.box(s, x + i * w, y, w, h, lab, fill=f, size=size, font=font)


def grid(dd, s, x0, y0, fills, labels=None, n=32, cols=8, cw=0.62, ch=0.5, size=12):
    """Disk blocks 0..n-1 as a grid; returns centre coordinates per block."""
    centre = {}
    for b in range(n):
        r, c = divmod(b, cols)
        x, y = x0 + c * cw, y0 + r * ch
        dd.box(s, x, y, cw, ch, (labels or {}).get(b, str(b)), fill=fills.get(b, "white"), size=size, lw=0.75)
        centre[b] = (x + cw / 2, y + ch / 2)
    return centre


# ======================= slides =======================
d.cover(["I/O hardware and DMA", "Principles of I/O software", "Disk structure and disk scheduling",
         "File concept, directories, allocation", "Free space, RAID, formatting, bad blocks"],
        notes="Unit 6 of PCC-IT503. Course outcome CO6: illustrate I/O and file management with disk scheduling.")

d.bullets("Agenda", ["I/O hardware: devices, controllers, memory-mapped I/O, DMA",
                     "I/O software: goals, interrupt handlers, drivers, device-independent and user-space layers",
                     "Secondary storage: disk structure and access time",
                     "Disk scheduling: FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK",
                     "File management: files, access methods, directories, file-system layers",
                     "Allocation and free-space management, directory implementation",
                     "Disk management: RAID, formatting, boot block, bad blocks"], numbered=True, size=24)

d.bullets("Learning outcomes", ["**Explain** device controllers, programmed I/O, interrupts and DMA",
                                "**Describe** the layers of I/O software and what each layer does",
                                "**Compute** disk access time and total head movement",
                                "**Apply** FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK to a request queue",
                                "**Compare** directory structures and file allocation methods",
                                "**Explain** free-space management, RAID, formatting and bad blocks"],
          size=26, notes="Maps to CO6 (Apply, L3).")

# ---------- Part 1: I/O hardware ----------
d.statement("how does one OS talk to so many different devices?",
            "Keyboards, disks, printers, networks: each speaks its own !!language!!.",
            notes="Open with the variety of devices; the answer is layers of hardware and software.")

kb, kb_cr = img("Wireless computer keyboard with mouse an USB receiver.jpg")
d.split("I/O devices", [("**Human-readable**", ["keyboard, mouse, display, printer"]),
                        ("**Machine-readable**", ["disk, SSD, USB drive, sensors"]),
                        ("**Communication**", ["network card, modem"]),
                        "They differ in **data rate**, unit of transfer, errors, complexity"],
        path=kb, caption="keyboard, mouse and USB receiver", credit=kb_cr, size=24,
        notes="Teacher's list: mouse, keyboard, touch pad, disk drives, display adapters, USB devices, printers, network.")

d.two_col("Block devices vs character devices", "Block devices",
          ["Data in **fixed-size blocks** (512 B to 4 KB)", "Each block has an **address**",
           "**Seek** to any block", "Hard disk, SSD, USB stick"],
          "Character devices", ["A **stream of bytes**", "**Not addressable**, no seek",
                                "Keyboard, mouse, serial port, printer", "Network: a third kind (sockets)"],
          notes="Teacher's definition: the driver sends whole blocks to a block device and single bytes to a character device.")

d.bullets("Device controllers", ["The electronic part of a device: an **adapter** card or chip",
                                 "Interface between the **device** and the **device driver**",
                                 "Has **registers** (status, command, data) and a **buffer**",
                                 "Converts the serial **bit stream** into **blocks of bytes**",
                                 "Does **error correction** (ECC)",
                                 "One controller may handle **several devices**"],
          notes="The device itself is the mechanical part; the controller is the electronic part the OS talks to.")


def bus(dd, s):
    devs = ["Monitor", "Keyboard", "USB drive", "Disk"]
    ctrls = ["Video\ncontroller", "Keyboard\ncontroller", "USB\ncontroller", "Disk\ncontroller"]
    dd.box(s, 0.8, 3.4, 1.6, 1.0, "CPU", fill="black", size=22)
    dd.box(s, 2.8, 3.4, 1.6, 1.0, "Memory", fill="light", size=20)
    for i, (dv, ct) in enumerate(zip(devs, ctrls)):
        x = 4.9 + i * 2.05
        dd.box(s, x, 3.4, 1.8, 1.0, ct, fill="pale", size=16)
        dd.box(s, x, 1.85, 1.8, 0.8, dv, size=17, shape="round")
        dd.arrow(s, x + 0.9, 3.4, x + 0.9, 2.65, width=2, both=True)
    dd.box(s, 0.8, 5.0, 12.0, 0.35, "system bus", fill="grey", size=14)
    for x in [1.6, 3.6] + [5.8 + i * 2.05 for i in range(4)]:
        dd.arrow(s, x, 4.4, x, 5.0, width=2, both=True)


d.diagram("CPU, memory and controllers share a bus", bus,
          caption="the CPU talks to **controllers**, never to the device mechanics",
          notes="Teacher's slide 5 model. Each controller has a driver in the OS.")

d.bullets("How the CPU talks to a controller", [("**Special I/O instructions** (port-mapped I/O)",
                                                  ["Separate I/O port space: `IN`, `OUT` on x86"]),
                                                 ("**Memory-mapped I/O**",
                                                  ["Device registers appear as **memory addresses**",
                                                   "Ordinary load / store instructions reach the device"]),
                                                 ("**Direct memory access (DMA)**",
                                                  ["A DMA controller moves whole blocks to memory"])],
          notes="Teacher's 'communication to I/O devices' slide lists exactly these three approaches.")


def mmio(dd, s):
    dd.text(s, "separate I/O space", 0.8, 1.65, 5.5, 0.4, size=22, bold=True, align="c")
    dd.box(s, 1.3, 2.2, 2.0, 3.6, "memory\naddresses", fill="light", size=18)
    dd.box(s, 3.9, 2.2, 1.9, 1.4, "I/O ports\n0 … FFFF", fill="pale", size=18)
    dd.text(s, "IN / OUT", 3.9, 3.7, 1.9, 0.4, size=16, align="c", font=MONO)
    dd.text(s, "memory-mapped I/O", 7.0, 1.65, 5.5, 0.4, size=22, bold=True, align="c")
    dd.box(s, 8.75, 2.2, 2.0, 2.6, "memory\naddresses", fill="light", size=18)
    dd.box(s, 8.75, 4.8, 2.0, 1.0, "device\nregisters", fill="pale", size=18)
    dd.text(s, "one address space:\nload / store", 10.9, 4.8, 2.3, 1.0, size=15)


d.diagram("Port-mapped vs memory-mapped I/O", mmio,
          caption="memory-mapped: no special instructions, but device registers take **address space**",
          notes="Memory-mapped I/O also lets the OS protect devices with the normal page-protection bits.")

d.code("Programmed I/O (polling)", """copy_from_user(buffer, p, count);
for (i = 0; i < count; i++) {
!!    while (*status_reg != READY) ;   /* busy wait */
    *data_reg = p[i];                  /* one byte */
}
return_to_user();""", side=["CPU does **all** the work", "CPU **polls** the status register",
                             "Simple, but CPU **wastes** time waiting", "Fine for very fast or very simple devices"],
       size=20, notes="Tanenbaum's printer example. The highlighted line is the busy-wait loop.")


def irq(dd, s):
    dd.box(s, 1.0, 1.8, 3.6, 0.7, "CPU", fill="black", size=20)
    dd.box(s, 8.7, 1.8, 3.6, 0.7, "I/O controller", fill="pale", size=20)
    dd.line(s, 2.8, 2.5, 2.8, 6.0, color="grey", dash=True)
    dd.line(s, 10.5, 2.5, 10.5, 6.0, color="grey", dash=True)
    steps = [(2.9, "1  driver starts I/O (writes command)", True),
             (3.6, "2  CPU runs another process", None),
             (4.3, "3  device done: controller raises an interrupt", False),
             (5.0, "4  CPU saves state, runs the interrupt handler", None),
             (5.7, "5  handler moves data, wakes the process; CPU resumes", None)]
    for y, lab, to_dev in steps:
        if to_dev is True:
            dd.arrow(s, 2.8, y, 10.5, y, width=2)
        elif to_dev is False:
            dd.arrow(s, 10.5, y, 2.8, y, width=2, color="accent")
        dd.text(s, lab, 3.1, y - 0.45, 7.2, 0.4, size=17, align="c")


d.diagram("Interrupt-driven I/O", irq, caption="the CPU **does not wait**; but it still handles **every** byte or word",
          notes="One interrupt per character on a printer is still expensive. DMA removes that cost.")

d.bullets("Direct memory access (DMA)", ["**DMA**: data moves between device and memory **without the CPU**",
                                         "A **DMA controller** does the transfer for the CPU",
                                         ("CPU sets up: memory **address**, byte **count**, direction",
                                          ["then goes on with other work"]),
                                         "One **interrupt** at the **end** of the whole block",
                                         "Used for disks, network cards, graphics"],
          notes="Teacher's definition: DMA is transferring data without the involvement of the processor itself.")


def dma(dd, s):
    dd.box(s, 0.6, 1.8, 1.8, 1.0, "CPU", fill="black", size=22)
    dd.box(s, 10.0, 1.7, 2.8, 1.9, "", fill="light")
    dd.text(s, "memory", 10.0, 1.72, 2.8, 0.4, size=16, align="c")
    dd.box(s, 10.3, 2.3, 2.2, 0.6, "buffer X", fill="pale", size=16)
    dd.box(s, 0.6, 3.75, 12.2, 0.3, "", fill="grey")
    dd.text(s, "memory bus", 5.4, 3.37, 2.4, 0.4, size=14, color=GREY, align="c")
    dd.box(s, 4.6, 4.6, 3.2, 1.0, "DMA controller", fill="paleblue", size=18)
    dd.box(s, 9.2, 4.6, 2.6, 1.0, "disk controller", fill="pale", size=17)
    dd.box(s, 9.6, 5.85, 0.8, 0.55, "", shape="can", fill="light")
    dd.box(s, 10.6, 5.85, 0.8, 0.55, "", shape="can", fill="light")
    dd.arrow(s, 1.5, 2.8, 1.5, 3.75, width=2)
    dd.text(s, "1, 2", 1.6, 3.0, 0.8, 0.4, size=18, bold=True, color=ACCENT)
    dd.arrow(s, 9.2, 5.1, 7.8, 5.1, width=2)
    dd.text(s, "3, 4", 8.1, 4.65, 0.8, 0.4, size=18, bold=True, color=ACCENT)
    dd.arrow(s, 6.2, 4.6, 11.4, 3.0, width=2, color="accent")
    dd.text(s, "5", 8.9, 3.85, 0.5, 0.4, size=18, bold=True, color=ACCENT)
    dd.arrow(s, 4.6, 5.1, 2.0, 2.8, width=2, dash=True)
    dd.text(s, "6 interrupt", 2.2, 4.6, 1.8, 0.4, size=17, bold=True, color=ACCENT)


d.diagram("DMA transfer", dma, caption="numbers match the six steps on the next slide",
          notes="Silberschatz figure 13.5. The CPU only appears at the start (steps 1, 2) and at the end (step 6).")

d.bullets("DMA: the six steps", ["Device driver is told to transfer disk data to **buffer at address X**",
                                 "Driver tells the disk controller to transfer **C bytes** to X",
                                 "Disk controller starts the **DMA transfer**",
                                 "Disk controller sends each byte to the DMA controller",
                                 "DMA controller writes bytes to X, **increments the address**, **decrements C** until C = 0",
                                 "When C = 0, DMA **interrupts** the CPU: transfer complete"],
          numbered=True, size=22, notes="Teacher's list, word for word in meaning. A favourite 5-mark answer.")

chip, chip_cr = img("Siemens SAB8237A5P.jpg")
d.split("A DMA controller chip: the 8237", ["Intel **8237**: 4 DMA **channels**, used in the IBM PC",
                                            "Per channel: **address** and **count** registers",
                                            "Handshake: device **DREQ** → controller **HRQ** → CPU **HLDA** → device **DACK**",
                                            ("Modes", ["**Cycle stealing**: one word, then give the bus back",
                                                       "**Burst**: the whole block at once"])],
        path=chip, caption="Siemens SAB 8237A (an 8237 second source)", credit=chip_cr, size=22, ratio=0.56,
        notes="The CPU and the DMA controller share the bus; while DMA holds it the CPU may wait: cycle stealing.")

d.two_col("DMA: advantages and disadvantages", "Advantages",
          ["**Frees the CPU** during the transfer", "**High transfer rates**", "Fewer CPU cycles per transfer"],
          "Disadvantages", ["Needs a DMA controller: **more cost**", "Competes with the CPU for the **bus**",
                            "**Cache coherence**: memory may change under the CPU's cache"],
          notes="Teacher: synchronization mechanisms must be provided to avoid accessing non-updated information.")

d.table("Three ways to do I/O", [["", "Programmed I/O", "Interrupt-driven", "DMA"],
                                 ["Who moves data", "CPU", "CPU", "DMA controller"],
                                 ["CPU waits?", "yes, busy-waits", "no", "no"],
                                 ["Interrupts", "none", "one per word", "one per block"],
                                 ["Best for", "simple devices", "slow devices", "disks, network"]],
        col_w=[2.6, 3.0, 3.0, 3.0], size=22, hl={(0, 3), (3, 3)},
        notes="A compact answer for 'compare programmed I/O, interrupt-driven I/O and DMA'.")

# ---------- Part 2: I/O software ----------
d.statement("how should I/O software be organised?", "In !!layers!!: each layer hides the details of the one below.")

d.bullets("Goals of I/O software", ["**Device independence**: same program reads a file on disk, USB or DVD",
                                    "**Uniform naming**: `/dev/sda1`, `/mnt/usb/notes.txt`: names, not devices",
                                    "**Error handling** as close to the hardware as possible",
                                    "**Synchronous vs asynchronous**: blocking calls over interrupt-driven hardware",
                                    "**Buffering**: hold data until the receiver is ready",
                                    "**Shared vs dedicated** devices: disk shared, printer dedicated"],
          size=24, notes="Tanenbaum section 5.2.1.")


def layers(dd, s):
    rows = [("User-level I/O software", "library calls, spooling", "white"),
            ("Device-independent OS software", "naming, protection, buffering, block size", "pale"),
            ("Device drivers", "set up device registers, check status", "pale"),
            ("Interrupt handlers", "wake the driver when I/O completes", "pale"),
            ("Hardware", "controllers and devices", "light")]
    for i, (name, job, fill) in enumerate(rows):
        y = 1.75 + i * 0.85
        dd.box(s, 2.0, y, 4.6, 0.72, name, fill=fill, size=19, bold=i == 0)
        dd.text(s, job, 7.0, y + 0.13, 6.0, 0.5, size=18, color=GREY)
    dd.arrow(s, 1.4, 1.85, 1.4, 5.8, width=3)
    dd.text(s, "I/O\nrequest", 0.3, 3.5, 1.0, 0.8, size=15, align="c")
    dd.arrow(s, 6.75, 5.8, 6.75, 1.85, width=3, color="accent")
    dd.text(s, "reply", 6.0, 6.0, 1.5, 0.4, size=15, align="c", color=ACCENT)


d.diagram("Layers of the I/O system", layers, caption="a request goes **down** the layers; the reply comes back **up**",
          notes="Tanenbaum figure 5-17. The dashed line is the user/kernel boundary.")

d.bullets("Interrupt handlers", ["Hide interrupts as deep in the OS as possible",
                                 "Driver starts I/O and **blocks** (semaphore down, wait on condition)",
                                 ("When the interrupt comes, the handler", ["Saves registers, acknowledges the controller",
                                                                           "Runs the service routine",
                                                                           "**Unblocks** the waiting driver"]),
                                 "Then the scheduler picks the next process"],
          notes="The syllabus says 'goals of interrupt handlers': keep interrupt work short and hidden from the rest of the OS.")

d.bullets("Device drivers", ["**Device-specific** code that controls one type of device",
                             "Written by the device maker; usually runs in the **kernel**",
                             ("Jobs", ["Accept abstract read / write requests from above",
                                       "Translate them into **controller commands**",
                                       "Check status and errors; return data"]),
                             "Standard interface: block drivers vs character drivers"],
          notes="Teacher: device drivers are software modules plugged into the OS to handle a particular device.")

d.two_col("Device-independent and user-space I/O", "Device-independent layer",
          ["**Uniform interface** for all drivers", "**Buffering**", "**Error reporting**",
           "Allocate and release **dedicated** devices", "Device-independent **block size**"],
          "User-space layer", ["**Library** routines: `printf`, `scanf`, `fwrite`",
                                      "They format data and make the **system call**",
                                      "**Spooling**: a daemon and a spool directory share a printer"],
          size=22, notes="Tanenbaum figure 5-13 lists the device-independent functions.")

d.bullets("Example: one read() through the layers", ["Process calls `read(fd, buf, n)`: library traps into the kernel",
                                                     "Device-independent layer: check rights, look in the **buffer cache**",
                                                     "Cache miss: call the **disk driver**; process **blocks**",
                                                     "Driver programs the controller; **DMA** fills the buffer",
                                                     "Interrupt handler wakes the driver; data copied to `buf`",
                                                     "Process is made **ready**; `read` returns n"],
          numbered=True, size=24, notes="Ties DMA, interrupts and the software layers together in one story.")

# ---------- Part 3: secondary storage ----------
d.statement("where does all the data live?", "On !!secondary storage!!: non-volatile, large, cheap, slow.",
            notes="Teacher: secondary storage is non-volatile, cheaper and slower than primary memory.")

hdd, hdd_cr = img("Laptop-hard-drive-exposed.jpg")
d.image("Inside a hard disk drive", hdd, caption="platter, spindle, and the arm with the read-write head",
        credit=hdd_cr, notes="A 2.5-inch laptop drive with the cover removed.")


def disk(dd, s):
    cx, cy = 3.2, 3.9
    for r, fill in ((2.1, "light"), (1.7, None), (1.3, None), (0.9, None)):
        dd.box(s, cx - r, cy - r * 0.9, 2 * r, 1.8 * r, "", shape="oval", fill=fill or "none", line="grey", lw=1)
    dd.box(s, cx - 1.5, cy - 1.35, 3.0, 2.7, "", shape="oval", fill="none", line="accent", lw=4)
    dd.line(s, cx, cy, cx + 2.1, cy - 0.5, color="black", width=1.5)
    dd.line(s, cx, cy, cx + 2.1, cy + 0.4, color="black", width=1.5)
    dd.box(s, cx - 0.18, cy - 0.18, 0.36, 0.36, "", shape="oval", fill="black")
    dd.text(s, "track", cx - 2.4, cy - 2.25, 1.6, 0.4, size=18, color=ACCENT, bold=True)
    dd.text(s, "sector", cx + 2.2, cy - 0.3, 1.2, 0.4, size=18, bold=True)
    dd.text(s, "top view of one surface", cx - 2.1, 6.0, 4.2, 0.4, size=15, color=GREY, align="c")
    x0 = 7.6
    dd.line(s, x0 + 1.6, 1.8, x0 + 1.6, 5.9, width=4)
    for i in range(3):
        y = 2.4 + i * 1.2
        dd.box(s, x0, y, 3.2, 0.5, "", shape="oval", fill="light", line="grey", lw=1)
        dd.box(s, x0 + 3.3, y - 0.13, 1.3, 0.12, "", fill="black", line=None)
        dd.box(s, x0 + 3.3, y + 0.5, 1.3, 0.12, "", fill="black", line=None)
    dd.box(s, x0 + 4.55, 2.15, 0.25, 3.15, "", fill="black", line=None)
    dd.box(s, x0 + 0.6, 2.2, 2.0, 3.0, "", fill="none", line="accent", lw=2.5)
    dd.text(s, "cylinder", x0 + 0.6, 5.3, 2.0, 0.4, size=18, color=ACCENT, bold=True, align="c")
    dd.text(s, "arm + heads", x0 + 3.2, 5.35, 2.0, 0.4, size=15, align="c")
    dd.text(s, "spindle", x0 + 1.0, 5.9, 1.2, 0.4, size=15, align="c")


d.diagram("Disk structure", disk, caption="tracks of the same radius on all surfaces form a **cylinder**",
          notes="Native drawing. Left: one platter surface; right: side view of 3 platters with an arm per surface.")

chs, chs_cr = img("Cylinder Head Sector.svg")
d.split("Disk terms", ["**Platter**: a disk coated with magnetic material; both surfaces used",
                       "**Track**: a ring on one surface", "**Sector**: part of a track; 512 B or 4 KB",
                       "**Cylinder**: same track on all surfaces", "**Head**: one per surface, all on one **arm**",
                       "OS sees an array of **logical blocks** (LBA 0, 1, 2 …) mapped to sectors"],
        path=chs, credit=chs_cr, size=22, ratio=0.6,
        notes="Teacher: logical blocks are mapped sequentially, from sector 0 of the outermost cylinder inwards.")


def access(dd, s):
    parts = [("seek time", 4.6, "pale"), ("rotational latency", 4.0, "paleblue"), ("transfer", 1.6, "light")]
    x = 1.2
    for lab, w, f in parts:
        dd.box(s, x, 2.3, w, 0.9, lab, fill=f, size=20)
        x += w
    dd.line(s, 1.2, 3.5, 11.4, 3.5, width=2)
    dd.text(s, "access time = seek + rotational latency", 1.2, 3.6, 8.6, 0.4, size=18, align="c")
    for y, t in [(4.4, "**Seek time**: move the arm to the right **track** (cylinder)"),
                 (4.95, "**Rotational latency**: wait for the **sector** to come under the head"),
                 (5.5, "**Transfer time**: read the bits as the sector passes")]:
        dd.text(s, t, 1.2, y, 11.0, 0.5, size=21)


d.diagram("Disk access time", access, caption="seek time dominates: disk scheduling tries to **cut seek time**",
          notes="Teacher's L2: sum of seek time and rotational delay is the access time; then the data transfer.")

d.bullets("Disk performance formulas", ["Seek time: **Ts = m × n + s**  (n tracks crossed, m per track, s start-up)",
                                        "One revolution = 1 / r;  **average latency = 1 / (2r)**",
                                        "Transfer time: **T = b / (r × N)**  (b bytes, N bytes per track)",
                                        "!!Ta = Ts + 1/(2r) + b/(rN)!!",
                                        f"Example: 3600 rpm → {60000 / 3600:.1f} ms per turn, average latency "
                                        f"{60000 / 3600 / 2:.1f} ms"],
          size=24, notes="Stallings' notation, used in the teacher's L2 notes. r is in revolutions per second.")

ts, rpm, spt, sect = 4, 7500, 500, 512
rev = 60000 / rpm
lat = rev / 2
xfer1 = rev / spt
d.bullets("Worked example: disk access time", [f"Average seek {ts} ms, {rpm} rpm, {spt} sectors of {sect} B per track",
                                               f"One revolution = 60000 / {rpm} = **{rev:g} ms**; average latency = **{lat:g} ms**",
                                               f"Transfer one sector = {rev:g} / {spt} = **{xfer1:.3f} ms**",
                                               f"Read one random sector: {ts} + {lat:g} + {xfer1:.3f} = !!{ts + lat + xfer1:.3f} ms!!",
                                               f"Read one whole track: {ts} + {lat:g} + {rev:g} = !!{ts + lat + rev:g} ms!!"],
          numbered=True, size=24, notes="Stallings' example values. Seek plus latency cost far more than the transfer.")

ram, ram_cr = img("IBM 350 RAMAC.jpg")
ssd, ssd_cr = img("SAMSUNG SATA SSD 870 QVO 1TB FRONT.jpg")


def then_now(dd, s):
    d.picture(s, ram, 0.8, 1.7, 5.6, 3.6)
    d.picture(s, ssd, 6.9, 1.7, 5.6, 3.6)
    dd.text(s, "**1956**: IBM 350 RAMAC, fifty 24-inch platters, about 5 million characters", 0.8, 5.4, 5.6, 0.8,
            size=17, align="c")
    dd.text(s, "**today**: SSD, flash memory, no moving parts: **no seek, no rotation**", 6.9, 5.4, 5.6, 0.8,
            size=17, align="c")
    dd.text(s, ram_cr + ";\n" + ssd_cr.replace("Image: ", ""), 0.3, H - 0.62, 5.7, 0.55, size=8, color=GREY)


d.diagram("Then and now", then_now, notes="The first disk drive and a modern SSD. SSDs make disk scheduling far less important.")

# ---------- Part 4: disk scheduling ----------
d.statement("many requests wait for the disk arm. which one first?",
            "Order the requests to make the !!total head movement!! small.")

d.bullets("Disk scheduling: the problem", ["Requests queue up when the disk is busy",
                                           "Each request: a **cylinder** (track) number",
                                           "Goal: small **total head movement** (seek time), fair service",
                                           f"Running example: cylinders **0 to 199**, head at **{HEAD}**",
                                           f"Queue: `{', '.join(map(str, Q))}`"],
          notes="This is the teacher's question (and Silberschatz's). Every algorithm below uses this queue.")

names = {"fcfs": "FCFS: first come, first served", "sstf": "SSTF: shortest seek time first",
         "scan": "SCAN (elevator)", "cscan": "C-SCAN (circular SCAN)", "look": "LOOK", "clook": "C-LOOK"}
rules = {"fcfs": ["Serve requests **in arrival order**: fair, but the arm swings wildly"],
         "sstf": ["Serve the request **closest** to the head next",
                  "Like SJF: good total, but far requests may **starve**"],
         "scan": ["Arm sweeps to **one end**, serving requests, then **reverses**",
                  "Here the head first moves toward **0** (as in the teacher's notes)"],
         "cscan": ["Sweep toward **199** serving requests; at the end **jump back to 0** without serving",
                   "More **uniform wait**: cylinders treated as a circular list"],
         "look": ["Like SCAN, but turn at the **last request**, not the disk end. Head moves toward 0 first"],
         "clook": ["Like C-SCAN, but go only to the **last request**, then jump to the **lowest request**"]}
jumps = {"cscan": (PATHS["cscan"].index(0) + 1,), "clook": (PATHS["clook"].index(min(Q)) + 1,)}
for a, _ in ALGOS:
    png = chart(a, PATHS[a], HEAD, Q, jumps.get(a, ()))
    lines = rules[a] + [f"Order: {HEAD} → " + " → ".join(map(str, PATHS[a])),
                        "Total = " + sum_line(PATHS[a], HEAD)]
    extra = ""
    if a == "fcfs":
        extra = " Some notes print 532: that sum leaves out the 122 to 14 move of 108 cylinders."
    if a in jumps:
        ret = moves(PATHS[a], HEAD)[jumps[a][0] - 1]
        extra = f" The dashed return sweep is {ret} cylinders; without it the total is {TOT[a] - ret}. Check which convention the exam uses."
    chart_slide(names[a], png, lines, notes="Queue 98, 183, 37, 122, 14, 124, 65, 67; head 53." + extra)

d.table("Comparing the algorithms (head at 53)", [["Algorithm", "Total head movement", "Note"]] +
        [[a.upper().replace("CSCAN", "C-SCAN").replace("CLOOK", "C-LOOK"), str(TOT[a]), n] for (a, _), n in zip(ALGOS, [
            "fair, but slow", "starvation possible", "toward 0 first", "includes 199 → 0 return",
            "toward 0 first", "includes 183 → 14 return"])],
        col_w=[2.6, 3.4, 4.6], size=22, hl={(i + 1, 1) for i, (a, _) in enumerate(ALGOS) if TOT[a] == min(TOT.values())},
        note="SSTF and SCAN are good defaults; LOOK / C-LOOK are what real systems use. SSDs: FCFS is enough",
        notes="Totals depend on direction and on whether the return sweep counts. State both in the exam.")

png = chart("cscan_left", P2, H2, Q2, (P2.index(199) + 1,))
chart_slide("Worked example: C-SCAN moving left", png,
            [f"Queue `{', '.join(map(str, Q2))}`; head at **{H2}**, moving toward 0; cylinders 0 to 199",
             f"Order: {H2} → " + " → ".join(map(str, P2)),
             "Total = " + sum_line(P2, H2)],
            notes="From the teacher's unit 6 slide 28 (it says '100 tracks', but the cylinders run to 199).")

# ---------- Part 5: file management ----------
d.statement("what is a file?", "The OS's !!logical!! view of stored data: a named collection on secondary storage.")

d.bullets("File concept", ["**File**: a named collection of related information on secondary storage",
                           "Smallest unit of storage a user can allocate",
                           "Types of content: text, source, object, executable, image, audio …",
                           "The OS maps files onto **physical blocks** of the device",
                           ("File management", ["Create, locate, organize into directories, change, delete files"])],
          notes="Teacher: file management means manipulating files: creating, modifying, deleting, locating.")

d.table("File attributes", [["Attribute", "Meaning"],
                            ["Name", "human-readable name"], ["Identifier", "unique number inside the file system"],
                            ["Type", "for systems that support types"], ["Location", "device and block addresses"],
                            ["Size", "current size in bytes or blocks"], ["Protection", "who may read, write, execute"],
                            ["Time, date, user", "creation, last change, last use; owner"]],
        col_w=[3.2, 7.4], size=20, align="l",
        notes="Kept in the directory entry or in the file control block (UNIX inode).")

d.table("File operations", [["Operation", "What the OS does"],
                            ["create", "find space, make a directory entry"], ["open", "search directory, copy entry to open-file table"],
                            ["read / write", "use the current-file-position pointer"], ["reposition (seek)", "set the file pointer"],
                            ["delete", "free the space, remove the entry"], ["truncate", "keep attributes, set length 0"],
                            ["close", "remove from the open-file table"]],
        col_w=[3.2, 7.4], size=20, align="l",
        notes="Open-file table: file pointer, open count, disk location, access rights.")

d.table("File types", [["Type", "Usual extension", "Purpose"],
                       ["executable", "exe, com, bin, none", "ready-to-run program"],
                       ["object", "obj, o", "compiled, not linked"], ["source code", "c, cpp, java, py", "program text"],
                       ["batch / script", "bat, sh", "commands to the shell"], ["text / document", "txt, docx, pdf", "documents"],
                       ["library", "lib, a, so, dll", "routines for programs"], ["archive", "zip, tar", "files grouped, compressed"],
                       ["multimedia", "mp3, mp4, jpg", "audio, video, images"]],
        col_w=[2.8, 3.8, 4.4], size=18, align="l",
        notes="UNIX does not enforce types: regular files, directories and special (device, FIFO) files, as in the teacher's table.")


def seq_direct(dd, s):
    dd.text(s, "sequential access", 0.8, 1.65, 6, 0.4, size=22, bold=True)
    cells(dd, s, 1.0, 2.25, 0.85, 0.7, [f"R{i}" for i in range(10)], size=15, vertical=False,
          fills=["light"] * 4 + ["pale"] + ["white"] * 5)
    dd.text(s, "beginning", 0.8, 3.0, 1.4, 0.4, size=14, color=GREY)
    dd.text(s, "end", 8.9, 3.0, 0.8, 0.4, size=14, color=GREY)
    dd.arrow(s, 4.82, 3.6, 4.82, 2.95, "current position", size=15, label_dy=0.5)
    dd.text(s, "read next, write next, rewind\n(tape model)", 9.8, 2.25, 3.4, 0.8, size=17)
    dd.text(s, "direct (relative) access", 0.8, 4.3, 6, 0.4, size=22, bold=True)
    cells(dd, s, 1.0, 4.9, 0.85, 0.7, [str(i) for i in range(10)], size=15, vertical=False,
          fills=["white"] * 2 + ["pale"] + ["white"] * 4 + ["pale"] + ["white"] * 2)
    dd.text(s, "read n, write n: any block,\nany order (disk model)", 9.8, 4.9, 3.4, 0.8, size=17)


d.diagram("Access methods: sequential and direct", seq_direct,
          caption="sequential: editors, compilers. direct: **databases**, airline booking",
          notes="Direct access uses relative block numbers: block 0 is the first block of the file, whatever its disk address.")


def indexed(dd, s):
    dd.text(s, "index file", 1.0, 1.7, 3.0, 0.4, size=18, bold=True, align="c")
    keys = ["Adams", "Arthur", "Asher", "…", "Smith"]
    for i, k in enumerate(keys):
        dd.box(s, 1.0, 2.2 + i * 0.6, 1.8, 0.6, k, size=16)
        dd.box(s, 2.8, 2.2 + i * 0.6, 1.0, 0.6, "→", size=16)
    dd.text(s, "relative file", 7.5, 1.7, 3.5, 0.4, size=18, bold=True, align="c")
    for i in range(7):
        rec = "Smith, John\nSSN, age …" if i == 4 else ""
        dd.box(s, 7.5, 2.1 + i * 0.55, 3.5, 0.55, rec, fill="pale" if i == 4 else "white", size=13)
    dd.arrow(s, 3.8, 2.2 + 4 * 0.6 + 0.3, 7.5, 2.1 + 4 * 0.55 + 0.27, width=2, color="accent")
    dd.text(s, "1. search the **index** for the key\n2. follow the pointer to the **record**", 1.0, 5.4, 6.0, 0.8,
            size=18)


d.diagram("Access methods: indexed (indexed sequential)", indexed,
          caption="an **index** of keys points into the file: fast search on large files",
          notes="IBM ISAM: a small master index points to blocks of a secondary index, which points to the file blocks.")

d.bullets("Directory structure", ["**Directory**: a table of the files on a device, with their attributes",
                                  ("Operations", ["Search, create, delete, rename a file",
                                                  "List a directory, traverse the file system"]),
                                  ("Goals", ["**Efficiency**: find a file fast", "**Naming**: convenient names",
                                             "**Grouping**: files by user, project, type"])],
          notes="Teacher's directory slides: listing of related files; operations create, search, delete, rename, traverse, list.")


def single(dd, s):
    files = ["cat", "bo", "a", "test", "data", "mail", "cont", "hex", "records"]
    dd.text(s, "directory", 0.6, 2.3, 1.6, 0.4, size=16, color=GREY)
    for i, f in enumerate(files):
        x = 2.3 + i * 1.15
        dd.box(s, x, 2.1, 1.15, 0.75, f, fill="pale", size=16)
        dd.box(s, x + 0.25, 4.1, 0.65, 0.65, "", shape="oval", fill="light")
        dd.line(s, x + 0.575, 2.85, x + 0.575, 4.1)
    dd.text(s, "files", 0.6, 4.2, 1.6, 0.4, size=16, color=GREY)


d.diagram("Single-level directory", single, caption="one directory for everybody: simple, but **names must be unique**",
          notes="Fails with many users or many files: naming and grouping problems.")


def two_level(dd, s):
    users = ["user 1", "user 2", "user 3", "user 4"]
    ufd = [["cat", "bo", "a"], ["a", "data"], ["a", "test", "x"], ["hex"]]
    dd.text(s, "master file\ndirectory", 0.3, 1.8, 1.8, 0.8, size=14, color=GREY)
    for i, u in enumerate(users):
        dd.box(s, 2.6 + i * 2.6, 1.8, 2.0, 0.7, u, fill="black", size=17)
    dd.text(s, "user file\ndirectories", 0.3, 3.2, 1.8, 0.8, size=14, color=GREY)
    for i, fs in enumerate(ufd):
        x0 = 2.6 + i * 2.6
        dd.line(s, x0 + 1.0, 2.5, x0 + 1.0, 3.2)
        for j, f in enumerate(fs):
            w = 2.0 / len(fs)
            dd.box(s, x0 + j * w, 3.2, w, 0.7, f, fill="pale", size=15)
            dd.box(s, x0 + j * w + w / 2 - 0.25, 4.7, 0.5, 0.5, "", shape="oval", fill="light")
            dd.line(s, x0 + j * w + w / 2, 3.9, x0 + j * w + w / 2, 4.7)


d.diagram("Two-level directory", two_level,
          caption="each user has a **UFD**: the same name \"a\" in different users is fine; path = user + file",
          notes="Isolates users; sharing needs full path names. System files sit in a special user directory.")


def tree(dd, s):
    def node(x, y, lab, fill="pale", w=1.3):
        dd.box(s, x - w / 2, y, w, 0.55, lab, fill=fill, size=15)
    node(6.66, 1.75, "/ (root)", "black", 1.8)
    lvl1 = [(2.5, "bin"), (6.66, "home"), (10.8, "etc")]
    for x, lab in lvl1:
        dd.line(s, 6.66, 2.3, x, 2.9); node(x, 2.9, lab)
    for x, lab in [(1.7, "ls"), (3.3, "cp")]:
        dd.line(s, 2.5, 3.45, x, 4.1); node(x, 4.1, lab, "light", 1.0)
    for x, lab in [(5.3, "asha"), (8.0, "ravi")]:
        dd.line(s, 6.66, 3.45, x, 4.1); node(x, 4.1, lab)
    for x, lab in [(4.6, "os"), (6.0, "notes.txt")]:
        dd.line(s, 5.3, 4.65, x, 5.3); node(x, 5.3, lab, "pale" if lab == "os" else "light", 1.3)
    dd.line(s, 10.8, 3.45, 10.8, 4.1); node(10.8, 4.1, "passwd", "light")
    dd.text(s, "absolute path:  `/home/asha/notes.txt`\nrelative (from /home/asha):  `notes.txt`", 8.4, 5.0, 4.8,
            0.9, size=15)


d.diagram("Tree-structured directory", tree,
          caption="directories inside directories; **current directory**, absolute and relative path names",
          notes="Pink: directories, grey: files. Deleting a non-empty directory: refuse (MS-DOS) or delete all (rm -r).")


def acyclic(dd, s):
    dd.box(s, 5.9, 1.75, 1.5, 0.55, "root", fill="black", size=15)
    for x, lab in [(2.6, "dict"), (10.0, "spell")]:
        dd.line(s, 6.65, 2.3, x + 0.65, 2.9); dd.box(s, x, 2.9, 1.3, 0.55, lab, fill="pale", size=15)
    for x, lab in [(1.4, "all"), (3.4, "w")]:
        dd.line(s, 3.25, 3.45, x + 0.5, 4.1); dd.box(s, x, 4.1, 1.0, 0.55, lab, fill="light", size=15)
    dd.line(s, 10.65, 3.45, 10.5, 4.1); dd.box(s, 10.0, 4.1, 1.0, 0.55, "words", fill="light", size=15)
    dd.box(s, 6.0, 5.0, 1.3, 0.55, "list", fill="accent", size=15)
    dd.line(s, 3.25, 3.45, 6.4, 5.0)
    dd.line(s, 10.65, 3.45, 6.9, 5.0, color="accent", width=2.5, dash=True)
    dd.text(s, "link", 8.9, 4.2, 0.8, 0.4, size=15, color=ACCENT)
    dd.text(s, "one file, **two names**: `/dict/list` and `/spell/list`", 2.5, 5.75, 8.3, 0.4, size=17, align="c")


d.diagram("Acyclic-graph directory", acyclic,
          caption="**sharing** via links (hard or symbolic); no cycles allowed",
          notes="Problems: a file has several path names; deletion must not leave dangling pointers (use reference counts).")


def general(dd, s):
    dd.box(s, 5.9, 1.75, 1.5, 0.55, "root", fill="black", size=15)
    dd.line(s, 6.65, 2.3, 3.3, 3.0); dd.box(s, 2.6, 3.0, 1.4, 0.55, "avi", fill="pale", size=15)
    dd.line(s, 6.65, 2.3, 10.0, 3.0); dd.box(s, 9.3, 3.0, 1.4, 0.55, "jim", fill="pale", size=15)
    dd.line(s, 3.3, 3.55, 3.3, 4.3); dd.box(s, 2.6, 4.3, 1.4, 0.55, "book", fill="pale", size=15)
    dd.line(s, 10.0, 3.55, 10.0, 4.3); dd.box(s, 9.3, 4.3, 1.4, 0.55, "text", fill="light", size=15)
    dd.arrow(s, 4.0, 4.55, 6.3, 2.3, color="accent", width=2.5, dash=True)
    dd.text(s, "link back to root:\na **cycle**", 5.3, 3.55, 2.4, 0.8, size=15, color=ACCENT)
    d.bullet_block(s, ["Search may **loop forever**: limit the depth or skip links",
                       "Reference count may never reach 0: need **garbage collection**"], 6.3, 4.9, 6.6, 1.3,
                   size=18, gap=4)


d.diagram("General-graph directory", general, caption="links may create **cycles**",
          notes="Most systems avoid this by allowing links only to files, or by not following symbolic links during traversal.")


def fs_layers(dd, s):
    rows = [("application programs", "open(\"notes.txt\")", "white"),
            ("logical file system", "directories, FCB / inode, protection", "pale"),
            ("file-organization module", "logical block → physical block; free space", "pale"),
            ("basic file system", "read / write physical blocks; buffer cache", "pale"),
            ("I/O control", "device drivers, interrupt handlers", "pale"),
            ("devices", "disk, SSD", "light")]
    for i, (name, job, f) in enumerate(rows):
        y = 1.7 + i * 0.75
        dd.box(s, 1.6, y, 4.2, 0.6, name, fill=f, size=18)
        dd.text(s, job, 6.2, y + 0.1, 6.8, 0.45, size=17, color=GREY)
        if i < 5:
            dd.arrow(s, 3.7, y + 0.6, 3.7, y + 0.75, width=1.5)


d.diagram("File-system structure: layers", fs_layers,
          caption="each layer uses the one below; the lower layers are **shared** by many file systems",
          notes="Silberschatz figure 12.1, same as the teacher's slide 26.")

# ---------- allocation ----------
d.statement("how are a file's blocks placed on the disk?",
            "Three answers: !!contiguous!!, !!linked!!, !!indexed!!.")

CONTIG = [("count", 0, 2), ("tr", 14, 3), ("mail", 19, 6), ("list", 28, 4), ("f", 6, 2)]


def contiguous(dd, s):
    fills, labels = {}, {}
    for name, st, ln in CONTIG:
        for b in range(st, st + ln):
            fills[b] = "pale"; labels[b] = f"{b} {name}"
    grid(dd, s, 0.7, 1.9, fills, labels, cw=0.78, ch=0.62, size=11)
    d.table_at(s, [["file", "start", "length"]] + [[n, str(st), str(ln)] for n, st, ln in CONTIG],
               8.0, 1.9, 4.6, 3.3, size=17)


d.diagram("Contiguous allocation", contiguous,
          caption="directory keeps **start + length**: fast sequential and direct access, but **external fragmentation**",
          notes="Silberschatz figure 12.5. Files cannot grow easily; need to know the size in advance; compaction helps.")

LINK = [9, 16, 1, 10, 25]


def linked(dd, s):
    fills = {b: "pale" for b in LINK}
    c = grid(dd, s, 0.7, 1.9, fills, cw=0.78, ch=0.62, size=12)
    for a, b in zip(LINK, LINK[1:]):
        dd.arrow(s, *c[a], *c[b], color="accent", width=2)
    d.table_at(s, [["file", "start", "end"], ["jeep", str(LINK[0]), str(LINK[-1])]], 8.0, 1.9, 4.6, 1.1, size=17)
    d.bullet_block(s, ["Each block holds a **pointer** to the next", "No external fragmentation; file can grow",
                       "Only **sequential** access is efficient", "A broken pointer loses the rest"],
                   7.9, 3.3, 5.0, 2.8, size=18, gap=4)


d.diagram("Linked allocation", linked, caption="directory keeps **first and last block**; the chain is " +
          " → ".join(map(str, LINK)),
          notes="Silberschatz figure 12.6. Pointers use some space in every block; clusters reduce this overhead.")

FAT = [217, 618, 339]


def fat(dd, s):
    d.table_at(s, [["name", "…", "start"], ["test", "…", str(FAT[0])]], 0.8, 2.2, 3.6, 1.0, size=17)
    dd.text(s, "directory entry", 0.8, 1.75, 3.6, 0.4, size=16, color=GREY, align="c")
    rows = [(0, ""), (FAT[0], str(FAT[1])), (FAT[2], "EOF"), (FAT[1], str(FAT[2])), ("N − 1", "")]
    ys = {}
    dd.text(s, "FAT (one entry per block)", 6.0, 1.75, 4.2, 0.4, size=16, color=GREY, align="c")
    for i, (blk, val) in enumerate(rows):
        y = 2.2 + i * 0.75
        dd.text(s, str(blk), 6.0, y + 0.12, 1.0, 0.45, size=16, align="r", color=GREY)
        dd.box(s, 7.1, y, 2.4, 0.75, val, fill="pale" if val else "white", size=18, font=MONO)
        ys[blk] = y + 0.37
    dd.arrow(s, 4.4, 2.92, 7.1, ys[FAT[0]], width=2, color="accent")
    for a, b in zip(FAT, FAT[1:]):
        dd.line(s, 9.5, ys[a], 10.1, ys[a], color="accent", width=2)
        dd.line(s, 10.1, ys[a], 10.1, ys[b], color="accent", width=2)
        dd.arrow(s, 10.1, ys[b], 9.5, ys[b], color="accent", width=2)
    dd.text(s, "chain: " + " → ".join(map(str, FAT)) + " → EOF", 6.3, 6.0, 5.5, 0.4, size=17, align="c")


d.diagram("File allocation table (FAT)", fat,
          caption="the linked list lives in **one table** at the start of the volume: cache it in memory",
          notes="Silberschatz figure 12.7. Used by MS-DOS and FAT32 on USB sticks. Random access becomes cheap if the FAT is cached.")

IDX, IDXB = [9, 16, 1, 10, 25], 19


def indexed_alloc(dd, s):
    fills = {b: "pale" for b in IDX}
    fills[IDXB] = "accent"
    grid(dd, s, 0.7, 1.9, fills, cw=0.78, ch=0.62, size=12)
    d.table_at(s, [["file", "index block"], ["jeep", str(IDXB)]], 7.9, 1.9, 4.8, 1.1, size=17)
    dd.text(s, f"index block {IDXB}", 7.9, 3.3, 4.8, 0.4, size=16, color=ACCENT, align="c", bold=True)
    cells(dd, s, 9.7, 3.7, 1.2, 0.3, [str(b) for b in IDX] + ["−1", "−1"], size=13, font=MONO)


d.diagram("Indexed allocation", indexed_alloc,
          caption="all pointers in one **index block**: direct access, no external fragmentation",
          notes="Silberschatz figure 12.8. Large files: linked index blocks, multilevel index, or the UNIX combined scheme.")


def inode(dd, s):
    fields = ["mode", "owners", "timestamps", "size", "block count"]
    for i, f in enumerate(fields):
        dd.box(s, 0.8, 1.75 + i * 0.35, 2.6, 0.35, f, size=12)
    y = 1.75 + len(fields) * 0.35
    dd.box(s, 0.8, y, 2.6, 1.0, "12 direct\nblocks", fill="pale", size=14)
    labels = ["single indirect", "double indirect", "triple indirect"]
    for i, lab in enumerate(labels):
        dd.box(s, 0.8, y + 1.0 + i * 0.38, 2.6, 0.38, lab, fill="paleblue", size=12)
    dd.text(s, "inode", 0.8, y + 2.16, 2.6, 0.35, size=15, bold=True, align="c")
    for k in range(3):
        dd.box(s, 5.3 + k * 0.7, 1.8, 0.6, 0.45, "data", fill="light", size=10)
        dd.arrow(s, 3.4, y + 0.5, 5.3 + k * 0.7 + 0.3, 2.25, width=1, color="grey")
    yy = [y + 1.19, y + 1.57, y + 1.95]
    dd.box(s, 4.5, 3.2, 1.0, 0.5, "index", fill="paleblue", size=12)
    dd.arrow(s, 3.4, yy[0], 4.5, 3.45, width=1.5)
    dd.box(s, 6.1, 3.2, 0.6, 0.45, "data", fill="light", size=10); dd.arrow(s, 5.5, 3.45, 6.1, 3.42, width=1)
    dd.box(s, 4.5, 4.2, 1.0, 0.5, "index", fill="paleblue", size=12); dd.arrow(s, 3.4, yy[1], 4.5, 4.45, width=1.5)
    dd.box(s, 6.1, 4.2, 1.0, 0.5, "index", fill="paleblue", size=12); dd.arrow(s, 5.5, 4.45, 6.1, 4.45, width=1)
    dd.box(s, 7.3, 4.22, 0.6, 0.45, "data", fill="light", size=10); dd.arrow(s, 7.1, 4.45, 7.3, 4.45, width=1)
    dd.box(s, 4.5, 5.2, 1.0, 0.5, "index", fill="paleblue", size=12); dd.arrow(s, 3.4, yy[2], 4.5, 5.45, width=1.5)
    dd.box(s, 6.1, 5.2, 1.0, 0.5, "index", fill="paleblue", size=12); dd.arrow(s, 5.5, 5.45, 6.1, 5.45, width=1)
    dd.box(s, 7.7, 5.2, 1.0, 0.5, "index", fill="paleblue", size=12); dd.arrow(s, 7.1, 5.45, 7.7, 5.45, width=1)
    dd.box(s, 9.3, 5.22, 0.6, 0.45, "data", fill="light", size=10); dd.arrow(s, 8.7, 5.45, 9.3, 5.45, width=1)
    d.bullet_block(s, ["**Small files**: direct pointers only, fast", "**Large files**: one, two, three levels of index blocks",
                       "The inode is the UNIX **file control block**"], 8.3, 1.8, 4.8, 3.0, size=18, gap=6)


d.diagram("The UNIX inode: combined scheme", inode, caption="direct pointers + single, double, triple **indirect** blocks",
          notes="Silberschatz figure 12.9 (UFS). ext2/ext3 use the same 12 + 3 layout.")

BS, PS_ = 4096, 4
ppb = BS // PS_
sizes = [12 * BS, ppb * BS, ppb ** 2 * BS, ppb ** 3 * BS]
total = sum(sizes)


def hb(b):
    for u, k in (("TB", 40), ("GB", 30), ("MB", 20), ("KB", 10)):
        if b >= 2 ** k:
            return f"{b / 2 ** k:g} {u}"
    return f"{b} B"


d.bullets("Worked example: largest file with an inode", [f"Block = {BS // 1024} KB, pointer = {PS_} B → "
                                                         f"{BS} / {PS_} = **{ppb} pointers** per index block",
                                                         f"12 direct: 12 × 4 KB = **{hb(sizes[0])}**",
                                                         f"Single indirect: {ppb} × 4 KB = **{hb(sizes[1])}**",
                                                         f"Double indirect: {ppb}² × 4 KB = **{hb(sizes[2])}**",
                                                         f"Triple indirect: {ppb}³ × 4 KB = **{hb(sizes[3])}**",
                                                         f"Total = {total:,} bytes ≈ !!{total / 2 ** 40:.2f} TB!!"],
          numbered=True, size=24, notes="A standard exam numerical. The triple-indirect term dominates.")

d.table("Comparing allocation methods", [["", "Contiguous", "Linked / FAT", "Indexed"],
                                         ["Sequential access", "fast", "fast", "fast"],
                                         ["Direct access", "fast", "slow (FAT: better)", "fast"],
                                         ["External fragmentation", "yes", "no", "no"],
                                         ["File growth", "hard", "easy", "easy"],
                                         ["Space overhead", "none", "pointer per block", "index blocks"]],
        col_w=[3.4, 2.6, 3.4, 2.6], size=20, hl={(3, 1)},
        notes="Many systems mix them: contiguous for small files, indexed for large ones.")

# ---------- free space ----------
FREE = [2, 3, 4, 5, 8, 9, 10, 11, 12, 13, 17, 18, 25, 26, 27]
bits = "".join("1" if b in FREE else "0" for b in range(32))
runs_ = []
for b in FREE:
    if runs_ and runs_[-1][0] + runs_[-1][1] == b:
        runs_[-1][1] += 1
    else:
        runs_.append([b, 1])


def bitvec(dd, s):
    dd.text(s, "free blocks: " + ", ".join(map(str, FREE)), 0.8, 1.7, 11.8, 0.4, size=18, align="c")
    for b in range(32):
        x = 0.8 + b * 0.37
        dd.box(s, x, 2.4, 0.37, 0.6, bits[b], fill="pale" if bits[b] == "1" else "white", size=15, font=MONO, lw=0.75)
        if b % 4 == 0:
            dd.text(s, str(b), x - 0.1, 3.05, 0.6, 0.3, size=11, color=GREY)
    disk_b = 2 ** 40
    nb = disk_b // BS
    d.bullet_block(s, ["One **bit per block**: 1 = free, 0 = allocated (Silberschatz convention)",
                       "Find the first free block fast with word-level instructions",
                       f"Size: 1 TB disk, 4 KB blocks → 2^{int(math.log2(nb))} bits = !!{nb // 8 // 2 ** 20} MB!! of bitmap"],
                   0.8, 3.7, 11.8, 2.4, size=21, gap=6)


d.diagram("Free space: bit vector (bitmap)", bitvec, caption="simple and compact, but must be kept **in memory** to be fast",
          notes="Block number of first free block = (bits per word) x (number of zero-valued words) + offset of first 1 bit.")


def freelist(dd, s):
    fills = {b: "pale" for b in FREE[:6]}
    c = grid(dd, s, 0.7, 1.9, fills, cw=0.78, ch=0.62, size=12)
    for a, b in zip(FREE[:6], FREE[1:6]):
        dd.arrow(s, *c[a], *c[b], color="accent", width=2)
    dd.box(s, 7.9, 2.0, 2.6, 0.7, f"free-list head → {FREE[0]}", fill="black", size=16)
    d.bullet_block(s, ["Link all free blocks; keep a pointer to the **first**",
                       "No extra space needed", "Traversing the list is slow (one I/O per block)",
                       "FAT has the free list built in"], 7.8, 3.0, 5.2, 3.0, size=18, gap=6)


d.diagram("Free space: linked list", freelist, caption="each free block stores the address of the **next** free block",
          notes="Silberschatz figure 12.10. Usually only the first free block is needed, so the slowness rarely matters.")

d.two_col("Free space: grouping and counting", "Grouping",
          ["First free block holds the addresses of **n** free blocks", "The first n − 1 are free; the n-th holds the next group",
           "Many free blocks found **quickly**"],
          "Counting", ["Store **(first block, count)** for each run of free blocks",
                       "Example: " + ", ".join(f"({a}, {n})" for a, n in runs_),
                       "Short list when free space comes in runs"],
          size=22, notes="Counting pairs are computed from the same free list as the bit-vector example.")

d.two_col("Directory implementation", "Linear list",
          ["List of (file name, pointer to data blocks)", "Simple to program", "Search is **linear**: slow",
           "Sorted list or tree: faster search, costlier updates"],
          "Hash table", ["Hash the file name → index into the table", "Search time **greatly reduced**",
                         "**Collisions**: chain entries", "Fixed size: growing the table means rehashing"],
          notes="Many systems cache recently used directory entries to avoid repeated disk reads.")

d.bullets("Efficiency and performance", [("**Efficiency** depends on", ["allocation and directory algorithms",
                                                                         "what is kept in the FCB / inode (e.g. last access time)",
                                                                         "pointer size (32 vs 64 bit)"]),
                                         ("**Performance** tricks", ["**Buffer cache** / page cache in main memory",
                                                                     "**Read-ahead** and **free-behind** for sequential files",
                                                                     "**Asynchronous** writes; synchronous only for metadata",
                                                                     "Pre-allocate inodes over the disk, near their data"])],
          size=24, notes="Silberschatz section 12.6. Unified buffer cache avoids double caching of file data.")

# ---------- Part 6: disk management ----------
d.statement("disks fail. how do we keep the data?", "Use !!several disks!! together: RAID.",
            notes="Teacher: disks are prone to failure due to moving parts and tight tolerances.")


def raid(dd, s):
    def disk_(x, blocks, fills):
        dd.box(s, x, 2.1, 1.25, 3.3, "", shape="can", fill="light")
        for i, (b, f) in enumerate(zip(blocks, fills)):
            dd.box(s, x + 0.15, 2.75 + i * 0.6, 0.95, 0.5, b, fill=f, size=13)
    dd.text(s, "RAID 0: striping", 0.4, 1.6, 3.2, 0.4, size=18, bold=True, align="c")
    disk_(0.5, ["A1", "A3", "A5", "A7"], ["white"] * 4)
    disk_(2.0, ["A2", "A4", "A6", "A8"], ["white"] * 4)
    dd.text(s, "RAID 1: mirroring", 3.9, 1.6, 3.2, 0.4, size=18, bold=True, align="c")
    disk_(4.0, ["A1", "A2", "A3", "A4"], ["white"] * 4)
    disk_(5.5, ["A1", "A2", "A3", "A4"], ["paleblue"] * 4)
    dd.text(s, "RAID 5: block striping + distributed parity", 7.3, 1.6, 5.8, 0.4, size=18, bold=True, align="c")
    par = [["A1", "B1", "C1", "Dp"], ["A2", "B2", "Cp", "D1"], ["A3", "Bp", "C2", "D2"], ["Ap", "B3", "C3", "D3"]]
    for k in range(4):
        disk_(7.6 + k * 1.4, par[k], ["accent" if p.endswith("p") else "white" for p in par[k]])
    dd.text(s, "speed, no redundancy", 0.4, 5.5, 3.2, 0.4, size=15, align="c", color=GREY)
    dd.text(s, "survives 1 disk failure, 2× disks", 3.9, 5.5, 3.2, 0.4, size=15, align="c", color=GREY)
    dd.text(s, "survives 1 failure; parity costs 1 disk", 7.3, 5.5, 5.8, 0.4, size=15, align="c", color=GREY)


d.diagram("RAID: redundant array of independent disks", raid,
          caption="**reliability** by redundancy (mirroring, parity); **speed** by striping",
          notes="Pink blocks are parity. Parity = XOR of the data blocks in the stripe; any one lost block can be rebuilt.")

d.table("RAID levels (brief)", [["Level", "Idea", "Survives"],
                                ["0", "block striping, no redundancy", "no failure"],
                                ["1", "mirroring (two copies)", "1 disk"],
                                ["2, 3", "bit / byte striping with ECC or parity disk", "1 disk"],
                                ["4", "block striping, one parity disk", "1 disk"],
                                ["5", "block striping, parity spread over all disks", "1 disk"],
                                ["6", "like 5 with two parities (P + Q)", "2 disks"],
                                ["1+0", "stripe across mirrored pairs", "1 per pair"]],
        col_w=[1.4, 7.0, 2.4], size=19, align="l", hl={(5, None)},
        notes="RAID 5 is the most common parity level; RAID 1+0 when performance and reliability both matter.")


def fmt(dd, s):
    dd.box(s, 1.0, 1.9, 2.3, 0.9, "header", fill="paleblue", size=18)
    dd.box(s, 3.3, 1.9, 6.4, 0.9, "data area (usually 512 B or 4 KB)", fill="white", size=18)
    dd.box(s, 9.7, 1.9, 2.6, 0.9, "trailer: ECC", fill="pale", size=18)
    dd.text(s, "one sector after low-level formatting", 1.0, 2.85, 11.3, 0.4, size=15, color=GREY, align="c")
    d.bullet_block(s, [("**Low-level (physical) formatting**", ["Divide each track into **sectors**; done at the factory",
                                                               "Header / trailer hold the **sector number** and **ECC**"]),
                       ("**Logical formatting**", ["**Partition** the disk into groups of cylinders",
                                                   "Create a **file system**: free-space map, empty root directory"])],
                   1.0, 3.4, 11.3, 2.7, size=20, gap=6)


d.diagram("Disk formatting", fmt, caption="ECC: the controller detects and **corrects** small errors on every read",
          notes="Teacher's slide 29. Some databases use a raw partition with no file system.")


def boot(dd, s):
    steps = [("ROM\nbootstrap", "light"), ("boot block\n(MBR, sector 0)", "pale"), ("boot loader\nin boot partition", "pale"),
             ("OS kernel\nloaded", "black")]
    for i, (lab, f) in enumerate(steps):
        x = 0.7 + i * 3.2
        dd.box(s, x, 2.0, 2.6, 1.1, lab, fill=f, size=17)
        if i < 3:
            dd.arrow(s, x + 2.6, 2.55, x + 3.2, 2.55, width=2.5)
    dd.text(s, "disk", 0.7, 3.65, 1.2, 0.4, size=16, color=GREY)
    cells(dd, s, 1.8, 3.6, 1.2, 0.6, ["MBR", "part 1", "part 2", "part 3"], size=14, vertical=False,
          fills=["accent", "pale", "white", "white"])
    dd.text(s, "boot partition", 3.0, 4.25, 1.2, 0.4, size=12, color=ACCENT, align="c")
    d.bullet_block(s, ["A tiny **bootstrap** program in ROM runs at power-on",
                       "It reads the **boot block** from a fixed place on disk",
                       "MBR: boot code + **partition table**; marks the boot partition"],
                   6.6, 3.5, 6.4, 2.6, size=18, gap=6)


d.diagram("Boot block", boot, caption="a disk with a boot partition is a **boot disk** (system disk)",
          notes="Windows: MBR in the first sector; the boot code finds the boot partition and loads the OS from it.")


def bad(dd, s):
    dd.text(s, "sector sparing", 0.8, 1.7, 5.5, 0.4, size=20, bold=True)
    cells(dd, s, 0.8, 2.3, 0.75, 0.6, ["15", "16", "17", "18", "19"], size=15, vertical=False,
          fills=["white", "white", "accent", "white", "white"])
    dd.box(s, 5.0, 2.3, 1.0, 0.6, "spare", fill="pale", size=14)
    dd.line(s, 2.67, 2.9, 2.67, 3.15, color="accent", width=2); dd.line(s, 2.67, 3.15, 5.5, 3.15, color="accent", width=2)
    dd.arrow(s, 5.5, 3.15, 5.5, 2.9, color="accent", width=2)
    dd.text(s, "controller remaps bad 17 to a spare", 0.8, 3.25, 5.5, 0.4, size=15, color=GREY)
    dd.text(s, "sector slipping", 7.0, 1.7, 5.5, 0.4, size=20, bold=True)
    cells(dd, s, 7.0, 2.3, 0.85, 0.6, ["17", "18", "…", "202", "spare"], size=15, vertical=False,
          fills=["accent", "white", "white", "white", "pale"])
    dd.text(s, "every sector from 18 to 202 moves down one slot;\nspare after 202 is used", 7.0, 3.0, 6.0, 0.8, size=15,
            color=GREY)
    d.bullet_block(s, ["Disks have **bad blocks** from the factory and gain more with age",
                       "Controller keeps a **bad-block list**, set at low-level format",
                       "**Soft** errors: ECC recovers the data; **hard** errors: data lost, restore from backup"],
                   0.8, 4.1, 12.0, 2.0, size=19, gap=6)


d.diagram("Bad blocks: sparing and slipping", bad, caption="spare sectors hide bad blocks from the OS",
          notes="Teacher's slide 30: each bad sector may be replaced with a spare sector: sector sparing (forwarding).")

d.bullets("Practice questions (1)", ["Explain DMA with a neat diagram. List its advantages and disadvantages",
                                     "Compare programmed I/O, interrupt-driven I/O and DMA",
                                     "Explain the layers of I/O software. What does a device driver do?",
                                     "Head at 50, cylinders 0-199, queue 82, 170, 43, 140, 24, 16, 190: find total movement for FCFS, SSTF, SCAN, C-SCAN",
                                     "Define seek time, rotational latency and transfer time. 10000 rpm: find average latency"],
          numbered=True, size=22, notes="Answers on the summary slide notes.")

d.bullets("Practice questions (2)", ["Explain single-level, two-level and tree-structured directories",
                                     "Compare contiguous, linked and indexed allocation with diagrams",
                                     "Explain the UNIX inode. Block 1 KB, pointer 4 B: find the largest file size",
                                     "Explain bit vector and linked-list free-space management",
                                     "Write short notes: RAID, boot block, bad blocks, disk formatting"],
          numbered=True, size=22)

PQ, PH = [82, 170, 43, 140, 24, 16, 190], 50
pq = {a: sum(moves(order(a, PQ, PH, up=False if a == "scan" else True), PH)) for a in ("fcfs", "sstf", "scan", "cscan")}
inode1k = (12 + 256 + 256 ** 2 + 256 ** 3) * 1024
d.summary(["**DMA** moves blocks without the CPU; one interrupt per block",
           "I/O software layers: **user → device-independent → driver → interrupt handler**",
           "Disk access = **seek + rotational latency + transfer**; scheduling cuts seek",
           "FCFS, **SSTF**, **SCAN**, C-SCAN, LOOK, C-LOOK: compare total head movement",
           "Files: attributes, access methods, **directories**, contiguous / linked / **indexed** allocation",
           "Free space: **bit vector**, list, grouping, counting; **RAID** for reliability"],
          notes=f"Practice answers (1) Q4 with SCAN toward 0 first: FCFS {pq['fcfs']}, SSTF {pq['sstf']}, SCAN {pq['scan']}, "
                f"C-SCAN up {pq['cscan']} (with return). Q5: 60000/10000/2 = 3 ms. (2) Q3: (12 + 256 + 256^2 + 256^3) KB "
                f"= {inode1k:,} bytes, about 16 GB.")

d.references(["Course teacher's notes: Unit 6/7 I/O hardware and disk management; File and I/O management L2, L3",
              "MIT OpenCourseWare 6.033 Computer System Engineering, Spring 2018: design reference"])

if __name__ == "__main__":
    print("totals", TOT, "teacher cscan", sum(moves(P2, H2)), "practice", pq, "inode4k", hb(total))
    d.save()
