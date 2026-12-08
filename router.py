import json
import re

from llm import ask_llm

HINTS = re.compile(r"burst|arrival|quantum|gantt|waiting time|reference string|frames?|page faults?|"
                   r"cylinder|head|disk queue|banker|allocation|available|safe", re.I)

ROUTER_PROMPT = """If this message is an OS numerical problem, extract its data as ONE JSON object.
Otherwise return {"tool": "none"}. Output only JSON.

Formats:
{"tool": "cpu_scheduling", "algorithms": ["fcfs"|"sjf"|"srtf"|"priority"|"rr", ...],
 "processes": [{"name": "P1", "arrival": 0, "burst": 5, "priority": 1}], "quantum": 4}
{"tool": "page_replacement", "algorithms": ["fifo"|"lru"|"optimal", ...], "references": [7,0,1], "frames": 3}
{"tool": "disk_scheduling", "algorithms": ["fcfs"|"sstf"|"scan"|"cscan"|"look"|"clook", ...],
 "requests": [98,183], "head": 53, "disk_size": 200, "direction": "up" or "down"}
{"tool": "bankers", "available": [3,3,2], "max": [[7,5,3]], "allocation": [[0,1,0]]}

Notes: "preemptive SJF" = "srtf"; "round robin" = "rr"; "towards 0" = "down"; cylinders 0-199 = disk_size 200.

Message: """


def route(question):
    """Return a list of solver calls (one per algorithm), or [] for theory questions."""
    if len(re.findall(r"\d+", question)) < 3 or not HINTS.search(question):
        return []                         # clearly not a numerical: skip the extra LLM call
    reply = ask_llm("You extract data as JSON.", ROUTER_PROMPT + question)
    match = re.search(r"\{.*\}", reply, re.S)
    if not match:
        return []
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return []
    if data.get("tool") in (None, "none"):
        return []
    if data["tool"] == "bankers":
        return [data]
    algos = data.get("algorithms") or [data.get("algorithm")]
    return [{**data, "algorithm": str(a).lower()} for a in algos if a]
