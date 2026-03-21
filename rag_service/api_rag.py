import json
import os
from fastapi import FastAPI
from pydantic import BaseModel
import numpy as np
import faiss

APP_DIR = os.path.dirname(__file__)
INDEX_PATH = os.path.join(APP_DIR, "leetcode_faiss.index")
META_PATH = os.path.join(APP_DIR, "metadata.jsonl")
EMB_PATH = os.path.join(APP_DIR, "embeddings.npy")

app = FastAPI()

class QueryIn(BaseModel):
    query: str
    top_k: int = 5

# Load metadata
if os.path.exists(META_PATH):
    meta = [json.loads(line) for line in open(META_PATH, encoding="utf-8").read().splitlines()]
else:
    meta = []

# Load FAISS index if exists
if os.path.exists(INDEX_PATH):
    index = faiss.read_index(INDEX_PATH)
else:
    index = None

def deterministic_query_emb(query, dim=768):
    # deterministic pseudo-embedding for dry-run (hash -> seeded RNG)
    import hashlib
    h = hashlib.sha256(query.encode('utf-8')).digest()
    seed = int.from_bytes(h[:4], 'little')
    rng = np.random.RandomState(seed)
    v = rng.randn(dim).astype('float32')
    v = v / (np.linalg.norm(v) + 1e-9)
    return v

def search(query, k=5):
    if index is None or len(meta) == 0:
        return []
    # if embeddings file exists, we can compute similarity without external model
    dim = index.d
    q_emb = deterministic_query_emb(query, dim=dim).reshape(1, -1)
    faiss.normalize_L2(q_emb)
    D, I = index.search(q_emb, k)
    results = []
    for score, idx in zip(D[0], I[0]):
        if idx < 0: continue
        m = meta[idx]
        results.append({"score": float(score), "id": m.get("id"), "title": m.get("title"), "text": m.get("text"), "source": m.get("source")})
    return results

def call_llm_stub(prompt):
    # Simple stub: return the prompt summary outline. Replace with actual LLM call.
    return {"answer": "[LLM stub] Use retrieved context to answer. Prompt length=" + str(len(prompt))}

@app.post('/rag')
def rag(q: QueryIn):
    results = search(q.query, q.top_k)
    context = "\n\n---\n\n".join([f"Source: {r['source']}\n\n{r['text']}" for r in results])
    prompt = f"Use the following context to answer the question. If the answer is not contained, say you don't know.\n\nContext:\n{context}\n\nQuestion: {q.query}"
    resp = call_llm_stub(prompt)
    return {"answer": resp, "retrieved": results}
