"""Unit 4 assignment (Deadlocks): computes every number, writes unit4.md, renders unit4.pdf.
Run from the repo root: ~/.venvs/os-sem3/bin/python assignments/unit4.py
The deck (slides/unit4.py) loads this file for its numbers and lab programs; only __main__ writes files."""
import base64, io, itertools, math, subprocess, sys, tempfile
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent


# ---------- vectors and the two Banker's algorithms ----------
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def add(a, b): return tuple(x + y for x, y in zip(a, b))
def le(a, b): return all(x <= y for x, y in zip(a, b))
def v(t): return " ".join(map(str, t))
def P(i): return f"P{i}"
def seqtxt(seq): return ", ".join(P(i) for i in seq)
def colsum(rows): return tuple(map(sum, zip(*rows)))


def safety(avail, alloc, need):
    """Banker's safety algorithm, scanning P0..Pn-1 in repeated passes (the order the teacher uses).
    Returns (rows, sequence, safe); one row per check: (Pi, need_i, work_before, ok, work_after)."""
    n, work, fin, rows, seq = len(alloc), tuple(avail), [False] * len(alloc), [], []
    seen = set()  # a check with the same Work cannot change its answer: show it once
    progress = True
    while progress and not all(fin):
        progress = False
        for i in range(n):
            if fin[i]:
                continue
            ok = le(need[i], work)
            new = add(work, alloc[i]) if ok else None
            if (i, work) not in seen:
                rows.append((i, need[i], work, ok, new))
                seen.add((i, work))
            if ok:
                work, fin[i], progress = new, True, True
                seq.append(i)
    return rows, seq, all(fin)


def request(avail, alloc, need, i, req):
    """Resource-request algorithm. Returns (verdict, new_avail, new_alloc, new_need, safety result)."""
    if not le(req, need[i]):
        return "error", None, None, None, None
    if not le(req, avail):
        return "wait", None, None, None, None
    a2 = sub(avail, req)
    al2 = [add(x, req) if k == i else x for k, x in enumerate(alloc)]
    n2 = [sub(x, req) if k == i else x for k, x in enumerate(need)]
    res = safety(a2, al2, n2)
    return ("grant" if res[2] else "unsafe"), a2, al2, n2, res


# Example A: Silberschatz, 5 processes, A=10 B=5 C=7 (also the teacher's slides and Banker.docx)
A_alloc = [(0, 1, 0), (2, 0, 0), (3, 0, 2), (2, 1, 1), (0, 0, 2)]
A_max = [(7, 5, 3), (3, 2, 2), (9, 0, 2), (2, 2, 2), (4, 3, 3)]
A_avail = (3, 3, 2)
A_need = [sub(m, a) for m, a in zip(A_max, A_alloc)]
A_total = add(A_avail, colsum(A_alloc))
A_rows, A_seq, A_safe = safety(A_avail, A_alloc, A_need)
assert A_total == (10, 5, 7)
assert A_need == [(7, 4, 3), (1, 2, 2), (6, 0, 0), (0, 1, 1), (4, 3, 1)]
assert A_safe and A_seq == [1, 3, 4, 0, 2]          # teacher: P2,P4,P5,P1,P3 in 1-based names
A_r1 = request(A_avail, A_alloc, A_need, 1, (1, 0, 2))
assert A_r1[0] == "grant" and A_r1[1] == (2, 3, 0) and A_r1[4][1] == [1, 3, 4, 0, 2]
A_r4 = request(*A_r1[1:4], 4, (3, 3, 0))
A_r0 = request(*A_r1[1:4], 0, (0, 2, 0))
assert A_r4[0] == "wait" and A_r0[0] == "unsafe"
# teacher's Q3 grants (1,0,2) to the FIRST process (her P1 = our P0) after checking only Request <= Available
assert request(A_avail, A_alloc, A_need, 0, (1, 0, 2))[0] == "unsafe"
# largest k so that P0's request (0, k, 0) keeps the T0 state safe
A_k = {k: request(A_avail, A_alloc, A_need, 0, (0, k, 0)) for k in (1, 2, 3)}
assert [A_k[k][0] for k in (1, 2, 3)] == ["grant", "grant", "unsafe"]
A_kmax = 2

# Example B: teacher's exercise 1 (exampleofbankeralgorithm1.pdf), 4 resource types
B_alloc = [(0, 1, 1, 0), (1, 2, 3, 1), (1, 3, 6, 5), (0, 6, 3, 2), (0, 0, 1, 4)]
B_max = [(0, 2, 1, 0), (1, 6, 5, 2), (2, 3, 6, 6), (0, 6, 5, 2), (0, 6, 5, 6)]
B_avail = (1, 5, 2, 0)
B_need = [sub(m, a) for m, a in zip(B_max, B_alloc)]
B_rows, B_seq, B_safe = safety(B_avail, B_alloc, B_need)
assert B_need == [(0, 1, 0, 0), (0, 4, 2, 1), (1, 0, 0, 1), (0, 0, 2, 0), (0, 6, 4, 2)]
assert B_safe and B_seq == [0, 3, 4, 1, 2]
B_total = add(B_avail, colsum(B_alloc))
assert B_total == (3, 17, 16, 12)
B_ra = request(B_avail, B_alloc, B_need, 1, (2, 1, 1, 0))
B_rb = request(B_avail, B_alloc, B_need, 1, (0, 2, 1, 0))
assert B_ra[0] == "error" and B_rb[0] == "grant" and B_rb[4][1] == [0, 3, 4, 1, 2]

