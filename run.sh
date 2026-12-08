#!/bin/bash
# Starts the chatbot. Builds the book database first if it doesn't exist yet.
set -e
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  echo "Run setup first:  bash setup.sh"
  exit 1
fi
source .venv/bin/activate

if [ ! -f book/osc.pdf ]; then
  echo "Put your PDF in the book folder and name it osc.pdf"
  exit 1
fi

if [ ! -d chroma_db ]; then
  echo "==> First run: reading and indexing the book (a few minutes)"
  python ingest.py
fi

echo "==> Opening OS Tutor at http://localhost:8501"
streamlit run app.py
