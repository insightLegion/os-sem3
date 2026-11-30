# Unit 5 Assignment: Memory Management

PCC-IT503 Operating Systems | B.Tech IT, Semester 3 | 20 questions, easy to hard, with full solutions

How to use this sheet: try each question first, then read the solution under it. Every number here is computed and
checked by `assignments/unit5.py`. Units: KB = 2^10 bytes, MB = 2^20 bytes, GB = 2^30 bytes; memory is byte-addressable
unless the question says otherwise.

## Part A: Concepts

### A1. Logical and physical addresses <span class="lvl">Easy</span>

Define *logical address* and *physical address*. Which hardware maps one to the other? At which binding time are they different?

<div class="ans" markdown="1">
- A *logical address* (virtual address) is the address the CPU makes when a program runs. The program sees only this address.
- A *physical address* is the address the memory unit sees, the value loaded into the memory-address register.
- The *MMU* (Memory Management Unit) maps them at run time. In the simplest MMU, physical = *relocation register* + logical.
  Example: 14000 + 346 = 14346.
- Compile-time and load-time binding give the same logical and physical addresses. *Execution-time binding* gives different
  addresses, because the process can move while it runs.
</div>

### A2. Fragmentation <span class="lvl">Easy</span>

What are internal and external fragmentation? Where does each one occur? Can we remove them completely?

<div class="ans" markdown="1">
- *Internal fragmentation*: unused space **inside** an allocated block. The block is bigger than the request.
  It occurs with fixed partitions and in the last page of a process under paging.
- *External fragmentation*: free memory **between** blocks. The total is enough, but no single hole is big enough.
  It occurs with variable partitions and segmentation.
- External fragmentation can be removed completely: use *paging* (any frame fits any page) or *compaction*.
- Internal fragmentation cannot be removed under paging. We can make it smaller with a smaller page size
  (on average half a page is lost per process).
- Exam trap: variable partitions have no internal fragmentation, unless the OS rounds each request up to a block size.
</div>

### A3. Page fault <span class="lvl">Easy</span>

What is a page fault? List the steps the OS takes to handle it.

<div class="ans" markdown="1">
A *page fault* is a reference to a page that is valid but **not in memory** now. It is a normal event, not an error.

1. The process references the page. The entry has the *valid-invalid bit* = i, so the hardware traps to the OS.
2. The OS checks its table. If the address is illegal, it ends the process. If it is legal, the page is on disk.
3. The OS finds a *free frame*. If there is none, a page-replacement algorithm chooses a *victim* (a *dirty* victim is written out first).
4. The OS starts a disk read of the page into the frame. The CPU runs other processes meanwhile.
5. When the read is complete, the OS updates the page table and sets the bit to v.
6. The instruction that caused the fault is *restarted*.
</div>

### A4. Locality, demand paging and the dirty bit <span class="lvl m">Medium</span>

Explain *locality of reference*. Why does it make demand paging work? What does the *dirty bit* save?

<div class="ans" markdown="1">
- *Temporal locality*: a location used now is likely to be used again soon (a loop). *Spatial locality*: nearby
  locations are likely to be used soon (an array, sequential code).
- A program uses a small set of pages (its *locality*) at a time. *Demand paging* loads a page only when it is used,
  so only the current locality must be in RAM. Page faults are rare, and the program runs nearly at full speed.
- The *dirty bit* (modify bit, M) is set by the hardware when a page is written. When the victim is clean, the copy on
  disk is still correct, so the OS does not write it back. This saves one disk write for each clean victim: up to half the page I/O.
</div>

## Part B: Numericals and tracing

### B1. Memory and address size (teacher's numericals 1, 2) <span class="lvl">Easy</span>

(a) An address has 22 bits and the memory is 2-byte addressable. Find the memory size.

(b) A memory of 16 GB is 4-byte addressable. How many address bits are needed?

<div class="ans" markdown="1">
(a) Locations = 2^22. Size = 2^22 × 2 B = 2^23 B = **8 MB**.