# Example C: teacher's exercise 3 (unsafe)
C_alloc = [(1, 0, 1), (2, 1, 2), (3, 0, 0), (1, 0, 1)]
C_max = [(2, 1, 1), (5, 4, 4), (3, 1, 1), (1, 1, 1)]
C_avail = (2, 1, 1)
C_need = [sub(m, a) for m, a in zip(C_max, C_alloc)]
C_rows, C_seq, C_safe = safety(C_avail, C_alloc, C_need)
assert C_need == [(1, 1, 0), (3, 3, 2), (0, 1, 1), (0, 1, 0)] and not C_safe and C_seq == [0, 2, 3]
C_total = add(C_avail, colsum(C_alloc))

# Example D: detection algorithm (Silberschatz), A=7 B=2 C=6
D_alloc = [(0, 1, 0), (2, 0, 0), (3, 0, 3), (2, 1, 1), (0, 0, 2)]
D_req = [(0, 0, 0), (2, 0, 2), (0, 0, 0), (1, 0, 0), (0, 0, 2)]
D_avail = (0, 0, 0)
D_rows, D_seq, D_ok = safety(D_avail, D_alloc, D_req)   # detection = safety with Request in place of Need
assert D_ok and D_seq == [0, 2, 3, 4, 1]
D2_req = [r if k != 2 else (0, 0, 1) for k, r in enumerate(D_req)]
D2_rows, D2_seq, D2_ok = safety(D_avail, D_alloc, D2_req)
assert not D2_ok and D2_seq == [0]

# Example E: single resource type, 12 tape drives (safe state)
E_max, E_alloc, E_free = [10, 4, 9], [5, 2, 2], 3
E_need = [m - a for m, a in zip(E_max, E_alloc)]
assert sum(E_alloc) + E_free == 12
E_rows, E_seq, E_safe = safety((E_free,), [(a,) for a in E_alloc], [(n,) for n in E_need])
assert E_safe and E_seq == [1, 0, 2]
E2_rows, E2_seq, E2_safe = safety((E_free - 1,), [(5,), (2,), (3,)], [(5,), (2,), (6,)])
assert not E2_safe and E2_seq == [1]

# Example F: classic exam data
F_alloc = [(0, 0, 1, 2), (1, 0, 0, 0), (1, 3, 5, 4), (0, 6, 3, 2), (0, 0, 1, 4)]
F_max = [(0, 0, 1, 2), (1, 7, 5, 0), (2, 3, 5, 6), (0, 6, 5, 2), (0, 6, 5, 6)]
F_avail = (1, 5, 2, 0)
F_need = [sub(m, a) for m, a in zip(F_max, F_alloc)]
F_rows, F_seq, F_safe = safety(F_avail, F_alloc, F_need)
F_r = request(F_avail, F_alloc, F_need, 1, (0, 4, 2, 0))
assert F_safe and F_r[0] == "grant"

# Example G (hard): only Total is given, so Available must be computed first
G_alloc = [(1, 2, 2, 1), (1, 0, 3, 3), (1, 2, 1, 0)]
G_max = [(3, 3, 2, 2), (1, 2, 3, 4), (1, 3, 5, 0)]
G_total = (6, 5, 7, 6)
G_avail = sub(G_total, colsum(G_alloc))
G_need = [sub(m, a) for m, a in zip(G_max, G_alloc)]
G_rows, G_seq, G_safe = safety(G_avail, G_alloc, G_need)
assert G_avail == (3, 1, 1, 2) and G_need == [(2, 1, 0, 1), (0, 2, 0, 1), (0, 1, 4, 0)]
assert G_safe and G_seq == [0, 1, 2]
G_r1 = request(G_avail, G_alloc, G_need, 1, (0, 1, 0, 0))     # one B only, and still unsafe
G_r0 = request(G_avail, G_alloc, G_need, 0, (1, 0, 0, 1))
assert G_r1[0] == "unsafe" and G_r1[1] == (3, 0, 1, 2) and G_r1[4][1] == []
assert G_r0[0] == "grant"

# Example H (hard, one resource type): smallest number of free units that makes the state safe
H_max, H_alloc = [10, 6, 9, 3], [4, 1, 3, 1]
H_need = [m - a for m, a in zip(H_max, H_alloc)]
H_try = {x: safety((x,), [(a,) for a in H_alloc], [(n,) for n in H_need]) for x in range(0, 7)}
H_min = min(x for x, r in H_try.items() if r[2])
assert H_need == [6, 5, 6, 2] and H_min == 4 and H_try[4][1] == [3, 1, 2, 0]
assert not H_try[2][2] and not H_try[3][2]   # the smallest Need (2) is not enough


# ---------- minimum resources: n processes, process i needs at most k_i ----------
def min_res(needs):
    return sum(k - 1 for k in needs) + 1


