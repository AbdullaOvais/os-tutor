import os
from dotenv import load_dotenv

load_dotenv()

# --- the book ---
PDF_PATH = os.getenv("PDF_PATH", "book/osc.pdf")
FIRST_PAGE = int(os.getenv("FIRST_PAGE", "1"))    # PDF page where Chapter 1 starts
LAST_PAGE = int(os.getenv("LAST_PAGE", "0"))      # PDF page where the last chapter ends (0 = till the end)
PAGE_OFFSET = int(os.getenv("PAGE_OFFSET", "0"))  # PDF page number minus printed page number

# --- retrieval ---
EMBED_MODEL = os.getenv("EMBED_MODEL", "BAAI/bge-small-en-v1.5")
DB_DIR = "chroma_db"
COLLECTION = "os_book"
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200
TOP_K = 5

# --- LLM ---
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama")  # "ollama" (free, local) or "anthropic"
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