(b) 2^n × 4 B = 16 GB = 2^34 B, so 2^n = 2^34 / 2^2 = 2^32 and **n = 32 bits**.
</div>

### B2. Fixed partitions: first, best and worst fit (teacher's numerical 9) <span class="lvl">Easy</span>

Six fixed partitions of 200, 400, 600, 500, 300 and 250 KB (in this order). Processes of 357, 210, 468 and 491 KB arrive
in this order. Each partition holds one process. Allocate them with first fit, best fit and worst fit, and find the
internal fragmentation.

<div class="ans" markdown="1">
| Process | Size (KB) | First fit | Best fit | Worst fit |
|---|---|---|---|---|
| P1 | 357 | M2 (400) | M2 (400) | M3 (600) |
| P2 | 210 | M3 (600) | M6 (250) | M4 (500) |
| P3 | 468 | M4 (500) | M4 (500) | waits |
| P4 | 491 | waits | M3 (600) | waits |

- *First fit*: P1 → M2 (400, the first partition ≥ 357); P2 → M3 (600; M1 = 200 is too small); P3 → M4 (500).
  No free partition ≥ 491 is left, so P4 waits.
- *Best fit*: P1 → M2 (400, the smallest ≥ 357); P2 → M6 (250); P3 → M4 (500); P4 → M3 (600). All four are placed.
- *Worst fit*: P1 → M3 (600), P2 → M4 (500). The largest free partition is now M2 (400) < 468, so P3 and P4 wait.
- Internal fragmentation (partition − process, summed): first **465 KB**, best **224 KB**,
  worst **533 KB**.
</div>

### B3. Variable partitions with shrinking holes (Lab 5, program 1) <span class="lvl m">Medium</span>

Holes of 100, 500, 200, 300 and 600 KB (blocks B1 to B5). Requests of 212, 417, 112 and 426 KB arrive in this order.
After an allocation, the rest of the hole stays free. Use first fit, next fit, best fit and worst fit.

<div class="ans" markdown="1">
| Process | Size | First fit | Next fit | Best fit | Worst fit |
|---|---|---|---|---|---|
| P1 | 212 | B2 | B2 | B4 | B5 |
| P2 | 417 | B5 | B5 | B2 | B2 |
| P3 | 112 | B2 | B5 | B3 | B5 |
| P4 | 426 | waits | waits | B5 | waits |
| Holes left |  | 100 176 200 300 183 | 100 288 200 300 71 | 100 83 88 88 174 | 100 83 200 300 276 |

Best fit, step by step (the hole chosen at each step is in bold):

| Step | B1 | B2 | B3 | B4 | B5 |
|---|---|---|---|---|---|
| start | 100 | 500 | 200 | 300 | 600 |
| P1 = 212 | 100 | 500 | 200 | **88** | 600 |
| P2 = 417 | 100 | **83** | 200 | 88 | 600 |
| P3 = 112 | 100 | 83 | **88** | 88 | 600 |
| P4 = 426 | 100 | 83 | 88 | 88 | **174** |

- *First fit* scans from B1 each time: 212 → B2 (500 → 288), 417 → B5 (600 → 183), 112 → B2 (288 → 176). No hole ≥ 426 is left.
- *Next fit* starts where the last search stopped: 212 → B2; from B2: 417 → B5; from B5: 112 → B5 (183 → 71);
  from B5 the search wraps round and finds no hole ≥ 426.
- *Best fit* places all four and leaves the smallest pieces. *Worst fit* breaks up the big holes early, so 426 KB waits.
- The lab's C program gives the same first, best and worst fit results.
</div>

### B4. The buddy system <span class="lvl m">Medium</span>

A 1 MB block is managed with the buddy system. The requests are: A = 100 KB, B = 240 KB, C = 64 KB, D = 256 KB, release B,
release A, E = 75 KB, release C, release E, release D. Show memory after each step and the internal fragmentation of A to E.

