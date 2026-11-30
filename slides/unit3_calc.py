"""Unit 3 worked examples: every number used by slides/unit3.py and assignments/unit3.py is computed (and asserted) here."""
import itertools, math
from collections import Counter


# ---- 1. race condition: every interleaving of load / modify / store ----
def race_outcomes(start, deltas):
    """Each process: r = x; r = r + delta; x = r. Return Counter of final x over all interleavings."""
    n = len(deltas)
    seqs = set(itertools.permutations([p for p in range(n) for _ in range(3)]))
    out = Counter()
    for seq in seqs:
        x, reg, pc = start, [0] * n, [0] * n
        for p in seq:
            if pc[p] == 0: reg[p] = x
            elif pc[p] == 1: reg[p] += deltas[p]
            else: x = reg[p]
            pc[p] += 1
        out[x] += 1
    return out


RACE = race_outcomes(5, [+1, -1])
RACE2 = race_outcomes(0, [+1, +1])

# ---- 2. tiny model checker for two-process entry protocols ----
# program: list of steps; ("set", fn(shared, i) -> dict of updates) | ("await", fn(shared, i) -> bool) | ("cs",)
def check(prog, init):
    """Explore all interleavings. Returns (mutual_exclusion_ok, stuck_possible)."""
    start = ((0, 0), tuple(sorted(init.items())))
    seen, todo, edges = {start}, [start], {}
    L = len(prog)
    while todo:
        st = todo.pop()
        pcs, sh = st
        succ = []
        for i in (0, 1):
            op = prog[pcs[i]]
            shd = dict(sh)
            nxt = (pcs[i] + 1) % L
            if op[0] == "await":
                if not op[1](shd, i):
                    continue                       # spinning: no change
            elif op[0] == "set":
                shd.update(op[1](shd, i))
            elif op[0] == "if" and op[1](shd, i):
                nxt = op[2]
            np = list(pcs); np[i] = nxt
            succ.append((tuple(np), tuple(sorted(shd.items()))))
        edges[st] = succ
        for t in succ:
            if t not in seen:
                seen.add(t); todo.append(t)
    cs = next(k for k, op in enumerate(prog) if op[0] == "cs")
    me_ok = not any(p == (cs, cs) for p, _ in seen)
    good = {s for s in seen if cs in s[0]}      # states from which some process can reach the CS
    changed = True
    while changed:
        changed = False
        for s in seen:
            if s not in good and any(t in good for t in edges[s]):
                good.add(s); changed = True
    return me_ok, bool(seen - good)


j = lambda i: 1 - i
F = lambda sh, i: {f"f{i}": False}
PETERSON = [("set", lambda sh, i: {f"f{i}": True}), ("set", lambda sh, i: {"turn": j(i)}),
            ("await", lambda sh, i: not (sh[f"f{j(i)}"] and sh["turn"] == j(i))), ("cs",), ("set", F)]
FLAG_FIRST = [("set", lambda sh, i: {f"f{i}": True}), ("await", lambda sh, i: not sh[f"f{j(i)}"]), ("cs",), ("set", F)]
CHECK_FIRST = [("await", lambda sh, i: not sh[f"f{j(i)}"]), ("set", lambda sh, i: {f"f{i}": True}), ("cs",), ("set", F)]
TURN_SELF = [("set", lambda sh, i: {f"f{i}": True}), ("set", lambda sh, i: {"turn": i}),
             ("await", lambda sh, i: not (sh[f"f{j(i)}"] and sh["turn"] == j(i))), ("cs",), ("set", F)]
LOCKVAR = [("await", lambda sh, i: sh["lock"] == 0), ("set", lambda sh, i: {"lock": 1}), ("cs",),
           ("set", lambda sh, i: {"lock": 0})]
T = lambda sh, i: {f"f{i}": True}
DEKKER = [("set", T), ("if", lambda sh, i: not sh[f"f{j(i)}"], 7), ("if", lambda sh, i: sh["turn"] != j(i), 1),
          ("set", F), ("await", lambda sh, i: sh["turn"] != j(i)), ("set", T), ("if", lambda sh, i: True, 1),
          ("cs",), ("set", lambda sh, i: {"turn": j(i)}), ("set", F)]
