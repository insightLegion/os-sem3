# Unit 6 Assignment: I/O, File and Disk Management
PCC-IT503 Operating Systems, B.Tech IT Semester 3. Part A: concepts; Part B: numericals and tracing; Part C: long and design questions. Every number below is computed and checked by `assignments/unit6.py`.

## Part A: short concept questions

### A1. <span class="lvl">Easy</span>

What is the difference between a *block device* and a *character device*? Give two examples of each. How does `ls -l /dev` show the kind?

<div class="ans" markdown="1">

**Solution.**

A *block device* stores data in fixed-size blocks (512 B to 4 KB). Every block has an address, so the OS can seek to any
block. Examples: hard disk, SSD, USB stick.

A *character device* gives or takes a stream of bytes. It has no block addresses and no seek. Examples: keyboard,
mouse, serial port, printer.

In `ls -l /dev` the first letter of the line tells the kind: `b` = block device (`brw-rw---- ... /dev/sda`),
`c` = character device (`crw--w---- ... /dev/tty1`). The two numbers before the date (for example `8, 0`) are the
*major number* (which driver) and the *minor number* (which unit).

</div>

### A2. <span class="lvl">Easy</span>

List the six steps of a *DMA* transfer. Give two advantages and two disadvantages of DMA.

<div class="ans" markdown="1">

**Solution.**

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

</div>

### A3. <span class="lvl m">Medium</span>

Explain *buffering*, *caching* and *spooling* with one example each. Then explain blocking, non-blocking and asynchronous I/O.

<div class="ans" markdown="1">

**Solution.**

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

</div>

### A4. <span class="lvl m">Medium</span>

Compare a *hard link* and a *symbolic link*. What happens to each when the original name is deleted? Why does a general-graph directory need garbage collection?

<div class="ans" markdown="1">

**Solution.**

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

</div>

## Part B: numericals and tracing

### B1. <span class="lvl m">Medium</span>

A CPU runs at **500 MHz**. One poll costs **400 cycles**.
(a) Find the CPU share used by polling a mouse 30 times per second, a floppy disk (50 KB/s, 2-byte units) and a
hard disk (4 MB/s, 16-byte units). (b) The disk instead raises an interrupt per 16 bytes, at 500 cycles each. Find
the share. (c) With DMA, set-up costs 1000 cycles and the completion interrupt 500 cycles; one DMA moves 8 KB. Find
the share. Use decimal units (1 KB = 1000 B).

<div class="ans" markdown="1">

**Solution.**

Rule: polls per second = rate / unit size; CPU share = polls × cycles per poll / cycles per second.

| Device | Polls per second | Cycles per second | CPU share |
|---|---|---|---|
| Mouse | 30 | 30 × 400 = 12,000 | 12,000 / 500 M = 0.0024 % |
| Floppy | 50,000 / 2 = 25,000 | 25,000 × 400 = 10 M | 2 % |
| Hard disk | 4,000,000 / 16 = 250,000 | 250,000 × 400 = 100 M | *20 %* |

(b) Interrupts: 250,000 × 500 = 125 M cycles per second → 125 / 500 = *25 %*. This is worse than polling
while the disk is busy, but it costs nothing while the disk is idle; polling costs 20 % all the time.

(c) DMA: 4,000,000 / 8,000 = 500 transfers per second; each costs 1000 + 500 = 1500 cycles;
500 × 1500 = 750,000 cycles → 0.75 / 500 = *0.15 %*. DMA is more than 100 times cheaper.

Check-yourself variant: 1 GHz CPU, 2 MB/s device, 4-byte units, 250 cycles per poll: 2,000,000 / 4 = 500,000 polls;
× 250 = 125 M cycles of 1000 M = 12.5 %.

</div>

### B2. <span class="lvl m">Medium</span>

