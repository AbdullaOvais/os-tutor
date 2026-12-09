"""Tests for the agent loop, verifier and escalation, using a scripted fake LLM (no Ollama needed)."""
from agent import AgentTutor

QUESTION = "Use round robin with quantum 4 for P1 burst 24, P2 burst 3, P3 burst 3. Find the average waiting time."
RR_ARGS = {"algorithm": "rr", "quantum": 4,
           "processes": [{"name": "P1", "burst": 24}, {"name": "P2", "burst": 3}, {"name": "P3", "burst": 3}]}


class FakeStore:
    def search(self, query, k=4):
        return [{"text": "Round robin gives each process a time quantum...", "section": "5.3.4",
                 "title": "Round-Robin Scheduling", "chapter": 5, "page": 210}]


def fake_session(script):
    """A ChatSession stand-in that replays scripted (text, calls) replies and records what it was sent."""
    class Fake:
        def __init__(self, system, tools):
            self.sent, self.replies = [], list(script)

        def add_user(self, text):
            self.sent.append(text)

        add_assistant = add_user

        def step(self, use_tools=True):
            return self.replies.pop(0)

        def add_tool_results(self, results):
            self.sent.extend(text for _, text in results)
    return Fake


def call(name, args):
    return {"id": name, "name": name, "args": args}


def test_agent_calls_tools_then_answers_and_passes_checks():
    script = [("", [call("cpu_scheduling", RR_ARGS), call("search_book", {"query": "round robin"})]),
              ("Average waiting time = 5.67 ms, average turnaround = 15.67 ms [1].", [])]
    agent = AgentTutor(FakeStore(), session_factory=fake_session(script))
    answer, hits, solver = agent.ask(QUESTION, [])
    assert "5.67" in solver and len(hits) == 1
    assert agent.last_report["ok"] and agent.last_report["confidence"] == "high"
    assert [t["tool"] for t in agent.last_trace] == ["cpu_scheduling", "search_book"]


def test_wrong_number_is_corrected():
    script = [("", [call("cpu_scheduling", RR_ARGS), call("search_book", {"query": "round robin"})]),
              ("Average waiting time = 6 ms [1].", []),                       # wrong: the LLM changed the number
              ("Average waiting time = 5.67 ms, turnaround 15.67 ms [1].", [])]  # fixed after verifier feedback
    agent = AgentTutor(FakeStore(), session_factory=fake_session(script))
    agent.ask(QUESTION, [])
    assert agent.last_report["ok"] and agent.last_report["corrected"]


def test_unfixable_answer_is_escalated():
    script = [("", [call("search_book", {"query": "round robin"})]),
              ("Average waiting time is about 6 ms [1].", []),                  # never used the solver
              ("It is roughly 6 ms [1].", [])]
    agent = AgentTutor(FakeStore(), session_factory=fake_session(script))
    answer, _, _ = agent.ask(QUESTION, [])
    assert agent.last_report["escalated"]
    assert "Please double-check" in answer and "5.3.4" in answer


def test_bad_tool_call_error_is_shown_to_agent():
    bad = {"algorithm": "rr", "processes": RR_ARGS["processes"]}                # missing quantum
    script = [("", [call("cpu_scheduling", bad)]),
              ("", [call("cpu_scheduling", RR_ARGS), call("search_book", {"query": "rr"})]),
              ("Average waiting time = 5.67, turnaround 15.67 [1].", [])]
    agent = AgentTutor(FakeStore(), session_factory=fake_session(script))
    agent.ask(QUESTION, [])
    assert agent.last_trace[0]["result"].startswith("ERROR")
    assert agent.last_report["ok"]


def test_correction_can_call_the_solver():
    # the exact failure seen with Llama 3.1: it answered a numerical without the solver
    script = [("", [call("search_book", {"query": "round robin"})]),
              ("Average waiting time: 5, average turnaround: 7.67 [1].", []),       # made-up numbers
              ("", [call("cpu_scheduling", RR_ARGS)]),                              # verifier feedback -> uses solver
              ("Average waiting time = 5.67, average turnaround = 15.67 [1].", [])]
    agent = AgentTutor(FakeStore(), session_factory=fake_session(script))
    answer, _, solver = agent.ask(QUESTION, [])
    assert agent.last_report["ok"] and agent.last_report["corrected"]
    assert "Please double-check" not in answer and "5.67" in solver


def test_tool_call_written_as_text_is_parsed():
    from llm import parse_text_tool_calls
    text = ('To find it, I\'ll use the tool.\n{"name": "cpu_scheduling", "parameters": {"algorithm": "rr", '
            '"processes": [{"arrival": 0, "burst": 24, "name": "P1", "priority": 0}], "quantum": 4}}\n'
            'The tool returns: Average waiting time: 5')
    calls = parse_text_tool_calls(text, {"cpu_scheduling", "search_book"})
    assert len(calls) == 1 and calls[0]["name"] == "cpu_scheduling" and calls[0]["args"]["quantum"] == 4
    assert parse_text_tool_calls('{"name": "not_a_tool", "parameters": {}}', {"cpu_scheduling"}) == []


def test_worse_rewrite_keeps_first_draft():
    # the failure seen with Llama 3.1: after feedback it forgot the question and replied to the instructions
    script = [("", [call("search_book", {"query": "paging vs segmentation"})]),
              ("Paging uses fixed-size pages; segmentation uses variable-size segments.", []),  # good, no citation
              ("Please provide a new question about Operating Systems.", [])]                 # lost the question
    agent = AgentTutor(FakeStore(), session_factory=fake_session(script))
    answer, _, _ = agent.ask("What is the difference between paging and segmentation?", [])
    assert answer.startswith("Paging uses fixed-size pages")
    assert "kept the first draft" in agent.last_trace[-1]["result"]


