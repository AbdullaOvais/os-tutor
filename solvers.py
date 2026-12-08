"""Exact solvers for OS numericals. Lower priority number = higher priority (book convention)."""
from collections import deque


def cpu_schedule(algorithm, processes, quantum=None):
    """algorithm: fcfs, sjf, srtf, priority, rr.  processes: [{"name","arrival","burst","priority"}]"""
    procs = [{"name": p.get("name") or f"P{i+1}", "arrival": p.get("arrival") or 0,
              "burst": p["burst"], "priority": p.get("priority") or 0, "i": i} for i, p in enumerate(processes)]
    left = {p["i"]: p["burst"] for p in procs}
    start, done, gantt, time = {}, {}, [], 0

    def run(p, until):
        nonlocal time
        start.setdefault(p["i"], time)
        if gantt and gantt[-1][0] == p["name"] and gantt[-1][2] == time:
            gantt[-1] = (p["name"], gantt[-1][1], until)
        else:
            gantt.append((p["name"], time, until))
        left[p["i"]] -= until - time
        time = until
        if left[p["i"]] <= 0:
            done[p["i"]] = time

    if algorithm == "rr":
        order = sorted(procs, key=lambda p: (p["arrival"], p["i"]))
        queue, nxt = deque(), 0
        while len(done) < len(procs):
            while nxt < len(order) and order[nxt]["arrival"] <= time:
                queue.append(order[nxt]); nxt += 1
            if not queue:                       # CPU idle until next arrival
                gantt.append(("idle", time, order[nxt]["arrival"])); time = order[nxt]["arrival"]
                continue
            p = queue.popleft()
            run(p, time + min(quantum, left[p["i"]]))
            while nxt < len(order) and order[nxt]["arrival"] <= time:   # new arrivals go first
                queue.append(order[nxt]); nxt += 1
            if left[p["i"]] > 0:
                queue.append(p)
    else:
        pick = {"fcfs": lambda p: (p["arrival"], p["i"]),
                "sjf": lambda p: (p["burst"], p["arrival"], p["i"]),
                "srtf": lambda p: (left[p["i"]], p["arrival"], p["i"]),
                "priority": lambda p: (p["priority"], p["arrival"], p["i"])}[algorithm]
        while len(done) < len(procs):
            ready = [p for p in procs if p["arrival"] <= time and p["i"] not in done]
            if not ready:
                nxt = min(p["arrival"] for p in procs if p["i"] not in done)
                gantt.append(("idle", time, nxt)); time = nxt
                continue
            p = min(ready, key=pick)
            until = time + left[p["i"]]
            if algorithm == "srtf":             # preempt at the next arrival
                future = [q["arrival"] for q in procs if q["arrival"] > time]
                if future:
                    until = min(until, min(future))
            run(p, until)

    rows = []
    for p in procs:
        tat = done[p["i"]] - p["arrival"]
        rows.append({"name": p["name"], "arrival": p["arrival"], "burst": p["burst"], "completion": done[p["i"]],
                     "turnaround": tat, "waiting": tat - p["burst"], "response": start[p["i"]] - p["arrival"]})
    n = len(rows)
    return {"gantt": gantt, "rows": rows,
            "avg_waiting": sum(r["waiting"] for r in rows) / n,
            "avg_turnaround": sum(r["turnaround"] for r in rows) / n}


def page_replacement(algorithm, refs, frames):
    """algorithm: fifo, lru, optimal"""
    mem, loaded, used, steps, faults = [], {}, {}, [], 0
    for t, page in enumerate(refs):
        fault, victim = page not in mem, None
        if fault:
            faults += 1
            if len(mem) < frames:
                mem.append(page)
            else:
                if algorithm == "fifo":
                    victim = min(mem, key=lambda q: loaded[q])
                elif algorithm == "lru":
                    victim = min(mem, key=lambda q: used[q])
                else:  # optimal: the page needed farthest in the future (or never)
                    future = refs[t + 1:]
                    victim = max(mem, key=lambda q: (future.index(q) if q in future else 10**9, -loaded[q]))
                mem[mem.index(victim)] = page
            loaded[page] = t
        used[page] = t
        steps.append((page, list(mem), fault, victim))
    return {"steps": steps, "faults": faults, "hits": len(refs) - faults}