<div class="ans" markdown="1">
Each request gets the smallest power of 2 that is large enough: 100 → 128, 240 → 256, 64 → 64, 256 → 256, 75 → 128.
A block is split into two *buddies* until it is the right size. On release, a free block joins its buddy (address XOR size) if the buddy is free.

| Step | Memory from address 0 (KB) |
|---|---|
| start | free 1024 |
| request A = 100 KB | **A** 128, free 128, free 256, free 512 |
| request B = 240 KB | **A** 128, free 128, **B** 256, free 512 |
| request C = 64 KB | **A** 128, **C** 64, free 64, **B** 256, free 512 |
| request D = 256 KB | **A** 128, **C** 64, free 64, **B** 256, **D** 256, free 256 |
| release B | **A** 128, **C** 64, free 64, free 256, **D** 256, free 256 |
| release A | free 128, **C** 64, free 64, free 256, **D** 256, free 256 |
| request E = 75 KB | **E** 128, **C** 64, free 64, free 256, **D** 256, free 256 |
| release C | **E** 128, free 128, free 256, **D** 256, free 256 |
| release E | free 512, **D** 256, free 256 |
| release D | free 1024 |

Internal fragmentation: A 28, B 16, C 0, D 0, E 53 KB.
For A to D together: **44 KB**. At the end all buddies join again into one 1024 KB block.
</div>

### B5. Page-table size and optimal page size (teacher's numericals 3 to 8) <span class="lvl m">Medium</span>

(a) 32-bit logical addresses, 4 KB pages, 4-byte entries: find the page-table size.

(b) 64 MB physical memory, 32-bit virtual addresses, 4 KB pages: find the approximate page-table size.

(c) 32-bit virtual, 30-bit physical addresses, 4 KB pages, 32-bit entries: how many bits are left for protection and other information?

(d) Find the optimal page size for: 4 KB space with 8-byte entries; 16 MB with 2-byte entries; 256 GB with 32-byte entries.

<div class="ans" markdown="1">
(a) Entries = 2^32 / 2^12 = 2^20. Size = 2^20 × 4 B = **4 MB**.

(b) Physical address = log2(64 MB) = 26 bits. Offset = 12 bits. Frame number = 26 − 12 = **14 bits** ≈ 2 bytes.
Entries = 2^32 / 2^12 = 2^20. Size ≈ 2^20 × 2 B = **2 MB**.

(c) Frames = 2^30 / 2^12 = 2^18, so the frame number needs 18 bits. Bits left = 32 − 18 = **14 bits**.

(d) *Optimal page size* p = √(2 × S × e). The overhead is S·e/p (page table) + p/2 (half a page lost):
the derivative is zero at p = √(2Se).

| S | e | 2Se | p |
|---|---|---|---|
| 4 KB | 8 B | 2^16 | 2^8 B = 256 B |
| 16 MB | 2 B | 2^26 | 2^13 B = 8 KB |
| 256 GB | 32 B | 2^44 | 2^22 B = 4 MB |
</div>

### B6. Address translation <span class="lvl m">Medium</span>

Page size = 2 KB. Page table: page 0 → frame 3, 1 → 9, 2 → 6, 3 → 1. Translate the logical addresses 1500, 4200, 7000 and 9000.

<div class="ans" markdown="1">
p = address div 2048, d = address mod 2048, physical = frame × 2048 + d.

| Logical | p | d | Frame | Physical |
|---|---|---|---|---|
| 1500 | 0 | 1500 | 3 | 7644 |
| 4200 | 2 | 104 | 6 | 12392 |
| 7000 | 3 | 856 | 1 | 2904 |
| 9000 | 4 | 808 | - | trap (p ≥ 4) |

Address 9000 gives page 4, but the table has only 4 entries (0 to 3). The hardware compares p with the
*page-table length register* and traps: this is an illegal address, not a page fault. (The Lab 5 program prints "Page Fault" here.)
</div>

### B7. TLB and effective access time <span class="lvl m">Medium</span>

(a) Teacher's L4: memory access 400 µs, TLB access 50 µs, hit ratio 90%. Find the EAT with and without the TLB.

