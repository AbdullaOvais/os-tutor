"""Tools the agent can call. Each tool has a JSON schema (what the LLM sees) and Python code (what runs)."""
from solvers import solve
import json
import re



PROCESS = {"type": "object", "properties": {
    "name": {"type": "string"}, "arrival": {"type": "integer"},
    "burst": {"type": "integer"}, "priority": {"type": "integer"}}, "required": ["burst"]}

TOOLS = [
    {"name": "search_book",
     "description": "Search the Operating System Concepts textbook. Use it to explain any concept, or to find the "
                    "section about an algorithm. Returns numbered passages [n] with chapter, section and page.",
     "parameters": {"type": "object", "properties": {
         "query": {"type": "string", "description": "What to look up, e.g. 'round robin scheduling'"}},
         "required": ["query"]}},
    {"name": "cpu_scheduling",
     "description": "Exact CPU scheduling: Gantt chart, waiting, turnaround and response times. One algorithm per call.",
     "parameters": {"type": "object", "properties": {
         "algorithm": {"type": "string", "enum": ["fcfs", "sjf", "srtf", "priority", "rr"],
                       "description": "preemptive SJF = srtf, round robin = rr"},
         "processes": {"type": "array", "items": PROCESS},
         "quantum": {"type": "integer", "description": "Only for rr"}},
         "required": ["algorithm", "processes"]}},
    {"name": "page_replacement",
     "description": "Exact page replacement: page faults and the frames after each reference. One algorithm per call.",
     "parameters": {"type": "object", "properties": {
         "algorithm": {"type": "string", "enum": ["fifo", "lru", "optimal"]},
         "references": {"type": "array", "items": {"type": "integer"}},
         "frames": {"type": "integer"}},
         "required": ["algorithm", "references", "frames"]}},
    {"name": "disk_scheduling",
     "description": "Exact disk scheduling: service order and total head movement. One algorithm per call.",
     "parameters": {"type": "object", "properties": {
         "algorithm": {"type": "string", "enum": ["fcfs", "sstf", "scan", "cscan", "look", "clook"]},
         "requests": {"type": "array", "items": {"type": "integer"}},
         "head": {"type": "integer"},
         "disk_size": {"type": "integer", "description": "cylinders 0-199 means 200"},
         "direction": {"type": "string", "enum": ["up", "down"], "description": "towards 0 = down"}},
         "required": ["algorithm", "requests", "head"]}},
    {"name": "bankers",
     "description": "Banker's algorithm: need matrix and whether the state is safe, with a safe sequence.",
     "parameters": {"type": "object", "properties": {
         "available": {"type": "array", "items": {"type": "integer"}},
         "max": {"type": "array", "items": {"type": "array", "items": {"type": "integer"}}},
         "allocation": {"type": "array", "items": {"type": "array", "items": {"type": "integer"}}}},
         "required": ["available", "max", "allocation"]}},
]

SOLVER_TOOLS = {"cpu_scheduling", "page_replacement", "disk_scheduling", "bankers"}


def label(hit):
    if hit.get("section"):
        return f"Ch {hit['chapter']}, {hit['section']} {hit['title']}, p.{hit['page']}"
    return f"p.{hit['page']}"


def clean_processes(raw):
    """Small models send processes in odd shapes: a JSON string, ["P1 burst 10", ...] or [10, 5, 8].
    Turn them into [{"name", "arrival", "burst", "priority"}] or raise ValueError with a clear message."""
    if isinstance(raw, str):
        raw = json.loads(raw)
    if not isinstance(raw, list) or not raw:
        raise ValueError("'processes' must be a list of objects like {\"name\": \"P1\", \"burst\": 10}")
    out = []
    for i, p in enumerate(raw):
        if isinstance(p, str):
            try:
                p = json.loads(p)
            except json.JSONDecodeError:
                nums = re.findall(r"\d+", p.split(":", 1)[-1] if ":" in p else re.sub(r"^P\d+", "", p))
                if len(nums) != 1:
                    raise ValueError(f"could not read process {p!r}; send objects like {{\"name\": \"P1\", \"burst\": 10}}")
                p = {"name": f"P{i + 1}", "burst": int(nums[0])}
        if isinstance(p, (int, float)):
            p = {"name": f"P{i + 1}", "burst": p}
        if not isinstance(p, dict) or "burst" not in p:
            raise ValueError(f"process {i + 1} has no burst time")
        out.append({"name": str(p.get("name") or f"P{i + 1}"), "arrival": int(p.get("arrival") or 0),
                    "burst": int(p["burst"]), "priority": int(p.get("priority") or 0)})
    return out