def can_deadlock(R, needs):
    """Brute force: is there a state where every process holds less than its need and none can finish?"""
    for a in itertools.product(*[range(k) for k in needs]):
        if sum(a) <= R and all(k - x > R - sum(a) for k, x in zip(needs, a)):
            return True
    return False


for needs in ([2] * 3, [3] * 3, [3] * 6, [3, 4, 5], [2] * 5, [4] * 4):
    first_safe = next(r for r in range(max(needs), 60) if not can_deadlock(r, needs))
    assert first_safe == min_res(needs), needs
MR_n_max = (6 - 1) // (2 - 1)           # 6 drives, each process needs 2: most processes
assert min_res([2] * MR_n_max) <= 6 < min_res([2] * (MR_n_max + 1)) and MR_n_max == 5
MR_k_max = (10 - 1) // 5 + 1            # 10 units, 5 processes: largest equal need k
assert min_res([MR_k_max] * 5) <= 10 < min_res([MR_k_max + 1] * 5) and MR_k_max == 2


# ---------- lab 7 part 1: Banker's algorithm in C (compiled and run when this file is loaded) ----------
BANKER_C = r"""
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
"""


def run_c(src):
    with tempfile.TemporaryDirectory(dir="/tmp/claude-1001") as t:
        (Path(t) / "b.c").write_text(src)
        subprocess.run(["gcc", "-std=c99", "-Wall", "-Werror", "-o", f"{t}/b", f"{t}/b.c"], check=True)
        return subprocess.run([f"{t}/b"], check=True, capture_output=True, text=True).stdout


BANKER_OUT = run_c(BANKER_C)
assert f"SAFE: {' '.join(P(i) for i in A_seq)}" in BANKER_OUT
assert "P1 asks 1 0 2: SAFE" in BANKER_OUT and "GRANT" in BANKER_OUT
assert "P4 asks 3 3 0: WAIT" in BANKER_OUT and "P0 asks 0 2 0: UNSAFE" in BANKER_OUT


# ---------- lab 7 part 2: deadlock detection from a resource-allocation graph (Python) ----------
RAG_PY = r'''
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
'''
lab = {}
exec(RAG_PY, lab)

# RAG exercise 1: R1 x1, R2 x2, R3 x1. P1 holds R1 wants R2; P2 holds an R2 wants R3; P3 holds R3 and an R2 wants R1
R_inst = {"R1": 1, "R2": 2, "R3": 1}
R1_holds = {"P1": {"R1": 1}, "P2": {"R2": 1}, "P3": {"R3": 1, "R2": 1}}
R1_wants = {"P1": {"R2": 1}, "P2": {"R3": 1}, "P3": {"R1": 1}}
# RAG exercise 2: the same cycle, but the second R2 is held by P4, which wants nothing
R2_holds = {"P1": {"R1": 1}, "P2": {"R2": 1}, "P3": {"R3": 1}, "P4": {"R2": 1}}
R2_wants = {"P1": {"R2": 1}, "P2": {"R3": 1}, "P3": {"R1": 1}}
R1_dead, R2_dead = lab["detect"](R_inst, R1_holds, R1_wants), lab["detect"](R_inst, R2_holds, R2_wants)
assert R1_dead == ["P1", "P2", "P3"] and R2_dead == []


def to_matrix(holds, wants, procs):
    rs = list(R_inst)
    al = [tuple(holds.get(p, {}).get(r, 0) for r in rs) for p in procs]
    rq = [tuple(wants.get(p, {}).get(r, 0) for r in rs) for p in procs]
    return al, rq, sub(tuple(R_inst.values()), colsum(al))


# cross-check the graph reduction with the matrix detection algorithm
_al, _rq, _av = to_matrix(R1_holds, R1_wants, ["P1", "P2", "P3"])
assert _av == (0, 0, 0) and safety(_av, _al, _rq)[1] == []
_al, _rq, _av = to_matrix(R2_holds, R2_wants, ["P1", "P2", "P3", "P4"])
R2_order = ["P1", "P2", "P3", "P4"]
R2_rows, R2_seq, R2_ok = safety(_av, _al, _rq)
assert R2_ok and [R2_order[i] for i in R2_seq] == ["P4", "P1", "P3", "P2"]

# Wait-for-graph exercise (single instance): R1..R5, one each
W_holds = {"P1": {"R1": 1}, "P2": {"R2": 1}, "P3": {"R3": 1}, "P4": {"R4": 1}, "P5": {"R5": 1}}
W_wants = {"P1": {"R2": 1}, "P2": {"R4": 1}, "P3": {"R1": 1}, "P4": {"R3": 1}, "P5": {"R2": 1}}
W_graph = lab["wait_for"](W_holds, W_wants)
W_cycle = lab["find_cycle"](W_graph)
W_dead = lab["detect"]({f"R{i}": 1 for i in range(1, 6)}, W_holds, W_wants)
assert W_graph == {"P1": ["P2"], "P2": ["P4"], "P3": ["P1"], "P4": ["P3"], "P5": ["P2"]}
assert W_cycle == ["P1", "P2", "P4", "P3", "P1"] and W_dead == ["P1", "P2", "P3", "P4", "P5"]

RAG_MAIN = r'''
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
'''
_buf = io.StringIO()
with redirect_stdout(_buf):
    exec(RAG_MAIN, dict(lab))
