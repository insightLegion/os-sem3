# Unit 3 Assignment: Inter-process Communication
PCC-IT503 Operating Systems | B.Tech IT, Semester 3 | 19 questions, easy to hard, each with a full solution. Numbers are computed and checked by `assignments/unit3.py`.

## Part A: short concept questions

### 1. Basic terms <span class="lvl">Easy</span>

Define *race condition*, *critical section* and *mutual exclusion*.
State the three requirements that every solution to the critical-section problem must meet.

<div class="ans" markdown="1">

**Solution.**

- *Race condition*: two or more processes read and write shared data at the same time, and the final result
  depends on the order in which their instructions run.
- *Critical section (CS)*: the part of a program that accesses shared data.
- *Mutual exclusion*: at most one process is in its critical section at any time.

The three requirements:

1. *Mutual exclusion*: if one process is in its CS, no other process is in its CS.
2. *Progress*: if the CS is free and some processes want to enter, only the processes in their entry or exit
   sections take part in the decision, and the decision cannot be put off for ever.
3. *Bounded waiting*: after a process asks to enter, there is a limit on how many times other processes can
   enter before it gets in.

No assumption is allowed about the speed of the processes or the number of CPUs.

</div>

### 2. Two models of IPC <span class="lvl">Easy</span>

Give two differences between *shared memory* and *message passing*.
Name one Linux system call for each. A classmate says "a FIFO is full duplex". Is this correct on Linux?

<div class="ans" markdown="1">

**Solution.**

| | Shared memory | Message passing |
|---|---|---|
| Kernel use | only to set the region up | copies every message |
| Speed | fastest (plain loads and stores) | slower (a system call per message) |
| Synchronization | the processes must do it (semaphores, mutexes) | built in (a blocking `receive()` waits) |
| Across machines | no | yes (sockets) |
| Linux calls | `shm_open()` + `mmap()`, or `shmget()` + `shmat()` | `mq_send()` / `mq_receive()`, `msgsnd()`, `pipe()`, sockets |

A Unix *FIFO* (named pipe) is *half duplex*: data goes one way. For two-way talk, open two FIFOs.
(Windows named pipes can be full duplex, which is where the claim comes from.)

</div>

### 3. Strict alternation <span class="lvl m">Medium</span>

Two processes use `int turn = 0;`. P0 runs
`while (turn != 0); CS; turn = 1; remainder;` in a loop, P1 the same with 0 and 1 swapped.
Show that mutual exclusion holds but progress does not.

<div class="ans" markdown="1">

**Solution.**

*Mutual exclusion holds*: P0 enters only when `turn == 0` and P1 only when `turn == 1`. `turn` has one value,
so both cannot pass their while loops at the same time.

*Progress fails*. A run that shows it:

| Step | Event | turn |
|---|---|---|
| 1 | P0 enters, leaves, sets turn = 1 | 1 |
| 2 | P1 enters, leaves, sets turn = 0 | 0 |
| 3 | P0 enters, leaves, sets turn = 1 | 1 |
| 4 | P1 is busy in a long remainder section | 1 |
| 5 | P0 wants the CS again and waits, although the CS is free | 1 |

P1 is not in its entry or exit section, but it still decides that P0 cannot enter. That breaks progress.

</div>

### 4. Peterson's solution with two lines swapped <span class="lvl m">Medium</span>

In Peterson's entry section, the lines
`flag[i] = true;` and `turn = j;` are swapped, so a process first sets `turn = j` and then `flag[i] = true`.
Is mutual exclusion still guaranteed? Give an order of steps or a proof.

<div class="ans" markdown="1">

**Solution.**

It is *not* guaranteed. (A program that tried every interleaving found a reachable state with both processes
in the CS.) One bad order, starting with `flag[0] = flag[1] = false`:

| Step | P0 | P1 | flag[0] | flag[1] | turn |
|---|---|---|---|---|---|
| 1 | turn = 1 | | F | F | 1 |
| 2 | | turn = 0 | F | F | 0 |
| 3 | | flag[1] = true | F | T | 0 |
| 4 | | test: flag[0]? false, so enter CS | F | T | 0 |
| 5 | flag[0] = true | | T | T | 0 |
| 6 | test: flag[1] && turn == 1? turn is 0, so enter CS | | T | T | 0 |

Both are in the CS. The order matters: a process must announce `flag[i] = true` *before* it gives the turn
away; otherwise the other process can read an old `false` flag.

</div>

### 5. Busy waiting, blocking and one CPU <span class="lvl m">Medium</span>