FLAGS0 = {"f0": False, "f1": False, "turn": 0}

MC = {name: check(p, init) for name, p, init in [
    ("peterson", PETERSON, FLAGS0), ("flag_first", FLAG_FIRST, FLAGS0), ("check_first", CHECK_FIRST, FLAGS0),
    ("turn_self", TURN_SELF, FLAGS0), ("lockvar", LOCKVAR, {"lock": 0}), ("dekker", DEKKER, FLAGS0)]}


# ---- 3. semaphore tracing: all possible outputs ----
def outputs(progs, sems):
    """progs: lists of ('P', s) | ('V', s) | ('print', c). Returns set of output strings (and 'DEADLOCK' marks)."""
    res = set()
    def go(pcs, sv, out):
        moved = False
        for i, pr in enumerate(progs):
            if pcs[i] == len(pr):
                continue
            op, a = pr[pcs[i]]
            nsv = dict(sv); nout = out
            if op == "P":
                if nsv[a] == 0:
                    continue
                nsv[a] -= 1
            elif op == "V":
                nsv[a] += 1
            else:
                nout = out + a
            moved = True
            np = list(pcs); np[i] += 1
            go(tuple(np), nsv, nout)
        if not moved:
            res.add(out if all(pcs[i] == len(p) for i, p in enumerate(progs)) else out + " (deadlock)")
    go(tuple(0 for _ in progs), dict(sems), "")
    return res


EX1 = outputs([[("print", "A"), ("V", "s"), ("P", "t"), ("print", "C")],
               [("P", "s"), ("print", "B"), ("V", "t"), ("print", "D")]], {"s": 0, "t": 0})
ALT = [[("P", "a"), ("print", "X"), ("V", "b")] * 2, [("P", "b"), ("print", "Y"), ("V", "a")] * 2]
EX2a = outputs(ALT, {"a": 1, "b": 0})
EX2b = outputs(ALT, {"a": 1, "b": 1})
EX2c = outputs(ALT, {"a": 0, "b": 0})

# ---- 4. counting semaphore arithmetic and a queue trace ----
def sem_value(s, p, v):
    return s - p + v


def sem_trace(s, ops):
    """Blocking semaphore (value may go negative). ops: list of (proc, 'P'|'V'). Rows: proc, op, value, queue, note."""
    q, rows = [], []
    for pr, op in ops:
        if op == "P":
            s -= 1
            note = "enters" if s >= 0 else "blocks"
            if s < 0: q.append(pr)
        else:
            s += 1
            note = f"wakes {q.pop(0)}" if s <= 0 else "no waiter"
        rows.append((pr, f"{'wait' if op == 'P' else 'signal'}(S)", s, " ".join(q) or "-", note))
    return rows


TRACE = sem_trace(2, [("P1", "P"), ("P2", "P"), ("P3", "P"), ("P4", "P"), ("P1", "V"), ("P2", "V"), ("P3", "V")])

# ---- 5. bakery tickets ----
def bakery(choices):
    """choices: list of (pid, max_seen) -> ticket = max_seen + 1. Order by (ticket, pid)."""
    tk = {p: m + 1 for p, m in choices}
    return tk, sorted(tk, key=lambda p: (tk[p], p))


BK_T, BK_ORDER = bakery([(0, 0), (3, 1), (1, 1), (2, 2)])

# ---- 6. priority inversion: unit-step priority scheduler ----
def prio_sim(inherit):
    tasks = {"L": dict(p=1, arr=0, ops=["r", "lock", "r", "r", "r", "unlock", "r"]),
             "H": dict(p=3, arr=2, ops=["r", "lock", "r", "unlock", "r"]),
             "M": dict(p=2, arr=3, ops=["r", "r", "r", "r"])}
    pc = {k: 0 for k in tasks}; owner = None; t = 0; slots = []; done = {}
    while len(done) < 3:
        def eff(k):
            e = tasks[k]["p"]
            if inherit and owner == k:
                e = max([e] + [tasks[w]["p"] for w in tasks if w not in done and tasks[w]["arr"] <= t
                               and tasks[w]["ops"][pc[w]] == "lock"])
            return e
        while True:  # instant lock/unlock steps for whoever runs next
            ready = [k for k in tasks if k not in done and tasks[k]["arr"] <= t
                     and not (tasks[k]["ops"][pc[k]] == "lock" and owner not in (None, k))]
            k = max(ready, key=eff) if ready else None
            if k is None: break
            op = tasks[k]["ops"][pc[k]]
            if op == "lock": owner = k; pc[k] += 1
            elif op == "unlock": owner = None; pc[k] += 1
            else: break
            if pc[k] == len(tasks[k]["ops"]): done[k] = t
        slots.append(k);
        if k:
            pc[k] += 1
            if pc[k] == len(tasks[k]["ops"]): done[k] = t + 1
        t += 1
    return slots, done


