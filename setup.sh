#!/bin/bash
# One-time setup: creates the Python environment and installs everything.
set -e
cd "$(dirname "$0")"

echo "==> Creating virtual environment (.venv)"
python3 -m venv .venv
source .venv/bin/activate

echo "==> Installing Python packages (takes a few minutes)"
pip install --upgrade pip
pip install -r requirements.txt

if command -v ollama >/dev/null 2>&1; then
  echo "==> Downloading the llama3.1 model for Ollama"
  ollama pull llama3.1
else
  echo ""
  echo "!! Ollama is not installed. Install it from https://ollama.com,"
  echo "   then run:  ollama pull llama3.1"
  echo "   (Or use Claude instead: edit .env)"
fi

echo ""
echo "Setup done. Next:"
echo "  1. Put your PDF at book/osc.pdf"
echo "  2. Set FIRST_PAGE and PAGE_OFFSET in .env"
echo "  3. Run:  bash run.sh"