def test_exercise_numbers_are_not_sections():
    from chunker import find_headings
    toc = {f"8.{i}": f"Title {i}" for i in range(1, 9)} | {f"{c}.1": "x" for c in range(1, 60)}
    text = "8.7 Example: Intel\nbody\n8.8 Summary\nbody\n8.11 Compare paging with segmentation with respect to the amount of\n"
    assert [n for _, n, _ in find_headings(text, toc)] == ["8.7", "8.8"]
    


def test_odd_process_formats_are_cleaned():
    from tools import clean_processes
    want = [10, 5, 8]
    for raw in ('[{"name": "P1", "burst": 10}, {"name": "P2", "burst": 5}, {"name": "P3", "burst": 8}]',
                ["P1 burst 10", "P2 burst 5", "P3 burst 8"],
                ["P1: 10", "P2: 5", "P3: 8"],
                [10, 5, 8],
                [{"name": "P1", "burst": "10"}, {"name": "P2", "burst": "5"}, {"name": "P3", "burst": "8"}]):
        assert [p["burst"] for p in clean_processes(raw)] == want


def test_invented_quantum_is_rejected_and_agent_asks():
    # "Solve Round Robin for P1 burst 10, P2 burst 5, P3 burst 8." gives no quantum
    q = "Solve Round Robin for P1 burst 10, P2 burst 5, P3 burst 8."
    args = {"algorithm": "rr", "quantum": 4, "processes": ["P1 burst 10", "P2 burst 5", "P3 burst 8"]}
    script = [("", [call("cpu_scheduling", args)]),
              ("What time quantum should I use for Round Robin?", [])]
    agent = AgentTutor(FakeStore(), session_factory=fake_session(script))
    answer, _, solver = agent.ask(q, [])
    assert "never gave a time quantum" in agent.last_trace[0]["result"]
    assert solver == "" and "quantum" in answer.lower()


def test_quantum_from_earlier_message_is_accepted():
    history = [{"role": "user", "content": "Use time quantum 2 please."},
               {"role": "assistant", "content": "Sure, send the processes."}]
    args = {"algorithm": "rr", "quantum": 2, "processes": [10, 5, 8]}
    from solvers import cpu_schedule
    r = cpu_schedule("rr", [{"burst": 10}, {"burst": 5}, {"burst": 8}], 2)
    script = [("", [call("cpu_scheduling", args)]),
              (f"Average waiting time = {r['avg_waiting']:.2f}, turnaround = {r['avg_turnaround']:.2f}.", [])]
    agent = AgentTutor(FakeStore(), session_factory=fake_session(script))
    _, _, solver = agent.ask("Solve Round Robin for P1 burst 10, P2 burst 5, P3 burst 8.", history)
    assert "RR Gantt" in solver and agent.last_report["ok"]


def test_quantum_must_be_stated_by_the_student():
    from tools import quantum_given
    assert quantum_given(4, "Using Round Robin with time quantum 4, find")
    assert quantum_given(4, "RR, q = 4") and quantum_given(2, "time slice of 2 ms")
    assert not quantum_given(2, "Solve Round Robin for P1 burst 10, P2 burst 5, P3 burst 8.")  # "P2" is not a quantum
    
    


def test_invented_arrival_times_are_rejected():
    # seen with Llama 3.1: it added arrival times 0, 1, 2 that the student never gave -> 11.00 instead of 12.00
    history = [{"role": "user", "content": "Solve Round Robin for P1 burst 10, P2 burst 5, P3 burst 8."},
               {"role": "assistant", "content": "What time quantum should I use?"}]
    bad = {"algorithm": "rr", "quantum": 2, "processes": [{"name": "P1", "burst": 10, "arrival": 0},
                                                         {"name": "P2", "burst": 5, "arrival": 1},
                                                         {"name": "P3", "burst": 8, "arrival": 2}]}
    good = {"algorithm": "rr", "quantum": 2, "processes": [{"name": "P1", "burst": 10}, {"name": "P2", "burst": 5},
                                                          {"name": "P3", "burst": 8}]}
    script = [("", [call("cpu_scheduling", bad)]), ("", [call("cpu_scheduling", good)]),
              ("Average WT = 12.00, average TAT = 19.67.", [])]
    agent = AgentTutor(FakeStore(), session_factory=fake_session(script))
    answer, _, solver = agent.ask("ok take time quantum as 2", history)
    assert "never gave these values: arrival=1" in agent.last_trace[0]["result"]
    assert "Average WT = 12.00" in solver and agent.last_report["ok"]


def test_stated_values_pass_the_check():
    from tools import invented_numbers
    ctx = "Disk queue 98, 183, 37, 122, 14, 124, 65, 67 with head at 53, cylinders 0-199"
    args = {"algorithm": "scan", "requests": [98, 183, 37, 122, 14, 124, 65, 67], "head": 53, "disk_size": 200}
    assert invented_numbers(args, ctx) == []
    assert invented_numbers({"frames": 4, "references": [7, 0, 1]}, "reference string 7, 0, 1 with 3 frames") == ["frames=4"]
    


def test_missing_arrival_times_are_not_asked_about():
    from tools import run_tool
    state = {"hits": [], "solver_outputs": [], "errors": [], "context": "P1 burst 10, P2 burst 5, P3 burst 8, quantum 2"}
    args = {"algorithm": "rr", "quantum": 2, "processes": [{"burst": 10, "arrival": 0}, {"burst": 5, "arrival": 1},
                                                          {"burst": 8, "arrival": 2}]}
    msg = run_tool("cpu_scheduling", args, None, state)
    assert "call the tool again WITHOUT them" in msg and "Do not ask the student" in msg