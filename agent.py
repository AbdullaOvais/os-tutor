"""Agent mode: the LLM decides which tools to call, in a loop, then a verifier checks the answer.

Flow:  plan + act (tool calls, up to MAX_STEPS)  ->  draft answer  ->  verify
       -> if checks fail: one self-correction with the problems listed
       -> if still failing: escalate (warn the student and point to the book sections)
"""
import json
import time

from llm import ChatSession
from tools import TOOLS, label, run_tool
from verifier import verify

MAX_STEPS = 6

SYSTEM_PROMPT = """You are OS Tutor, a friendly teacher for Operating System Concepts (Silberschatz, Galvin, Gagne).
You have tools. Decide which to call and in what order, then answer.

Rules:
- Numerical problems (CPU scheduling, page replacement, disk scheduling, Banker's): ALWAYS use the matching
  tool, once per algorithm asked. Never calculate yourself. Copy the tool's numbers exactly.
- Use search_book to ground explanations. Cite passages as [n] using the numbers the tool returns.
- If a tool returns ERROR, fix the arguments and call it again.
- If the question is missing data you need (e.g. the time quantum), ask the student instead of guessing.
- When you have what you need, stop calling tools and write the answer: simple English, a table for
  comparisons, the Gantt chart or steps for numericals.
- If the book does not cover it, say so and mark your short general answer "not from the book".
- Politely refuse questions that are not about operating systems."""


class AgentTutor:
    def __init__(self, store, max_steps=MAX_STEPS, session_factory=ChatSession):
        self.store, self.max_steps, self.session_factory = store, max_steps, session_factory
        self.last_trace, self.last_report = [], None

    def ask(self, question, history):
        # state = {"hits": [], "solver_outputs": [], "errors": []}
        # context = what the student actually said, so tools can reject values the model invented
        said = " ".join(m["content"] for m in history[-6:] if m["role"] == "user")
        state = {"hits": [], "solver_outputs": [], "errors": [], "context": f"{said} {question}"}
        trace = []
        chat = self.session_factory(SYSTEM_PROMPT, TOOLS)
        for m in history[-6:]:                        # short-term memory: the last 3 exchanges
            (chat.add_user if m["role"] == "user" else chat.add_assistant)(m["content"])
        chat.add_user(question)

        # 1. the agent loop: the LLM chooses tools until it is ready to answer
        answer = self._loop(chat, state, trace, self.max_steps)

        # 2. verify, 3. one self-correction, 4. escalate if still failing
        report = verify(question, answer, state)
        if not report["ok"]:
            trace.append({"step": len(trace) + 1, "tool": "verifier", "args": {}, "result": "; ".join(report["problems"]), "ms": 0})
            # restate the question and the draft: small models otherwise lose track of what they were answering
            chat.add_user(f"The student's question was: {question}\n\nYour draft answer:\n{answer}\n\n"
                          "It failed these checks:\n- " + "\n- ".join(report["problems"]) +
                          "\n\nFix every problem. Call the tools you need (a numerical MUST use its solver tool, "
                          "and cite book passages as [n]). Then write the full corrected answer to the student's "
                          "question. Do not reply to these instructions.")
            corrected = self._loop(chat, state, trace, 3)   # tools allowed: it may still need the solver
            new_report = verify(question, corrected, state)
            if len(new_report["problems"]) < len(report["problems"]):   # keep the rewrite only if it is better
                answer, report = corrected, new_report
                report["corrected"] = True
            else:
                trace.append({"step": len(trace) + 1, "tool": "verifier", "args": {},
                              "result": "rewrite was not better; kept the first draft", "ms": 0})
        if not report["ok"]:
            sections = sorted({label(h) for h in state["hits"]})[:3]
            answer += ("\n\n---\n**Please double-check this answer.** I could not fully verify it: "
                       + " ".join(report["problems"])
                       + (f" See {', '.join(sections)}." if sections else ""))
            report["escalated"] = True

        self.last_trace, self.last_report = trace, report
        return answer, state["hits"], "\n\n".join(state["solver_outputs"])

    def _loop(self, chat, state, trace, max_steps):
        """Let the LLM call tools until it answers without one (or the step budget runs out)."""
        for _ in range(max_steps):
            text, calls = chat.step(use_tools=True)
            if not calls:
                return text
            results = []
            for c in calls:
                t0 = time.time()
                out = run_tool(c["name"], c["args"], self.store, state)
                if out.startswith("ERROR"):
                    state["errors"].append(out)
                trace.append({"step": len(trace) + 1, "tool": c["name"], "args": c["args"],
                              "result": out[:300], "ms": int((time.time() - t0) * 1000)})
                results.append((c, out))
            chat.add_tool_results(results)
        chat.add_user("Stop calling tools now and write your best answer from the results so far.")
        trace.append({"step": len(trace) + 1, "tool": "-", "args": {}, "result": "step limit reached", "ms": 0})
        text, _ = chat.step(use_tools=False)
        return text


def format_trace(trace):
    return "\n".join(f"{t['step']}. {t['tool']}({json.dumps(t['args'])[:120]}) -> {t['result'][:120]!r} [{t['ms']} ms]"
                     for t in trace)