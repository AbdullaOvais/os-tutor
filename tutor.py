import config
from llm import ask_llm
from router import route
from solvers import solve

SYSTEM_PROMPT = """You are OS Tutor, a friendly teacher for operating systems, using the textbook
Operating System Concepts (Silberschatz, Galvin, Gagne).
- Answer from the numbered book passages and cite them like [1], [2] with the section (e.g. "see 6.3").
- If the passages don't cover the question, say so and give a short general answer marked "not from the book".
- Explain in your own words, simply, with examples. Don't copy long passages from the book.
- Use a table for "difference between" questions.
- If a SOLVER RESULT is given, its numbers are exact: never change them. Show the Gantt chart/table and explain each step.
- Politely refuse questions that are not about operating systems.
- Always answer in clear, simple English."""

REWRITE_PROMPT = """Rewrite the student's last message as one standalone question, using the chat for context.
Keep all numbers exactly. Output only the question.

Chat:
{chat}

Last message: {question}"""


def label(hit):
    if hit["section"]:
        return f"Ch {hit['chapter']}, {hit['section']} {hit['title']}, p.{hit['page']}"
    return f"p.{hit['page']}"


class Tutor:
    def __init__(self, store):
        self.store = store

    def ask(self, question, history):
        # 1. make follow-ups like "and its disadvantages?" standalone
        if history:
            chat = "\n".join(f"{m['role']}: {m['content'][:500]}" for m in history[-6:])
            question_for_search = ask_llm("Rewrite questions. Output only the question.",
                                          REWRITE_PROMPT.format(chat=chat, question=question)).strip()
        else:
            question_for_search = question

        # 2. numerical? run the exact solvers
        calls = route(question_for_search)
        solver_output = "\n\n".join(solve(c) for c in calls)

        # 3. find book passages
        search_for = " ".join(c.get("algorithm", c["tool"]) + " algorithm" for c in calls) or question_for_search
        hits = self.store.search(search_for, config.TOP_K)

        # 4. ask the LLM to teach
        context = "\n\n".join(f"[{i}] ({label(h)})\n{h['text']}" for i, h in enumerate(hits, 1))
        prompt = f"Book passages:\n{context or '(none)'}\n\n"
        if solver_output:
            prompt += f"SOLVER RESULT (exact):\n{solver_output}\n\n"
        prompt += f"Student question: {question}\n(Meaning: {question_for_search})"
        answer = ask_llm(SYSTEM_PROMPT, prompt)
        return answer, hits, solver_output
