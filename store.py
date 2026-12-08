import re

import chromadb
from rank_bm25 import BM25Okapi

import config

# bge models work better when the *question* gets this prefix (not the book text)
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


def tokenize(text):
    """Simple words for keyword search; keeps '6.3' and 'copy-on-write' as single tokens."""
    return re.findall(r"\d+(?:\.\d+)+|[a-z0-9]+(?:-[a-z0-9]+)*", text.lower())


class Store:
    def __init__(self, embedder=None):
        if embedder is None:
            from sentence_transformers import SentenceTransformer
            embedder = SentenceTransformer(config.EMBED_MODEL)
        self.model = embedder
        self.client = chromadb.PersistentClient(path=config.DB_DIR)
        self.col = self.client.get_or_create_collection(config.COLLECTION, metadata={"hnsw:space": "cosine"})
        self.build_keyword_index()

    def embed(self, texts):
        return self.model.encode(texts, normalize_embeddings=True).tolist()

    # ---------- saving ----------
    def add(self, chunks, batch=64):
        for i in range(0, len(chunks), batch):
            part = chunks[i:i + batch]
            self.col.upsert(
                ids=[c["id"] for c in part],
                documents=[c["text"] for c in part],
                embeddings=self.embed([c["text"] for c in part]),
                metadatas=[{k: c[k] for k in ("section", "title", "chapter", "page")} for c in part],
            )
            print(f"  embedded {min(i + batch, len(chunks))}/{len(chunks)}")
        self.build_keyword_index()

    def reset(self):
        self.client.delete_collection(config.COLLECTION)
        self.col = self.client.get_or_create_collection(config.COLLECTION, metadata={"hnsw:space": "cosine"})
        self.build_keyword_index()

    def build_keyword_index(self):
        data = self.col.get(include=["documents", "metadatas"])
        self.ids, self.docs, self.metas = data["ids"], data["documents"], data["metadatas"]
        self.bm25 = BM25Okapi([tokenize(d) for d in self.docs]) if self.docs else None

    # ---------- searching ----------
    def search(self, query, k=config.TOP_K):
        """Hybrid search: meaning (vectors) + exact words (BM25), merged with Reciprocal Rank Fusion."""
        if not self.docs:
            return []
        n = min(20, len(self.docs))
        vec = self.col.query(query_embeddings=self.embed([QUERY_PREFIX + query]), n_results=n)["ids"][0]

        scores = self.bm25.get_scores(tokenize(query))
        kw = [self.ids[i] for i in sorted(range(len(scores)), key=lambda i: -scores[i])[:n] if scores[i] > 0]

        fused = {}
        for ranking in (vec, kw):
            for rank, cid in enumerate(ranking):
                fused[cid] = fused.get(cid, 0) + 1 / (60 + rank + 1)

        # "section 6.3" in the question -> pull chunks from that section
        for num in re.findall(r"(?:section|sec\.?)\s*(\d{1,2}\.\d{1,2}(?:\.\d{1,2})?)", query, re.I):
            for cid, meta in zip(self.ids, self.metas):
                if meta["section"] == num or meta["section"].startswith(num + "."):
                    fused[cid] = fused.get(cid, 0) + 0.05

        best = sorted(fused, key=lambda c: -fused[c])[:k]
        by_id = {cid: (doc, meta) for cid, doc, meta in zip(self.ids, self.docs, self.metas)}
        return [{"text": by_id[c][0], **by_id[c][1]} for c in best]

    def count(self):
        return self.col.count()