PI_NO, PI_NO_DONE = prio_sim(False)
PI_YES, PI_YES_DONE = prio_sim(True)

# ---- 7. readers-writers timeline ----
def rw_sim(writer_pref):
    """Arrivals (name, kind, t, dur). Unit steps. Returns {name: (start, end)}."""
    arr = [("R1", "R", 0, 4), ("R2", "R", 1, 4), ("W1", "W", 2, 3), ("R3", "R", 3, 4), ("R4", "R", 6, 4)]
    run, res, t = {}, {}, 0
    while len(res) < len(arr):
        for nm, (s, e) in list(run.items()):
            if e == t: del run[nm]
        waiting = [a for a in arr if a[2] <= t and a[0] not in res]
        writing = any(n.startswith("W") for n in run)
        for nm, kind, at, dur in sorted(waiting, key=lambda a: a[2]):
            if kind == "R":
                w_wait = any(k == "W" for _, k, _, _ in waiting)
                if not writing and not (writer_pref and w_wait):
                    res[nm] = (t, t + dur); run[nm] = res[nm]
            elif not run:
                res[nm] = (t, t + dur); run[nm] = res[nm]; writing = True
                break
        waiting = None
        t += 1
    return res


RW1 = rw_sim(False)
RW2 = rw_sim(True)

# ---- 8. statement-level interleaving puzzle ----
def stmt_outcomes(p1, p2, x=0):
    vals = set()
    for pos in itertools.combinations(range(len(p1) + len(p2)), len(p2)):
        v, a, b = x, iter(p1), iter(p2)
        for k in range(len(p1) + len(p2)):
            v = (next(b) if k in pos else next(a))(v)
        vals.add(v)
    return vals


PUZ = stmt_outcomes([lambda v: v + 1, lambda v: v + 1], [lambda v: v * 2])

# ---- 9. event counter producer: item k may be stored when out >= k - N ----
EC_N = 2
EC = [(k, k - EC_N) for k in range(1, 6)]

assert RACE == {4: 9, 5: 2, 6: 9} and sum(RACE.values()) == 20 == math.comb(6, 3)
assert RACE2 == {1: 18, 2: 2}
assert MC == {"peterson": (True, False), "flag_first": (True, True), "check_first": (False, False),
              "turn_self": (False, False), "lockvar": (False, False), "dekker": (True, False)}
assert EX1 == {"ABCD", "ABDC"} and EX2a == {"XYXY"} and EX2b == {"XYXY", "XYYX", "YXXY", "YXYX"}
assert EX2c == {" (deadlock)"}
assert [r[2] for r in TRACE] == [1, 0, -1, -2, -1, 0, 1]
assert BK_T == {0: 1, 3: 2, 1: 2, 2: 3} and BK_ORDER == [0, 1, 3, 2]
assert PI_NO_DONE["H"] == 11 and PI_YES_DONE["H"] == 7 and len(PI_NO) == len(PI_YES) == 12
assert RW1["W1"] == (10, 13) and RW2["W1"] == (5, 8) and RW2["R3"] == (8, 12)
assert PUZ == {2, 3, 4} and sem_value(10, 6, 4) == 8 and sem_value(7, 20, 15) == 2

if __name__ == "__main__":
    print(RACE, RACE2)
    print(MC)
    print(EX1, EX2a, EX2b, EX2c)
    print(TRACE)
    print(BK_T, BK_ORDER)
    print(PI_NO, PI_NO_DONE)
    print(PI_YES, PI_YES_DONE)
    print(RW1); print(RW2)
    print(PUZ, sem_value(10, 6, 4), sem_value(7, 20, 15))
