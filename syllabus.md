# Operating Systems (PCC-IT503)

B.Tech Information Technology, Semester 3. Theory: 3 lectures per week.

**Prerequisite:** Computer Organization and Architecture.

## Lecture slides

| Unit | Topic | Lectures | Slides | Assignment |
|---|---|---|---|---|
| 1 | Introduction and OS structure | 3 | [unit1.pdf](docs/slides/unit1.pdf) / [unit1.pptx](docs/slides/unit1.pptx) | [unit1.pdf](docs/assignments/unit1.pdf) |
| 2 | Processes, threads and CPU scheduling | 10 | [unit2.pdf](docs/slides/unit2.pdf) / [unit2.pptx](docs/slides/unit2.pptx) | [unit2.pdf](docs/assignments/unit2.pdf) |
| 3 | Inter-process communication | 5 | [unit3.pdf](docs/slides/unit3.pdf) / [unit3.pptx](docs/slides/unit3.pptx) | [unit3.pdf](docs/assignments/unit3.pdf) |
| 4 | Deadlocks | 5 | [unit4.pdf](docs/slides/unit4.pdf) / [unit4.pptx](docs/slides/unit4.pptx) | [unit4.pdf](docs/assignments/unit4.pdf) |
| 5 | Memory management | 5 | [unit5.pdf](docs/slides/unit5.pdf) / [unit5.pptx](docs/slides/unit5.pptx) | [unit5.pdf](docs/assignments/unit5.pdf) |
| 6 | I/O, file and disk management | 5 | [unit6.pdf](docs/slides/unit6.pdf) / [unit6.pptx](docs/slides/unit6.pptx) | [unit6.pdf](docs/assignments/unit6.pdf) |

The course website is [docs/index.html](docs/index.html) (served by GitHub Pages from `docs/`).
Slides are built from [slides/](slides/): `python slides/unitN.py` writes `docs/slides/unitN.pptx` and `.pdf`.
Assignments are built from [assignments/](assignments/): `python assignments/unitN.py` writes `docs/assignments/unitN.pdf`.
The teacher's original material is in [material/](material/).

## Objectives

1. To learn the mechanisms of the OS to handle processes and threads and their communication.
2. To learn the mechanisms involved in memory management in contemporary operating systems.
3. To gain knowledge of distributed operating system concepts: architecture, mutual exclusion algorithms, deadlock detection algorithms and agreement protocols.
4. To know the components and management aspects of concurrency management.

## Units

### Unit 1: Introduction (3 lectures)

Generations of operating systems, types of operating systems, OS services, system calls. Structure of an OS: layered, monolithic, microkernel. Concept of a virtual machine. Case study on UNIX and Windows.

### Unit 2: Processes, threads and scheduling (10 lectures)

- **Processes:** definition, process relationship, different states of a process, process state transitions, Process Control Block (PCB), context switching.
- **Threads:** definition, various states, benefits of threads, types of threads, concept of multithreading.
- **Process scheduling:** foundation and scheduling objectives, types of schedulers.
- **Scheduling criteria:** CPU utilization, throughput, turnaround time, waiting time, response time.
- **Scheduling algorithms:** pre-emptive and non-pre-emptive; FCFS, SJF, RR.
- **Multiprocessor scheduling. Real-time scheduling:** RM and EDF.

### Unit 3: Inter-process communication (5 lectures)

Critical section, race conditions, mutual exclusion, hardware solution, strict alternation, Peterson's solution, the producer-consumer problem, semaphores, event counters, monitors, message passing. Classical IPC problems: readers and writers, dining philosophers, etc.

### Unit 4: Deadlocks (5 lectures)

Definition, necessary and sufficient conditions for deadlock, deadlock prevention, deadlock avoidance (Banker's algorithm), deadlock detection and recovery.

(The university text for this unit repeats the IPC topics of unit 3: producer-consumer, semaphores, event counters, monitors, message passing, readers-writers, dining philosophers. The unit 4 slides treat them only as deadlock examples.)

### Unit 5: Memory management (5 lectures)

- **Basics:** logical and physical address map.
- **Contiguous allocation:** fixed and variable partitions, internal and external fragmentation, compaction.
- **Paging:** principle of operation, page allocation, hardware support for paging, protection and sharing, disadvantages of paging.
- **Virtual memory:** hardware and control structures, locality of reference, page fault, working set, dirty page / dirty bit, demand paging.
- **Page replacement algorithms:** Optimal, First In First Out (FIFO), Second Chance (SC), Not Recently Used (NRU), Least Recently Used (LRU).

(The hours for this unit are missing in the university text; the lesson plan gives it lectures 19 to 23.)

### Unit 6: I/O, file and disk management (5 lectures)

- **I/O hardware:** I/O devices, device controllers, direct memory access.
- **Principles of I/O software:** goals, interrupt handlers, device drivers, device-independent I/O software.
- **Secondary-storage structure:** disk structure, disk scheduling algorithms.
- **File management:** concept of a file, access methods, file types, file operations, directory structure, file-system structure, allocation methods (contiguous, linked, indexed), free-space management (bit vector, linked list, grouping), directory implementation (linear list, hash table), efficiency and performance.
- **Disk management:** disk structure, disk scheduling (FCFS, SSTF, SCAN, C-SCAN), disk reliability, disk formatting, boot block, bad blocks.

## Course outcomes

On completion of the course, students will be able to:

| CO | Statement |
|---|---|
| CO1 | Explain the structure of different operating systems and their functions. |
| CO2 | Identify processes, threads, and the communication between application programs and hardware devices through system calls. |
| CO3 | Analyze CPU scheduling algorithms. Inspect process synchronization and its consequences. |
| CO4 | Inspect process synchronization and deadlock. |
| CO5 | Apply different memory management schemes. |
| CO6 | Analyze different file systems, I/O devices, disk scheduling and different security vulnerabilities. |

## Textbooks and reference books

1. Abraham Silberschatz, Peter Galvin, Greg Gagne: *Operating System Concepts Essentials*, 9th edition, Wiley Asia Student Edition.
2. William Stallings: *Operating Systems: Internals and Design Principles*, 5th edition, Prentice Hall of India.
3. Charles Crowley: *Operating System: A Design-oriented Approach*, 1st edition, Irwin Publishing.
4. Gary J. Nutt: *Operating Systems: A Modern Perspective*, 2nd edition, Addison-Wesley.
5. Maurice Bach: *Design of the Unix Operating System*, 8th edition, Prentice-Hall of India.
6. Daniel P. Bovet, Marco Cesati: *Understanding the Linux Kernel*, 3rd edition, O'Reilly and Associates.