Compare a *spinlock* with a *blocking* semaphore
(three points). Why is a spinlock useless on a single CPU, and what can go wrong there if a high-priority task
spins on a lock that a low-priority task holds?

<div class="ans" markdown="1">

**Solution.**

| | Spinlock | Blocking semaphore / mutex |
|---|---|---|
| Waiting | loops on the CPU | sleeps in a queue |
| Cost | wasted CPU cycles | two context switches |
| Best for | short critical sections on a multiprocessor | long critical sections, any machine |

On one CPU, while a process spins, the lock holder cannot run, so the lock cannot be released during that time
slice: the spinning only burns the rest of the slice.

With strict priority scheduling it is worse. The high-priority task H spins and is always chosen by the
scheduler; the low-priority holder L never runs, so it never releases the lock. H spins for ever: the system
hangs. This is an extreme form of *priority inversion*. Cure: block instead of spinning, and use *priority
inheritance*.

</div>

### 6. Monitors <span class="lvl m">Medium</span>

What is a *monitor*? How is `x.signal()` on a condition variable different from
`signal(S)` on a semaphore? Why does Java code write `while (count == 0) wait();` and not `if`?

<div class="ans" markdown="1">

**Solution.**

A *monitor* is a language construct: shared data, the operations on it, and initialization code in one module.
The compiler makes sure that only one process at a time runs any operation of the monitor, so mutual exclusion
needs no code from the programmer.

- `signal(S)` on a semaphore always adds 1: it is *remembered* even if nobody waits.
- `x.signal()` wakes one process waiting on `x`; if nobody waits, it does *nothing* (it is lost).

Java uses *Mesa* semantics (signal and continue): `notifyAll()` only moves the waiter to the ready state. Before
it runs again, another thread can enter and change `count`. So the woken thread must test the condition again:
`while`, not `if`. (With *Hoare* semantics the waiter runs at once and `if` would be enough.)

</div>

## Part B: numericals and tracing

### 7. Counting interleavings <span class="lvl">Easy</span>

`count = 5`. The producer runs `count++` and the consumer
`count--`; each compiles to three machine instructions (load, change, store). (a) How many different orders of the
six instructions exist? (b) How many give 4, 5 and 6? (c) Same question for two `count++` starting at 0.

<div class="ans" markdown="1">

**Solution.**

(a) Each process keeps its own three instructions in order, so an order is a choice of the 3 positions (out of 6)
that belong to the producer: C(6, 3) = 6! / (3! 3!) = *20*.

(b) We ran all 20 orders:

| final count | 4 | 5 | 6 |
|---|---|---|---|
| number of orders | 9 | 2 | 9 |

Only the 2 *serial* orders (all of the producer first, or all of the consumer first) give the correct 5.
If the stores come in the order "producer, then consumer" after both loads, the consumer's value 4 wins; in the
other order the producer's 6 wins.

(c) Two `count++` from 0: again 20 orders; 2 give 2 (the two serial orders) and 18 give 1
(a lost update).

</div>

### 8. Semaphore arithmetic <span class="lvl">Easy</span>

(a) A counting semaphore S = 10. 6 `wait()` and 4 `signal()`
operations complete. Final value? (b) S = 7; 20 `wait()` and 15 `signal()`. (c) S = 4; six processes call
`wait()` and nobody signals. What is S, and how many processes sleep?

<div class="ans" markdown="1">

**Solution.**

Rule (blocking semaphore): every `wait()` subtracts 1, every `signal()` adds 1.

(a) S = 10 - 6 + 4 = *8*.

(b) S = 7 - 20 + 15 = *2*.

(c) The value goes 3, 2, 1, 0, -1, -2:

| Call | S | Queue |
|---|---|---|
| P1 wait(S) | 3 | - |
| P2 wait(S) | 2 | - |
| P3 wait(S) | 1 | - |
| P4 wait(S) | 0 | - |
| P5 wait(S) | -1 | P5 |
| P6 wait(S) | -2 | P5 P6 |

S = *-2*; a negative value -k means *k = 2* processes sleep (P5 and P6).

</div>

### 9. A semaphore queue trace <span class="lvl m">Medium</span>

S = 2 (blocking semaphore, FIFO queue). P1, P2, P3, P4 call
`wait(S)` in this order; then P1, P2, P3 call `signal(S)`. Give S, the queue and the effect after each call.

<div class="ans" markdown="1">

**Solution.**

| Call | S | Queue | Effect |
|---|---|---|---|
| P1 wait(S) | 1 | - | enters |
| P2 wait(S) | 0 | - | enters |
| P3 wait(S) | -1 | P3 | blocks |
| P4 wait(S) | -2 | P3 P4 | blocks |
| P1 signal(S) | -1 | P4 | wakes P3 |
| P2 signal(S) | 0 | - | wakes P4 |
| P3 signal(S) | 1 | - | no waiter |

