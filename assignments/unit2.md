# Unit 2 Assignment: Processes, Threads and CPU Scheduling

PCC-IT503 Operating Systems | B.Tech IT, Semester 3 | 19 questions, with worked solutions. Conventions: AT = arrival time, BT = burst time, CT = completion time, TAT = turnaround time, WT = waiting time, RT = response time (first run - AT). Ties go to the earlier arrival, then the lower process number. In round robin, a new arrival joins the ready queue before the process whose quantum just ended.



## Part A: concepts

### A1. Program and process

Define a *process*. Give four differences between a program and a process. <span class="lvl">Easy</span>

<div class="ans" markdown="1">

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

</div>


### A2. States and transitions

Draw the five-state process diagram. Why can a process not go from *waiting* straight to *running*? <span class="lvl">Easy</span>

<div class="ans" markdown="1">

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

</div>


### A3. PCB and context switch

List the fields of a *PCB*. Explain the steps of a context switch, and the difference between a context switch and a mode switch. <span class="lvl m">Medium</span>

<div class="ans" markdown="1">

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

</div>


### A4. Threads

Compare user-level and kernel-level threads. In the many-to-one model, one thread calls a blocking `read()`. What happens to the other threads of the process, and why? <span class="lvl m">Medium</span>

<div class="ans" markdown="1">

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

</div>


### A5. Schedulers

Compare the long-term, short-term and medium-term schedulers (role, speed, effect on the degree of multiprogramming). <span class="lvl m">Medium</span>

<div class="ans" markdown="1">

| | Long-term | Short-term | Medium-term |
|---|---|---|---|
| also called | job scheduler | CPU scheduler | swapper |
| moves a process | new -> ready (disk -> memory) | ready -> running | memory <-> disk (suspend / resume) |
| runs | rarely (seconds, minutes) | very often (about every 100 ms) | sometimes |
| speed | may be slow | must be fast | medium |
| multiprogramming | controls it | little control | reduces it |

The long-term scheduler aims for a good mix of *CPU-bound* and *I/O-bound* jobs. Time-sharing systems (UNIX,
Windows) have almost no long-term scheduler.

</div>


### A6. Zombie and orphan; the exec() family

What are a *zombie* and an *orphan* process? Write a short C program that makes a zombie for 30 seconds. What do the letters l, v, p and e mean in the names of the exec() functions? <span class="lvl m">Medium</span>

