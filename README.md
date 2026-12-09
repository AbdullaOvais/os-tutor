# OS Tutor: chatbot for Operating System Concepts (Galvin)

Ask any question from the book and get an answer with chapter, section and page.
Numerical problems (CPU scheduling, page replacement, disk scheduling, Banker's) are calculated exactly.

## Run it (Mac)

Open Terminal in this folder (right-click the folder → "New Terminal at Folder"), then:

```bash
bash setup.sh        # one time: installs everything
```

1. Copy your book PDF into the `book` folder and rename it to `osc.pdf`.
2. Open `.env` in a text editor and set `FIRST_PAGE` and `PAGE_OFFSET` (instructions are inside the file).
   To see the file, press Cmd+Shift+. in Finder.

```bash
bash run.sh          # builds the database on the first run, then opens the chat in your browser
```

## Agent mode (default in the browser chat)

Turn it on or off with the **Agent mode** switch in the sidebar.

| | Pipeline mode (`tutor.py`) | Agent mode (`agent.py`) |
|---|---|---|
| Who decides the steps | Fixed order in code | The LLM, in a loop (up to 6 steps) |
| Tools | Router picks one solver | LLM calls `search_book` and the 4 solver tools as often as needed |
| Tool errors | Silent fallback | Error is shown to the LLM, which fixes its call |
| Checking the answer | None | `verifier.py` checks solver numbers, citations and that numericals used a solver |
| When checks fail | - | One self-correction, then a warning pointing to the book sections |
| Audit | - | Every step logged with arguments, result and time ("Agent steps") |

Agent mode needs a model with tool calling: `llama3.1` or `qwen2.5` on Ollama, or Claude.

## Tests
```bash
python -m pytest -q    # 12 textbook examples for the solvers + 4 agent tests (no LLM needed)
```

## Useful commands
```bash
source .venv/bin/activate
python ingest.py --preview   # check which sections were detected (nothing is saved)
python ingest.py             # rebuild the database (after changing .env or the PDF)
python chat.py               # chat in the terminal instead of the browser
```

## Files
| File | What it does |
|---|---|
| `config.py` | All settings (reads `.env`) |
| `loader.py` | Reads the PDF pages |
| `chunker.py` | Finds section headings (e.g. "6.3 Peterson's Solution") and splits the book into chunks |
| `store.py` | Embeddings + ChromaDB + keyword search (hybrid search) |
| `ingest.py` | Builds the database |
| `llm.py` | Talks to Ollama or Claude |
| `solvers.py` | Exact answers for numericals |
| `router.py` | Detects numerical questions |
| `tutor.py` | Pipeline mode: rewrites follow-ups → solver (if numerical) → book search → answer |
| `agent.py` | Agent mode: LLM tool-calling loop → verifier → self-correction → escalation |
| `tools.py` | Tool descriptions (JSON schemas) the agent sees, and the code that runs them |
| `verifier.py` | Checks answers: solver numbers kept exact, citations valid, numericals solved by code |
| `test_solvers.py` / `test_agent.py` | Tests |
| `chat.py` / `app.py` | Terminal chat / browser chat |

## Problems?
| Problem | Fix |
|---|---|
| `Connection refused` (port 11434) | Open the Ollama app, or run `ollama serve` |
| Wrong page numbers | Fix `PAGE_OFFSET` in `.env`, then `rm -r chroma_db` and `bash run.sh` |
| Very few sections in `--preview` | The PDF's headings weren't read well; the bot still works with page numbers only |
| Weak answers | `ollama pull qwen2.5:14b` and set `OLLAMA_MODEL=qwen2.5:14b`, or use Claude |

The book is copyrighted and not included. Use your own copy.