(b) Memory 120 ns, TLB 20 ns, hit ratio 85%: find the EAT. Which hit ratio gives an EAT of 150 ns?

(c) Memory 100 ns, TLB 20 ns, hit ratio 80%: find the EAT.

<div class="ans" markdown="1">
*EAT* = h (t + m) + (1 − h)(t + 2m). A hit needs the TLB and one memory access. A miss needs the TLB, the page table and the data.

(a) Without TLB: 2 × 400 = 800 µs. With TLB: 0.9 × 450 + 0.1 × 850 = 405 + 85 = **490 µs**.

(b) EAT = 0.85 × 140 + 0.15 × 260 = 119 + 39 = **158 ns**.
For 150 ns: h × 140 + (1 − h) × 260 = 150 → 260 − 120h = 150 → h = 110/120 = **0.9167** (about 91.7%).

(c) EAT = 0.8 × 120 + 0.2 × 220 = 96 + 44 = **140 ns**.
</div>

### B8. Two-level paging <span class="lvl h">Hard</span>

A system has 32-bit logical addresses, 4 KB pages and 4-byte entries, with a two-level page table.

(a) Split the address into p1, p2 and d.

(b) Find p1, p2 and d for 0x12345678.

(c) A process uses 64 MB at the bottom of its space and 8 MB of stack at the top. How much page-table memory does it need?

(d) How many levels are needed for 48-bit addresses (4 KB pages, 8-byte entries) and for 40-bit addresses (16 KB pages, 8-byte entries)?

<div class="ans" markdown="1">
(a) Offset = log2(4096) = 12 bits. One page holds 4096 / 4 = 1024 entries, so p2 = 10 bits. p1 = 32 − 12 − 10 = 10 bits.

(b) 0x12345678 = 0001 0010 00 | 11 0100 0101 | 0110 0111 1000. p1 = 0x48 = **72**, p2 = 0x345 = **837**, d = 0x678 = **1656**.

(c) One inner table (4 KB) maps 1024 × 4 KB = 4 MB. Bottom: 64 / 4 = 16 tables; stack: 8 / 4 = 2 tables.
Total = 18 inner + 1 outer = 19 pages = **76 KB**, against 4 MB for one flat table.

(d) Levels = ⌈(address bits − offset bits) / bits per level⌉.
48-bit: offset 12, 4096 / 8 = 512 entries = 9 bits, ⌈36 / 9⌉ = **4 levels** (x86-64).
40-bit: offset 14, 16384 / 8 = 2048 entries = 11 bits, ⌈26 / 11⌉ = **3 levels**.
</div>

### B9. Segmentation <span class="lvl m">Medium</span>

Segment table (base, limit): 0 (1400, 1000), 1 (6300, 400), 2 (4300, 400), 3 (3200, 1100), 4 (4700, 1000).
Find the physical address of (2, 53), (3, 852), (0, 1222), (4, 999) and (1, 400).

<div class="ans" markdown="1">
Rule: if d < limit, physical = base + d; else the hardware traps (addressing error).

| (s, d) | Check | Physical |
|---|---|---|
| (2, 53) | 53 < 400 | 4353 |
| (3, 852) | 852 < 1100 | 4052 |
| (0, 1222) | 1222 ≥ 1000 | trap |
| (4, 999) | 999 < 1000 | 5699 |
| (1, 400) | 400 ≥ 400 | trap |

Note (1, 400): d = limit is already outside the segment, as base + limit is with base and limit registers.
</div>

### B10. Demand paging with dirty victims <span class="lvl h">Hard</span>

Memory access = 150 ns. A page fault takes 10 ms when the victim is clean and 25 ms when it is dirty; 60% of victims are dirty.
(a) What is the highest page-fault rate p that keeps the EAT at or below 300 ns?

(b) With ma = 100 ns, fault time 10 ms and
p = 0.0001, find the EAT.