def quantum_given(value, text):
    """True if the student really stated this quantum (e.g. "quantum 4", "q = 4", "time slice of 4 ms")."""
    said = re.findall(r"(?:quantum|time[ -]?slice|\bq)\D{0,12}?(\d+)", text, re.I)
    return str(int(value)) in said

def invented_numbers(args, context):
    """Numbers in the tool arguments that the student never said. 0 is allowed (the default arrival/priority).
    Process labels like "P2" are ignored, so their digits cannot sneak in as values."""
    said = set(re.findall(r"\d+", re.sub(r"\bP\d+\b", " ", context, flags=re.I)))
    found = []

    def walk(x, key=""):
        if key in ("name", "disk_size"):          # labels, and the disk size that "0-199" implies
            return
        if isinstance(x, dict):
            for k, v in x.items():
                walk(v, k)
        elif isinstance(x, list):
            for v in x:
                walk(v, key)
        elif isinstance(x, (int, float)) and not isinstance(x, bool) and x != 0:
            if str(int(x)) not in said:
                found.append(f"{key}={int(x)}")
    walk(args)
    return found

def run_tool(name, args, store, state):
    """Run one tool call. Errors are returned as text so the agent can see them and fix its call."""
    try:
        if not isinstance(args, dict):
            return f"ERROR: arguments for {name} must be a JSON object."
        if name == "search_book":
            new = store.search(str(args["query"]), 4)
            if not new:
                return "No passages found. Try different words."
            lines = []
            for h in new:
                state["hits"].append(h)
                n = len(state["hits"])            # passage numbers keep counting across searches
                lines.append(f"[{n}] ({label(h)})\n{h['text']}")
            return "\n\n".join(lines)

        if name in SOLVER_TOOLS:
            call = {**args, "tool": name}
            if name != "bankers":
                call["algorithm"] = str(args["algorithm"]).lower()
            if name == "cpu_scheduling":
                call["processes"] = clean_processes(args["processes"])
                if call["algorithm"] == "rr":
                    q = call.get("quantum")
                    if not q:
                        return "ERROR: round robin needs a time quantum. Ask the student for it."
                    if not quantum_given(q, state.get("context", "")):
                        return (f"ERROR: the student never gave a time quantum of {q}. Do not invent values: "
                                "ask the student for the quantum.")
                    call["quantum"] = int(q)
            made_up = invented_numbers({k: v for k, v in call.items() if k != "tool"}, state.get("context", ""))
            # if made_up:
            #     return (f"ERROR: the student never gave these values: {', '.join(made_up)}. Use only numbers from "
            #             "the question (arrival and priority default to 0 when not given), or ask the student.")
            if made_up:
                if all(m.split("=")[0] in ("arrival", "priority") for m in made_up):
                    return (f"ERROR: the student never gave these values: {', '.join(made_up)}. Arrival and "
                            "priority are 0 when not given: call the tool again WITHOUT them. Do not ask the student.")
                return (f"ERROR: the student never gave these values: {', '.join(made_up)}. Use only numbers "
                        "from the question, or ask the student for the missing value.")
            result = solve(call)
            if not result:
                return f"ERROR: unknown tool or algorithm in {args}"
            state["solver_outputs"].append(result)
            return result

        return f"ERROR: there is no tool called {name}"
    except Exception as e:                        # never crash the app: show the error to the agent instead
        return f"ERROR: bad arguments for {name}: {type(e).__name__}: {e}. Fix the values and call again."