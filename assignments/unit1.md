# Unit 1 Assignment: Introduction and OS Structure

PCC-IT503 Operating Systems | B.Tech IT, Semester 3 | Generations and types of OS, services, system calls, structure, virtual machines, UNIX and Windows, lab sheets 1 and 2

<style>.ans { break-inside: auto; }</style>

How to use this sheet: try each question first, then read the solution under it. Every number in the solutions was computed and checked by a program (`assignments/unit1.py`). Units: ms = milliseconds, us = microseconds.

## Part A: Concepts

### Q1. <span class="lvl">Easy</span> Define an operating system. Explain it as an extended machine and as a resource manager. State its three goals.

<div class="ans" markdown="1">
An *operating system (OS)* is system software that manages the computer hardware and gives programs and users a convenient interface to it.

**Two views** (Tanenbaum):

| View | Direction | What the OS does | Example |
|---|---|---|---|
| *Extended machine* | top-down | hides ugly hardware behind clean *abstractions* | a *file* instead of disk sectors; a *process* instead of registers and timers |
| *Resource manager* | bottom-up | shares the hardware fairly and safely | *time multiplexing*: CPU and printer take turns; *space multiplexing*: memory and disk are split |

Silberschatz names the second view *resource allocator* and *control program* (it stops errors and misuse).

**Goals**: (1) run user programs and make problems easier to solve; (2) *convenience*: make the computer easy to use; (3) *efficiency*: use the hardware well.
</div>

### Q2. <span class="lvl">Easy</span> Differentiate (a) kernel and shell, (b) system software and application software.

<div class="ans" markdown="1">
(a)

| | Kernel | Shell |
|---|---|---|
| role | core of the OS; does the real work on the hardware | *command interpreter*: reads a command, asks the kernel to run it |
| when | always in memory, from boot to shutdown | runs while a user is logged in |
| mode | kernel mode | user mode (an ordinary program, e.g. `/bin/bash`) |
| examples | Linux, NT kernel (`ntoskrnl.exe`) | `bash`, `zsh`, `cmd`, PowerShell, desktop (GUI shell) |

Kernel features (teacher): low-level scheduling, inter-process communication (IPC), synchronisation, context switching. In plain words: the shell is the *waiter*, the kernel is the *kitchen*.

(b)

