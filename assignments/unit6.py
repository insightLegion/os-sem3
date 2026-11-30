"""Unit 6 assignment: I/O, file and disk management. Computes every number (with asserts), writes unit6.md, renders unit6.pdf.
Run from the repo root: ~/.venvs/os-sem3/bin/python assignments/unit6.py
"""
import math, sys
from pathlib import Path
sys.path.insert(0, "assignments")
from doc import render

OUT = Path("assignments/unit6.md")


# ---------------- disk scheduling (same rules as slides/unit6.py) ----------------
def order(algo, q, head, lo=0, hi=199, up=True):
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


LABEL = {"fcfs": "FCFS", "sstf": "SSTF", "scan": "SCAN", "cscan": "C-SCAN", "look": "LOOK", "clook": "C-LOOK"}


def trace(algo, q, head, up, hi=199):
    """One Markdown line: every hop with its distance, then the total."""
    p = order(algo, q, head, hi=hi, up=up)
    m = moves(p, head)
    hops, h = [], head
    for c, k in zip(p, m):
        hops.append(f"{h}→{c} ({k:,})"); h = c
    return p, m, f"**{LABEL[algo]}**: " + ", ".join(hops) + f". Total = " + " + ".join(f"{k:,}" for k in m) + f" = *{sum(m):,}*"


def sched_answer(q, head, dirs, hi=199, n=None):
    lines, tot = [], {}
    for a in ["fcfs", "sstf", "scan", "cscan", "look", "clook"]:
        p, m, line = trace(a, q, head, dirs[a], hi)
        tot[a] = sum(m)
        lines.append("- " + line)
    n = n or len(q)
    table = ["| Algorithm | Total head movement | Average per request |", "|---|---|---|"]
    table += [f"| {LABEL[a]} | {tot[a]:,} | {tot[a] / n:,.1f} |" for a in tot]
    return tot, "\n".join(lines) + "\n\n" + "\n".join(table)


def lvl(k):
    return {1: '<span class="lvl">Easy</span>', 2: '<span class="lvl m">Medium</span>', 3: '<span class="lvl h">Hard</span>'}[k]


Qs = []  # (part, level, question, answer)


def q(part, level, question, answer):
    Qs.append((part, level, question.strip(), answer.strip()))


# ======================= Part A =======================
q("A", 1, "What is the difference between a *block device* and a *character device*? Give two examples of each. "
          "How does `ls -l /dev` show the kind?",
  """
A *block device* stores data in fixed-size blocks (512 B to 4 KB). Every block has an address, so the OS can seek to any
block. Examples: hard disk, SSD, USB stick.

A *character device* gives or takes a stream of bytes. It has no block addresses and no seek. Examples: keyboard,
mouse, serial port, printer.

In `ls -l /dev` the first letter of the line tells the kind: `b` = block device (`brw-rw---- ... /dev/sda`),
`c` = character device (`crw--w---- ... /dev/tty1`). The two numbers before the date (for example `8, 0`) are the
*major number* (which driver) and the *minor number* (which unit).
""")

q("A", 1, "List the six steps of a *DMA* transfer. Give two advantages and two disadvantages of DMA.",
  """
1. The device driver is told to transfer disk data to a buffer at address X.
2. The driver tells the disk controller to transfer C bytes to address X.
3. The disk controller starts the DMA transfer.
4. The disk controller sends each byte to the DMA controller.
5. The DMA controller writes the byte to X, adds 1 to the address and subtracts 1 from C, until C = 0.
6. When C = 0, the DMA controller *interrupts* the CPU: the transfer is complete.

Advantages: the CPU is free during the transfer; high transfer rates; fewer CPU cycles per transfer (one interrupt
per block, not per byte).

Disadvantages: a DMA controller costs money; it competes with the CPU for the memory bus (*cycle stealing*);
memory changes under the CPU cache, so the hardware or OS must keep the cache *coherent*.
""")