- `wait`: S = S - 1; if S < 0 the caller joins the queue and blocks.
- `signal`: S = S + 1; if S <= 0 the first process in the queue wakes up.

Check: 2 - 4 + 3 = 1. At no time are more than 2 processes past `wait(S)` and not yet signalled.

</div>

### 10. What can be printed? (1) <span class="lvl m">Medium</span>

Semaphores s = 0, t = 0.

```
P1: print("A"); signal(s); wait(t); print("C");
P2: wait(s);    print("B"); signal(t); print("D");
```
List every possible output.

<div class="ans" markdown="1">

**Solution.**

Write down the order rules that the semaphores force:

1. `wait(s)` in P2 needs P1's `signal(s)`, so *A before B*.
2. `wait(t)` in P1 needs P2's `signal(t)`, so *B before C*.
3. Inside P2, *B before D*.

So the output starts with A B, and C and D can come in either order. Possible outputs: *ABCD, ABDC*.
(Checked by running all interleavings.)

</div>

### 11. What can be printed? (2) <span class="lvl m">Medium</span>

```
P1: repeat 2 times { wait(a); print("X"); signal(b); }
P2: repeat 2 times { wait(b); print("Y"); signal(a); }
```
List the possible outputs for (a) a = 1, b = 0; (b) a = 1, b = 1; (c) a = 0, b = 0.

<div class="ans" markdown="1">

**Solution.**

(a) a = 1, b = 0: only P1 can start. After each X, P1 needs a new `signal(a)`, which only P2 gives after a Y.
Output: *XYXY*: strict alternation.

(b) a = 1, b = 1: both can start, so the first letter can be X or Y. Each process starts with one "credit" and
gets one more per letter of the other process. So in every prefix of the output, the number of X's and the
number of Y's differ by at most 1 (XXYY and YYXX are impossible). Outputs: *XYXY, XYYX, YXXY, YXYX*.

(c) a = 0, b = 0: both block on their first `wait`. Nothing is printed: *deadlock*.

</div>

### 12. An interleaving puzzle <span class="lvl m">Medium</span>

x = 0. P1 runs `x = x + 1; x = x + 1;` and P2 runs `x = 2 * x;`.
(a) If each statement is atomic, what final values are possible? (b) If each statement is load, compute, store
(one register per process), what final values are possible?

<div class="ans" markdown="1">

**Solution.**

(a) P2's one statement can come before, between or after P1's two statements:

| P2 runs | computation | x |
|---|---|---|
| first | 0 * 2 = 0, then + 1 + 1 | 2 |
| in the middle | 0 + 1 = 1, 1 * 2 = 2, + 1 | 3 |
| last | 0 + 1 + 1 = 2, 2 * 2 | 4 |

Possible values: *2, 3, 4*.

(b) Now there are 9 instructions (6 for P1, 3 for P2): C(9, 3) = 84 orders. Running all of them
gives: 0 (18 orders), 1 (9 orders), 2 (55 orders), 3 (1 orders), 4 (1 orders). The new values 0 and 1 are *lost updates*: for example, P2 loads 0, P1 does both increments
(x = 2), then P2 stores 2 * 0 = 0.

</div>

### 13. Bakery tickets <span class="lvl m">Medium</span>

Four processes use the Bakery algorithm, all tickets 0 at the start.
P0 takes a ticket alone. Then P1 and P3 compute `max` at the same moment, before either stores its ticket.
Then P2 takes a ticket. Give each ticket and the order of entry. Why does the algorithm need `choosing[]`?

<div class="ans" markdown="1">

**Solution.**

`number[i] = 1 + max(number[])`:

| Process | max seen | ticket | order of entry |
|---|---|---|---|
| P0 | 0 | 1 | 1 |
| P1 | 1 | 2 | 2 |
| P2 | 2 | 3 | 4 |
| P3 | 1 | 2 | 3 |

P1 and P3 both get 2. Ties are broken by the process number: (2, 1) < (2, 3), so P1 goes before P3.
Order: P0, P1, P3, P2.

*Why choosing[]*: without it, P3 (larger id) could test P1 while P1 has computed max but not yet stored its
ticket. P3 sees number[1] = 0 and enters. Then P1 stores 2, compares with P3's (2, 3), finds itself smaller and
also enters: two processes in the CS. `while (choosing[j]);` makes P3 wait until P1's ticket is stored.

</div>