| | System software | Application software |
|---|---|---|
| purpose | runs and manages the computer | does a task for the user |
| examples | OS, device drivers, compilers, shells | browser, word processor, games |
| hardware | OS and drivers use it directly | only through the OS |
| language | mostly C and assembly | any (Java, Python, C#) |
</div>

### Q3. <span class="lvl">Easy</span> Differentiate an interrupt and a trap. List the steps the CPU takes when an interrupt arrives. Why is a system call a trap?

<div class="ans" markdown="1">
| | Interrupt (hardware) | Trap / exception (software) |
|---|---|---|
| cause | a device: disk, keyboard, timer | the running program |
| timing | *asynchronous*: any time | *synchronous*: at a fixed instruction |
| examples | key pressed, packet arrived, timer tick | system call, divide by zero, page fault |
| result | ISR runs, program continues | kernel handler runs; it may end the program |

Steps for an interrupt:

1. The device controller finishes its work and raises an *interrupt*.
2. The CPU finishes the current instruction.
3. The CPU saves the program counter (PC) and state, and enters kernel mode.
4. The CPU reads the *interrupt vector* to find the address of the *interrupt service routine (ISR)*.
5. The ISR runs (for example, it copies data from the controller and wakes a waiting process).
6. The saved state is restored, and the program continues as if nothing happened.

A system call is made **by the running program, on purpose, at a known instruction** (`syscall` on x86-64). So it is a trap (a "software interrupt"), not a hardware interrupt.
</div>

### Q4. <span class="lvl">Medium</span> Describe the boot process of a PC, from power-on to the login prompt. Why must the first code be in ROM or flash?

<div class="ans" markdown="1">
1. **Power on**: the CPU starts executing at a fixed address in ROM / flash.
2. **Firmware (BIOS or UEFI)** runs the *power-on self-test (POST)*, finds the hardware and the boot disk.
3. **Boot loader** (for example GRUB): this is the *bootstrap program*. It loads the kernel (and an initial RAM disk) into memory and jumps to it.
4. **Kernel** starts: it sets up memory management, the scheduler and drivers, and mounts the root file system `/`.
5. **init / systemd** (process ID 1) starts the system services.
6. A **login** program and then a **shell** appear.

RAM is *volatile*: it is empty at power-on. The first code must be in non-volatile memory (ROM or flash), so it is there when the power comes on.
On Windows the chain is UEFI -> Windows Boot Manager -> `ntoskrnl.exe` -> `smss.exe`.
</div>

### Q5. <span class="lvl">Medium</span> List the types of system calls with two UNIX and one Windows example each. Describe three ways to pass parameters to a system call.

<div class="ans" markdown="1">
| Type | UNIX | Windows |
|---|---|---|
| Process control | `fork()`, `exit()`, `wait()` | `CreateProcess()` |
| File management | `open()`, `read()` | `CreateFile()` |
| Device management | `ioctl()`, `read()` | `ReadConsole()` |
| Information maintenance | `getpid()`, `alarm()` | `GetCurrentProcessId()` |
| Communication | `pipe()`, `shmget()` | `CreatePipe()` |
| Protection | `chmod()`, `umask()` | `SetFileSecurity()` |

Passing parameters:

1. *In registers*: fastest, but only a few values (Linux x86-64: number in `rax`, arguments in `rdi, rsi, rdx, r10, r8, r9`).
2. *In a block (table) in memory*; the address of the block goes in a register (Linux, Solaris).
3. *On the stack*: the program pushes, the OS pops.

Methods 2 and 3 have no limit on the number of parameters.
</div>

### Q6. <span class="lvl">Medium</span> Explain dual-mode operation and the timer. What happens if a user program runs a privileged instruction? Why must "set the timer" be privileged?

<div class="ans" markdown="1">
The CPU has a *mode bit*: 0 = *kernel mode*, 1 = *user mode*. *Privileged instructions* (I/O, set the timer, disable interrupts, halt, change the page tables) run only in kernel mode. A system call or an interrupt switches the CPU to kernel mode; the return switches it back.

If a user program runs a privileged instruction, the hardware does **not** run it. It raises a *trap* to the OS, which normally ends the program ("illegal instruction" / "general protection fault").

The *timer* interrupts the CPU after a set time (for example every 10 ms), so the kernel gets control back even from a program stuck in `while(1);`. If a user program could set or stop the timer, it could keep the CPU forever. So setting the timer must be privileged.
</div>

### Q7. <span class="lvl">Medium</span> Compare multiprogramming, multitasking (time-sharing) and multiprocessing. Distinguish hard and soft real-time systems with examples.

<div class="ans" markdown="1">
| | Multiprogramming | Time-sharing (multitasking) | Multiprocessing |
|---|---|---|---|
| CPUs | one | one (or more) | two or more |
| switch when | a job waits for I/O | the *time slice* ends, or I/O | each CPU runs its own job |
| goal | maximise CPU use | short response time | more work per second (throughput) |
| users | little interaction | many interactive users | any |
| example | OS/360 | UNIX, MULTICS | Linux or Windows on a multi-core CPU |

Multiprogramming gives *concurrency* (jobs take turns); multiprocessing gives *parallelism* (jobs run at the same instant).

| | Hard real-time | Soft real-time |
|---|---|---|
| missed deadline | system failure | lower quality |
| examples | air-bag control, pacemaker, missile guidance | video streaming, online games, VoIP |
| OS | VxWorks, QNX, FreeRTOS | Linux with real-time priorities |
</div>

## Part B: Numericals and tracing

### Q8. <span class="lvl">Easy</span> (a) Assignment 1: p = 0.4, n = 5. Find the CPU utilisation U = 1 - p^n and tabulate U for n = 1 to 5. (b) p = 0.7, n = 3: find U. What is the smallest n that gives U >= 95 %?

<div class="ans" markdown="1">
p is the fraction of time a process waits for I/O. The CPU is idle only when **all** n processes wait at the same time, with probability p^n. So U = 1 - p^n.

(a) U = 1 - 0.4^5 = 1 - 0.01024 = **98.98 %**

| n | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| U | 60.00 % | 84.00 % | 93.60 % | 97.44 % | 98.98 % |

More processes in memory -> the CPU is idle less often.

(b) U = 1 - 0.7^3 = 1 - 0.343 = **65.7 %**

For U >= 0.95: 0.7^n <= 0.05, so n >= log 0.05 / log 0.7 = -2.9957 / -0.3567 = 8.40.
n must be a whole number, so round **up**: **n = 9**.
Check: n = 8 gives 94.24 % (too low); n = 9 gives 95.96 %.
</div>

### Q9. <span class="lvl">Medium</span> Jobs A and B each need CPU 5 ms, then I/O 15 ms, then CPU 5 ms. Each job has its own I/O device. Find the finish time and the CPU utilisation (a) in a batch system that runs them one after another, (b) with multiprogramming (FCFS, A first).

<div class="ans" markdown="1">
Each character below is 1 ms; a dot means idle.

(a) Batch: A runs to the end, then B.

```
CPU   |AAAAA...............AAAAABBBBB...............BBBBB|
I/O A |.....AAAAAAAAAAAAAAA..............................|
I/O B |..............................BBBBBBBBBBBBBBB.....|
       0    5    10   15   20   25   30   35   40   45   50   
```

Finish = 25 + 25 = **50 ms**. CPU busy = 4 x 5 = 20 ms. U = 20 / 50 = **40 %**.

(b) Multiprogramming: when A starts its I/O, B gets the CPU.

```
CPU   |AAAAABBBBB..........AAAAABBBBB|
I/O A |.....AAAAAAAAAAAAAAA..........|
I/O B |..........BBBBBBBBBBBBBBB.....|
       0    5    10   15   20   25   30   
```

| time (ms) | CPU | why |
|---|---|---|
| 0-5 | A | A is first |
| 5-10 | B | A does I/O 5-20 |
| 10-20 | idle | both jobs do I/O (B: 10-25) |
| 20-25 | A | A's I/O ended at 20 |
| 25-30 | B | B's I/O ended at 25 |

Finish = **30 ms**. CPU busy = 20 ms. U = 20 / 30 = **66.7 %**.
Multiprogramming saves 50 - 30 = 20 ms because one job's I/O *overlaps* the other job's CPU work.
</div>

### Q10. <span class="lvl">Medium</span> (a) Assignment 1: a system call takes 2 ms and a context switch 1 ms. A process makes 50 system calls and runs 200 ms (without overheads). Find the total overhead and the overhead percentage. (b) Repeat for 3 ms, 0.5 ms, 40 calls, 300 ms. (c) In (b), buffering halves the number of calls. Find the new percentage.

<div class="ans" markdown="1">
Overhead per call = system-call time + context-switch time. Total time = run time + overhead.

| | per call | overhead | total time | overhead share |
|---|---|---|---|---|
| (a) | 2 + 1 = 3 ms | 50 x 3 = **150 ms** | 200 + 150 = 350 ms | 150 / 350 x 100 = **42.86 %** |
| (b) | 3 + 0.5 = 3.5 ms | 40 x 3.5 = **140 ms** | 300 + 140 = 440 ms | 140 / 440 x 100 = **31.82 %** |
| (c) | 3.5 ms | 20 x 3.5 = 70 ms | 300 + 70 = 370 ms | 70 / 370 x 100 = **18.92 %** |

Lesson: every system call costs a trap and mode switches. Fewer, larger calls cut the overhead.
</div>

### Q11. <span class="lvl">Medium</span> A time-sharing system has 5 users, a time slice q = 40 ms and a context switch s = 10 ms. (a) What share of CPU time is useful? (b) What is the worst wait before a user gets the CPU again? (c) What q gives at least 90 % useful time, and what is the worst wait then?

<div class="ans" markdown="1">
(a) Each turn uses q + s = 50 ms, of which q is useful: 40 / 50 = **80 %**.

(b) In the worst case the other 4 users each take a full turn first: (n - 1)(q + s) = 4 x 50 = **200 ms**.

(c) q / (q + s) >= 0.9 -> q >= 0.9 q + 0.9 s -> 0.1 q >= 0.9 x 10 -> **q >= 90 ms**.
Worst wait = 4 x (90 + 10) = **400 ms**.
Trade-off: a bigger slice wastes less time on switches but makes users wait longer.
</div>

### Q12. <span class="lvl">Medium</span> 90 % of a program can run in parallel. (a) Find the speed-up on 8 CPUs (Amdahl's law). (b) What is the largest possible speed-up? (c) How many CPUs give a speed-up of 5?

<div class="ans" markdown="1">
*Amdahl's law*: S = 1 / ((1 - f) + f / N), with f = parallel fraction, N = number of CPUs.

(a) S = 1 / (0.1 + 0.9 / 8) = 1 / (0.1 + 0.1125) = 1 / 0.2125 = **4.71** (not 8).

(b) As N grows, f / N -> 0, so S -> 1 / 0.1 = **10**. The serial 10 % never gets faster.

(c) 1 / (0.1 + 0.9 / N) = 5 -> 0.1 + 0.9 / N = 0.2 -> 0.9 / N = 0.1 -> **N = 9**.
This is why the teacher's slide says "the speed-up ratio with N processors is less than N".
</div>

### Q13. <span class="lvl">Hard</span> A program writes a 64 KiB file. Each system call costs 2 us of overhead. Compare (a) one `write()` per 16 bytes, (b) a 4 KiB buffer (one `write()` per 4096 bytes).

<div class="ans" markdown="1">
64 KiB = 64 x 1024 = 65536 bytes.

| | calls | overhead |
|---|---|---|
| (a) 16 bytes per call | 65536 / 16 = **4096** | 4096 x 2 = 8192 us = **8.192 ms** |
| (b) 4096 bytes per call | 65536 / 4096 = **16** | 16 x 2 = **32 us** |

Buffering makes 4096 / 16 = **256x** fewer calls. This is why `printf()` and `fwrite()` collect data in a user-space buffer and call `write()` rarely.
</div>

### Q14. <span class="lvl">Hard</span> One `read()` goes app -> file server -> disk driver and back. A user/kernel crossing costs 0.5 us; in a microkernel each message is also copied (1 us per message). Find the cost of one read on a monolithic and on a microkernel OS. At 10 000 reads per second, what share of the CPU does each spend on this overhead?

<div class="ans" markdown="1">
*Monolithic*: the file system and the driver are inside the kernel. One read = enter the kernel + leave the kernel = 2 crossings.
Cost = 2 x 0.5 = **1.0 us**.

*Microkernel*: the file server and the driver are user-mode servers. Count the crossings:

| step | crossings |
|---|---|
| app -> kernel -> file server | 2 |
| file server -> kernel -> driver | 2 |
| driver -> kernel -> file server (reply) | 2 |
| file server -> kernel -> app (reply) | 2 |
| **total** | **8** |

4 messages are copied. Cost = 8 x 0.5 + 4 x 1 = 4 + 4 = **8.0 us**.

Per second: monolithic 10 000 x 1.0 us = 10 ms = **1 %** of the CPU; microkernel 10 000 x 8.0 us = 80 ms = **8 %**.
The microkernel pays 8x more for safety: a crashed driver cannot take down the kernel.
</div>

### Q15. <span class="lvl">Medium</span> Trace `cat notes.txt` from the keyboard to the screen. Name each system call. How would you check your answer in the lab?

<div class="ans" markdown="1">
1. You type the command and press Enter: keyboard *interrupt*; the terminal driver stores the characters.
2. `bash` gets the line with `read(0, ...)` and parses it.
3. `bash` calls `fork()` (on modern Linux: `clone()`) to make a child.
4. The child calls `execve("/usr/bin/cat", ...)` and becomes `cat`.
5. `cat` calls `openat(AT_FDCWD, "notes.txt", O_RDONLY)` and gets a file descriptor, for example 3.
6. `cat` loops: `read(3, buf, ...)` then `write(1, buf, n)`; the terminal driver draws the text.
7. `read` returns 0 at end of file; `cat` calls `close(3)` and `exit_group(0)`.
8. `bash` returns from `wait4()` and prints the prompt.

Check: `strace cat notes.txt` (or `strace -c` for counts). For `ls` in a folder of two files, `strace -c ls` on Ubuntu 24.04 shows 73 calls in all; most load libraries (`openat`, `mmap`); the real work is 2 `getdents64` and 1 `write`.
</div>

## Part C: Long answers and design

### Q16. <span class="lvl">Hard</span> Draw and compare monolithic, layered, microkernel, modular and hybrid structures. Where do Linux, Windows and macOS fit?

<div class="ans" markdown="1">
Draw one stack per structure (see the deck: MS-DOS, monolithic, layered, microkernel, Linux and macOS figures).

| | Monolithic | Layered | Microkernel | Modular | Hybrid |
|---|---|---|---|---|---|
| kernel | one large program | levels 0..N | minimal: IPC, scheduling, memory | small core + loadable modules | mix |
| parts talk by | function calls | calls to the layer below | messages | function calls via interfaces | calls and messages |
| speed | fast | slower | slowest (Q14: 8 vs 2 crossings) | fast | fast |
| reliability | one bug crashes all | better | best: a server crash is local | as monolithic | between |
| change | hard | medium | easy: add a server | easy: load a module | medium |
| examples | early UNIX, MS-DOS | THE, MULTICS | Mach, QNX, MINIX 3, L4 | **Linux**, Solaris | **Windows NT**, **macOS XNU** |

- *Linux* is monolithic with *loadable kernel modules* (`lsmod`, `modprobe`). Modules run in kernel mode, so Linux is **not** a microkernel.
- *Windows NT* has microkernel ideas, but the Executive, the drivers and the HAL run in kernel mode: a *hybrid*.
- *macOS (XNU)* puts the Mach microkernel and a BSD layer in one kernel address space: a *hybrid*.
- *MS-DOS* had a *simple* structure: the 8088 CPU had no dual mode, so programs could skip layers and touch the hardware.
</div>

### Q17. <span class="lvl">Hard</span> Choose an OS type and structure for (a) a pacemaker, (b) a car dashboard, (c) a smartphone, (d) a bank's transaction server. Justify each choice.

<div class="ans" markdown="1">
| Device | Type | Structure | Why |
|---|---|---|---|
| (a) pacemaker | *hard real-time*, embedded | very small RTOS (microkernel or a simple loop) | a late pulse is a failure; small, provable code; no disk, no GUI |
| (b) car dashboard | *soft real-time*, embedded | RTOS (QNX) or Linux | a late frame lowers quality only; needs graphics and drivers |
| (c) smartphone | *mobile* OS | Android: monolithic Linux + modules; iOS: hybrid XNU | touch UI, battery saving, app *sandboxes*, many drivers |
| (d) bank server | *multiprocessor*, network / clustered | monolithic or hybrid server OS, often on VMs | throughput, reliability, *failover* to another node |

Other choices get marks when the reason is sound (for example, QNX, a microkernel, is used in cars because a crashed driver does not stop the system).
</div>

### Q18. <span class="lvl">Hard</span> Explain how a type 1 hypervisor runs a guest OS (trap and emulate). Compare type 1 and type 2 hypervisors and containers. You must run one Windows-only program and 50 small Linux web services on one Linux server: what do you use for each?

<div class="ans" markdown="1">
*Trap and emulate*: the guest kernel runs in **user mode**, although it thinks it is in kernel mode. Normal instructions run directly on the CPU at full speed. A *privileged instruction* of the guest (for example "disable interrupts") traps to the *hypervisor (VMM)*, which changes the guest's **virtual** state, not the real one, and resumes the guest. Intel VT-x and AMD-V add a guest mode to make this fast.

| | Type 1 (bare metal) | Type 2 (hosted) | Container |
|---|---|---|---|
| runs on | the hardware | a host OS, as an app | the host kernel |
| kernel per guest | yes | yes | no: **shared** |
| size, start time | GBs, minutes | GBs, minutes | MBs, seconds |
| isolation | strong | strong | weaker (one kernel bug affects all) |
| examples | ESXi, Hyper-V, Xen, KVM | VirtualBox, VMware Workstation | Docker, LXC, Incus |

Answer: the Windows program needs the Windows kernel, so run it in a **VM** (KVM on the Linux server). The 50 Linux services share the Linux kernel, so use **containers**: small, fast to start, easy to manage. Linux builds containers from *namespaces* (what a process can see) and *cgroups* (how much it can use).
</div>

### Q19. <span class="lvl">Medium</span> Compare UNIX/Linux and Windows: architecture, process creation, file system and user interface. Give the commands for Assignment 1 Q1, Q4 and Q5 on both systems.

<div class="ans" markdown="1">
| Feature | UNIX / Linux | Windows |
|---|---|---|
| kernel | monolithic (+ modules) | hybrid NT: Executive, kernel, drivers, HAL |
| process creation | `fork()` + `exec()` | `CreateProcess()` |
| file system | one tree from `/`; ext4, XFS; "everything is a file" | drive letters `C:\`; NTFS |
| names | case-sensitive | case-insensitive |
| interface | CLI first (`bash`); many GUIs | GUI first; `cmd`, PowerShell |
| source | open (Linux, BSD) or closed | closed |

| Task | Linux | Windows |
|---|---|---|
| OS and kernel version | `uname -a`, `cat /etc/os-release` | `ver`, `systeminfo` |
| architecture | `uname -m`, `arch` | `echo %PROCESSOR_ARCHITECTURE%` |
| list, copy files | `ls -l`, `cp a b` | `dir`, `copy a b` |
| list processes | `ps aux`, `top` | `tasklist`, `Get-Process`, Task Manager |
| end a process | `kill PID` | `taskkill /PID n`, `Stop-Process` |

The *HAL* (hardware abstraction layer) hides hardware differences, so only the HAL changes when NT moves to new hardware. A Win32 call passes app -> `kernel32.dll` -> `ntdll.dll` -> `syscall` -> Executive.
</div>

### Q20. <span class="lvl">Medium</span> Assignment 1 Q3: write a C program with `fork()`, `getpid()` and `wait()`. Explain the output. How many processes exist after `fork(); fork(); fork();`?

<div class="ans" markdown="1">
```c
#include <stdio.h>
#include <unistd.h>
#include <sys/wait.h>

int main(void) {
    pid_t pid = fork();              /* now two processes run this line */
    if (pid == 0) {
        printf("child  %d, parent %d\n", getpid(), getppid());
    } else {
        wait(NULL);                  /* block until the child ends */
        printf("parent %d, child %d\n", getpid(), pid);
    }
    return 0;
}
```

Compile and run: `gcc fork.c -o fork && ./fork`.

- `fork()` returns **0** in the child and the **child's PID** in the parent (-1 on error).
- The parent calls `wait()`, so the child's line always prints first.
- The PIDs change on every run.

`fork(); fork(); fork();`: each `fork()` doubles the number of processes: 1 -> 2 -> 4 -> 8. So **2^3 = 8** processes exist, of which 2^3 - 1 = **7** are new.
</div>

## Appendix: key terms

| Term | Meaning |
|---|---|
| kernel | core of the OS, always in memory, runs in kernel mode |
| shell | command interpreter between the user and the kernel |
| system call | request from a program to the kernel, made by a trap |
| API | application programming interface: library calls (POSIX, Win32) |
| trap | synchronous switch to the kernel caused by the running program |
| interrupt | asynchronous signal from a device to the CPU |
| ISR | interrupt service routine: the handler for one interrupt |
| mode bit | hardware bit: 0 = kernel mode, 1 = user mode |
| bootstrap program | first code at power-on; loads the kernel |
| multiprogramming | many jobs in memory; the CPU switches when a job waits for I/O |
| time-sharing | the CPU switches on a timer; many interactive users |
| SMP | symmetric multiprocessing: every CPU runs the OS |
| RTOS | real-time OS: results must meet deadlines |
| microkernel | minimal kernel; services run as user-mode servers |
| loadable module | code added to a running kernel (Linux `.ko` file) |
| hypervisor (VMM) | software that creates and runs virtual machines |
| container | isolated group of processes that shares the host kernel |
| HAL | hardware abstraction layer in Windows NT |
| POSIX | IEEE standard interface for UNIX-like systems |
| file descriptor | small integer for an open file: 0 stdin, 1 stdout, 2 stderr |
| policy / mechanism | what to do / how to do it |