q("A", 2, "Explain *buffering*, *caching* and *spooling* with one example each. Then explain blocking, non-blocking "
          "and asynchronous I/O.",
  """
| | Buffer | Cache | Spool |
|---|---|---|---|
| Holds | data in transit | a copy of data kept elsewhere | whole jobs for one device |
| Where | main memory | main memory | disk |
| Why | speed or size mismatch | faster repeat access | share a dedicated device |
| Example | keyboard line buffer | Linux page cache | print queue (CUPS) |

A buffer may hold the *only* copy of the data; a cache never does. One memory area can be both: the Linux page
cache buffers writes and caches reads.

- *Blocking* I/O: the call returns only when the data is there; the process sleeps. Default `read()`.
- *Non-blocking* I/O: the call returns at once with whatever is ready (maybe 0 bytes). `O_NONBLOCK`, `select()`.
- *Asynchronous* I/O: the call returns at once; the OS tells the process later (signal, callback, completion queue)
  that the transfer is done. Linux `io_uring`, POSIX `aio`.
""")

q("A", 2, "Compare a *hard link* and a *symbolic link*. What happens to each when the original name is deleted? "
          "Why does a general-graph directory need garbage collection?",
  """
| | Hard link (`ln a b`) | Symbolic link (`ln -s a b`) |
|---|---|---|
| What it is | a second directory entry for the same inode | a small file that holds a path name |
| Own inode | no (link count goes 1 → 2) | yes (type `l` in `ls -l`) |
| Original deleted | data stays; link count 2 → 1 | the link *dangles* (points to nothing) |
| Across file systems | no | yes |
| To a directory | no (would allow cycles) | yes |

In an acyclic graph a *reference count* is enough: when it reaches 0, nobody can reach the file. In a general
graph a directory can link back to an ancestor. Then a group of directories can be unreachable from the root
while each still has a count above 0 (they point to each other). Only a *garbage collector*, which marks every
node it can reach from the root and frees the rest, can find them.
""")

# ======================= Part B =======================
CPU_HZ, POLL_CYC = 500e6, 400
mouse_pc = 100 * 30 * POLL_CYC / CPU_HZ
floppy_pc = 100 * (50e3 / 2) * POLL_CYC / CPU_HZ
disk_pc = 100 * (4e6 / 16) * POLL_CYC / CPU_HZ
irq_pc = 100 * (4e6 / 16) * 500 / CPU_HZ
dma_pc = 100 * (4e6 / 8e3) * 1500 / CPU_HZ
assert (round(mouse_pc, 4), floppy_pc, disk_pc, irq_pc, round(dma_pc, 2)) == (0.0024, 2.0, 20.0, 25.0, 0.15)
q("B", 2, f"""A CPU runs at **500 MHz**. One poll costs **400 cycles**.
(a) Find the CPU share used by polling a mouse 30 times per second, a floppy disk (50 KB/s, 2-byte units) and a
hard disk (4 MB/s, 16-byte units). (b) The disk instead raises an interrupt per 16 bytes, at 500 cycles each. Find
the share. (c) With DMA, set-up costs 1000 cycles and the completion interrupt 500 cycles; one DMA moves 8 KB. Find
the share. Use decimal units (1 KB = 1000 B).""",
  f"""
Rule: polls per second = rate / unit size; CPU share = polls × cycles per poll / cycles per second.

| Device | Polls per second | Cycles per second | CPU share |
|---|---|---|---|
| Mouse | 30 | 30 × 400 = 12,000 | 12,000 / 500 M = {mouse_pc:g} % |
| Floppy | 50,000 / 2 = 25,000 | 25,000 × 400 = 10 M | {floppy_pc:g} % |
| Hard disk | 4,000,000 / 16 = 250,000 | 250,000 × 400 = 100 M | *{disk_pc:g} %* |

(b) Interrupts: 250,000 × 500 = 125 M cycles per second → 125 / 500 = *{irq_pc:g} %*. This is worse than polling
while the disk is busy, but it costs nothing while the disk is idle; polling costs 20 % all the time.

(c) DMA: 4,000,000 / 8,000 = 500 transfers per second; each costs 1000 + 500 = 1500 cycles;
500 × 1500 = 750,000 cycles → 0.75 / 500 = *{dma_pc:g} %*. DMA is more than 100 times cheaper.

Check-yourself variant: 1 GHz CPU, 2 MB/s device, 4-byte units, 250 cycles per poll: 2,000,000 / 4 = 500,000 polls;
× 250 = 125 M cycles of 1000 M = 12.5 %.
""")