### 14. Priority inversion <span class="lvl h">Hard</span>

Three tasks, priorities H > M > L, run on one CPU with pre-emptive
priority scheduling (one time unit per step). L arrives at t = 0: it runs 1 unit, locks a mutex, runs 3 units,
unlocks, runs 1 unit. H arrives at t = 2: runs 1 unit, locks the same mutex, runs 1 unit, unlocks, runs 1 unit.
M arrives at t = 3 and runs 4 units. Draw who runs in each time unit (a) with a plain mutex and (b) with
priority inheritance. When does H finish?

<div class="ans" markdown="1">

**Solution.**

(a) Plain mutex:

| t | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| runs | L | L | H | M | M | M | M | L | L | H | H | L |

At t = 3 H asks for the mutex, which L holds: H blocks. M has a higher priority than L, so M runs t = 3 to 7.
Only then can L finish its critical section (t = 7, 8) and unlock. H runs t = 9, 10: *H finishes at
t = 11*. H waited for M, a task that has nothing to do with the mutex: *priority inversion*.

(b) Priority inheritance:

| t | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| runs | L | L | H | L | L | H | H | M | M | M | M | L |

When H blocks at t = 3, L inherits H's priority, so M cannot pre-empt it. L finishes the critical section at
t = 3, 4, unlocks, drops back to its own priority, and H runs t = 5, 6: *H finishes at t = 7*.
M then runs 7 to 10 and L ends at 12 in both cases. (This is the Mars Pathfinder fault of 1997.)

</div>

### 15. Readers-writers timeline <span class="lvl h">Hard</span>

Readers R1, R2, R3, R4 arrive at t = 0, 1, 3, 6; each reads for
4 units. Writer W1 arrives at t = 2 and writes for 3 units. Give start and end times and waiting times under
(a) the first version (readers first) and (b) the second version (writers first).

<div class="ans" markdown="1">

**Solution.**

| Process | arrives | first version: start-end | wait | second version: start-end | wait |
|---|---|---|---|---|---|
| R1 | 0 | 0-4 | 0 | 0-4 | 0 |
| R2 | 1 | 1-5 | 0 | 1-5 | 0 |
| W1 | 2 | 10-13 | 8 | 5-8 | 3 |
| R3 | 3 | 3-7 | 0 | 8-12 | 5 |
| R4 | 6 | 6-10 | 0 | 8-12 | 2 |

(a) Readers first: a new reader may start whenever another reader is reading. R3 joins at 3 (R1, R2 read),
R4 joins at 6 (R3 reads). Readers overlap without a gap until t = 10, so W1 waits *8*
units. If readers kept arriving, W1 would *starve*.

(b) Writers first: once W1 waits (t = 2), new readers must wait. R1 and R2 finish at 4 and 5; W1 writes 5 to 8;
then R3 and R4 read together 8 to 12. W1 waits only *3*, but R3 now waits
5 and R4 waits 2: with many writers, *readers* could starve.

</div>

## Part C: long and design questions

### 16. Is this solution correct? <span class="lvl h">Hard</span>

For each two-process entry protocol below, say whether
mutual exclusion holds and whether the processes can get stuck. Give a bad order of steps where one exists.

```
(a) flag[i] = true;  while (flag[j]) ;          CS   flag[i] = false;
(b) while (flag[j]) ;  flag[i] = true;          CS   flag[i] = false;
(c) flag[i] = true;  turn = i;
    while (flag[j] && turn == j) ;              CS   flag[i] = false;
```

<div class="ans" markdown="1">

**Solution.**

A program explored every interleaving of each protocol; its verdicts agree with the hand traces below.

| Protocol | Mutual exclusion | Can get stuck |
|---|---|---|
| (a) set flag, then wait | holds | yes |
| (b) wait, then set flag | fails | no |
| (c) Peterson with turn = i | fails | no |
| Peterson (for comparison) | holds | no |

(a) P0: flag[0] = true; P1: flag[1] = true; now each waits for the other's flag to drop: both spin for ever.
Mutual exclusion holds, but *progress* fails (a deadlock; with a back-off and retry it becomes a *livelock*).

(b) P0 tests flag[1] (false); switch; P1 tests flag[0] (false); P0 sets flag[0] and enters; P1 sets flag[1]
and enters. *Both in the CS*: the test and the set are two separate steps.

(c) P0: flag[0] = true, turn = 0, test flag[1] (false): enters. P1: flag[1] = true, turn = 1, test
`flag[0] && turn == 0`: turn is 1, so false: enters. *Both in the CS*. Giving the turn to yourself is useless;
Peterson gives it to the *other* process.

</div>

