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
| `tutor.py` | Rewrites follow-ups → solver (if numerical) → book search → answer |
| `chat.py` / `app.py` | Terminal chat / browser chat |

## Problems?
| Problem | Fix |
|---|---|
| `Connection refused` (port 11434) | Open the Ollama app, or run `ollama serve` |
| Wrong page numbers | Fix `PAGE_OFFSET` in `.env`, then `rm -r chroma_db` and `bash run.sh` |
| Very few sections in `--preview` | The PDF's headings weren't read well; the bot still works with page numbers only |
| Weak answers | `ollama pull qwen2.5:14b` and set `OLLAMA_MODEL=qwen2.5:14b`, or use Claude |

The book is copyrighted and not included. Use your own copy.