cases = [(10, 6, 1, 100), (8, 12, 2, 50)]
buf = [(n * (t + c), n * (max(t, c) + m), n * max(t, c)) for t, c, m, n in cases]
assert buf == [(1600, 1100, 1000), (1000, 700, 600)]
q("B", 2, """A process reads blocks from a device and works on each block. *T* = time to input one block, *C* = time to
process it, *M* = time to copy it from the system buffer to the process. Find the total time with no buffer, a single
buffer and a double buffer for (a) T = 10 ms, C = 6 ms, M = 1 ms, 100 blocks; (b) T = 8 ms, C = 12 ms, M = 2 ms,
50 blocks.""",
  f"""
Per block (Stallings 11.4): no buffer *T + C*; single buffer *max(T, C) + M* (the next input overlaps the processing,
but the copy does not); double buffer *max(T, C)* (the device fills one buffer while the process uses the other).

| Case | No buffer | Single buffer | Double buffer |
|---|---|---|---|
| (a) T 10, C 6, M 1, 100 blocks | 100 × 16 = {buf[0][0]} ms | 100 × (10 + 1) = {buf[0][1]} ms | 100 × 10 = *{buf[0][2]} ms* |
| (b) T 8, C 12, M 2, 50 blocks | 50 × 20 = {buf[1][0]} ms | 50 × (12 + 2) = {buf[1][1]} ms | 50 × 12 = *{buf[1][2]} ms* |

In (a) the device is the slow part (T > C), so double buffering runs at device speed. In (b) the process is the
slow part (C > T), so double buffering runs at processing speed and the device waits.
""")

ts, rpm, spt, sect = 4, 7500, 500, 512
rev, lat = 60000 / rpm, 60000 / rpm / 2
x1 = rev / spt
seq = (ts + lat + rev) + 4 * (lat + rev)
rnd = 2500 * (ts + lat + x1)
assert (rev, lat, round(x1, 3), seq, round(rnd)) == (8, 4, 0.016, 64, 20040)
q("B", 2, f"""A disk has average seek time **{ts} ms**, turns at **{rpm} rpm** and has **{spt} sectors of {sect} B** per track.
(a) Find the time to read one random sector and one whole track. (b) A file of 2500 sectors fills 5 adjacent tracks.
Find the time to read it sequentially and the time if its sectors were spread at random. (c) At 3600 rpm and at
12000 rpm, find the average rotational latency.""",
  f"""
(a) One turn = 60,000 ms / {rpm} = {rev:g} ms. Average *rotational latency* = half a turn = {lat:g} ms.
Transfer of one sector = {rev:g} / {spt} = {x1:.3f} ms.
Random sector: *access time* = seek + latency + transfer = {ts} + {lat:g} + {x1:.3f} = *{ts + lat + x1:.3f} ms*.
Whole track: {ts} + {lat:g} + {rev:g} (one full turn) = *{ts + lat + rev:g} ms*.

(b) Sequential: first track {ts} + {lat:g} + {rev:g} = {ts + lat + rev:g} ms; the other 4 tracks need no seek (adjacent),
so 4 × ({lat:g} + {rev:g}) = {4 * (lat + rev):g} ms. Total = *{seq:g} ms*.
Random: 2500 × ({ts} + {lat:g} + {x1:.3f}) = 2500 × {ts + lat + x1:.3f} = *{rnd:,.0f} ms ≈ {rnd / 1000:.2f} s*:
{rnd / seq:.0f} times slower. Placement on the disk matters; this is why contiguous allocation and defragmentation
help a hard disk.

(c) 3600 rpm: 60,000 / 3600 = {60000 / 3600:.1f} ms per turn → latency {60000 / 3600 / 2:.1f} ms.
12000 rpm: 60000 / 12000 = 5 ms → latency 2.5 ms.
""")
assert 60000 / 12000 / 2 == 2.5

