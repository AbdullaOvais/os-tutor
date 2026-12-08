
# How to Run and Demo OS Tutor

## 1. Demo on your own Mac (already set up)
1. **Open the Ollama app.** You should see the 🦙 icon in the menu bar.
2. In Terminal:
```bash
cd ~/Downloads/os-tutor
bash run.sh
```
The chat opens in your browser at **http://localhost:8501**. To stop it, press **Ctrl+C** in the terminal.

> **Tip:** About 2 minutes before the demo, ask one question (e.g. "what is a process") so the model loads into memory and later answers come quickly.

## 2. Fresh setup on another Mac (from GitHub)
```bash
# 1. Download the project
git clone https://github.com/AbdullaOvais/os-tutor.git
cd os-tutor

# 2. Create the settings file
cp .env.example .env

# 3. Install the libraries
bash setup.sh

# 4. AI model (first install Ollama from https://ollama.com)
ollama pull llama3.1

# 5. Put your own copy of the book PDF in the book/ folder, named osc.pdf

# 6. Run it (the first run builds the database, 3-8 minutes)
bash run.sh
```
For the same PDF edition, keep these values in `.env`:
```
FIRST_PAGE=17
LAST_PAGE=914
PAGE_OFFSET=14
```
For a different PDF, set `FIRST_PAGE` to the PDF page where Chapter 1 starts, and `PAGE_OFFSET` to that PDF page number minus the printed page number. Check with `python ingest.py --preview`.

## 3. Questions to show in the demo
| Type | Question | Expected result |
|---|---|---|
| Theory | What is the difference between a process and a thread? | Explanation with book sources |
| Follow-up | Explain deadlock → then: how can we prevent it? | Understands "it" = deadlock |
| CPU scheduling | P1=24, P2=3, P3=3 burst time, all arrive at 0. Find average waiting time for FCFS and round robin with quantum 4 | FCFS = 17, RR = 5.67 |
| Page replacement | Reference string 7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1 with 3 frames. Find page faults for FIFO, LRU and Optimal | 15, 12, 9 |
| Disk scheduling | Disk queue 98 183 37 122 14 124 65 67, head at 53, cylinders 0-199. Total head movement for FCFS and SSTF | 640, 236 |

Below each answer, open **"Sources from the book"** and **"Exact solver output"**. This shows that answers come from the book and that numericals are calculated exactly by code.

## 4. Troubleshooting
| Problem | Fix |
|---|---|
| `Connection refused` (port 11434) | Open the Ollama app, or run `ollama serve` |
| `ModuleNotFoundError` | Run `bash setup.sh` again |
| Streamlit asks for an email | Just press Enter |
| Wrong page numbers in answers | Fix `PAGE_OFFSET` in `.env`, then `rm -r chroma_db` and `bash run.sh` |