### 17. Dining philosophers <span class="lvl h">Hard</span>

(a) Show how the solution "one semaphore per chopstick, take left
then right" deadlocks. (b) Give two different fixes and say for each whether starvation is still possible.
(c) At most how many philosophers can eat at the same time, and why?

<div class="ans" markdown="1">

**Solution.**

(a) All five get hungry together. Each does `wait(chopstick[i])` and gets its left chopstick; now all five
chopsticks are taken. Each then waits on `chopstick[(i + 1) % 5]`, which its neighbour holds. Nobody can
eat or put a chopstick down: *circular wait*, deadlock.

(b) Fixes (any two):

| Fix | Why no deadlock | Starvation? |
|---|---|---|
| At most 4 philosophers at the table (`semaphore room = 4`) | among 4 people and 5 chopsticks, one gets two | no, with FIFO semaphores |
| Odd philosophers take left first, even ones right first | the circle of waiting is broken | no, with FIFO semaphores |
| Take both chopsticks in one critical section, or the monitor solution | no one holds one and waits for another | yes: two neighbours can take turns and keep the middle one hungry |

(c) Each eater uses 2 of the 5 chopsticks and neighbours cannot eat together, so at most 5 // 2 = *2*
philosophers eat at once (for example P0 and P2).

</div>

### 18. Cigarette smokers with pushers <span class="lvl h">Hard</span>

An agent repeatedly puts two of {tobacco, paper,
matches} on the table (it signals two of the semaphores `tobacco`, `paper`, `match`) and then waits on
`agentSem`. Each smoker has an endless supply of one item. The agent code may not be changed. Write semaphore
code so that the right smoker always takes the two items, and explain why the naive smoker code deadlocks.

<div class="ans" markdown="1">

**Solution.**

*Naive code*: the smoker with matches does `wait(tobacco); wait(paper);`. If the agent puts tobacco and
matches, the smoker with paper may take the tobacco, and the smoker with matches may not get anything: each
holds one item and waits for an item that never comes: deadlock.

*Solution with pushers* (one helper per item; they record what is on the table):

```
semaphore agentSem = 1, tobacco = 0, paper = 0, match = 0;
semaphore tobaccoSem = 0, paperSem = 0, matchSem = 0, mutex = 1;
bool isTobacco = false, isPaper = false, isMatch = false;

/* pusher for tobacco; the paper and match pushers are the same, rotated */
while (true) {
    wait(tobacco);
    wait(mutex);
    if (isPaper) {             /* tobacco + paper: wake the match smoker */
        isPaper = false;
        signal(matchSem);
    } else if (isMatch) {      /* tobacco + match: wake the paper smoker */
        isMatch = false;
        signal(paperSem);
    } else {
        isTobacco = true;      /* first item: just note it */
    }
    signal(mutex);
}

/* smoker who has matches */
while (true) {
    wait(matchSem);
    make_cigarette();
    signal(agentSem);
    smoke();
}
```

Each item wakes its pusher. The first pusher only notes its item; the second sees both items and wakes the one
smoker who has the third. The flags are shared, so `mutex` protects them. Only one smoker is woken per round,
so no smoker holds a single item: no deadlock.

</div>

### 19. Lab: more producers and consumers <span class="lvl h">Hard</span>

The lab program (slide 48) has one producer and one
consumer. (a) Change it for 2 producers and 2 consumers, each moving 10 items. What must change? (b) Is the mutex
still needed with one producer and one consumer? (c) What happens if a producer calls
`pthread_mutex_lock(&m)` before `sem_wait(&empty)`?

<div class="ans" markdown="1">

**Solution.**

(a) Create the threads in a loop: `pthread_t p[2], c[2];` and `pthread_create` / `pthread_join` for each.
Each thread still runs 10 iterations, so 20 items go through the buffer. The semaphores do not change
(`empty = N`, `full = 0`); the total number of `sem_wait(&full)` calls (20) equals the number of
`sem_post(&full)` calls, so no thread is left blocked.

(b) With one producer and one consumer, the producer changes only `in` and the consumer only `out`, and the
semaphores keep them on different slots, so the program works without the mutex. With *two* producers, both can
read the same `in`, write the same slot and lose an item: a race condition on `buf[in]` and `in`. The mutex is
needed.

(c) If the buffer is full, the producer holds `m` and sleeps on `empty`. A consumer then blocks on
`pthread_mutex_lock(&m)` and can never call `sem_post(&empty)`: *deadlock*. Rule: wait on the counting
semaphore first, then lock the mutex.

Build and run: `gcc pc.c -o pc -pthread && ./pc`.

</div>