cap = 16 * 2048 * 256 * 512
assert cap == 2 ** 32 and 8 * 1024 * 128 * 1024 == 2 ** 30
q("B", 2, """(a) A disk has 8 platters (16 surfaces), 2048 tracks per surface, 256 sectors per track and 512 B per sector.
Find its capacity, the number of bits in a sector address, and the data rate at 7200 rpm.
(b) Do the same capacity and address calculation for 8 surfaces, 1024 tracks, 128 sectors per track, 1 KB sectors.""",
  f"""
(a) Capacity = surfaces × tracks × sectors × bytes = 16 × 2048 × 256 × 512 = 2^4 × 2^11 × 2^8 × 2^9 = 2^32 B = *4 GB*.
Number of sectors = 2^32 / 2^9 = 2^23, so a sector address needs *23 bits*.
One track holds 256 × 512 = 131,072 B = 128 KB. 7200 rpm = 120 turns per second.
Data rate = 128 KB × 120 = *15,360 KB/s* ≈ 15 MB/s.

(b) 8 × 1024 × 128 × 1 KB = 2^3 × 2^10 × 2^7 × 2^10 = 2^30 B = *1 GB*. Sectors = 2^30 / 2^10 = 2^20 → *20 bits*.
""")

Q, HEAD = [98, 183, 37, 122, 14, 124, 65, 67], 53
dirs_t = {"fcfs": True, "sstf": True, "scan": False, "cscan": True, "look": False, "clook": True}
tot_t, ans_t = sched_answer(Q, HEAD, dirs_t)
assert tot_t == {"fcfs": 640, "sstf": 236, "scan": 236, "cscan": 382, "look": 208, "clook": 322}
q("B", 2, """A disk has 200 cylinders (0 to 199). The head is at **53**. The queue is **98, 183, 37, 122, 14, 124, 65, 67**.
Find the total head movement for FCFS, SSTF, SCAN, C-SCAN, LOOK and C-LOOK. For SCAN and LOOK the head moves toward 0
first; for C-SCAN and C-LOOK it moves toward 199. (This is the teacher's question.)""",
  ans_t + """

Notes:

- SCAN goes to the disk end (0) before it turns; LOOK turns at the last request (14).
- The C-SCAN and C-LOOK totals include the return jump (199 → 0 is 199; 183 → 14 is 169). Some books leave the
  return out (C-SCAN 183, C-LOOK 153): state your rule in the exam.
- Some printed notes give FCFS = 532. That sum leaves out the move 122 → 14 (108 cylinders); 532 + 108 = 640.
""")

PQ, PH = [82, 170, 43, 140, 24, 16, 190], 50
tot_p, ans_p = sched_answer(PQ, PH, {a: True for a in LABEL})
assert tot_p == {"fcfs": 642, "sstf": 208, "scan": 332, "cscan": 391, "look": 314, "clook": 341}
q("B", 2, """Cylinders 0 to 199, head at **50**, moving toward 199. Queue: **82, 170, 43, 140, 24, 16, 190**.
Find the total head movement and the average seek length (total / number of requests) for all six algorithms.
Which one is best here?""",
  ans_p + f"""

*SSTF* is best here ({tot_p['sstf']}), because the three low requests (43, 24, 16) are close to the head and are served
first; then the arm sweeps up once. SSTF can still starve far requests under heavy load.
""")

Q3, H3, PREV3, HI3 = [2069, 1212, 2296, 2800, 544, 1618, 356, 1523, 4965, 3681], 2150, 1805, 4999
up3 = H3 > PREV3
tot_3, ans_3 = sched_answer(Q3, H3, {a: up3 for a in LABEL}, hi=HI3)
assert up3 and tot_3 == {"fcfs": 13011, "sstf": 7586, "scan": 7492, "cscan": 9917, "look": 7424, "clook": 9137}
q("B", 3, """A disk has **5000 cylinders** (0 to 4999). The head is at **2150**; the request before it was at **1805**.
Queue (FIFO order): **2069, 1212, 2296, 2800, 544, 1618, 356, 1523, 4965, 3681**. Find the total head movement for all
six algorithms. If the arm needs 0.1 ms per cylinder, how long does the best algorithm spend seeking?""",
  f"""
Direction: the last request was at 1805 and the head is now at 2150 > 1805, so the arm is moving *up* (toward 4999).

{ans_3}

Best: *LOOK*, {tot_3['look']:,} cylinders × 0.1 ms = *{tot_3['look'] * 0.1:,.1f} ms*. SCAN is 68 more
(it goes on from 4965 to the end 4999 and back: 2 × 34 = 68). These totals match Silberschatz 9th ed., exercise 10.11.
""")
assert tot_3["scan"] - tot_3["look"] == 68