RAG_OUT = _buf.getvalue()
assert "Exercise 1 deadlocked: ['P1', 'P2', 'P3']" in RAG_OUT and "Exercise 2 deadlocked: []" in RAG_OUT
assert "Cycle: P1 -> P2 -> P4 -> P3 -> P1" in RAG_OUT


# ---------- Markdown helpers ----------
def mdtable(rows):
    out = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * len(rows[0])]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows[1:]]
    return "\n".join(out)


def trace(rows, word="Need", names=None):
    nm = names or [P(i) for i in range(100)]
    t = [["Step", "Process", word, "Work before", f"{word} <= Work?", "Work after"]]
    for k, (i, nd, w, ok, new) in enumerate(rows, 1):
        t.append([k, nm[i], v(nd), v(w), "**yes**" if ok else "no", v(new) if ok else "-"])
    return mdtable(t)


def snapshot(alloc, mx, need, names="ABC"):
    return mdtable([["Process", f"Allocation ({' '.join(names)})", f"Max ({' '.join(names)})",
                     f"Need = Max - Allocation"]] +
                   [[P(i), v(alloc[i]), v(mx[i]), f"**{v(need[i])}**"] for i in range(len(alloc))])


def given(alloc, mx, names, avail):
    return "\n" + mdtable([["Process", f"Allocation ({' '.join(names)})", f"Max ({' '.join(names)})"]] +
                           [[P(i), v(alloc[i]), v(mx[i])] for i in range(len(alloc))]) + \
        f"\n\nAvailable = ({', '.join(map(str, avail))})\n"


LVL = {1: '<span class="lvl">Easy</span>', 2: '<span class="lvl m">Medium</span>',
       3: '<span class="lvl h">Hard</span>'}


def rag_png(procs, ress, holds, wants, title):
    """Draw a resource-allocation graph with matplotlib; return an <img> tag with a data URI."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, FancyArrowPatch, Rectangle
    fig, ax = plt.subplots(figsize=(5.2, 3.2), dpi=130)
    ax.set_xlim(0, 10); ax.set_ylim(0, 6.2); ax.set_aspect("equal"); ax.axis("off")
    dots = {}
    for r, (x, y) in ress.items():
        n = R_inst.get(r, 1)
        w = 0.4 + 0.5 * n
        ax.add_patch(Rectangle((x - w / 2, y - 0.4), w, 0.8, fill=False, lw=1.6))
        dots[r] = [(x - w / 2 + 0.45 + 0.5 * k, y) for k in range(n)]
        for dx, dy in dots[r]:
            ax.add_patch(Circle((dx, dy), 0.09, color="black"))
        ax.text(x, y + 0.6, r, ha="center", fontsize=10, fontweight="bold")
    for p, (x, y) in procs.items():
        ax.add_patch(Circle((x, y), 0.45, facecolor="#DDE8F4", edgecolor="black", lw=1.4))
        ax.text(x, y, p, ha="center", va="center", fontsize=10)
    used = {r: 0 for r in ress}
    for p, h in holds.items():
        for r, n in h.items():
            for _ in range(n):
                a = dots[r][used[r]]; used[r] += 1
                ax.add_patch(FancyArrowPatch(a, procs[p], arrowstyle="-|>", mutation_scale=14, color="#F06E6E",
                                             lw=1.6, shrinkB=17, shrinkA=3))
    for p, wnt in wants.items():
        for r in wnt:
            ax.add_patch(FancyArrowPatch(procs[p], ress[r], arrowstyle="-|>", mutation_scale=14, color="black",
                                         lw=1.4, shrinkA=17, shrinkB=18))
    ax.set_title(title, fontsize=10)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight"); plt.close(fig)
    return f'<img src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}" style="width:85mm">'


# ---------- the document ----------
def build_md():
    a_st, a_av, a_al, a_nd, a_res = A_r1
    b_st, b_av, b_al, b_nd, b_res = B_rb
    g_st, g_av, g_al, g_nd, g_res = G_r1
    pos = {"P1": (1.2, 3.0), "P2": (5.0, 3.0), "P3": (8.8, 3.0)}
    rpos = {"R1": (3.1, 5.2), "R2": (3.1, 0.8), "R3": (6.9, 5.2)}
    pos2 = dict(pos, P4=(6.9, 0.8))
    rpos2 = {"R1": (3.1, 5.2), "R2": (3.1, 0.8), "R3": (6.9, 5.2)}
    img1 = rag_png(pos, rpos, R1_holds, R1_wants, "Exercise 1")
    img2 = rag_png(pos2, rpos2, R2_holds, R2_wants, "Exercise 2")
    g_names = ["P1", "P2", "P3", "P4"]
    q = 0

    def Q(level, text):
        nonlocal q
        q += 1
        return f"\n### Q{q}. {LVL[level]} {text}\n"

    md = [f"""# Unit 4 Assignment: Deadlocks