A process reads blocks from a device and works on each block. *T* = time to input one block, *C* = time to
process it, *M* = time to copy it from the system buffer to the process. Find the total time with no buffer, a single
buffer and a double buffer for (a) T = 10 ms, C = 6 ms, M = 1 ms, 100 blocks; (b) T = 8 ms, C = 12 ms, M = 2 ms,
50 blocks.

<div class="ans" markdown="1">

**Solution.**

Per block (Stallings 11.4): no buffer *T + C*; single buffer *max(T, C) + M* (the next input overlaps the processing,
but the copy does not); double buffer *max(T, C)* (the device fills one buffer while the process uses the other).

| Case | No buffer | Single buffer | Double buffer |
|---|---|---|---|
| (a) T 10, C 6, M 1, 100 blocks | 100 × 16 = 1600 ms | 100 × (10 + 1) = 1100 ms | 100 × 10 = *1000 ms* |
| (b) T 8, C 12, M 2, 50 blocks | 50 × 20 = 1000 ms | 50 × (12 + 2) = 700 ms | 50 × 12 = *600 ms* |

In (a) the device is the slow part (T > C), so double buffering runs at device speed. In (b) the process is the
slow part (C > T), so double buffering runs at processing speed and the device waits.

</div>

### B3. <span class="lvl m">Medium</span>

A disk has average seek time **4 ms**, turns at **7500 rpm** and has **500 sectors of 512 B** per track.
(a) Find the time to read one random sector and one whole track. (b) A file of 2500 sectors fills 5 adjacent tracks.
Find the time to read it sequentially and the time if its sectors were spread at random. (c) At 3600 rpm and at
12000 rpm, find the average rotational latency.

<div class="ans" markdown="1">

**Solution.**

(a) One turn = 60,000 ms / 7500 = 8 ms. Average *rotational latency* = half a turn = 4 ms.
Transfer of one sector = 8 / 500 = 0.016 ms.
Random sector: *access time* = seek + latency + transfer = 4 + 4 + 0.016 = *8.016 ms*.
Whole track: 4 + 4 + 8 (one full turn) = *16 ms*.

(b) Sequential: first track 4 + 4 + 8 = 16 ms; the other 4 tracks need no seek (adjacent),
so 4 × (4 + 8) = 48 ms. Total = *64 ms*.
Random: 2500 × (4 + 4 + 0.016) = 2500 × 8.016 = *20,040 ms ≈ 20.04 s*:
313 times slower. Placement on the disk matters; this is why contiguous allocation and defragmentation
help a hard disk.

(c) 3600 rpm: 60,000 / 3600 = 16.7 ms per turn → latency 8.3 ms.
12000 rpm: 60000 / 12000 = 5 ms → latency 2.5 ms.

</div>

### B4. <span class="lvl m">Medium</span>

(a) A disk has 8 platters (16 surfaces), 2048 tracks per surface, 256 sectors per track and 512 B per sector.
Find its capacity, the number of bits in a sector address, and the data rate at 7200 rpm.
(b) Do the same capacity and address calculation for 8 surfaces, 1024 tracks, 128 sectors per track, 1 KB sectors.

<div class="ans" markdown="1">

**Solution.**

(a) Capacity = surfaces × tracks × sectors × bytes = 16 × 2048 × 256 × 512 = 2^4 × 2^11 × 2^8 × 2^9 = 2^32 B = *4 GB*.
Number of sectors = 2^32 / 2^9 = 2^23, so a sector address needs *23 bits*.
One track holds 256 × 512 = 131,072 B = 128 KB. 7200 rpm = 120 turns per second.
Data rate = 128 KB × 120 = *15,360 KB/s* ≈ 15 MB/s.

(b) 8 × 1024 × 128 × 1 KB = 2^3 × 2^10 × 2^7 × 2^10 = 2^30 B = *1 GB*. Sectors = 2^30 / 2^10 = 2^20 → *20 bits*.

</div>

### B5. <span class="lvl m">Medium</span>