BS, PS = 4096, 4
ppb = BS // PS
sz = [12 * BS, ppb * BS, ppb ** 2 * BS, ppb ** 3 * BS]
ppb1 = 1024 // 4
sz1 = (12 + ppb1 + ppb1 ** 2 + ppb1 ** 3) * 1024
assert (ppb, sum(sz)) == (1024, 4402345721856) and sz1 == 17247252480
q("B", 2, """A UNIX *inode* has 12 direct pointers and one single, one double and one triple indirect pointer.
Find the largest file size for (a) 4 KB blocks and 4-byte pointers; (b) 1 KB blocks and 4-byte pointers.""",
  f"""
Pointers per index block = block size / pointer size.

(a) 4096 / 4 = *1024 pointers*.

| Part | Blocks | Bytes |
|---|---|---|
| 12 direct | 12 | 12 × 4 KB = 48 KB |
| single indirect | 1024 | 1024 × 4 KB = 4 MB |
| double indirect | 1024² = 1,048,576 | 4 GB |
| triple indirect | 1024³ = 1,073,741,824 | 4 TB |
| Total | | {sum(sz):,} B ≈ *4 TB* |

(b) 1024 / 4 = *256 pointers*. Total = (12 + 256 + 256² + 256³) × 1 KB = (12 + 256 + 65,536 + 16,777,216) KB
= 16,843,020 KB = {sz1:,} B ≈ *16 GB*.

The triple-indirect part is almost all of the total. In practice other limits (32-bit size fields) may be smaller.
""")

OFF = 5_000_000
lim_d, lim_s = 12 * BS, 12 * BS + ppb * BS
rel = OFF - lim_s
blk, byte = divmod(rel, BS)
i1, i2 = divmod(blk, ppb)
FILE = 100 * 2 ** 20
nblk = FILE // BS
rest = nblk - 12 - ppb
singles = math.ceil(rest / ppb)
idx = 1 + 1 + singles
assert (lim_d, lim_s, rel, blk, byte, i1, i2) == (49152, 4243456, 756544, 184, 2880, 0, 184)
assert (nblk, rest, singles, idx) == (25600, 24564, 24, 26)
q("B", 3, """Same inode with 4 KB blocks and 4-byte pointers. (a) Which pointer is used to reach byte offset
**5,000,000** of a file? Give the index entries and the offset in the data block. How many disk reads are needed if
the inode is already in memory? (b) How many index blocks does a **100 MB** file need?""",
  f"""
(a) The 12 direct blocks cover bytes 0 to {lim_d - 1:,} (12 × 4096 = {lim_d:,}).
The single indirect block covers the next 1024 × 4096 = 4,194,304 bytes, up to byte {lim_s - 1:,}.
5,000,000 > {lim_s - 1:,}, so the byte is in the *double indirect* part.

- Offset inside the double-indirect part = 5,000,000 − {lim_s:,} = {rel:,}.
- Data block number inside that part = {rel:,} div 4096 = *{blk}*, offset in the block = {rel:,} mod 4096 = *{byte:,}*.
- Entry in the double-indirect block = {blk} div 1024 = *{i1}*; entry in that single-indirect block = {blk} mod 1024 = *{i2}*.

Disk reads: the double-indirect block, then the single-indirect block, then the data block = *3 reads*.

(b) 100 MB = 104,857,600 B → 104,857,600 / 4096 = {nblk:,} data blocks.
12 are direct; 1024 use the single-indirect block; {nblk:,} − 12 − 1024 = {rest:,} use the double-indirect part.
They need ⌈{rest:,} / 1024⌉ = {singles} single-level index blocks under the double-indirect block.
Index blocks = 1 (single) + 1 (double) + {singles} = *{idx}*, that is {idx} × 4 KB = {idx * 4} KB of overhead (about 0.1 %).
""")

