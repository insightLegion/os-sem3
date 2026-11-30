# Unit 4 Assignment: Deadlocks

PCC-IT503 Operating Systems | B.Tech IT, Semester 3 | Definition, conditions, RAG, prevention, avoidance (Banker's algorithm), detection and recovery, lab assignment 7

<style>.ans { break-inside: auto; }</style>

How to use this sheet: try each question first, then read the solution under it. Every number in the solutions was computed and checked by a program.
Notation: vectors are compared *element by element*: X <= Y means X[j] <= Y[j] for every resource type j. Processes are numbered from P0 unless the question says otherwise.

## Part A: Concepts


### Q1. <span class="lvl">Easy</span> Define a deadlock. State the four necessary conditions (Coffman conditions).

<div class="ans" markdown="1">
A set of processes is *deadlocked* when every process in the set waits for an event that only another process in the set can cause. The event is usually the release of a resource. All four conditions must hold at the same time:

1. *Mutual exclusion*: at least one resource is non-shareable (one process at a time).
2. *Hold and wait*: a process holds at least one resource and waits for more.
3. *No preemption*: a resource is released only by the process that holds it.
4. *Circular wait*: P0 waits for P1, P1 for P2, ..., Pn for P0.

Example: traffic gridlock. Each car holds its piece of road (1, 2), no car can be lifted away (3), and the queue goes round the block (4).
</div>


### Q2. <span class="lvl">Easy</span> Compare deadlock, livelock and starvation. Give one example of each.

<div class="ans" markdown="1">
| | Deadlock | Livelock | Starvation |
|---|---|---|---|
| State of the processes | blocked, do nothing | running, change state again and again | one process waits, others run |
| Progress | none | none | others progress |
| Ends by itself? | never | possible, by chance | possible, not guaranteed |
| Example | P0 holds S, waits for Q; P1 holds Q, waits for S | two threads use `trylock`, both back off and retry in step forever | a low-priority process never gets the CPU |
| Cure | prevent, avoid, or detect and recover | random back-off times | *aging* |

Deadlocked processes also starve, but a starving process need not be deadlocked.
</div>


### Q3. <span class="lvl m">Medium</span> A resource-allocation graph (RAG) has a cycle. Is the system deadlocked? Explain both cases.

<div class="ans" markdown="1">
- *Single instance* of every resource type in the cycle: yes. A cycle is necessary **and sufficient**.
- *Several instances*: not always. A cycle is necessary but **not sufficient**. A process outside the cycle can hold an instance and release it, which breaks the cycle (see Q13, exercise 2).
- No cycle: never a deadlock, in both cases.

Related point: a *safe* state has no deadlock; an *unsafe* state can lead to deadlock but is not a deadlock yet. Deadlocked states are a subset of unsafe states.
</div>


### Q4. <span class="lvl m">Medium</span> For each Coffman condition, say how deadlock prevention breaks it and what it costs. Which one is practical, and why does it work?

<div class="ans" markdown="1">
| Condition | How to break it | Cost |
|---|---|---|
| Mutual exclusion | make resources shareable (read-only files, spooling) | not possible for printers or mutex locks |
| Hold and wait | request all resources at the start, or only when holding none | low utilization, starvation |
| No preemption | a waiting process gives up what it holds | only for resources whose state can be saved (CPU, memory) |
| Circular wait | number the resource types; request only in increasing order | **practical**: lock ordering |

Why ordering works (proof by contradiction): suppose a cycle P0 -> P1 -> ... -> Pn -> P0, where Pi waits for Ri held by Pi+1. Pi+1 holds Ri and requests Ri+1, so F(Ri) < F(Ri+1). Around the cycle F(R0) < F(R1) < ... < F(Rn) < F(R0). A number cannot be less than itself, so the cycle cannot exist.
</div>

## Part B: Numericals and tracing


### Q5. <span class="lvl">Easy</span> Minimum resources. (a) 3 processes each need at most 2 tape drives. (b) 6 processes each need 3. (c) 3 processes need at most 3, 4 and 5 units. Find the smallest number of units that makes deadlock impossible.

<div class="ans" markdown="1">
*Idea*: the worst case is that every process holds one unit less than its maximum, and no unit is free. Then all wait. One more unit lets one process finish, and it releases everything. So

**total >= n(k - 1) + 1** (equal needs), or **total >= sum of (k_i - 1) + 1** (different needs).

| Case | Worst case: units held | One more | Answer |
|---|---|---|---|
| (a) n = 3, k = 2 | 3 x 1 = 3 | 3 + 1 | **4** |
| (b) n = 6, k = 3 | 6 x 2 = 12 | 12 + 1 | **13** |
| (c) k = 3, 4, 5 | 2 + 3 + 4 = 9 | 9 + 1 | **10** |

Check of (a) with 3 units: each process holds 1 and waits for 1 more; nothing is free: deadlock. With 4 units one is free, so one process finishes.
</div>


### Q6. <span class="lvl m">Medium</span> Inverse questions. (a) A system has 6 tape drives and every process needs 2. What is the largest number of processes that can never deadlock? (b) 10 units are shared by 5 processes that all have the same maximum need k. What is the largest k?

<div class="ans" markdown="1">
Use n(k - 1) + 1 <= total.

- (a) n(2 - 1) + 1 <= 6, so n <= 5. Answer: **5 processes**. With 6 processes each could hold 1 drive and wait: deadlock.
- (b) 5(k - 1) + 1 <= 10, so k - 1 <= 9/5 = 1.8, k <= 2.8. Answer: **k = 2**. Check k = 3: 5 x 2 + 1 = 11 > 10.
</div>


### Q7. <span class="lvl">Easy</span> Safe state with one resource type. 12 tape drives; P0, P1, P2 have Max 10, 4, 9 and hold 5, 2, 2. Is the state safe? Then P2 asks for one more drive. Should the OS grant it?

<div class="ans" markdown="1">
Free = 12 - (5 + 2 + 2) = **3**. Need = Max - Allocated = 5, 2, 7.

| Step | Process | Need | Work before | Need <= Work? | Work after |
|---|---|---|---|---|---|
| 1 | P0 | 5 | 3 | no | - |
| 2 | P1 | 2 | 3 | **yes** | 5 |
| 3 | P2 | 7 | 5 | no | - |
| 4 | P0 | 5 | 5 | **yes** | 10 |
| 5 | P2 | 7 | 10 | **yes** | 12 |

Safe sequence **&lt;P1, P0, P2>**: the state is *safe*.

If P2 gets one more drive: free = 2, P2 holds 3 and needs 6. P1 can still finish (needs 2): free becomes 4. Now P0 needs 5 and P2 needs 6, both more than 4: **unsafe**. The OS must make P2 *wait*, even though a drive is free.
</div>


### Q8. <span class="lvl m">Medium</span> Banker's algorithm (Silberschatz). 5 processes, A = 10, B = 5, C = 7. (a) Need matrix. (b) Is the state safe? (c) Can P1's request (1, 0, 2) be granted?


| Process | Allocation (A B C) | Max (A B C) |
|---|---|---|
| P0 | 0 1 0 | 7 5 3 |
| P1 | 2 0 0 | 3 2 2 |
| P2 | 3 0 2 | 9 0 2 |
| P3 | 2 1 1 | 2 2 2 |
| P4 | 0 0 2 | 4 3 3 |

Available = (3, 3, 2)

<div class="ans" markdown="1">
Available = **3 3 2**.

(a) Need = Max - Allocation, row by row:

| Process | Allocation (A B C) | Max (A B C) | Need = Max - Allocation |
|---|---|---|---|
| P0 | 0 1 0 | 7 5 3 | **7 4 3** |
| P1 | 2 0 0 | 3 2 2 | **1 2 2** |
| P2 | 3 0 2 | 9 0 2 | **6 0 0** |
| P3 | 2 1 1 | 2 2 2 | **0 1 1** |
| P4 | 0 0 2 | 4 3 3 | **4 3 1** |

(b) Safety algorithm. Work = Available; scan P0..P4 again and again:

| Step | Process | Need | Work before | Need <= Work? | Work after |
|---|---|---|---|---|---|
| 1 | P0 | 7 4 3 | 3 3 2 | no | - |
| 2 | P1 | 1 2 2 | 3 3 2 | **yes** | 5 3 2 |
| 3 | P2 | 6 0 0 | 5 3 2 | no | - |
| 4 | P3 | 0 1 1 | 5 3 2 | **yes** | 7 4 3 |
| 5 | P4 | 4 3 1 | 7 4 3 | **yes** | 7 4 5 |
| 6 | P0 | 7 4 3 | 7 4 5 | **yes** | 7 5 5 |
| 7 | P2 | 6 0 0 | 7 5 5 | **yes** | 10 5 7 |

All Finish = true: **safe**, sequence **&lt;P1, P3, P4, P0, P2>**. (Other safe sequences exist, e.g. &lt;P1, P3, P4, P2, P0>.)

(c) Resource-request algorithm for P1, Request = 1 0 2:

1. Request <= Need[1] = 1 2 2: yes.
2. Request <= Available = 3 3 2: yes.
3. Pretend: Available = 2 3 0, Allocation[1] = 3 0 2, Need[1] = 0 2 0. Run safety:

| Step | Process | Need | Work before | Need <= Work? | Work after |
|---|---|---|---|---|---|
| 1 | P0 | 7 4 3 | 2 3 0 | no | - |
| 2 | P1 | 0 2 0 | 2 3 0 | **yes** | 5 3 2 |
| 3 | P2 | 6 0 0 | 5 3 2 | no | - |
| 4 | P3 | 0 1 1 | 5 3 2 | **yes** | 7 4 3 |
| 5 | P4 | 4 3 1 | 7 4 3 | **yes** | 7 4 5 |
| 6 | P0 | 7 4 3 | 7 4 5 | **yes** | 7 5 5 |
| 7 | P2 | 6 0 0 | 7 5 5 | **yes** | 10 5 7 |

Safe, sequence &lt;P1, P3, P4, P0, P2>: **grant** the request.
</div>


### Q9. <span class="lvl m">Medium</span> Teacher's exercise (4 resource types). Allocation and Max are given below, Available = (1, 5, 2, 0). (a) Need, total instances and a safe sequence. (b) Can P1 get (2, 1, 1, 0)? (c) Can P1 get (0, 2, 1, 0)?


| Process | Allocation (A B C D) | Max (A B C D) |
|---|---|---|
| P0 | 0 1 1 0 | 0 2 1 0 |
| P1 | 1 2 3 1 | 1 6 5 2 |
| P2 | 1 3 6 5 | 2 3 6 6 |
| P3 | 0 6 3 2 | 0 6 5 2 |
| P4 | 0 0 1 4 | 0 6 5 6 |

Available = (1, 5, 2, 0)

<div class="ans" markdown="1">
| Process | Allocation (A B C D) | Max (A B C D) | Need = Max - Allocation |
|---|---|---|---|
| P0 | 0 1 1 0 | 0 2 1 0 | **0 1 0 0** |
| P1 | 1 2 3 1 | 1 6 5 2 | **0 4 2 1** |
| P2 | 1 3 6 5 | 2 3 6 6 | **1 0 0 1** |
| P3 | 0 6 3 2 | 0 6 5 2 | **0 0 2 0** |
| P4 | 0 0 1 4 | 0 6 5 6 | **0 6 4 2** |

Total = Available + column sums of Allocation = 1 5 2 0 + 2 12 14 12 = **3 17 16 12**.

(a) Safety:

| Step | Process | Need | Work before | Need <= Work? | Work after |
|---|---|---|---|---|---|
| 1 | P0 | 0 1 0 0 | 1 5 2 0 | **yes** | 1 6 3 0 |
| 2 | P1 | 0 4 2 1 | 1 6 3 0 | no | - |
| 3 | P2 | 1 0 0 1 | 1 6 3 0 | no | - |
| 4 | P3 | 0 0 2 0 | 1 6 3 0 | **yes** | 1 12 6 2 |
| 5 | P4 | 0 6 4 2 | 1 12 6 2 | **yes** | 1 12 7 6 |
| 6 | P1 | 0 4 2 1 | 1 12 7 6 | **yes** | 2 14 10 7 |
| 7 | P2 | 1 0 0 1 | 2 14 10 7 | **yes** | 3 17 16 12 |

**Safe**, sequence **&lt;P0, P3, P4, P1, P2>** (same as the teacher's answer).

(b) Request (2, 1, 1, 0) <= Need[1] = 0 4 2 1? No: 2 > 0 for A. *Error*: P1 asks for more than its maximum claim. (It also fails Request <= Available, because only 1 A is free, but the first check already rejects it.)

(c) (0, 2, 1, 0) <= Need[1] and <= Available: yes. Pretend: Available = 1 3 1 0, Allocation[1] = 1 4 4 1, Need[1] = 0 2 1 1.

| Step | Process | Need | Work before | Need <= Work? | Work after |
|---|---|---|---|---|---|
| 1 | P0 | 0 1 0 0 | 1 3 1 0 | **yes** | 1 4 2 0 |
| 2 | P1 | 0 2 1 1 | 1 4 2 0 | no | - |
| 3 | P2 | 1 0 0 1 | 1 4 2 0 | no | - |
| 4 | P3 | 0 0 2 0 | 1 4 2 0 | **yes** | 1 10 5 2 |
| 5 | P4 | 0 6 4 2 | 1 10 5 2 | **yes** | 1 10 6 6 |
| 6 | P1 | 0 2 1 1 | 1 10 6 6 | **yes** | 2 14 10 7 |
| 7 | P2 | 1 0 0 1 | 2 14 10 7 | **yes** | 3 17 16 12 |

Safe, sequence &lt;P0, P3, P4, P1, P2>: **grant**.
</div>


### Q10. <span class="lvl h">Hard</span> Only the totals are given. Resources A, B, C, D have 6, 5, 7, 6 instances. Allocation: P0 (1 2 2 1), P1 (1 0 3 3), P2 (1 2 1 0). Max: P0 (3 3 2 2), P1 (1 2 3 4), P2 (1 3 5 0). (a) Available and Need. (b) Safe? (c) P1 requests only (0, 1, 0, 0). Grant it? (d) P0 requests (1, 0, 0, 1). Grant it?

<div class="ans" markdown="1">
(a) Column sums of Allocation = 3 4 6 4. Available = Total - sum = 6 5 7 6 - 3 4 6 4 = **3 1 1 2**.

| Process | Allocation (A B C D) | Max (A B C D) | Need = Max - Allocation |
|---|---|---|---|
| P0 | 1 2 2 1 | 3 3 2 2 | **2 1 0 1** |
| P1 | 1 0 3 3 | 1 2 3 4 | **0 2 0 1** |
| P2 | 1 2 1 0 | 1 3 5 0 | **0 1 4 0** |

(b) Safety check:

| Step | Process | Need | Work before | Need <= Work? | Work after |
|---|---|---|---|---|---|
| 1 | P0 | 2 1 0 1 | 3 1 1 2 | **yes** | 4 3 3 3 |
| 2 | P1 | 0 2 0 1 | 4 3 3 3 | **yes** | 5 3 6 6 |
| 3 | P2 | 0 1 4 0 | 5 3 6 6 | **yes** | 6 5 7 6 |

**Safe**, sequence &lt;P0, P1, P2>.

(c) (0 1 0 0) <= Need[1] = 0 2 0 1 and <= Available: yes. Pretend: Available = **3 0 1 2**, Need[1] = 0 1 0 1.

| Step | Process | Need | Work before | Need <= Work? | Work after |
|---|---|---|---|---|---|
| 1 | P0 | 2 1 0 1 | 3 0 1 2 | no | - |
| 2 | P1 | 0 1 0 1 | 3 0 1 2 | no | - |
| 3 | P2 | 0 1 4 0 | 3 0 1 2 | no | - |

Every process still needs one B, and no B is free: **unsafe**. P1 must *wait*, although it asked for only one unit. *Trap*: a small request is not always a safe request.

(d) Pretend: Available = 2 1 1 1, Need[0] = 1 1 0 0. Safety gives &lt;P0, P1, P2>: **grant**.
</div>


### Q11. <span class="lvl h">Hard</span> Largest safe request. In the Silberschatz state of Q8 (before any request), P0 asks for (0, k, 0). What is the largest k the OS can grant?

<div class="ans" markdown="1">
Try k = 1, 2, 3 (k = 4 fails Request <= Available, because only 3 B are free):

| k | Request <= Need[0] = 7 4 3? | Request <= Available = 3 3 2? | Available after | Safe sequence | Verdict |
|---|---|---|---|---|---|
| 1 | yes | yes | 3 2 2 | &lt;P1, P3, P4, P0, P2> | **grant** |
| 2 | yes | yes | 3 1 2 | &lt;P3, P1, P2, P0, P4> | **grant** |
| 3 | yes | yes | 3 0 2 | none can finish | **unsafe** |

For k = 3 the safety trace is:

| Step | Process | Need | Work before | Need <= Work? | Work after |
|---|---|---|---|---|---|
| 1 | P0 | 7 1 3 | 3 0 2 | no | - |
| 2 | P1 | 1 2 2 | 3 0 2 | no | - |
| 3 | P2 | 6 0 0 | 3 0 2 | no | - |
| 4 | P3 | 0 1 1 | 3 0 2 | no | - |
| 5 | P4 | 4 3 1 | 3 0 2 | no | - |

Answer: **k = 2**. With k = 3 no B is left: P0, P1, P3 and P4 each need at least one B, and P2 needs 6 A but only 3 are free. No process can finish. *Method*: increase k one step at a time and run the safety algorithm each time; stop at the first unsafe value.
</div>


### Q12. <span class="lvl h">Hard</span> Smallest free pool. One resource type. P0..P3 have Max 10, 6, 9, 3 and hold 4, 1, 3, 1. What is the smallest number of free units for which the state is safe? What is the total then?

<div class="ans" markdown="1">
Need = Max - Allocation = 6, 5, 6, 2. With fewer than 2 free units no process can finish, so start at 2.

| Free units | Safe sequence | Result |
|---|---|---|
| 2 | only &lt;P3> | unsafe |
| 3 | only &lt;P3> | unsafe |
| 4 | &lt;P3, P1, P2, P0> | **safe** |

With 2 or 3 free units, P3 finishes and returns 1 unit, but then no Need (6, 5, 6) fits. With **4** free units:

| Step | Process | Need | Work before | Need <= Work? | Work after |
|---|---|---|---|---|---|
| 1 | P0 | 6 | 4 | no | - |
| 2 | P1 | 5 | 4 | no | - |
| 3 | P2 | 6 | 4 | no | - |
| 4 | P3 | 2 | 4 | **yes** | 5 |
| 5 | P0 | 6 | 5 | no | - |
| 6 | P1 | 5 | 5 | **yes** | 6 |
| 7 | P2 | 6 | 6 | **yes** | 9 |
| 8 | P0 | 6 | 9 | **yes** | 13 |

Answer: **4 free units**, total = 9 + 4 = **13**.
*Trap*: the smallest Need (2) is not always enough.
</div>


### Q13. <span class="lvl m">Medium</span> Draw the RAG and decide. Resources: R1 (1 instance), R2 (2 instances), R3 (1 instance). **Exercise 1**: P1 holds R1 and requests R2; P2 holds one R2 and requests R3; P3 holds R3 and one R2 and requests R1. **Exercise 2**: the same, but the second R2 is held by P4, which requests nothing, and P3 holds only R3.

<div class="ans" markdown="1">
Circles are processes; boxes are resource types with one dot per instance. Black arrow P -> R: *request edge*. Salmon arrow from a dot to P: *assignment edge*.

<img src="data:image/png;base64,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" style="width:85mm"> <img src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAh4AAAFzCAYAAABxQQBTAAAAOnRFWHRTb2Z0d2FyZQBNYXRwbG90bGliIHZlcnNpb24zLjExLjIsIGh0dHBzOi8vbWF0cGxvdGxpYi5vcmcvgI3uAAAAAAlwSFlzAAAT/gAAE/4BB5Q5hAAAcetJREFUeJzt3XdUFPcaxvHvLr0rdrEkMfYWxYK9xEIUC8beYW3RGKPp7ZreY4m9LGLvPViIxmjsir0bu1ixgCydnfvH4kbEAgg7C7yfc+65TtmZF7LDPjvzKxpFURSEEEIIISxAq3YBQgghhMg7JHgIIYQQwmIkeAghhBDCYiR4CCGEEMJiJHgIIYQQwmIkeAghhBDCYiR4CCGEEMJiJHgIIYQQwmIkeAghhBDCYiR4CCGEEMJiJHgIIYQQwmIkeAghsszdu3c5deoUCQkJapcihLBStmoXIIQwuXfvHjdv3nzqdnt7e1555RULVpRxQUFBfPDBB5w8eZIKFSqoVsetW7fQaDQUKlRItRqEEE8mwUMIKzF79mxGjhz51O1lypTh33//tWBFGVegQAHKly+Pg4ODxc+9e/dupk2bxqpVq7h//z4A7u7u6HQ6Pv/8czw9PS1ekxAiLY2iKIraRQghYNy4cYwcOZLixYvj5uaWZnvp0qXZuHGjCpXlDE2bNmXr1q0AFCxYEK1Wy61btwCoXr06e/fuxd7eXs0ShRBIGw8hrM5vv/3GqVOn0vzvYeiIjo7m1KlT3LhxI81rDQbDU7cZjUauXr3KlStXMBqNabYnJiZy6tQpIiIiAEhOTubKlStcv3491X5xcXFcvHiRmJiYNMd4VhuP+Ph4Ll26RGxs7DN//piYGM6fP8+9e/eeud/j6tWrR3BwMPfu3eP27dvcvHmT3bt3U6RIEQ4fPkxoaGiGjieEyB4SPITIYbRaLZ06daJq1apcu3bNvF5RFLp06UK1atW4fPmyeX1SUhKjR4+mcOHClCxZklKlSlG0aFF+//33VMcNDw+nYsWKTJw4keDgYIoXL06pUqX4+OOPAThz5gzt27fH3d2dl19+GTc3N5o2bUpYWJj5GEFBQVSsWJHz58+b1507dw5fX1+cnJx46aWXcHFxoWbNmoSEhKQ6/5kzZ/Dz88PDw4MyZcrg6elJ/fr1OXz4cLp+Lz/88AP9+vUjX7585nV169blgw8+AHhiGBNCWJ608RDCyly7do1Tp06lWZ8/f36KFCmCs7Mzixcvpk6dOvTq1YvNmzej1WoZM2YM69ev55dffqFOnTrm1/Xo0YNly5ah0WgoUqQIWq2WGzduMGLECBITE3nvvfdSnWfz5s1s374dBwcHypYtS9GiRTl79iw+Pj7muxDFihUjKiqKrVu3MmHCBIKDg5/683Tq1IkjR45gb29P8eLFuXPnDgcPHuSzzz6jbdu2AJw/f5569epx9+5dHBwc8PLy4s6dO+zatYumTZty6NAhSpcunanfZ3R0NECq34kQQkWKEMIqjB07VgGe+r/Bgwen2n/y5MkKoHz99dfK/v37FXt7e8XX11cxGo3mfdavX68ASvPmzZVz586Z1584cUIpV66c4uHhocTExCiKoigXLlwwn+vbb79VkpKSzPu3b99eAZRevXopt27dUhRFUYxGo7J161Zl4sSJ5v1++eUXBVBOnjypKIqiREZGKoDSunVr5cGDB+b9Dh8+rHz++efm5TfffFPRaDTKL7/8osTGxiqKoijJycnKtGnTFK1Wq7z11luZ+p1evHhR8fT0VHr37p2p1wshsp7c8RDCyjytcWnRokVTLb/11lts3ryZr776imnTpuHp6cns2bPRaDTmfZYvXw7A559/TkJCgvlOikajITAwkI8//pj9+/fTqFEj82saNGjAZ599Zl6Oi4tjw4YNVKhQgeDgYGxtbc3HaNy4MY0bN37qz+Lm5kaRIkUoWLAgTk5O5vXVqlWjWrVqgKntR0hICPXr18fPz4+LFy+a92vcuDE1a9Zk8+bNz/29Pe7KlSu0aNGCsmXLMmXKlAy/XgiRPSR4CGFlfvvtN7p3756ufadOncratWsJDw9n+fLlFC5cONX2CxcuANC8efOnHuPxsUPq1q2bavn69eskJCTQsGFDc+hIL41Gw9KlS9HpdHh5edGwYUNq166Nn58flStXNh8/Li6OHTt2ULFixScex8PDI0PnPXbsGG+88QavvPIKf/zxB66urhl6vRAi+0jwECIHGz9+PAkJCWg0GubOnUunTp1Sbbe1tUWr1VK2bNmnHsPZ2TnV8uN3W+zs7AB48OBBpmps1KgRZ86c4ejRo+zbt49du3ZRr149evTowbRp08xhJn/+/GmC00MuLi7pPt9ff/1Fp06d8PHxYeXKlanutAgh1CfBQ4gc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Q+WqxLlz55g1axbBwcGEh4en2la6dGkCAgIICAiglJXMH6XExZGwfz8J//yTZmBGAI2HB+5ff61CZQIkeKgq4ehRYmfONC9rXF2xr18f+wYN0ObLp15hQqhg6dKldO3aFTAN971nzx6r+SATJsnJyWzcuBG9Xs+aNWtIeqSthEajoWXLlgQGBtKxY0ccHBxUrNREURSSz50jYft2Eg8dMo8CjZ0dHr/+qmpteZkEj6eIjY3l8OHDHD58mMjISGJjY9FoNDg6OuLh4UH16tWpXr06Ti/w+EMxGjFMmYLx9m0cmjXDvkEDNLl8UieRMxmNRs6cOcOBAwe4fv06sbGxJCUl4eDggLOzM+XKlcPb25vChQtn6vi7du2iWbNmxMfH4+zszLZt2/D29s7in0Jkpdu3bzN37lz0ej0nTpxItc3T05PevXuj0+lSNVhVkzEykrjVq0k6exaH5s1xaNbshY538+ZNwsLCOHv2LDExMcTHx2NnZ4ejoyPFixfH29ubV1991WoeQ1kTCR4pEhISWLFiBRs3biQsLIwTJ06QnJz8zNfY2NhQqVIlvL298fX1xd/f39wtTYicbt++fSxatIj9+/dz4MABoqOjn/uakiVL4u3tTYMGDejTpw9FihRJ17maNm3K1q1b0Wg0rFq1ivbt279o+cJCFEVhz549BAUFsXDhwjTvE29vb3Q6HT169CBfDr6Te/36debMmcPOnTsJCwtL88jpSdzd3alRowa1a9emR48e1KxZ0wKV5gBKHnfp0iXls88+UwoXLqwAL/S/IkWKKJ9//rly+fJltX8sITLFYDAoQUFBSq1atV74erCzs1N69uypbN++XTEajc8871dffaXkz59fmTFjhoV+UpEdoqOjlVmzZikNGzZM835wdHRUevfurWzZsuW57wdrYTQalb///lvp2rWrYmtr+8LXRN26dZXZs2crsbGxav9oqsqzdzzCw8MZOXIky5cvx2g0mtc7OTlTuVp1qlSrQdXqNalctTqFChfBwcE0L0R8fBy3b93k2JFDHDtykGNHDnL8yGFiY2PMx9BqtXTu3JmxY8dSvHhxi/9sQmRUYmIiv/zyC7/++iv37t0zr9doNJQtX5Eq1WpQpdprVKleg9IvvYKjkxO2NrYkJibwICqKUyeOpVwPhzhyKIzbt26mOn61atUYN24czZ5xe1tRFGlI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" style="width:85mm">

**Exercise 1**: cycles P1 -> R2 -> P2 -> R3 -> P3 -> R1 -> P1 and P1 -> R2 -> P3 -> R1 -> P1. Both R2 instances are held by processes in the cycles, and nothing is free. **Deadlock: P1, P2, P3**.

**Exercise 2**: the cycle P1 -> R2 -> P2 -> R3 -> P3 -> R1 -> P1 still exists, but P4 is outside it. Check with the detection algorithm (Available = 0 0 0, order of rows P1..P4):

| Step | Process | Request | Work before | Request <= Work? | Work after |
|---|---|---|---|---|---|
| 1 | P1 | 0 1 0 | 0 0 0 | no | - |
| 2 | P2 | 0 0 1 | 0 0 0 | no | - |
| 3 | P3 | 1 0 0 | 0 0 0 | no | - |
| 4 | P4 | 0 0 0 | 0 0 0 | **yes** | 0 1 0 |
| 5 | P1 | 0 1 0 | 0 1 0 | **yes** | 1 1 0 |
| 6 | P2 | 0 0 1 | 1 1 0 | no | - |
| 7 | P3 | 1 0 0 | 1 1 0 | **yes** | 1 1 1 |
| 8 | P2 | 0 0 1 | 1 1 1 | **yes** | 1 2 1 |

All finish: **no deadlock**. P4 releases its R2, P1 gets it, and the cycle breaks. This shows that a cycle with multi-instance resources is not enough for deadlock.
</div>


### Q14. <span class="lvl m">Medium</span> Wait-for graph. Five resources R1..R5 with one instance each; Pi holds Ri. P1 requests R2, P2 requests R4, P3 requests R1, P4 requests R3, P5 requests R2. Draw the wait-for graph. Which processes are deadlocked?

<div class="ans" markdown="1">
*Wait-for graph*: remove the resource nodes; draw Pi -> Pj when Pi waits for a resource that Pj holds.

| Process | Requests | Held by | Edge |
|---|---|---|---|
| P1 | R2 | P2 | P1 -> P2 |
| P2 | R4 | P4 | P2 -> P4 |
| P3 | R1 | P1 | P3 -> P1 |
| P4 | R3 | P3 | P4 -> P3 |
| P5 | R2 | P2 | P5 -> P2 |

Depth-first search finds the cycle **P1 -> P2 -> P4 -> P3 -> P1**. With single instances a cycle means deadlock: P1, P2, P3, P4 are *deadlocked*.
P5 is not on the cycle, but it waits for P2, which never runs again. So P5 also waits forever; the detection algorithm reports **P1, P2, P3, P4, P5**.
</div>


### Q15. <span class="lvl m">Medium</span> Detection algorithm (Silberschatz). A = 7, B = 2, C = 6; Available = (0, 0, 0). Allocation: P0 (0 1 0), P1 (2 0 0), P2 (3 0 3), P3 (2 1 1), P4 (0 0 2). Request: P0 (0 0 0), P1 (2 0 2), P2 (0 0 0), P3 (1 0 0), P4 (0 0 2). (a) Is there a deadlock? (b) P2 now requests one more C. Is there a deadlock now?

<div class="ans" markdown="1">
The detection algorithm is the safety algorithm with the current *Request* in place of Need.

(a) Detection check:

| Step | Process | Request | Work before | Request <= Work? | Work after |
|---|---|---|---|---|---|
| 1 | P0 | 0 0 0 | 0 0 0 | **yes** | 0 1 0 |
| 2 | P1 | 2 0 2 | 0 1 0 | no | - |
| 3 | P2 | 0 0 0 | 0 1 0 | **yes** | 3 1 3 |
| 4 | P3 | 1 0 0 | 3 1 3 | **yes** | 5 2 4 |
| 5 | P4 | 0 0 2 | 5 2 4 | **yes** | 5 2 6 |
| 6 | P1 | 2 0 2 | 5 2 6 | **yes** | 7 2 6 |

All finish: **no deadlock**, order &lt;P0, P2, P3, P4, P1>.

(b) Request[2] = 0 0 1:

| Step | Process | Request | Work before | Request <= Work? | Work after |
|---|---|---|---|---|---|
| 1 | P0 | 0 0 0 | 0 0 0 | **yes** | 0 1 0 |
| 2 | P1 | 2 0 2 | 0 1 0 | no | - |
| 3 | P2 | 0 0 1 | 0 1 0 | no | - |
| 4 | P3 | 1 0 0 | 0 1 0 | no | - |
| 5 | P4 | 0 0 2 | 0 1 0 | no | - |

Only P0 finishes (Work becomes 0 1 0); no other request fits. **P1, P2, P3, P4 are deadlocked.**
</div>


### Q16. <span class="lvl h">Hard</span> Classic exam data. Allocation and Max below; Available = (1, 5, 2, 0). (a) Need. (b) Safe? (c) Can P1's request (0, 4, 2, 0) be granted at once?


| Process | Allocation (A B C D) | Max (A B C D) |
|---|---|---|
| P0 | 0 0 1 2 | 0 0 1 2 |
| P1 | 1 0 0 0 | 1 7 5 0 |
| P2 | 1 3 5 4 | 2 3 5 6 |
| P3 | 0 6 3 2 | 0 6 5 2 |
| P4 | 0 0 1 4 | 0 6 5 6 |

Available = (1, 5, 2, 0)

<div class="ans" markdown="1">
| Process | Allocation (A B C D) | Max (A B C D) | Need = Max - Allocation |
|---|---|---|---|
| P0 | 0 0 1 2 | 0 0 1 2 | **0 0 0 0** |
| P1 | 1 0 0 0 | 1 7 5 0 | **0 7 5 0** |
| P2 | 1 3 5 4 | 2 3 5 6 | **1 0 0 2** |
| P3 | 0 6 3 2 | 0 6 5 2 | **0 0 2 0** |
| P4 | 0 0 1 4 | 0 6 5 6 | **0 6 4 2** |

(b) Safety check:

| Step | Process | Need | Work before | Need <= Work? | Work after |
|---|---|---|---|---|---|
| 1 | P0 | 0 0 0 0 | 1 5 2 0 | **yes** | 1 5 3 2 |
| 2 | P1 | 0 7 5 0 | 1 5 3 2 | no | - |
| 3 | P2 | 1 0 0 2 | 1 5 3 2 | **yes** | 2 8 8 6 |
| 4 | P3 | 0 0 2 0 | 2 8 8 6 | **yes** | 2 14 11 8 |
| 5 | P4 | 0 6 4 2 | 2 14 11 8 | **yes** | 2 14 12 12 |
| 6 | P1 | 0 7 5 0 | 2 14 12 12 | **yes** | 3 14 12 12 |

**Safe**, sequence &lt;P0, P2, P3, P4, P1>.

(c) (0 4 2 0) <= Need[1] = 0 7 5 0 and <= Available = 1 5 2 0: yes. Pretend: Available = 1 1 0 0, Need[1] = 0 3 3 0.

| Step | Process | Need | Work before | Need <= Work? | Work after |
|---|---|---|---|---|---|
| 1 | P0 | 0 0 0 0 | 1 1 0 0 | **yes** | 1 1 1 2 |
| 2 | P1 | 0 3 3 0 | 1 1 1 2 | no | - |
| 3 | P2 | 1 0 0 2 | 1 1 1 2 | **yes** | 2 4 6 6 |
| 4 | P3 | 0 0 2 0 | 2 4 6 6 | **yes** | 2 10 9 8 |
| 5 | P4 | 0 6 4 2 | 2 10 9 8 | **yes** | 2 10 10 12 |
| 6 | P1 | 0 3 3 0 | 2 10 10 12 | **yes** | 3 14 12 12 |

Safe, sequence &lt;P0, P2, P3, P4, P1>: **grant**.
</div>

## Part C: Programs and design


### Q17. <span class="lvl m">Medium</span> Lab assignment 7, part 1: implement the Banker's algorithm in C. Test it on the Silberschatz data with the requests P1 (1, 0, 2), then P4 (3, 3, 0), then P0 (0, 2, 0).

<div class="ans" markdown="1">
The program keeps Available, Allocation, Max and Need; `safe()` is the safety algorithm and `request()` the resource-request algorithm.

```c
#include <stdio.h>
#define N 5                       /* processes */
#define M 3                       /* resource types A, B, C */
int alloc[N][M] = {{0,1,0},{2,0,0},{3,0,2},{2,1,1},{0,0,2}};
int max[N][M]   = {{7,5,3},{3,2,2},{9,0,2},{2,2,2},{4,3,3}};
int avail[M]    = {3,3,2};
int need[N][M];

/* safety algorithm: prints a safe sequence; returns 1 if safe */
int safe(void) {
    int work[M], finish[N] = {0}, seq[N], k = 0, found = 1;
    for (int j = 0; j < M; j++) work[j] = avail[j];
    while (found) {
        found = 0;
        for (int i = 0; i < N; i++) {
            if (finish[i]) continue;
            int j = 0;
            while (j < M && need[i][j] <= work[j]) j++;
            if (j < M) continue;                 /* Need[i] > Work */
            for (j = 0; j < M; j++) work[j] += alloc[i][j];
            finish[i] = 1; seq[k++] = i; found = 1;
        }
    }
    if (k < N) { printf("UNSAFE\n"); return 0; }
    printf("SAFE:");
    for (int i = 0; i < N; i++) printf(" P%d", seq[i]);
    printf("\n");
    return 1;
}

/* resource-request algorithm for process p */
void request(int p, int req[M]) {
    printf("P%d asks %d %d %d: ", p, req[0], req[1], req[2]);
    for (int j = 0; j < M; j++)
        if (req[j] > need[p][j]) { printf("ERROR, over max claim\n"); return; }
    for (int j = 0; j < M; j++)
        if (req[j] > avail[j]) { printf("WAIT, not enough free\n"); return; }
    for (int j = 0; j < M; j++) {                /* pretend to allocate */
        avail[j] -= req[j]; alloc[p][j] += req[j]; need[p][j] -= req[j];
    }
    if (safe()) { printf("   GRANT\n"); return; }
    for (int j = 0; j < M; j++) {                /* unsafe: restore the old state */
        avail[j] += req[j]; alloc[p][j] -= req[j]; need[p][j] += req[j];
    }
    printf("   P%d WAITS, state restored\n", p);
}

int main(void) {
    printf("Need matrix:\n");
    for (int i = 0; i < N; i++) {
        for (int j = 0; j < M; j++) need[i][j] = max[i][j] - alloc[i][j];
        printf("  P%d: %d %d %d\n", i, need[i][0], need[i][1], need[i][2]);
    }
    safe();
    int r1[M] = {1,0,2}, r2[M] = {3,3,0}, r3[M] = {0,2,0};
    request(1, r1);
    request(4, r2);
    request(0, r3);
    return 0;
}
```

Compile and run: `gcc -std=c99 -Wall banker.c -o banker && ./banker`. Output:

```
Need matrix:
  P0: 7 4 3
  P1: 1 2 2
  P2: 6 0 0
  P3: 0 1 1
  P4: 4 3 1
SAFE: P1 P3 P4 P0 P2
P1 asks 1 0 2: SAFE: P1 P3 P4 P0 P2
   GRANT
P4 asks 3 3 0: WAIT, not enough free
P0 asks 0 2 0: UNSAFE
   P0 WAITS, state restored
```

The output agrees with Q8: P1's request is granted, P4 must wait (only 2 3 0 free), and P0's request would lead to an unsafe state.
</div>


### Q18. <span class="lvl h">Hard</span> Lab assignment 7, part 2: implement deadlock detection with a resource-allocation graph. Handle multi-instance resources and, for single instances, print the cycle. Test on Q13 and Q14.

<div class="ans" markdown="1">
Two methods:

- *Graph reduction* (any number of instances): erase a process whose requests can all be met, and give back what it holds. Repeat. The processes that remain are deadlocked. This is the detection algorithm in graph form.
- *Wait-for graph* (single instance): build Pi -> Pj edges and search for a cycle with depth-first search (DFS). A node that is still "open" when we meet it again closes a cycle.

```python
def detect(instances, holds, wants):
    """Graph reduction. instances {R: count}; holds, wants {P: {R: count}}.
    Erase a process whose requests can all be met: it finishes and
    releases what it holds. Repeat. The processes left are deadlocked."""
    free = {r: n - sum(h.get(r, 0) for h in holds.values())
            for r, n in instances.items()}
    left = sorted(set(holds) | set(wants))
    changed = True
    while changed:
        changed = False
        for p in list(left):
            if all(n <= free[r] for r, n in wants.get(p, {}).items()):
                for r, n in holds.get(p, {}).items():
                    free[r] += n
                left.remove(p)
                changed = True
    return left

def wait_for(holds, wants):
    """Single instances: edge P -> Q when P wants a resource Q holds."""
    owner = {r: q for q, h in holds.items() for r in h}
    return {p: sorted({owner[r] for r in w if r in owner}) for p, w in wants.items()}

def find_cycle(g):
    """Depth-first search; returns one cycle as a list, or None."""
    state, path = {}, []
    def dfs(u):
        state[u] = "open"; path.append(u)
        for x in g.get(u, []):
            if state.get(x) == "open":
                return path[path.index(x):] + [x]
            if x not in state:
                c = dfs(x)
                if c:
                    return c
        state[u] = "done"; path.pop()
        return None
    for u in sorted(g):
        if u not in state:
            c = dfs(u)
            if c:
                return c
    return None

R = {"R1": 1, "R2": 2, "R3": 1}
print("Exercise 1 deadlocked:", detect(R, {"P1": {"R1": 1}, "P2": {"R2": 1}, "P3": {"R3": 1, "R2": 1}},
                                       {"P1": {"R2": 1}, "P2": {"R3": 1}, "P3": {"R1": 1}}))
print("Exercise 2 deadlocked:", detect(R, {"P1": {"R1": 1}, "P2": {"R2": 1}, "P3": {"R3": 1}, "P4": {"R2": 1}},
                                       {"P1": {"R2": 1}, "P2": {"R3": 1}, "P3": {"R1": 1}}))
holds = {f"P{i}": {f"R{i}": 1} for i in range(1, 6)}
wants = {"P1": {"R2": 1}, "P2": {"R4": 1}, "P3": {"R1": 1}, "P4": {"R3": 1}, "P5": {"R2": 1}}
g = wait_for(holds, wants)
print("Wait-for graph:", g)
print("Cycle:", " -> ".join(find_cycle(g)))
```

Output:

```
Exercise 1 deadlocked: ['P1', 'P2', 'P3']
Exercise 2 deadlocked: []
Wait-for graph: {'P1': ['P2'], 'P2': ['P4'], 'P3': ['P1'], 'P4': ['P3'], 'P5': ['P2']}
Cycle: P1 -> P2 -> P4 -> P3 -> P1
```

Cost: graph reduction is O(m x n^2) like the detection algorithm; DFS on the wait-for graph is O(n + e) for n processes and e edges.
</div>


### Q19. <span class="lvl h">Hard</span> Design. A bank program moves money with `transfer(from, to, amount)`, which locks both accounts. Show how two transfers can deadlock, and fix it without a global lock.

<div class="ans" markdown="1">
```c
void transfer(account *from, account *to, int amount) {
    lock(&from->m);          /* T1: transfer(A, B)  holds A */
    lock(&to->m);            /* T2: transfer(B, A)  holds B, then waits for A */
    from->balance -= amount;  to->balance += amount;
    unlock(&to->m);  unlock(&from->m);
}
```

T1 = transfer(A, B) and T2 = transfer(B, A) at the same time: T1 holds A and waits for B; T2 holds B and waits for A. All four conditions hold: *deadlock*. The lock order depends on the arguments, so a fixed order in the source code does not help (Silberschatz calls this a *dynamic* lock-order deadlock).

Fix: break *circular wait* with a global order, e.g. by account number:

```c
account *first  = from->id < to->id ? from : to;
account *second = from->id < to->id ? to : from;
lock(&first->m);  lock(&second->m);
```

Both threads now lock the lower account number first, so no cycle can form. (Alternatives: `trylock` with back-off, which can livelock; or one global lock, which removes all parallelism.)
</div>


### Q20. <span class="lvl h">Hard</span> Design. Which deadlock method would you choose for (a) a desktop OS kernel, (b) a database server, (c) a real-time controller with a fixed set of tasks? Explain the combined approach.

<div class="ans" markdown="1">
- (a) *Desktop kernel* (Linux, Windows): **ignore** deadlocks for user resources (ostrich approach) and **prevent** them inside the kernel with lock ordering. Linux checks lock order at run time with *lockdep* ("possible circular locking dependency detected").
- (b) *Database server*: transactions lock rows in an order that the program decides, so deadlocks happen. The server **detects** them with a wait-for graph and **recovers** by rolling back one victim transaction (MySQL InnoDB: error 1213; PostgreSQL checks after `deadlock_timeout`, 1 s by default). Timestamp schemes *wait-die* and *wound-wait* are prevention alternatives.
- (c) *Real-time controller*: tasks and their maximum needs are known in advance, and a deadlock is not acceptable: **avoidance** (Banker's algorithm) or **preallocation** of all resources at start (breaks hold and wait).

*Combined approach* (Howard, 1973): divide resources into classes, order the classes (no circular wait between classes), and use the best method inside each class: internal resources (e.g. process control blocks) by ordering; main memory by preemption; devices and files by avoidance; swap space by preallocation.
</div>
