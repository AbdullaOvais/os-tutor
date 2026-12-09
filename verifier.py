"""Checks the agent's answer before the student sees it. Pure code, no LLM: fast, cheap and predictable."""
import re

from router import HINTS

# The numbers in solver output that the answer must report correctly
KEY_LINES = [
    r"Average WT = ([\d.]+), Average TAT = ([\d.]+)",
    r"Page faults = (\d+)",
    r"Total head movement = (\d+)",
]


def numbers_in(text):
    return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", text)]


def verify(question, answer, state):
    """Return {"ok", "problems", "confidence"} for this answer."""
    problems = []
    solver_text = "\n".join(state["solver_outputs"])
    found = numbers_in(answer)

    # 1. a numerical question must be solved by code, never by the LLM
    looks_numerical = len(re.findall(r"\d+", question)) >= 3 and HINTS.search(question)
    # asking the student for missing data (e.g. the quantum) is the right move, not a failure
    asks_student = looks_numerical and "?" in answer and len(answer) < 400 and not state["solver_outputs"]
    if asks_student:
        return {"ok": True, "problems": [], "confidence": "high", "asked_student": True}
    if looks_numerical and not state["solver_outputs"]:
        problems.append("This looks like a numerical problem, but no solver was used.")

    # 2. every key solver number must appear in the answer (rounding to 2 decimals allowed)
    for pattern in KEY_LINES:
        for match in re.finditer(pattern, solver_text):
            for value in match.groups():
                v = float(value)
                if not any(abs(v - x) < 0.01 or round(v, 1) == x for x in found):
                    problems.append(f"The solver result {value} is missing or changed in the answer.")
    for seq in re.findall(r"Safe sequence: <([^>]*)>", solver_text):
        if seq.replace(" ", "") not in answer.replace(" ", ""):
            problems.append(f"The safe sequence <{seq}> is missing or changed.")
    if "UNSAFE state" in solver_text and "unsafe" not in answer.lower():
        problems.append("The solver found the state UNSAFE, but the answer does not say so.")

    # 3. citations must point to passages that were actually retrieved
    cited = {int(n) for n in re.findall(r"\[(\d+)\]", answer)}
    bad = sorted(n for n in cited if n < 1 or n > len(state["hits"]))
    if bad:
        problems.append(f"Citations {bad} do not match any retrieved passage.")
    if state["hits"] and not cited and "not from the book" not in answer.lower():
        problems.append("The answer does not cite the book passages it used.")

    # 4. a tool error that was never fixed
    if state["errors"] and not state["solver_outputs"] and looks_numerical:
        problems.append("A solver call failed and was not corrected.")

    confidence = "high" if not problems else ("medium" if len(problems) == 1 else "low")
    return {"ok": not problems, "problems": problems, "confidence": confidence}