PCC-IT503 Operating Systems | B.Tech IT, Semester 3 | Definition, conditions, RAG, prevention, avoidance (Banker's algorithm), detection and recovery, lab assignment 7

<style>.ans {{ break-inside: auto; }}</style>

How to use this sheet: try each question first, then read the solution under it. Every number in the solutions was computed and checked by a program.
Notation: vectors are compared *element by element*: X <= Y means X[j] <= Y[j] for every resource type j. Processes are numbered from P0 unless the question says otherwise.

## Part A: Concepts
"""]
    md.append(Q(1, "Define a deadlock. State the four necessary conditions (Coffman conditions)."))
    md.append("""<div class="ans" markdown="1">
A set of processes is *deadlocked* when every process in the set waits for an event that only another process in the set can cause. The event is usually the release of a resource. All four conditions must hold at the same time:

1. *Mutual exclusion*: at least one resource is non-shareable (one process at a time).
2. *Hold and wait*: a process holds at least one resource and waits for more.
3. *No preemption*: a resource is released only by the process that holds it.
4. *Circular wait*: P0 waits for P1, P1 for P2, ..., Pn for P0.

Example: traffic gridlock. Each car holds its piece of road (1, 2), no car can be lifted away (3), and the queue goes round the block (4).
</div>
""")
    md.append(Q(1, "Compare deadlock, livelock and starvation. Give one example of each."))
    md.append("""<div class="ans" markdown="1">
| | Deadlock | Livelock | Starvation |
|---|---|---|---|
| State of the processes | blocked, do nothing | running, change state again and again | one process waits, others run |
| Progress | none | none | others progress |
| Ends by itself? | never | possible, by chance | possible, not guaranteed |
| Example | P0 holds S, waits for Q; P1 holds Q, waits for S | two threads use `trylock`, both back off and retry in step forever | a low-priority process never gets the CPU |
| Cure | prevent, avoid, or detect and recover | random back-off times | *aging* |

Deadlocked processes also starve, but a starving process need not be deadlocked.
</div>
""")
    md.append(Q(2, "A resource-allocation graph (RAG) has a cycle. Is the system deadlocked? Explain both cases."))
    md.append("""<div class="ans" markdown="1">
- *Single instance* of every resource type in the cycle: yes. A cycle is necessary **and sufficient**.
- *Several instances*: not always. A cycle is necessary but **not sufficient**. A process outside the cycle can hold an instance and release it, which breaks the cycle (see Q13, exercise 2).
- No cycle: never a deadlock, in both cases.

Related point: a *safe* state has no deadlock; an *unsafe* state can lead to deadlock but is not a deadlock yet. Deadlocked states are a subset of unsafe states.
</div>
""")
    md.append(Q(2, "For each Coffman condition, say how deadlock prevention breaks it and what it costs. Which one is practical, and why does it work?"))
    md.append("""<div class="ans" markdown="1">
| Condition | How to break it | Cost |
|---|---|---|
| Mutual exclusion | make resources shareable (read-only files, spooling) | not possible for printers or mutex locks |
| Hold and wait | request all resources at the start, or only when holding none | low utilization, starvation |
| No preemption | a waiting process gives up what it holds | only for resources whose state can be saved (CPU, memory) |
| Circular wait | number the resource types; request only in increasing order | **practical**: lock ordering |

Why ordering works (proof by contradiction): suppose a cycle P0 -> P1 -> ... -> Pn -> P0, where Pi waits for Ri held by Pi+1. Pi+1 holds Ri and requests Ri+1, so F(Ri) < F(Ri+1). Around the cycle F(R0) < F(R1) < ... < F(Rn) < F(R0). A number cannot be less than itself, so the cycle cannot exist.
</div>

## Part B: Numericals and tracing
""")
    # ---- B: minimum resources
    md.append(Q(1, "Minimum resources. (a) 3 processes each need at most 2 tape drives. (b) 6 processes each need 3. "
                   "(c) 3 processes need at most 3, 4 and 5 units. Find the smallest number of units that makes deadlock impossible."))
    md.append(f"""<div class="ans" markdown="1">
*Idea*: the worst case is that every process holds one unit less than its maximum, and no unit is free. Then all wait. One more unit lets one process finish, and it releases everything. So

**total >= n(k - 1) + 1** (equal needs), or **total >= sum of (k_i - 1) + 1** (different needs).

| Case | Worst case: units held | One more | Answer |
|---|---|---|---|
| (a) n = 3, k = 2 | 3 x 1 = 3 | 3 + 1 | **{min_res([2] * 3)}** |
| (b) n = 6, k = 3 | 6 x 2 = 12 | 12 + 1 | **{min_res([3] * 6)}** |
| (c) k = 3, 4, 5 | 2 + 3 + 4 = 9 | 9 + 1 | **{min_res([3, 4, 5])}** |

Check of (a) with 3 units: each process holds 1 and waits for 1 more; nothing is free: deadlock. With 4 units one is free, so one process finishes.
</div>
""")
    md.append(Q(2, "Inverse questions. (a) A system has 6 tape drives and every process needs 2. What is the largest number of processes that can never deadlock? "
                   "(b) 10 units are shared by 5 processes that all have the same maximum need k. What is the largest k?"))
    md.append(f"""<div class="ans" markdown="1">
Use n(k - 1) + 1 <= total.

- (a) n(2 - 1) + 1 <= 6, so n <= 5. Answer: **{MR_n_max} processes**. With 6 processes each could hold 1 drive and wait: deadlock.
- (b) 5(k - 1) + 1 <= 10, so k - 1 <= 9/5 = 1.8, k <= 2.8. Answer: **k = {MR_k_max}**. Check k = 3: 5 x 2 + 1 = 11 > 10.
</div>
""")
    md.append(Q(1, "Safe state with one resource type. 12 tape drives; P0, P1, P2 have Max 10, 4, 9 and hold 5, 2, 2. "
                   "Is the state safe? Then P2 asks for one more drive. Should the OS grant it?"))
    md.append(f"""<div class="ans" markdown="1">
Free = 12 - (5 + 2 + 2) = **{E_free}**. Need = Max - Allocated = {', '.join(map(str, E_need))}.

{trace(E_rows)}

Safe sequence **&lt;{seqtxt(E_seq)}>**: the state is *safe*.

If P2 gets one more drive: free = {E_free - 1}, P2 holds 3 and needs 6. P1 can still finish (needs 2): free becomes {E_free - 1 + 2}. Now P0 needs 5 and P2 needs 6, both more than 4: **unsafe**. The OS must make P2 *wait*, even though a drive is free.
</div>
""")
    md.append(Q(2, "Banker's algorithm (Silberschatz). 5 processes, A = 10, B = 5, C = 7. "
                   "(a) Need matrix. (b) Is the state safe? (c) Can P1's request (1, 0, 2) be granted?"))
    md.append(given(A_alloc, A_max, "ABC", A_avail))
    md.append(f"""<div class="ans" markdown="1">
Available = **{v(A_avail)}**.

(a) Need = Max - Allocation, row by row:

{snapshot(A_alloc, A_max, A_need)}

(b) Safety algorithm. Work = Available; scan P0..P4 again and again:

{trace(A_rows)}

All Finish = true: **safe**, sequence **&lt;{seqtxt(A_seq)}>**. (Other safe sequences exist, e.g. &lt;P1, P3, P4, P2, P0>.)

(c) Resource-request algorithm for P1, Request = 1 0 2:

1. Request <= Need[1] = {v(A_need[1])}: yes.
2. Request <= Available = {v(A_avail)}: yes.
3. Pretend: Available = {v(a_av)}, Allocation[1] = {v(a_al[1])}, Need[1] = {v(a_nd[1])}. Run safety:

{trace(a_res[0])}

Safe, sequence &lt;{seqtxt(a_res[1])}>: **grant** the request.
</div>
""")
    md.append(Q(2, "Teacher's exercise (4 resource types). Allocation and Max are given below, Available = (1, 5, 2, 0). "
                   "(a) Need, total instances and a safe sequence. (b) Can P1 get (2, 1, 1, 0)? (c) Can P1 get (0, 2, 1, 0)?"))
    md.append(given(B_alloc, B_max, "ABCD", B_avail))
    md.append(f"""<div class="ans" markdown="1">
{snapshot(B_alloc, B_max, B_need, "ABCD")}

Total = Available + column sums of Allocation = {v(B_avail)} + {v(colsum(B_alloc))} = **{v(B_total)}**.

(a) Safety:

{trace(B_rows)}

**Safe**, sequence **&lt;{seqtxt(B_seq)}>** (same as the teacher's answer).

(b) Request (2, 1, 1, 0) <= Need[1] = {v(B_need[1])}? No: 2 > 0 for A. *Error*: P1 asks for more than its maximum claim. (It also fails Request <= Available, because only 1 A is free, but the first check already rejects it.)

(c) (0, 2, 1, 0) <= Need[1] and <= Available: yes. Pretend: Available = {v(b_av)}, Allocation[1] = {v(b_al[1])}, Need[1] = {v(b_nd[1])}.

{trace(b_res[0])}

Safe, sequence &lt;{seqtxt(b_res[1])}>: **grant**.
</div>
""")
    md.append(Q(3, "Only the totals are given. Resources A, B, C, D have 6, 5, 7, 6 instances. "
                   "Allocation: P0 (1 2 2 1), P1 (1 0 3 3), P2 (1 2 1 0). Max: P0 (3 3 2 2), P1 (1 2 3 4), P2 (1 3 5 0). "
                   "(a) Available and Need. (b) Safe? (c) P1 requests only (0, 1, 0, 0). Grant it? (d) P0 requests (1, 0, 0, 1). Grant it?"))
    md.append(f"""<div class="ans" markdown="1">
(a) Column sums of Allocation = {v(colsum(G_alloc))}. Available = Total - sum = {v(G_total)} - {v(colsum(G_alloc))} = **{v(G_avail)}**.

{snapshot(G_alloc, G_max, G_need, "ABCD")}

(b) Safety check:

{trace(G_rows)}

**Safe**, sequence &lt;{seqtxt(G_seq)}>.

(c) (0 1 0 0) <= Need[1] = {v(G_need[1])} and <= Available: yes. Pretend: Available = **{v(g_av)}**, Need[1] = {v(g_nd[1])}.

{trace(g_res[0])}

Every process still needs one B, and no B is free: **unsafe**. P1 must *wait*, although it asked for only one unit. *Trap*: a small request is not always a safe request.

(d) Pretend: Available = {v(G_r0[1])}, Need[0] = {v(G_r0[3][0])}. Safety gives &lt;{seqtxt(G_r0[4][1])}>: **grant**.
</div>
""")
    md.append(Q(3, "Largest safe request. In the Silberschatz state of Q8 (before any request), P0 asks for (0, k, 0). What is the largest k the OS can grant?"))
    rows_k = [["k", "Request <= Need[0] = 7 4 3?", "Request <= Available = 3 3 2?", "Available after", "Safe sequence", "Verdict"]]
    for k in (1, 2, 3):
        r = A_k[k]
        rows_k.append([k, "yes", "yes", v(r[1]), f"&lt;{seqtxt(r[4][1])}>" if r[0] == "grant" else
                       f"only &lt;{seqtxt(r[4][1])}> finish" if r[4][1] else "none can finish", f"**{r[0]}**"])
    md.append(f"""<div class="ans" markdown="1">
Try k = 1, 2, 3 (k = 4 fails Request <= Available, because only 3 B are free):

{mdtable(rows_k)}

For k = 3 the safety trace is:

{trace(A_k[3][4][0])}

Answer: **k = {A_kmax}**. With k = 3 no B is left: P0, P1, P3 and P4 each need at least one B, and P2 needs 6 A but only 3 are free. No process can finish. *Method*: increase k one step at a time and run the safety algorithm each time; stop at the first unsafe value.
</div>
""")
    md.append(Q(3, "Smallest free pool. One resource type. P0..P3 have Max 10, 6, 9, 3 and hold 4, 1, 3, 1. "
                   "What is the smallest number of free units for which the state is safe? What is the total then?"))
    rows_h = [["Free units", "Safe sequence", "Result"]]
    for x in range(2, 5):
        r = H_try[x]
        rows_h.append([x, f"&lt;{seqtxt(r[1])}>" if r[2] else f"only &lt;{seqtxt(r[1])}>", "**safe**" if r[2] else "unsafe"])
    md.append(f"""<div class="ans" markdown="1">
Need = Max - Allocation = {', '.join(map(str, H_need))}. With fewer than {min(H_need)} free units no process can finish, so start at {min(H_need)}.

{mdtable(rows_h)}

With 2 or 3 free units, P3 finishes and returns 1 unit, but then no Need (6, 5, 6) fits. With **{H_min}** free units:

{trace(H_try[H_min][0])}

Answer: **{H_min} free units**, total = {sum(H_alloc)} + {H_min} = **{sum(H_alloc) + H_min}**.
*Trap*: the smallest Need ({min(H_need)}) is not always enough.
</div>
""")
    md.append(Q(2, "Draw the RAG and decide. Resources: R1 (1 instance), R2 (2 instances), R3 (1 instance). "
                   "**Exercise 1**: P1 holds R1 and requests R2; P2 holds one R2 and requests R3; P3 holds R3 and one R2 and requests R1. "
                   "**Exercise 2**: the same, but the second R2 is held by P4, which requests nothing, and P3 holds only R3."))
    al2, rq2, av2 = to_matrix(R2_holds, R2_wants, g_names)
    md.append(f"""<div class="ans" markdown="1">
Circles are processes; boxes are resource types with one dot per instance. Black arrow P -> R: *request edge*. Salmon arrow from a dot to P: *assignment edge*.

{img1} {img2}

**Exercise 1**: cycles P1 -> R2 -> P2 -> R3 -> P3 -> R1 -> P1 and P1 -> R2 -> P3 -> R1 -> P1. Both R2 instances are held by processes in the cycles, and nothing is free. **Deadlock: {', '.join(R1_dead)}**.

**Exercise 2**: the cycle P1 -> R2 -> P2 -> R3 -> P3 -> R1 -> P1 still exists, but P4 is outside it. Check with the detection algorithm (Available = {v(av2)}, order of rows P1..P4):

{trace(R2_rows, "Request", g_names)}

All finish: **no deadlock**. P4 releases its R2, P1 gets it, and the cycle breaks. This shows that a cycle with multi-instance resources is not enough for deadlock.
</div>
""")
    md.append(Q(2, "Wait-for graph. Five resources R1..R5 with one instance each; Pi holds Ri. "
                   "P1 requests R2, P2 requests R4, P3 requests R1, P4 requests R3, P5 requests R2. Draw the wait-for graph. Which processes are deadlocked?"))
    md.append(f"""<div class="ans" markdown="1">
*Wait-for graph*: remove the resource nodes; draw Pi -> Pj when Pi waits for a resource that Pj holds.

| Process | Requests | Held by | Edge |
|---|---|---|---|
""" + "\n".join(f"| {p} | {list(W_wants[p])[0]} | {W_graph[p][0]} | {p} -> {W_graph[p][0]} |" for p in W_graph) + f"""

Depth-first search finds the cycle **{' -> '.join(W_cycle)}**. With single instances a cycle means deadlock: P1, P2, P3, P4 are *deadlocked*.
P5 is not on the cycle, but it waits for P2, which never runs again. So P5 also waits forever; the detection algorithm reports **{', '.join(W_dead)}**.
</div>
""")
    md.append(Q(2, "Detection algorithm (Silberschatz). A = 7, B = 2, C = 6; Available = (0, 0, 0). "
                   "Allocation: P0 (0 1 0), P1 (2 0 0), P2 (3 0 3), P3 (2 1 1), P4 (0 0 2). Request: P0 (0 0 0), P1 (2 0 2), P2 (0 0 0), P3 (1 0 0), P4 (0 0 2). "
                   "(a) Is there a deadlock? (b) P2 now requests one more C. Is there a deadlock now?"))
    md.append(f"""<div class="ans" markdown="1">
The detection algorithm is the safety algorithm with the current *Request* in place of Need.

(a) Detection check:

{trace(D_rows, "Request")}

All finish: **no deadlock**, order &lt;{seqtxt(D_seq)}>.

(b) Request[2] = 0 0 1:

{trace(D2_rows, "Request")}

Only P0 finishes (Work becomes {v(D2_rows[-1][2])}); no other request fits. **P1, P2, P3, P4 are deadlocked.**
</div>
""")
    md.append(Q(3, "Classic exam data. Allocation and Max below; Available = (1, 5, 2, 0). "
                   "(a) Need. (b) Safe? (c) Can P1's request (0, 4, 2, 0) be granted at once?"))
    md.append(given(F_alloc, F_max, "ABCD", F_avail))
    f_st, f_av, f_al, f_nd, f_res = F_r
    md.append(f"""<div class="ans" markdown="1">
{snapshot(F_alloc, F_max, F_need, "ABCD")}

(b) Safety check:

{trace(F_rows)}

**Safe**, sequence &lt;{seqtxt(F_seq)}>.

(c) (0 4 2 0) <= Need[1] = {v(F_need[1])} and <= Available = {v(F_avail)}: yes. Pretend: Available = {v(f_av)}, Need[1] = {v(f_nd[1])}.

{trace(f_res[0])}

Safe, sequence &lt;{seqtxt(f_res[1])}>: **grant**.
</div>

## Part C: Programs and design
""")
    md.append(Q(2, "Lab assignment 7, part 1: implement the Banker's algorithm in C. Test it on the Silberschatz data with the requests "
                   "P1 (1, 0, 2), then P4 (3, 3, 0), then P0 (0, 2, 0)."))
    md.append(f"""<div class="ans" markdown="1">
The program keeps Available, Allocation, Max and Need; `safe()` is the safety algorithm and `request()` the resource-request algorithm.

```c
{BANKER_C.strip()}
```

Compile and run: `gcc -std=c99 -Wall banker.c -o banker && ./banker`. Output:

```
{BANKER_OUT.strip()}
```

The output agrees with Q8: P1's request is granted, P4 must wait (only {v(a_av)} free), and P0's request would lead to an unsafe state.
</div>
""")
    md.append(Q(3, "Lab assignment 7, part 2: implement deadlock detection with a resource-allocation graph. "
                   "Handle multi-instance resources and, for single instances, print the cycle. Test on Q13 and Q14."))
    md.append(f"""<div class="ans" markdown="1">
Two methods:

- *Graph reduction* (any number of instances): erase a process whose requests can all be met, and give back what it holds. Repeat. The processes that remain are deadlocked. This is the detection algorithm in graph form.
- *Wait-for graph* (single instance): build Pi -> Pj edges and search for a cycle with depth-first search (DFS). A node that is still "open" when we meet it again closes a cycle.

```python
{RAG_PY.strip()}

{RAG_MAIN.strip()}
```

Output:

```
{RAG_OUT.strip()}
```

Cost: graph reduction is O(m x n^2) like the detection algorithm; DFS on the wait-for graph is O(n + e) for n processes and e edges.
</div>
""")
    md.append(Q(3, "Design. A bank program moves money with `transfer(from, to, amount)`, which locks both accounts. "
                   "Show how two transfers can deadlock, and fix it without a global lock."))
    md.append("""<div class="ans" markdown="1">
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
""")
    md.append(Q(3, "Design. Which deadlock method would you choose for (a) a desktop OS kernel, (b) a database server, (c) a real-time controller "
                   "with a fixed set of tasks? Explain the combined approach."))
    md.append("""<div class="ans" markdown="1">
- (a) *Desktop kernel* (Linux, Windows): **ignore** deadlocks for user resources (ostrich approach) and **prevent** them inside the kernel with lock ordering. Linux checks lock order at run time with *lockdep* ("possible circular locking dependency detected").
- (b) *Database server*: transactions lock rows in an order that the program decides, so deadlocks happen. The server **detects** them with a wait-for graph and **recovers** by rolling back one victim transaction (MySQL InnoDB: error 1213; PostgreSQL checks after `deadlock_timeout`, 1 s by default). Timestamp schemes *wait-die* and *wound-wait* are prevention alternatives.
- (c) *Real-time controller*: tasks and their maximum needs are known in advance, and a deadlock is not acceptable: **avoidance** (Banker's algorithm) or **preallocation** of all resources at start (breaks hold and wait).

*Combined approach* (Howard, 1973): divide resources into classes, order the classes (no circular wait between classes), and use the best method inside each class: internal resources (e.g. process control blocks) by ordering; main memory by preemption; devices and files by avoidance; swap space by preallocation.
</div>
""")
    return "\n".join(md), q


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    from doc import render
    text, nq = build_md()
    assert 12 <= nq <= 20, nq
    out = HERE / "unit4.md"
    out.write_text(text)
    print(f"{out.name}: {nq} questions")
    render(out)