<div class="ans" markdown="1">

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
    printf("child %d is a zombie now\n", pid);
    sleep(30);         /* no wait(): run  ps -o pid,ppid,stat,cmd  now */
    return 0;                       /* parent ends; init reaps the zombie */
}
```

exec() family: `l` = arguments as a **list** (`execl`, `execlp`), `v` = arguments as a **vector** (array)
(`execv`, `execvp`), `p` = search the **PATH** for the program, `e` = pass a new **environment** (`execle`,
`execve`). All of them replace the process image; they return only on error.

</div>


## Part B: numericals and tracing

### B1. The lab set: FCFS, SJF and RR

Lab sheet data: three processes arrive at time 0 with bursts P1 = 10, P2 = 5, P3 = 8. Find the average WT and TAT for FCFS, SJF and RR (q = 4). <span class="lvl">Easy</span>

<div class="ans" markdown="1">

**FCFS** (order P1, P2, P3). WT of a process = sum of the bursts before it: 0, 10, 10 + 5 = 15.

| slot | P1 | P2 | P3 |
|---|---|---|---|
| time | 0-10 | 10-15 | 15-23 |

| Process | AT | BT | CT | TAT = CT - AT | WT = TAT - BT |
|---|---|---|---|---|---|
| P1 | 0 | 10 | 10 | 10 - 0 = 10 | 10 - 10 = 0 |
| P2 | 0 | 5 | 15 | 15 - 0 = 15 | 15 - 5 = 10 |
| P3 | 0 | 8 | 23 | 23 - 0 = 23 | 23 - 8 = 15 |
| **Average** |  |  |  | **16** | **8.33** |

Average TAT = (10 + 15 + 23) / 3 = **16**; average WT = (0 + 10 + 15) / 3 = **8.33**.

**SJF** (order by burst: P2 (5), P3 (8), P1 (10)).

| slot | P2 | P3 | P1 |
|---|---|---|---|
| time | 0-5 | 5-13 | 13-23 |

| Process | AT | BT | CT | TAT = CT - AT | WT = TAT - BT |
|---|---|---|---|---|---|
| P1 | 0 | 10 | 23 | 23 - 0 = 23 | 23 - 10 = 13 |
| P2 | 0 | 5 | 5 | 5 - 0 = 5 | 5 - 5 = 0 |
| P3 | 0 | 8 | 13 | 13 - 0 = 13 | 13 - 8 = 5 |
| **Average** |  |  |  | **13.67** | **6** |

Average TAT = (23 + 5 + 13) / 3 = **13.67**; average WT = (13 + 0 + 5) / 3 = **6**.

**RR, q = 4.**

| slot | P1 | P2 | P3 | P1 | P2 | P3 | P1 |
|---|---|---|---|---|---|---|---|
| time | 0-4 | 4-8 | 8-12 | 12-16 | 16-17 | 17-21 | 21-23 |

| Process | AT | BT | CT | TAT = CT - AT | WT = TAT - BT | RT |
|---|---|---|---|---|---|---|
| P1 | 0 | 10 | 23 | 23 - 0 = 23 | 23 - 10 = 13 | 0 |
| P2 | 0 | 5 | 17 | 17 - 0 = 17 | 17 - 5 = 12 | 4 |
| P3 | 0 | 8 | 21 | 21 - 0 = 21 | 21 - 8 = 13 | 8 |
| **Average** |  |  |  | **20.33** | **12.67** | **4** |

Average TAT = (23 + 17 + 21) / 3 = **20.33**; average WT = (13 + 12 + 13) / 3 = **12.67**. SJF gives the lowest average WT; RR gives the best response time (average RT
4).

</div>


### B2. FCFS with an idle CPU; utilisation and throughput

FCFS: P1 (AT 0, BT 4), P2 (2, 3), P3 (9, 2), P4 (10, 4). Draw the Gantt chart. Find the average WT, the CPU utilisation and the throughput. <span class="lvl m">Medium</span>

<div class="ans" markdown="1">

P1 runs 0-4, P2 4-7. Nothing has arrived at 7, so the CPU is **idle** from 7 to 9. P3 runs 9-11, P4 11-15.

| slot | P1 | P2 | idle | P3 | P4 |
|---|---|---|---|---|---|
| time | 0-4 | 4-7 | 7-9 | 9-11 | 11-15 |

| Process | AT | BT | CT | TAT = CT - AT | WT = TAT - BT |
|---|---|---|---|---|---|
| P1 | 0 | 4 | 4 | 4 - 0 = 4 | 4 - 4 = 0 |
| P2 | 2 | 3 | 7 | 7 - 2 = 5 | 5 - 3 = 2 |
| P3 | 9 | 2 | 11 | 11 - 9 = 2 | 2 - 2 = 0 |
| P4 | 10 | 4 | 15 | 15 - 10 = 5 | 5 - 4 = 1 |
| **Average** |  |  |  | **4** | **0.75** |

Average TAT = (4 + 5 + 2 + 5) / 4 = **4**; average WT = (0 + 2 + 0 + 1) / 4 = **0.75**.

CPU *utilisation* = busy time / total time = 13 / 15 = **86.7 %**.
*Throughput* = 4 processes / 15 units = **0.267** processes per unit time.

</div>


### B3. One set, four algorithms

Processes (AT, BT): P1 (0, 5), P2 (1, 3), P3 (2, 1), P4 (3, 2), P5 (4, 3). Draw the Gantt chart and find average WT and TAT for FCFS, SJF, SRTF and RR (q = 2). Which is best for waiting time, which for response time? <span class="lvl m">Medium</span>

<div class="ans" markdown="1">

**FCFS**

| slot | P1 | P2 | P3 | P4 | P5 |
|---|---|---|---|---|---|
| time | 0-5 | 5-8 | 8-9 | 9-11 | 11-14 |

| Process | AT | BT | CT | TAT = CT - AT | WT = TAT - BT | RT |
|---|---|---|---|---|---|---|
| P1 | 0 | 5 | 5 | 5 - 0 = 5 | 5 - 5 = 0 | 0 |
| P2 | 1 | 3 | 8 | 8 - 1 = 7 | 7 - 3 = 4 | 4 |
| P3 | 2 | 1 | 9 | 9 - 2 = 7 | 7 - 1 = 6 | 6 |
| P4 | 3 | 2 | 11 | 11 - 3 = 8 | 8 - 2 = 6 | 6 |
| P5 | 4 | 3 | 14 | 14 - 4 = 10 | 10 - 3 = 7 | 7 |
| **Average** |  |  |  | **7.4** | **4.6** | **4.6** |

Average TAT = (5 + 7 + 7 + 8 + 10) / 5 = **7.4**; average WT = (0 + 4 + 6 + 6 + 7) / 5 = **4.6**.

**SJF (non-pre-emptive)**

| slot | P1 | P3 | P4 | P2 | P5 |
|---|---|---|---|---|---|
| time | 0-5 | 5-6 | 6-8 | 8-11 | 11-14 |

| Process | AT | BT | CT | TAT = CT - AT | WT = TAT - BT | RT |
|---|---|---|---|---|---|---|
| P1 | 0 | 5 | 5 | 5 - 0 = 5 | 5 - 5 = 0 | 0 |
| P2 | 1 | 3 | 11 | 11 - 1 = 10 | 10 - 3 = 7 | 7 |
| P3 | 2 | 1 | 6 | 6 - 2 = 4 | 4 - 1 = 3 | 3 |
| P4 | 3 | 2 | 8 | 8 - 3 = 5 | 5 - 2 = 3 | 3 |
| P5 | 4 | 3 | 14 | 14 - 4 = 10 | 10 - 3 = 7 | 7 |
| **Average** |  |  |  | **6.8** | **4** | **4** |

Average TAT = (5 + 10 + 4 + 5 + 10) / 5 = **6.8**; average WT = (0 + 7 + 3 + 3 + 7) / 5 = **4**.

**SRTF**

| slot | P1 | P2 | P3 | P2 | P4 | P5 | P1 |
|---|---|---|---|---|---|---|---|
| time | 0-1 | 1-2 | 2-3 | 3-5 | 5-7 | 7-10 | 10-14 |

| Process | AT | BT | CT | TAT = CT - AT | WT = TAT - BT | RT |
|---|---|---|---|---|---|---|
| P1 | 0 | 5 | 14 | 14 - 0 = 14 | 14 - 5 = 9 | 0 |
| P2 | 1 | 3 | 5 | 5 - 1 = 4 | 4 - 3 = 1 | 0 |
| P3 | 2 | 1 | 3 | 3 - 2 = 1 | 1 - 1 = 0 | 0 |
| P4 | 3 | 2 | 7 | 7 - 3 = 4 | 4 - 2 = 2 | 2 |
| P5 | 4 | 3 | 10 | 10 - 4 = 6 | 6 - 3 = 3 | 3 |
| **Average** |  |  |  | **5.8** | **3** | **1** |

Average TAT = (14 + 4 + 1 + 4 + 6) / 5 = **5.8**; average WT = (9 + 1 + 0 + 2 + 3) / 5 = **3**.

**RR, q = 2**

| slot | P1 | P2 | P3 | P1 | P4 | P5 | P2 | P1 | P5 |
|---|---|---|---|---|---|---|---|---|---|
| time | 0-2 | 2-4 | 4-5 | 5-7 | 7-9 | 9-11 | 11-12 | 12-13 | 13-14 |

| Process | AT | BT | CT | TAT = CT - AT | WT = TAT - BT | RT |
|---|---|---|---|---|---|---|
| P1 | 0 | 5 | 13 | 13 - 0 = 13 | 13 - 5 = 8 | 0 |
| P2 | 1 | 3 | 12 | 12 - 1 = 11 | 11 - 3 = 8 | 1 |
| P3 | 2 | 1 | 5 | 5 - 2 = 3 | 3 - 1 = 2 | 2 |
| P4 | 3 | 2 | 9 | 9 - 3 = 6 | 6 - 2 = 4 | 4 |
| P5 | 4 | 3 | 14 | 14 - 4 = 10 | 10 - 3 = 7 | 5 |
| **Average** |  |  |  | **8.6** | **5.8** | **2.4** |

Average TAT = (13 + 11 + 3 + 6 + 10) / 5 = **8.6**; average WT = (8 + 8 + 2 + 4 + 7) / 5 = **5.8**.

SRTF decisions: at 1, P2 (3) is shorter than P1's remaining 4, so P2 pre-empts; at 2, P3 (1) pre-empts P2 (2 left);
P1 waits until every shorter job is done.

RR ready-queue trace:

| time | runs | ready queue after dispatch |
|---|---|---|
| 0 | P1 | - |
| 2 | P2 | P3 P1 |
| 4 | P3 | P1 P4 P5 P2 |
| 5 | P1 | P4 P5 P2 |
| 7 | P4 | P5 P2 P1 |
| 9 | P5 | P2 P1 |
| 11 | P2 | P1 P5 |
| 12 | P1 | P5 |
| 13 | P5 | - |

Best average WT: **SRTF** (3). Best average RT: **SRTF** here
(1), then RR (2.4). RR has the most context switches
(8).

</div>


### B4. Round robin with context-switch cost

Lab set (P1 = 10, P2 = 5, P3 = 8, all at 0). Each switch between two different processes costs 1 time unit. Find the total time and the share of useful CPU time for q = 1, 2, 4, 10. <span class="lvl m">Medium</span>

<div class="ans" markdown="1">

Count the switches in the Gantt chart: every boundary between two different processes is one switch (a process that
continues after its own quantum needs no switch). Total time = 23 units of work + the switch time.

| q | switches | useful time | total = useful + switches x 1 | useful share |
|---|---|---|---|---|
| 1 | 21 | 23 | 44 | 52.3 % |
| 2 | 11 | 23 | 34 | 67.6 % |
| 4 | 6 | 23 | 29 | 79.3 % |
| 10 | 2 | 23 | 25 | 92.0 % |

For q = 4 the Gantt chart is P1 0-4, P2 4-8, P3 8-12, P1 12-16, P2 16-17, P3 17-21, P1 21-23: 6 switches, so the last
process ends at 23 + 6 = **29** and only 23 / 29 = **79.3 %** of the time is useful. A small quantum improves response
but wastes CPU time; with q >= 10 RR becomes FCFS (2 switches).

</div>


### B5. Predicting the next CPU burst

Exponential averaging with a = 0.5 and tau(0) = 10. The measured bursts are 6, 4, 6. Predict the next burst. What do a = 0 and a = 1 mean? <span class="lvl">Easy</span>

<div class="ans" markdown="1">

Formula: tau(n+1) = a t(n) + (1 - a) tau(n).

- tau(1) = 0.5 x 6 + 0.5 x 10 = **8**
- tau(2) = 0.5 x 4 + 0.5 x 8 = **6**
- tau(3) = 0.5 x 6 + 0.5 x 6 = **6**  (the prediction for the next burst)

a = 0: the prediction never changes (history only). a = 1: the prediction is the last burst (no history).

</div>


### B6. Priority, starvation and aging

Non-pre-emptive priority (smaller number = higher priority). PL arrives at 0 with priority 5, burst 4. Jobs H1-H6 have priority 2 and burst 3 and arrive at 0, 2, 5, 8, 11, 14. (a) When does PL run without aging? (b) With aging (the priority number drops by 1 for every 3 units of waiting)? <span class="lvl h">Hard</span>

<div class="ans" markdown="1">

(a) Without aging an H job is always ready when the CPU becomes free, so PL waits for all of them:

| slot | H1 | H2 | H3 | H4 | H5 | H6 | PL |
|---|---|---|---|---|---|---|---|
| time | 0-3 | 3-6 | 6-9 | 9-12 | 12-15 | 15-18 | 18-22 |

PL waits **18** units. With a stream that never ends, PL would *starve*.

(b) With *aging*, the effective priority at time t is priority - (t - AT) // 3 (not below 0). At every
decision:

| time | effective priorities of the waiting processes | runs |
|---|---|---|
| 0 | PL: 5 - (0 - 0) // 3 = 5, H1: 2 - (0 - 0) // 3 = 2 | H1 |
| 3 | PL: 5 - (3 - 0) // 3 = 4, H2: 2 - (3 - 2) // 3 = 2 | H2 |
| 6 | PL: 5 - (6 - 0) // 3 = 3, H3: 2 - (6 - 5) // 3 = 2 | H3 |
| 9 | PL: 5 - (9 - 0) // 3 = 2, H4: 2 - (9 - 8) // 3 = 2 | PL |
| 13 | H4: 2 - (13 - 8) // 3 = 1, H5: 2 - (13 - 11) // 3 = 2 | H4 |
| 16 | H5: 2 - (16 - 11) // 3 = 1, H6: 2 - (16 - 14) // 3 = 2 | H5 |
| 19 | H6: 2 - (19 - 14) // 3 = 1 | H6 |

At 9 PL has priority 5 - 3 = 2, the same as H4, and PL arrived first, so PL runs 9-13:

| slot | H1 | H2 | H3 | PL | H4 | H5 | H6 |
|---|---|---|---|---|---|---|---|
| time | 0-3 | 3-6 | 6-9 | 9-13 | 13-16 | 16-19 | 19-22 |

PL waits **9** units instead of 18. The average WT changes from
3.29 to 3.71: aging costs the H jobs a little and removes starvation.

</div>


### B7. HRRN (highest response ratio next)

HRRN is non-pre-emptive: when the CPU is free, it picks the process with the largest response ratio (W + S) / S, where W = time waited so far and S = burst. Schedule A (0, 3), B (2, 6), C (4, 4), D (6, 5), E (8, 2) (Stallings). Compare with FCFS and SJF. <span class="lvl h">Hard</span>

<div class="ans" markdown="1">

| time | waiting processes: (W + S) / S | runs |
|---|---|---|
| 0 | A: (0 + 3) / 3 = 1.00 | A |
| 3 | B: (1 + 6) / 6 = 1.17 | B |
| 9 | C: (5 + 4) / 4 = 2.25, D: (3 + 5) / 5 = 1.60, E: (1 + 2) / 2 = 1.50 | C |
| 13 | D: (7 + 5) / 5 = 2.40, E: (5 + 2) / 2 = 3.50 | E |
| 15 | D: (9 + 5) / 5 = 2.80 | D |

| slot | A | B | C | E | D |
|---|---|---|---|---|---|
| time | 0-3 | 3-9 | 9-13 | 13-15 | 15-20 |

| Process | AT | BT | CT | TAT = CT - AT | WT = TAT - BT |
|---|---|---|---|---|---|
| A | 0 | 3 | 3 | 3 - 0 = 3 | 3 - 3 = 0 |
| B | 2 | 6 | 9 | 9 - 2 = 7 | 7 - 6 = 1 |
| C | 4 | 4 | 13 | 13 - 4 = 9 | 9 - 4 = 5 |
| D | 6 | 5 | 20 | 20 - 6 = 14 | 14 - 5 = 9 |
| E | 8 | 2 | 15 | 15 - 8 = 7 | 7 - 2 = 5 |
| **Average** |  |  |  | **8** | **4** |

Average TAT = (3 + 7 + 9 + 14 + 7) / 5 = **8**; average WT = (0 + 1 + 5 + 9 + 5) / 5 = **4**. Compare: FCFS average WT 4.6, SJF
3.6. HRRN favours short jobs (small S) but a long job's ratio grows while it
waits, so nothing starves.

</div>


### B8. Multilevel feedback queue

MLFQ with three queues: Q0 round robin q = 4, Q1 round robin q = 8, Q2 FCFS. New processes enter Q0. A process that uses its whole quantum moves down one queue. A lower queue runs only when the higher queues are empty; a new arrival in Q0 pre-empts a process from a lower queue, which goes back to the tail of its own queue. Schedule A (0, 20), B (3, 6), C (8, 3), D (14, 10). <span class="lvl h">Hard</span>

<div class="ans" markdown="1">

Events: t = 4: A moves down to Q1; t = 8: B moves down to Q1; t = 14: A is pre-empted by a new arrival, stays in its queue; t = 18: D moves down to Q1; t = 28: A moves down to Q2.

| time | runs | queue |
|---|---|---|
| 0-4 | A | Q0 |
| 4-8 | B | Q0 |
| 8-11 | C | Q0 |
| 11-14 | A | Q1 |
| 14-18 | D | Q0 |
| 18-20 | B | Q1 |
| 20-28 | A | Q1 |
| 28-34 | D | Q1 |
| 34-39 | A | Q2 |

| Process | AT | BT | CT | TAT | WT |
|---|---|---|---|---|---|
| A | 0 | 20 | 39 | 39 | 19 |
| B | 3 | 6 | 20 | 17 | 11 |
| C | 8 | 3 | 11 | 3 | 0 |
| D | 14 | 10 | 34 | 20 | 10 |

Average WT = (19 + 11 + 0 + 10) / 4 = **10**. The short job C finishes
first (11); the long job A sinks to Q2 and finishes last (39). MLFQ learns which jobs are
short without knowing the bursts in advance.

</div>


### B9. Linux CFS idea

CFS runs the task with the smallest *virtual runtime* (vruntime). After a task runs 1 ms, its vruntime grows by 1 x 1024 / weight. Task A has weight 1024, task B weight 2048, both start at vruntime 0 (ties: A first). Trace 12 ms. How much CPU time does each task get? <span class="lvl m">Medium</span>

<div class="ans" markdown="1">

| t (ms) | vruntime A (w 1024) | vruntime B (w 2048) | runs |
|---|---|---|---|
| 0 | 0 | 0 | A |
| 1 | 1 | 0 | B |
| 2 | 1 | 0.5 | B |
| 3 | 1 | 1 | A |
| 4 | 2 | 1 | B |
| 5 | 2 | 1.5 | B |
| 6 | 2 | 2 | A |
| 7 | 3 | 2 | B |
| 8 | 3 | 2.5 | B |
| 9 | 3 | 3 | A |
| 10 | 4 | 3 | B |
| 11 | 4 | 3.5 | B |

A runs 4 ms and B 8 ms: B gets **twice** the CPU because its weight is twice as
large. At the end both vruntimes are equal (4): CFS keeps the vruntimes level, which is its idea of
fairness. (Real weights: nice 0 = 1024, nice 5 = 335, nice -5 = 3121. Since Linux 6.6 the EEVDF scheduler replaces
CFS but keeps the vruntime idea.)

</div>


### B10. fork() puzzles

For each fragment (inside `main`, all forks succeed, output to a terminal), how many processes exist at the end and how many lines are printed? Then: fragment (e) with `printf("x")` (no newline) and output sent to a file prints 24 x's, not 14. Why? <span class="lvl h">Hard</span>

<div class="ans" markdown="1">

**(a)**

```c
fork(); fork(); printf("hi\n");
```

4 processes, **4** lines. Each fork doubles the processes: 1 -> 2 -> 4. Each prints once.

**(b)**

```c
for (i = 0; i < 3; i++) fork();
printf("hi\n");
```

8 processes, **8** lines. Three forks in a row: 2^3 = 8 processes, each prints once.

**(c)**

```c
if (fork() == 0) fork();
printf("hi\n");
```

3 processes, **3** lines. The parent skips the inner fork; the child forks once more: parent, child, grandchild = 3.

**(d)**

```c
fork() && fork() || fork();
printf("hi\n");
```

5 processes, **5** lines. Parent: first fork != 0, so it runs the second fork; in the parent that is != 0, so `||` stops. First child: 0, so `&&` stops and it runs the third fork (2 processes). Second child: second fork = 0, so it runs the third fork (2 processes). Total 1 + 2 + 2 = 5.

**(e)**

```c
for (i = 0; i < 3; i++) {
    fork();
    printf("x\n");
}
```

8 processes, **14** lines. After the k-th fork there are 2^k processes and each prints one line: 2 + 4 + 8 = 14.

**(f)**

```c
for (i = 0; i < 2; i++)
    if (fork() == 0) printf("child\n");