LA, BLK = 2000, 512
CSTART, LINK, IDX = 14, [9, 16, 1, 10, 25], [9, 16, 1, 10, 25]
lq, lr = divmod(LA, BLK)
kq, kr = divmod(LA, BLK - 4)
assert (lq, lr, kq, kr, CSTART + lq, LINK[kq], IDX[lq]) == (3, 464, 3, 476, 17, 10, 10)
q("B", 2, f"""Blocks are **{BLK} B**. A process asks for logical byte **{LA}** of a file. Find the physical block and the
offset in it when the file is stored with (a) contiguous allocation starting at block {CSTART}; (b) linked allocation
with chain 9 → 16 → 1 → 10 → 25 and a 4-byte pointer at the start of each block; (c) indexed allocation with index
block entries 9, 16, 1, 10, 25. How many disk reads does each need (directory entry in memory)?""",
  f"""
(a) *Contiguous*: Q = {LA} div {BLK} = {lq}, R = {LA} mod {BLK} = {lr}. Physical block = start + Q = {CSTART} + {lq} =
*{CSTART + lq}*, offset *{lr}*. 1 disk read.

(b) *Linked*: each block holds {BLK} − 4 = {BLK - 4} data bytes. Q = {LA} div {BLK - 4} = {kq}, R = {LA} mod {BLK - 4} = {kr}.
Follow Q = {kq} links from the first block: 9 → 16 → 1 → *{LINK[kq]}* (the 4th block). Offset = R + 4 (skip the
pointer) = *{kr + 4}*. 4 disk reads (one per block on the chain).

(c) *Indexed*: Q = {LA} div {BLK} = {lq}, R = {lr}. Entry {lq} of the index block (counting from 0) = *{IDX[lq]}*,
offset *{lr}*. 2 disk reads (index block, then data block), or 1 if the index block is cached.
""")

fat16 = 2 ** 16 * 32 * 1024
fat32_n = 32 * 2 ** 30 // 4096
assert fat16 == 2 * 2 ** 30 and fat32_n == 2 ** 23 and fat32_n * 4 == 32 * 2 ** 20
q("B", 2, """(a) FAT16 has 16-bit entries and clusters of at most 32 KB. Find the largest volume.
(b) A 32 GB FAT32 volume uses 4 KB clusters and 4-byte FAT entries. Find the size of one FAT and of the two copies.
(c) Why can FAT32 not store a 5 GB video file?""",
  f"""
(a) 16-bit entries → at most 2^16 = 65,536 clusters (a few values are reserved). 2^16 × 32 KB = 2^16 × 2^15 B = 2^31 B
= *2 GB*.

(b) Clusters = 32 GB / 4 KB = 2^35 / 2^12 = 2^23 = {fat32_n:,}. One FAT = 2^23 × 4 B = 2^25 B = *32 MB*.
FAT keeps two copies for safety → *64 MB*. The OS caches the FAT in memory so that following a chain is fast.

(c) The directory entry stores the file size in a *32-bit* field, so the largest file is 2^32 − 1 B = 4 GB − 1 B.
Use exFAT or NTFS for larger files.
""")