A disk has 200 cylinders (0 to 199). The head is at **53**. The queue is **98, 183, 37, 122, 14, 124, 65, 67**.
Find the total head movement for FCFS, SSTF, SCAN, C-SCAN, LOOK and C-LOOK. For SCAN and LOOK the head moves toward 0
first; for C-SCAN and C-LOOK it moves toward 199. (This is the teacher's question.)

<div class="ans" markdown="1">

**Solution.**

- **FCFS**: 53→98 (45), 98→183 (85), 183→37 (146), 37→122 (85), 122→14 (108), 14→124 (110), 124→65 (59), 65→67 (2). Total = 45 + 85 + 146 + 85 + 108 + 110 + 59 + 2 = *640*
- **SSTF**: 53→65 (12), 65→67 (2), 67→37 (30), 37→14 (23), 14→98 (84), 98→122 (24), 122→124 (2), 124→183 (59). Total = 12 + 2 + 30 + 23 + 84 + 24 + 2 + 59 = *236*
- **SCAN**: 53→37 (16), 37→14 (23), 14→0 (14), 0→65 (65), 65→67 (2), 67→98 (31), 98→122 (24), 122→124 (2), 124→183 (59). Total = 16 + 23 + 14 + 65 + 2 + 31 + 24 + 2 + 59 = *236*
- **C-SCAN**: 53→65 (12), 65→67 (2), 67→98 (31), 98→122 (24), 122→124 (2), 124→183 (59), 183→199 (16), 199→0 (199), 0→14 (14), 14→37 (23). Total = 12 + 2 + 31 + 24 + 2 + 59 + 16 + 199 + 14 + 23 = *382*
- **LOOK**: 53→37 (16), 37→14 (23), 14→65 (51), 65→67 (2), 67→98 (31), 98→122 (24), 122→124 (2), 124→183 (59). Total = 16 + 23 + 51 + 2 + 31 + 24 + 2 + 59 = *208*
- **C-LOOK**: 53→65 (12), 65→67 (2), 67→98 (31), 98→122 (24), 122→124 (2), 124→183 (59), 183→14 (169), 14→37 (23). Total = 12 + 2 + 31 + 24 + 2 + 59 + 169 + 23 = *322*

| Algorithm | Total head movement | Average per request |
|---|---|---|
| FCFS | 640 | 80.0 |
| SSTF | 236 | 29.5 |
| SCAN | 236 | 29.5 |
| C-SCAN | 382 | 47.8 |
| LOOK | 208 | 26.0 |
| C-LOOK | 322 | 40.2 |

Notes:

- SCAN goes to the disk end (0) before it turns; LOOK turns at the last request (14).
- The C-SCAN and C-LOOK totals include the return jump (199 → 0 is 199; 183 → 14 is 169). Some books leave the
  return out (C-SCAN 183, C-LOOK 153): state your rule in the exam.
- Some printed notes give FCFS = 532. That sum leaves out the move 122 → 14 (108 cylinders); 532 + 108 = 640.

</div>

### B6. <span class="lvl m">Medium</span>

Cylinders 0 to 199, head at **50**, moving toward 199. Queue: **82, 170, 43, 140, 24, 16, 190**.
Find the total head movement and the average seek length (total / number of requests) for all six algorithms.
Which one is best here?

<div class="ans" markdown="1">

**Solution.**

- **FCFS**: 50→82 (32), 82→170 (88), 170→43 (127), 43→140 (97), 140→24 (116), 24→16 (8), 16→190 (174). Total = 32 + 88 + 127 + 97 + 116 + 8 + 174 = *642*
- **SSTF**: 50→43 (7), 43→24 (19), 24→16 (8), 16→82 (66), 82→140 (58), 140→170 (30), 170→190 (20). Total = 7 + 19 + 8 + 66 + 58 + 30 + 20 = *208*
- **SCAN**: 50→82 (32), 82→140 (58), 140→170 (30), 170→190 (20), 190→199 (9), 199→43 (156), 43→24 (19), 24→16 (8). Total = 32 + 58 + 30 + 20 + 9 + 156 + 19 + 8 = *332*
- **C-SCAN**: 50→82 (32), 82→140 (58), 140→170 (30), 170→190 (20), 190→199 (9), 199→0 (199), 0→16 (16), 16→24 (8), 24→43 (19). Total = 32 + 58 + 30 + 20 + 9 + 199 + 16 + 8 + 19 = *391*
- **LOOK**: 50→82 (32), 82→140 (58), 140→170 (30), 170→190 (20), 190→43 (147), 43→24 (19), 24→16 (8). Total = 32 + 58 + 30 + 20 + 147 + 19 + 8 = *314*
- **C-LOOK**: 50→82 (32), 82→140 (58), 140→170 (30), 170→190 (20), 190→16 (174), 16→24 (8), 24→43 (19). Total = 32 + 58 + 30 + 20 + 174 + 8 + 19 = *341*

| Algorithm | Total head movement | Average per request |
|---|---|---|
| FCFS | 642 | 91.7 |
| SSTF | 208 | 29.7 |
| SCAN | 332 | 47.4 |
| C-SCAN | 391 | 55.9 |
| LOOK | 314 | 44.9 |
| C-LOOK | 341 | 48.7 |

*SSTF* is best here (208), because the three low requests (43, 24, 16) are close to the head and are served
first; then the arm sweeps up once. SSTF can still starve far requests under heavy load.

</div>

### B7. <span class="lvl h">Hard</span>

A disk has **5000 cylinders** (0 to 4999). The head is at **2150**; the request before it was at **1805**.
Queue (FIFO order): **2069, 1212, 2296, 2800, 544, 1618, 356, 1523, 4965, 3681**. Find the total head movement for all
six algorithms. If the arm needs 0.1 ms per cylinder, how long does the best algorithm spend seeking?

<div class="ans" markdown="1">

**Solution.**

Direction: the last request was at 1805 and the head is now at 2150 > 1805, so the arm is moving *up* (toward 4999).

- **FCFS**: 2150→2069 (81), 2069→1212 (857), 1212→2296 (1,084), 2296→2800 (504), 2800→544 (2,256), 544→1618 (1,074), 1618→356 (1,262), 356→1523 (1,167), 1523→4965 (3,442), 4965→3681 (1,284). Total = 81 + 857 + 1,084 + 504 + 2,256 + 1,074 + 1,262 + 1,167 + 3,442 + 1,284 = *13,011*
- **SSTF**: 2150→2069 (81), 2069→2296 (227), 2296→2800 (504), 2800→3681 (881), 3681→4965 (1,284), 4965→1618 (3,347), 1618→1523 (95), 1523→1212 (311), 1212→544 (668), 544→356 (188). Total = 81 + 227 + 504 + 881 + 1,284 + 3,347 + 95 + 311 + 668 + 188 = *7,586*
- **SCAN**: 2150→2296 (146), 2296→2800 (504), 2800→3681 (881), 3681→4965 (1,284), 4965→4999 (34), 4999→2069 (2,930), 2069→1618 (451), 1618→1523 (95), 1523→1212 (311), 1212→544 (668), 544→356 (188). Total = 146 + 504 + 881 + 1,284 + 34 + 2,930 + 451 + 95 + 311 + 668 + 188 = *7,492*
- **C-SCAN**: 2150→2296 (146), 2296→2800 (504), 2800→3681 (881), 3681→4965 (1,284), 4965→4999 (34), 4999→0 (4,999), 0→356 (356), 356→544 (188), 544→1212 (668), 1212→1523 (311), 1523→1618 (95), 1618→2069 (451). Total = 146 + 504 + 881 + 1,284 + 34 + 4,999 + 356 + 188 + 668 + 311 + 95 + 451 = *9,917*
- **LOOK**: 2150→2296 (146), 2296→2800 (504), 2800→3681 (881), 3681→4965 (1,284), 4965→2069 (2,896), 2069→1618 (451), 1618→1523 (95), 1523→1212 (311), 1212→544 (668), 544→356 (188). Total = 146 + 504 + 881 + 1,284 + 2,896 + 451 + 95 + 311 + 668 + 188 = *7,424*
- **C-LOOK**: 2150→2296 (146), 2296→2800 (504), 2800→3681 (881), 3681→4965 (1,284), 4965→356 (4,609), 356→544 (188), 544→1212 (668), 1212→1523 (311), 1523→1618 (95), 1618→2069 (451). Total = 146 + 504 + 881 + 1,284 + 4,609 + 188 + 668 + 311 + 95 + 451 = *9,137*

| Algorithm | Total head movement | Average per request |
|---|---|---|
| FCFS | 13,011 | 1,301.1 |
| SSTF | 7,586 | 758.6 |
| SCAN | 7,492 | 749.2 |
| C-SCAN | 9,917 | 991.7 |
| LOOK | 7,424 | 742.4 |
| C-LOOK | 9,137 | 913.7 |

Best: *LOOK*, 7,424 cylinders × 0.1 ms = *742.4 ms*. SCAN is 68 more
(it goes on from 4965 to the end 4999 and back: 2 × 34 = 68). These totals match Silberschatz 9th ed., exercise 10.11.

</div>

### B8. <span class="lvl m">Medium</span>

A UNIX *inode* has 12 direct pointers and one single, one double and one triple indirect pointer.
Find the largest file size for (a) 4 KB blocks and 4-byte pointers; (b) 1 KB blocks and 4-byte pointers.

<div class="ans" markdown="1">

**Solution.**

Pointers per index block = block size / pointer size.

(a) 4096 / 4 = *1024 pointers*.

| Part | Blocks | Bytes |
|---|---|---|
| 12 direct | 12 | 12 × 4 KB = 48 KB |
| single indirect | 1024 | 1024 × 4 KB = 4 MB |
| double indirect | 1024² = 1,048,576 | 4 GB |
| triple indirect | 1024³ = 1,073,741,824 | 4 TB |
| Total | | 4,402,345,721,856 B ≈ *4 TB* |

(b) 1024 / 4 = *256 pointers*. Total = (12 + 256 + 256² + 256³) × 1 KB = (12 + 256 + 65,536 + 16,777,216) KB
= 16,843,020 KB = 17,247,252,480 B ≈ *16 GB*.

The triple-indirect part is almost all of the total. In practice other limits (32-bit size fields) may be smaller.

</div>

### B9. <span class="lvl h">Hard</span>

Same inode with 4 KB blocks and 4-byte pointers. (a) Which pointer is used to reach byte offset
**5,000,000** of a file? Give the index entries and the offset in the data block. How many disk reads are needed if
the inode is already in memory? (b) How many index blocks does a **100 MB** file need?

<div class="ans" markdown="1">

**Solution.**

(a) The 12 direct blocks cover bytes 0 to 49,151 (12 × 4096 = 49,152).
The single indirect block covers the next 1024 × 4096 = 4,194,304 bytes, up to byte 4,243,455.
5,000,000 > 4,243,455, so the byte is in the *double indirect* part.

- Offset inside the double-indirect part = 5,000,000 − 4,243,456 = 756,544.
- Data block number inside that part = 756,544 div 4096 = *184*, offset in the block = 756,544 mod 4096 = *2,880*.
- Entry in the double-indirect block = 184 div 1024 = *0*; entry in that single-indirect block = 184 mod 1024 = *184*.

Disk reads: the double-indirect block, then the single-indirect block, then the data block = *3 reads*.

(b) 100 MB = 104,857,600 B → 104,857,600 / 4096 = 25,600 data blocks.
12 are direct; 1024 use the single-indirect block; 25,600 − 12 − 1024 = 24,564 use the double-indirect part.
They need ⌈24,564 / 1024⌉ = 24 single-level index blocks under the double-indirect block.
Index blocks = 1 (single) + 1 (double) + 24 = *26*, that is 26 × 4 KB = 104 KB of overhead (about 0.1 %).

</div>

### B10. <span class="lvl m">Medium</span>

Blocks are **512 B**. A process asks for logical byte **2000** of a file. Find the physical block and the
offset in it when the file is stored with (a) contiguous allocation starting at block 14; (b) linked allocation
with chain 9 → 16 → 1 → 10 → 25 and a 4-byte pointer at the start of each block; (c) indexed allocation with index
block entries 9, 16, 1, 10, 25. How many disk reads does each need (directory entry in memory)?

<div class="ans" markdown="1">

**Solution.**

(a) *Contiguous*: Q = 2000 div 512 = 3, R = 2000 mod 512 = 464. Physical block = start + Q = 14 + 3 =
*17*, offset *464*. 1 disk read.

(b) *Linked*: each block holds 512 − 4 = 508 data bytes. Q = 2000 div 508 = 3, R = 2000 mod 508 = 476.
Follow Q = 3 links from the first block: 9 → 16 → 1 → *10* (the 4th block). Offset = R + 4 (skip the
pointer) = *480*. 4 disk reads (one per block on the chain).

(c) *Indexed*: Q = 2000 div 512 = 3, R = 464. Entry 3 of the index block (counting from 0) = *10*,
offset *464*. 2 disk reads (index block, then data block), or 1 if the index block is cached.

</div>

### B11. <span class="lvl m">Medium</span>

(a) FAT16 has 16-bit entries and clusters of at most 32 KB. Find the largest volume.
(b) A 32 GB FAT32 volume uses 4 KB clusters and 4-byte FAT entries. Find the size of one FAT and of the two copies.
(c) Why can FAT32 not store a 5 GB video file?

<div class="ans" markdown="1">

**Solution.**

(a) 16-bit entries → at most 2^16 = 65,536 clusters (a few values are reserved). 2^16 × 32 KB = 2^16 × 2^15 B = 2^31 B
= *2 GB*.

(b) Clusters = 32 GB / 4 KB = 2^35 / 2^12 = 2^23 = 8,388,608. One FAT = 2^23 × 4 B = 2^25 B = *32 MB*.
FAT keeps two copies for safety → *64 MB*. The OS caches the FAT in memory so that following a chain is fast.

(c) The directory entry stores the file size in a *32-bit* field, so the largest file is 2^32 − 1 B = 4 GB − 1 B.
Use exFAT or NTFS for larger files.

</div>

### B12. <span class="lvl h">Hard</span>

(a) A 16 GB disk has 512-byte blocks. How large is its *bit vector* (in bytes and in disk blocks)?
(b) A bitmap (1 = free) starts with the 32-bit words 0x00000000, 0x00000000, 0x00F00000 (bit 0 = leftmost bit of
word 0). Find the first free block. (c) A 1 TB disk has 4 KB blocks and 32-bit block numbers. When does a free
*list* (one 32-bit number per free block) take less space than the bitmap?

<div class="ans" markdown="1">

**Solution.**

(a) Blocks = 16 GB / 512 B = 2^34 / 2^9 = 2^25. One bit per block → 2^25 bits = 2^22 B = *4 MB*.
In disk blocks: 4 MB / 512 B = *8192 blocks*.

(b) Skip the words that are 0 (no free block in them): words 0 and 1, so 2 × 32 = 64 blocks.
Word 2 = 0x00F00000 = `00000000111100000000000000000000`; its first 1 bit is at offset 8 from the left.
First free block = 32 × (number of zero words) + offset = 32 × 2 + 8 = *72*.

(c) Blocks N = 1 TB / 4 KB = 2^40 / 2^12 = 2^28. Bitmap = N bits = 2^28 bits = 32 MB (fixed).
A list of F free blocks = F × 32 bits. The list is smaller when F × 32 < 2^28, that is F < 2^23 = *8,388,608 free
blocks*: less than 1/32 = 3.125 % of the disk free (32 GB). On a nearly full disk the list is smaller; on an
empty disk the bitmap wins by far.

</div>

### B13. <span class="lvl h">Hard</span>

(a) You have **six 4 TB disks**. Find the usable capacity and the number of disk failures survived for
RAID 0, RAID 5, RAID 6 and RAID 10 (and RAID 1 with two of the disks).
(b) A RAID 5 stripe holds data D1 = 10110010, D2 = 01101100, D3 = 11100001. Find the parity. Disk 2 fails: rebuild D2.
(c) A disk has MTTF = 100,000 hours. With 100 disks, how often does one fail? For a mirrored pair with a 10-hour
repair time, find the mean time to data loss (MTTF² / (2 × MTTR)).

<div class="ans" markdown="1">

**Solution.**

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
100,000² / (2 × 10) = 10^10 / 20 = *5 × 10^8 hours* ≈ 57,078 years. Real failures are not independent
(same batch, same power fault), so the real value is lower; RAID never replaces backups.

</div>

### B14. <span class="lvl">Easy</span>

(a) Write the octal `chmod` number for: `rwxr-xr-x`, `rw-r--r--`, `rwx------`, `rw-r-----`, `rwxrwxr-x`.
(b) What does `chmod 750 run.sh` give? (c) With `umask 022`, which permissions do new files and directories get?
And with `umask 027`?

<div class="ans" markdown="1">

**Solution.**

(a) Each class (owner, group, others) is three bits: r = 4, w = 2, x = 1. Add the bits that are set.

| Bits | Owner | Group | Others | chmod |
|---|---|---|---|---|
| `rwxr-xr-x` | 4+2+1 = 7 | 4+0+1 = 5 | 4+0+1 = 5 | *755* |
| `rw-r--r--` | 4+2+0 = 6 | 4+0+0 = 4 | 4+0+0 = 4 | *644* |
| `rwx------` | 4+2+1 = 7 | 0+0+0 = 0 | 0+0+0 = 0 | *700* |
| `rw-r-----` | 4+2+0 = 6 | 4+0+0 = 4 | 0+0+0 = 0 | *640* |
| `rwxrwxr-x` | 4+2+1 = 7 | 4+2+1 = 7 | 4+0+1 = 5 | *775* |

(b) 7 = 4 + 2 + 1 = `rwx`, 5 = 4 + 1 = `r-x`, 0 = `---` → `rwxr-x---`: the owner can do everything, the group can
read and run, others nothing.

(c) The *umask* removes bits from the default 666 (files) or 777 (directories).
umask 022: files 666 − 022 = *644* (`rw-r--r--`), directories 777 − 022 = *755* (`rwxr-xr-x`).
umask 027: files *640* (`rw-r-----`), directories *750*. (Strictly it is "AND NOT", not subtraction; for these
values the result is the same.)

</div>

## Part C: long and design questions

### C1. <span class="lvl h">Hard</span>

You run (a) a database server with one large hard disk under heavy load and (b) a laptop with an NVMe SSD.
Which disk-scheduling algorithm would you choose for each, and why? Discuss total movement, fairness (starvation),
uniform wait and what Linux offers.

<div class="ans" markdown="1">

**Solution.**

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

</div>

### C2. <span class="lvl h">Hard</span>

Creating a file changes three places on disk: the inode, the free-space bitmap and the directory entry.
(a) What can go wrong if the power fails between these writes? (b) How does `fsck` repair it, and why is it slow?
(c) Explain how a *journaling* file system (ext4, NTFS) avoids the problem. Write the steps.

<div class="ans" markdown="1">

**Solution.**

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

</div>