def disk_schedule(algorithm, requests, head, disk_size=200, direction="up"):
    """algorithm: fcfs, sstf, scan, cscan, look, clook.  direction: up (to higher) or down (to 0)."""
    below = sorted(r for r in requests if r < head)
    above = sorted(r for r in requests if r >= head)
    low, high, up = 0, disk_size - 1, direction == "up"
    if algorithm == "fcfs":
        path = list(requests)
    elif algorithm == "sstf":
        pending, pos, path = list(requests), head, []
        while pending:
            nearest = min(pending, key=lambda r: abs(r - pos))
            pending.remove(nearest); path.append(nearest); pos = nearest
    elif algorithm == "scan":
        path = above + ([high] if below else []) + below[::-1] if up else below[::-1] + ([low] if above else []) + above
    elif algorithm == "look":
        path = above + below[::-1] if up else below[::-1] + above
    elif algorithm == "cscan":
        path = above + ([high, low] if below else []) + below if up else below[::-1] + ([low, high] if above else []) + above[::-1]
    else:  # clook
        path = above + below if up else below[::-1] + above[::-1]
    total, pos = 0, head
    for cyl in path:
        total += abs(cyl - pos); pos = cyl
    return {"order": path, "total": total}


def bankers(available, maximum, allocation):
    n, m = len(allocation), len(available)
    need = [[maximum[i][j] - allocation[i][j] for j in range(m)] for i in range(n)]
    work, finished, sequence = list(available), [False] * n, []
    changed = True
    while changed:
        changed = False
        for i in range(n):
            if not finished[i] and all(need[i][j] <= work[j] for j in range(m)):
                work = [work[j] + allocation[i][j] for j in range(m)]
                finished[i] = True; sequence.append(f"P{i}"); changed = True
    return {"need": need, "safe": all(finished), "sequence": sequence}


def solve(call):
    """Run the solver chosen by the router and return a readable text result."""
    tool, alg = call["tool"], call.get("algorithm")
    if tool == "cpu_scheduling":
        r = cpu_schedule(alg, call["processes"], call.get("quantum"))
        lines = [f"{alg.upper()} Gantt: " + " | ".join(f"{n} {s}-{e}" for n, s, e in r["gantt"])]
        lines += [f"{x['name']}: CT={x['completion']} TAT={x['turnaround']} WT={x['waiting']} RT={x['response']}" for x in r["rows"]]
        lines.append(f"Average WT = {r['avg_waiting']:.2f}, Average TAT = {r['avg_turnaround']:.2f}")
    elif tool == "page_replacement":
        r = page_replacement(alg, call["references"], call["frames"])
        lines = [f"{alg.upper()} with {call['frames']} frames:"]
        lines += [f"ref {p}: {f} {'FAULT' if fault else 'hit'}" + (f" (replaced {v})" if v is not None else "") for p, f, fault, v in r["steps"]]
        lines.append(f"Page faults = {r['faults']}, hits = {r['hits']}")
    elif tool == "disk_scheduling":
        r = disk_schedule(alg, call["requests"], call["head"], call.get("disk_size") or 200, call.get("direction") or "up")
        lines = [f"{alg.upper()}: {call['head']} -> " + " -> ".join(map(str, r["order"])),
                 f"Total head movement = {r['total']} cylinders"]
    elif tool == "bankers":
        r = bankers(call["available"], call["max"], call["allocation"])
        lines = [f"Need matrix: {r['need']}",
                 f"Safe sequence: <{', '.join(r['sequence'])}>" if r["safe"] else "UNSAFE state"]
    else:
        return ""
    return "\n".join(lines)