<div class="ans" markdown="1">
(a) Average fault service = 0.4 × 10 + 0.6 × 25 = **19 ms** = 19,000,000 ns.
EAT = (1 − p) × 150 + p × 19,000,000 ≤ 300 → 150 + p × (19,000,000 − 150) ≤ 300 →
p ≤ 150 / 18,999,850 = **7.89e-06**: at most about 1 fault in 126,666 accesses.

(b) EAT = 0.9999 × 100 + 0.0001 × 10,000,000 = 99.99 + 1000 = **1,099.99 ns**: about 11 times slower than memory.
</div>

### B11. FIFO, LRU and Optimal, 3 frames (teacher's numericals 10 to 12) <span class="lvl m">Medium</span>

Reference string 4 7 6 1 7 6 1 2 7 2, three frames, initially empty. Count the faults and find the hit and miss ratios
for FIFO, LRU and Optimal.

<div class="ans" markdown="1">
Bold = the page loaded at that step; F = page fault.

**FIFO** (victim = oldest page):

| Ref | 4 | 7 | 6 | 1 | 7 | 6 | 1 | 2 | 7 | 2 |
|---|---|---|---|---|---|---|---|---|---|---|
| F1 | **4** | 4 | 4 | **1** | 1 | 1 | 1 | 1 | 1 | 1 |
| F2 |  | **7** | 7 | 7 | 7 | 7 | 7 | **2** | 2 | 2 |
| F3 |  |  | **6** | 6 | 6 | 6 | 6 | 6 | **7** | 7 |
| Fault | F | F | F | F |  |  |  | F | F |  |

**LRU** (victim = least recently used):

| Ref | 4 | 7 | 6 | 1 | 7 | 6 | 1 | 2 | 7 | 2 |
|---|---|---|---|---|---|---|---|---|---|---|
| F1 | **4** | 4 | 4 | **1** | 1 | 1 | 1 | 1 | 1 | 1 |
| F2 |  | **7** | 7 | 7 | 7 | 7 | 7 | **2** | 2 | 2 |
| F3 |  |  | **6** | 6 | 6 | 6 | 6 | 6 | **7** | 7 |
| Fault | F | F | F | F |  |  |  | F | F |  |

**Optimal** (victim = used farthest in the future):

| Ref | 4 | 7 | 6 | 1 | 7 | 6 | 1 | 2 | 7 | 2 |
|---|---|---|---|---|---|---|---|---|---|---|
| F1 | **4** | 4 | 4 | **1** | 1 | 1 | 1 | 1 | 1 | 1 |
| F2 |  | **7** | 7 | 7 | 7 | 7 | 7 | 7 | 7 | 7 |
| F3 |  |  | **6** | 6 | 6 | 6 | 6 | **2** | 2 | 2 |
| Fault | F | F | F | F |  |  |  | F |  |  |

| Algorithm | Faults | Hits | Hit ratio | Miss ratio |
|---|---|---|---|---|
| FIFO | 6 | 4 | 40% | 60% |
| LRU | 6 | 4 | 40% | 60% |
| OPT | 5 | 5 | 50% | 50% |
</div>

### B12. Four frames, four algorithms, and Belady's anomaly <span class="lvl h">Hard</span>

(a) String 1 2 3 4 2 1 5 6 2 1 2 3 7 6 3 2 1 2 3 6, four frames. Count faults for FIFO, LRU, Optimal and Second Chance.

(b) Show Belady's anomaly with FIFO on 1 2 3 4 1 2 5 1 2 3 4 5.

<div class="ans" markdown="1">
**FIFO**: 14 faults