```

4 processes, **3** lines. Every new child prints once when it is created. 2 forks in a row make 3 children (1 + 2), so 3 lines.

Rule for loops: n forks in a row (no condition) make 2^n processes, so 2^n - 1 children.

Buffer trap: without `\n`, or with output sent to a file, `printf` keeps the text in a user-space **buffer**.
`fork()` copies the whole memory, buffer included, so each child inherits the unprinted x's. Every one of the 8
final processes flushes its buffer at exit: the process that went through 3 prints holds 3 x's, so the total is
8 x 3 = **24**. Fix: `fflush(stdout)` before `fork()`.

</div>


### B11. Real-time: RM and EDF

Periodic tasks with deadline = period. For each set apply the RM test, then check by simulating RM and EDF over one hyperperiod. Set 1: T1 (1, 4), T2 (2, 6), T3 (3, 12). Set 2: T1 (2, 4), T2 (2, 8), T3 (4, 16). Set 3: T1 (2, 5), T2 (4, 7). <span class="lvl h">Hard</span>

<div class="ans" markdown="1">

**Set 1**: T1 (t = 1, p = 4), T2 (t = 2, p = 6), T3 (t = 3, p = 12). U = 1/4 + 2/6 + 3/12 = **0.833**; RM bound for n = 3: 0.780. U > bound: the RM test says nothing; simulate one hyperperiod (12).

RM schedule:

| slot | T1 | T2 | T3 | T1 | T3 | T2 | T1 | T3 | idle |
|---|---|---|---|---|---|---|---|---|---|
| time | 0-1 | 1-3 | 3-4 | 4-5 | 5-6 | 6-8 | 8-9 | 9-10 | 10-12 |

RM meets every deadline. EDF (U <= 1, so guaranteed): meets every deadline.

**Set 2**: T1 (t = 2, p = 4), T2 (t = 2, p = 8), T3 (t = 4, p = 16). U = 2/4 + 2/8 + 4/16 = **1.000**; RM bound for n = 3: 0.780. U > bound: the RM test says nothing; simulate one hyperperiod (16).

RM schedule:

| slot | T1 | T2 | T1 | T3 | T1 | T2 | T1 | T3 |
|---|---|---|---|---|---|---|---|---|
| time | 0-2 | 2-4 | 4-6 | 6-8 | 8-10 | 10-12 | 12-14 | 14-16 |

RM meets every deadline. EDF (U <= 1, so guaranteed): meets every deadline.

**Set 3**: T1 (t = 2, p = 5), T2 (t = 4, p = 7). U = 2/5 + 4/7 = **0.971**; RM bound for n = 2: 0.828. U > bound: the RM test says nothing; simulate one hyperperiod (35).

RM schedule:

| slot | T1 | T2 | T1 | T2 | T1 | T2 | idle | T2 | T1 | T2 | T1 | T2 | T1 | T2 | T1 | T2 | idle |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| time | 0-2 | 2-5 | 5-7 | 7-10 | 10-12 | 12-13 | 13-14 | 14-15 | 15-17 | 17-20 | 20-22 | 22-25 | 25-27 | 27-30 | 30-32 | 32-34 | 34-35 |

RM **misses**: T2 at its deadline 7 with 1 unit(s) left. EDF (U <= 1, so guaranteed): meets every deadline:

| slot | T1 | T2 | T1 | T2 | T1 | T2 | T1 | T2 | T1 | T2 | T1 | T2 | T1 | T2 | idle |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| time | 0-2 | 2-6 | 6-8 | 8-12 | 12-14 | 14-15 | 15-17 | 17-20 | 20-22 | 22-26 | 26-28 | 28-30 | 30-32 | 32-34 | 34-35 |

Lessons: the RM bound is *sufficient, not necessary* (sets 1 and 2 pass the simulation although U is above the
bound; set 2 has *harmonic* periods, each period divides the next, and RM can then use 100 %). EDF meets every
deadline whenever U <= 1 (set 3), where RM fails.

</div>


## Part C: long answers and design

### C1. Why SJF is optimal

Show that SJF gives the minimum average waiting time when all jobs arrive at 0. Use bursts 8, 4, 2 as an example. Why is SJF still hard to use? <span class="lvl h">Hard</span>

<div class="ans" markdown="1">

Order 8, 4, 2: WT = 0, 8, 8 + 4 = 12; average = 20 / 3 = **6.67**. Order 2, 4, 8: WT = 0, 2, 6; average = 8 / 3 =
**2.67**.

*Exchange argument*: take any order in which a long job L runs just before a short job S. Swap them. S now waits
L less; L now waits S more; since S < L, the total waiting time drops by L - S > 0. Repeat until no long job is
before a short one: that order is SJF, so no order can be better.

Hard to use: the length of the **next** CPU burst is not known. Real systems predict it (exponential averaging,
question B5) or use MLFQ, which learns it from behaviour. Long jobs can starve.

</div>


### C2. Design a scheduler for a phone

Design a CPU scheduling policy for a phone with 8 cores. The touch screen must react within 16 ms, music must not stutter, and background downloads and photo processing must still finish. Name the algorithms you would combine and explain each choice. <span class="lvl h">Hard</span>

<div class="ans" markdown="1">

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

</div>