nb16 = 16 * 2 ** 30 // 512
words = [0x00000000, 0x00000000, 0x00F00000]
z = next(i for i, w in enumerate(words) if w)
off = format(words[z], "032b").index("1")
first = 32 * z + off
N, D = 2 ** 40 // 4096, 32
assert (nb16, nb16 // 8, nb16 // 8 // 512, first, N // D) == (2 ** 25, 4 * 2 ** 20, 8192, 72, 2 ** 23)
q("B", 3, """(a) A 16 GB disk has 512-byte blocks. How large is its *bit vector* (in bytes and in disk blocks)?
(b) A bitmap (1 = free) starts with the 32-bit words 0x00000000, 0x00000000, 0x00F00000 (bit 0 = leftmost bit of
word 0). Find the first free block. (c) A 1 TB disk has 4 KB blocks and 32-bit block numbers. When does a free
*list* (one 32-bit number per free block) take less space than the bitmap?""",
  f"""
(a) Blocks = 16 GB / 512 B = 2^34 / 2^9 = 2^25. One bit per block → 2^25 bits = 2^22 B = *4 MB*.
In disk blocks: 4 MB / 512 B = *8192 blocks*.

(b) Skip the words that are 0 (no free block in them): words 0 and 1, so 2 × 32 = 64 blocks.
Word 2 = 0x00F00000 = `{format(words[2], '032b')}`; its first 1 bit is at offset {off} from the left.
First free block = 32 × (number of zero words) + offset = 32 × 2 + {off} = *{first}*.

(c) Blocks N = 1 TB / 4 KB = 2^40 / 2^12 = 2^28. Bitmap = N bits = 2^28 bits = 32 MB (fixed).
A list of F free blocks = F × 32 bits. The list is smaller when F × 32 < 2^28, that is F < 2^23 = *8,388,608 free
blocks*: less than 1/32 = 3.125 % of the disk free (32 GB). On a nearly full disk the list is smaller; on an
empty disk the bitmap wins by far.
""")

cap_r = {"RAID 0": 24, "RAID 1 (2 disks)": 4, "RAID 5": 20, "RAID 6": 16, "RAID 10": 12}
assert cap_r == {"RAID 0": 6 * 4, "RAID 1 (2 disks)": 4, "RAID 5": 5 * 4, "RAID 6": 4 * 4, "RAID 10": 6 * 4 // 2}
D1, D2, D3 = 0b10110010, 0b01101100, 0b11100001
P = D1 ^ D2 ^ D3
assert P == 0b00111111 and D1 ^ D3 ^ P == D2
MTTF, MTTR = 100_000, 10
mttdl = MTTF ** 2 / (2 * MTTR)
assert mttdl == 5e8 and round(mttdl / 8760) == 57078 and MTTF / 100 == 1000
q("B", 3, """(a) You have **six 4 TB disks**. Find the usable capacity and the number of disk failures survived for
RAID 0, RAID 5, RAID 6 and RAID 10 (and RAID 1 with two of the disks).
(b) A RAID 5 stripe holds data D1 = 10110010, D2 = 01101100, D3 = 11100001. Find the parity. Disk 2 fails: rebuild D2.
(c) A disk has MTTF = 100,000 hours. With 100 disks, how often does one fail? For a mirrored pair with a 10-hour
repair time, find the mean time to data loss (MTTF² / (2 × MTTR)).""",
  f"""
(a)

| Level | Usable formula | Usable | Efficiency | Survives |
|---|---|---|---|---|
| RAID 0 | n × size | 6 × 4 = *24 TB* | 100 % | no failure |
| RAID 1 (2 disks) | size | *4 TB* | 50 % | 1 disk |
| RAID 5 | (n − 1) × size | 5 × 4 = *20 TB* | 83 % | 1 disk |
| RAID 6 | (n − 2) × size | 4 × 4 = *16 TB* | 67 % | 2 disks |
| RAID 10 | n / 2 × size | 3 × 4 = *12 TB* | 50 % | 1 per mirrored pair |

(b) Parity = D1 XOR D2 XOR D3:

```
D1      1 0 1 1 0 0 1 0
D2      0 1 1 0 1 1 0 0
D1^D2   1 1 0 1 1 1 1 0
D3      1 1 1 0 0 0 0 1
P       0 0 1 1 1 1 1 1
```

Rebuild: D2 = D1 XOR D3 XOR P = 10110010 XOR 11100001 XOR 00111111 = *01101100*, the lost data. XOR works because
x XOR x = 0.

(c) 100 disks: one failure every 100,000 / 100 = *1000 hours* (about 42 days). Mirrored pair: MTTDL =
100,000² / (2 × 10) = 10^10 / 20 = *5 × 10^8 hours* ≈ {mttdl / 8760:,.0f} years. Real failures are not independent
(same batch, same power fault), so the real value is lower; RAID never replaces backups.
""")

PERMS = {"rwxr-xr-x": "755", "rw-r--r--": "644", "rwx------": "700", "rw-r-----": "640", "rwxrwxr-x": "775"}


def octal(p):
    return "".join(str(sum(v for ch, v in zip(p[i:i + 3], (4, 2, 1)) if ch != "-")) for i in (0, 3, 6))


assert all(octal(p) == o for p, o in PERMS.items())
assert (0o666 & ~0o022, 0o777 & ~0o022, 0o666 & ~0o027) == (0o644, 0o755, 0o640)
rows = "\n".join(f"| `{p}` | " + " | ".join(
    "+".join(str(v if ch != "-" else 0) for ch, v in zip(p[i:i + 3], (4, 2, 1))) + f" = {octal(p)[i // 3]}"
    for i in (0, 3, 6)) + f" | *{octal(p)}* |" for p in PERMS)
q("B", 1, """(a) Write the octal `chmod` number for: `rwxr-xr-x`, `rw-r--r--`, `rwx------`, `rw-r-----`, `rwxrwxr-x`.
(b) What does `chmod 750 run.sh` give? (c) With `umask 022`, which permissions do new files and directories get?
And with `umask 027`?""",
  f"""
(a) Each class (owner, group, others) is three bits: r = 4, w = 2, x = 1. Add the bits that are set.

| Bits | Owner | Group | Others | chmod |
|---|---|---|---|---|
{rows}

(b) 7 = 4 + 2 + 1 = `rwx`, 5 = 4 + 1 = `r-x`, 0 = `---` → `rwxr-x---`: the owner can do everything, the group can
read and run, others nothing.

(c) The *umask* removes bits from the default 666 (files) or 777 (directories).
umask 022: files 666 − 022 = *644* (`rw-r--r--`), directories 777 − 022 = *755* (`rwxr-xr-x`).
umask 027: files *640* (`rw-r-----`), directories *750*. (Strictly it is "AND NOT", not subtraction; for these
values the result is the same.)
""")

# ======================= Part C =======================
q("C", 3, """You run (a) a database server with one large hard disk under heavy load and (b) a laptop with an NVMe SSD.
Which disk-scheduling algorithm would you choose for each, and why? Discuss total movement, fairness (starvation),
uniform wait and what Linux offers.""",
  """
(a) *Hard disk, heavy load.* Seek time is the main cost, so the scheduler must reorder requests by cylinder.

- FCFS is fair but the arm swings wildly: worst total movement.
- SSTF gives a small total, but under heavy load new requests near the head keep arriving and a far request can
  *starve*.
- SCAN / LOOK serve every cylinder in each sweep: no starvation; requests in the middle wait less than those at the
  edges.
- C-SCAN / C-LOOK sweep one way only, so the wait is the most *uniform*. A good choice for a busy server.
- Linux: *mq-deadline* sorts requests by sector (like LOOK) and gives each request a deadline (reads about 500 ms),
  so nothing starves. Choose mq-deadline (or BFQ if fairness between processes matters more than throughput).

(b) *NVMe SSD.* There is no arm and no rotation, so access time is about the same for every block. Reordering by
block number saves nothing and costs CPU time. NVMe also has many deep hardware queues. Choose *FCFS*: in Linux the
scheduler `none`.
""")

q("C", 3, """Creating a file changes three places on disk: the inode, the free-space bitmap and the directory entry.
(a) What can go wrong if the power fails between these writes? (b) How does `fsck` repair it, and why is it slow?
(c) Explain how a *journaling* file system (ext4, NTFS) avoids the problem. Write the steps.""",
  """
(a) The three writes are not *atomic*. Examples: the bitmap says the block is used but no inode points to it (lost
space); the directory entry points to an inode that was never written (a broken file); an inode is marked used but
no directory names it (an orphan).

(b) `fsck` (file-system check) runs at boot after a crash. It reads every inode, every directory and the bitmap,
and makes them agree: it frees lost blocks, moves orphans to `lost+found`, fixes link counts. It must read the
*whole* file system, so on a large disk it can take hours.

(c) *Journaling* (write-ahead logging), steps:

1. Write a description of all changes (inode, bitmap, directory) to the *journal*, a reserved area on disk.
2. Write a *commit* record. Now the transaction counts as done.
3. Write the changes to their real places (*checkpoint*).
4. Free the journal entry.

After a crash the OS reads only the journal: committed transactions are *replayed* (step 3 again), uncommitted
ones are dropped. Recovery takes seconds. ext4 by default journals only metadata ("ordered" mode: data blocks are
written before the metadata commit); NTFS also journals metadata.
""")

# ======================= write Markdown =======================
assert 12 <= len(Qs) <= 20, len(Qs)
md = ["# Unit 6 Assignment: I/O, File and Disk Management",
      "PCC-IT503 Operating Systems, B.Tech IT Semester 3. Part A: concepts; Part B: numericals and tracing; "
      "Part C: long and design questions. Every number below is computed and checked by `assignments/unit6.py`.", ""]
heads = {"A": "Part A: short concept questions", "B": "Part B: numericals and tracing", "C": "Part C: long and design questions"}
for part in "ABC":
    md += [f"## {heads[part]}", ""]
    k = 0
    for p, level, ques, ans in Qs:
        if p != part:
            continue
        k += 1
        md += [f"### {part}{k}. {lvl(level)}", "", ques, "", '<div class="ans" markdown="1">', "", "**Solution.**", "", ans, "",
               "</div>", ""]
OUT.write_text("\n".join(md))
print(f"{OUT}: {len(Qs)} questions")
render(OUT)