| Ref | 1 | 2 | 3 | 4 | 2 | 1 | 5 | 6 | 2 | 1 | 2 | 3 | 7 | 6 | 3 | 2 | 1 | 2 | 3 | 6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F1 | **1** | 1 | 1 | 1 | 1 | 1 | **5** | 5 | 5 | 5 | 5 | **3** | 3 | 3 | 3 | 3 | **1** | 1 | 1 | 1 |
| F2 |  | **2** | 2 | 2 | 2 | 2 | 2 | **6** | 6 | 6 | 6 | 6 | **7** | 7 | 7 | 7 | 7 | 7 | **3** | 3 |
| F3 |  |  | **3** | 3 | 3 | 3 | 3 | 3 | **2** | 2 | 2 | 2 | 2 | **6** | 6 | 6 | 6 | 6 | 6 | 6 |
| F4 |  |  |  | **4** | 4 | 4 | 4 | 4 | 4 | **1** | 1 | 1 | 1 | 1 | 1 | **2** | 2 | 2 | 2 | 2 |
| Fault | F | F | F | F |  |  | F | F | F | F |  | F | F | F |  | F | F |  | F |  |

**LRU**: 10 faults

| Ref | 1 | 2 | 3 | 4 | 2 | 1 | 5 | 6 | 2 | 1 | 2 | 3 | 7 | 6 | 3 | 2 | 1 | 2 | 3 | 6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F1 | **1** | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | **6** | 6 | 6 | 6 | 6 | 6 | 6 |
| F2 |  | **2** | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| F3 |  |  | **3** | 3 | 3 | 3 | **5** | 5 | 5 | 5 | 5 | **3** | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |
| F4 |  |  |  | **4** | 4 | 4 | 4 | **6** | 6 | 6 | 6 | 6 | **7** | 7 | 7 | 7 | **1** | 1 | 1 | 1 |
| Fault | F | F | F | F |  |  | F | F |  |  |  | F | F | F |  |  | F |  |  |  |

**Optimal**: 8 faults

| Ref | 1 | 2 | 3 | 4 | 2 | 1 | 5 | 6 | 2 | 1 | 2 | 3 | 7 | 6 | 3 | 2 | 1 | 2 | 3 | 6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F1 | **1** | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | **7** | 7 | 7 | 7 | **1** | 1 | 1 | 1 |
| F2 |  | **2** | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| F3 |  |  | **3** | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |
| F4 |  |  |  | **4** | 4 | 4 | **5** | **6** | 6 | 6 | 6 | 6 | 6 | 6 | 6 | 6 | 6 | 6 | 6 | 6 |
| Fault | F | F | F | F |  |  | F | F |  |  |  |  | F |  |  |  | F |  |  |  |

**Second Chance** (* = reference bit 1; a new page enters with R = 0, a hit sets R = 1): 10 faults

| Ref | 1 | 2 | 3 | 4 | 2 | 1 | 5 | 6 | 2 | 1 | 2 | 3 | 7 | 6 | 3 | 2 | 1 | 2 | 3 | 6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F1 | **1** | 1 | 1 | 1 | 1 | 1* | 1 | 1 | 1 | 1* | 1* | 1 | 1 | **6** | 6 | 6 | 6 | 6 | 6 | 6* |
| F2 |  | **2** | 2 | 2 | 2* | 2* | 2 | 2 | 2* | 2* | 2* | 2 | 2 | 2 | 2 | 2* | 2 | 2* | 2* | 2* |
| F3 |  |  | **3** | 3 | 3 | 3 | **5** | 5 | 5 | 5 | 5 | **3** | 3 | 3 | 3* | 3* | 3 | 3 | 3* | 3* |
| F4 |  |  |  | **4** | 4 | 4 | 4 | **6** | 6 | 6 | 6 | 6 | **7** | 7 | 7 | 7 | **1** | 1 | 1 | 1 |
| Fault | F | F | F | F |  |  | F | F |  |  |  | F | F | F |  |  | F |  |  |  |

Optimal gives the minimum (8); LRU (10) is close; FIFO (14) is worst. The Lab 5 C program
prints the same FIFO, LRU and Optimal counts.

(b) FIFO gives **9 faults with 3 frames** and **10 faults with 4 frames**: one more frame, one more fault. This is
*Belady's anomaly*. OPT and LRU are *stack algorithms* (the pages in memory with n frames are always a subset of those with n + 1),
so they never show it.
</div>

### B13. Working set and frame allocation <span class="lvl m">Medium</span>

(a) String 1 2 1 3 4 4 3 5 1 2 (times 1 to 10), Δ = 4. Find WS(5) and WS(10).

(b) 120 free frames; processes of 30, 90 and 180 pages. Allocate frames equally and proportionally.

<div class="ans" markdown="1">
(a) The *working set* WS(t, Δ) = pages used in the last Δ references up to time t.
WS(5): references 2 to 5 = 2 1 3 4 → **{1, 2, 3, 4}**.
WS(10): references 7 to 10 = 3 5 1 2 → **{1, 2, 3, 5}**. Both have size 4.

(b) *Equal*: 120 / 3 = **40 frames each**. *Proportional*: a_i = s_i / S × m with S = 300:
30/300 × 120 = **12**, 90/300 × 120 = **36**, 180/300 × 120 = **72**.
</div>

## Part C: Long and design questions

### C1. Thrashing on a server <span class="lvl h">Hard</span>

A server with 16 GB RAM runs 40 worker processes. CPU use drops to 10% and the disk is busy all the time. Explain what
happens and propose two OS-level fixes and one fix outside the OS.

<div class="ans" markdown="1">
- This is *thrashing*: the sum of the working sets (D = Σ WSS_i) is larger than the number of frames. Each process
  faults, waits for the disk, and steals frames from the others, which then fault too. The CPU waits; a naive scheduler
  sees low CPU use and starts **more** processes, which makes it worse.
- OS fix 1: *working-set* or *page-fault-frequency* control. Keep each process's fault rate between a lower and an upper bound;
  when no frames are free, **suspend** (swap out) whole processes to lower the degree of multiprogramming.
- OS fix 2: use *local replacement* (or per-process memory limits such as Linux cgroups), so one process cannot steal
  the frames of all the others.
- Outside the OS: run fewer workers (a smaller pool), add RAM, or reduce each worker's memory footprint.
  Check with `vmstat 1` (columns si / so) and the "major faults" count.
</div>

### C2. Page tables for a 64-bit system <span class="lvl h">Hard</span>

Explain why a 64-bit system cannot use a single-level page table. Compare multilevel, hashed and inverted tables and
say which one you would choose for a general-purpose OS.

<div class="ans" markdown="1">
- A flat table for 64-bit addresses with 4 KB pages has 2^52 entries; at 8 B each this is 2^55 B = 32 PB per process. Impossible.
- *Multilevel*: memory grows with the pages in use; a TLB miss costs one access per level (4 on x86-64, 5 with 57-bit
  addresses). Hardware walks the table; huge pages (2 MB, 1 GB) cut the levels.
- *Hashed*: one hash table keyed by page number; good for sparse spaces; a miss walks a chain.
- *Inverted*: one entry per frame for the whole system (4 GB RAM / 4 KB × 8 B = 8 MB in total); small, but lookup needs a
  search or hash, and *shared pages* are hard because each frame holds one (pid, page).
- Choice: *multilevel* with a large TLB and huge pages, as Linux, Windows and macOS use on x86-64 and ARM64.
</div>

### C3. Review the Lab 5 sample code <span class="lvl m">Medium</span>

The Lab 5 sample programs declare `int page_table[n];` and `int pages[n];` and only then check the input. Find the
problem, and say whether the FIFO, LRU and Optimal parts give correct counts.

<div class="ans" markdown="1">
- The arrays are *variable-length arrays* sized by user input. They are declared **before** the program checks n > 0.
  A value of 0 or a negative value gives undefined behaviour. Fix: read n, check `n > 0 && n <= MAX`, then declare the array
  (or use a fixed `MAX` size).
- The translation program prints "Page Fault!" when p ≥ n. That is an illegal address (a trap), not a page fault.
  It also does not check that a frame number is valid.
- The page-replacement program gives correct counts. Compiled and run on the strings of B11 and B12, it prints
  FIFO 6, LRU 6, Optimal 5 and FIFO 14, LRU 10, Optimal 8: the same as the traces above.
</div>
