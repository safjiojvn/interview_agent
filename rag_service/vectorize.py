import glob
import json
import os
import argparse
try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except Exception:
    BeautifulSoup = None
    BS4_AVAILABLE = False
import numpy as np

# faiss is optional for dry-run; try import and fallback
try:
    import faiss
    FAISS_AVAILABLE = True
except Exception:
    faiss = None
    FAISS_AVAILABLE = False

DATA_GLOB = "leetcode-cn/originData/*.json"

def html_to_text(html):
    if not html:
        return ""
    if BS4_AVAILABLE and BeautifulSoup is not None:
        return BeautifulSoup(html, "html.parser").get_text(separator="\n")
    # Fallback: remove tags naively
    import re

    text = re.sub(r"<script.*?>.*?<\/script>", "", html, flags=re.S | re.I)
    text = re.sub(r"<style.*?>.*?<\/style>", "", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", "", text)
    # Unescape common HTML entities
    text = text.replace("&nbsp;", " ").replace("&lt;", "<").replace("&gt;", ">")
    return text

def chunk_text(text, max_chars=2000, overlap=200):
    chunks = []
    start = 0
    L = len(text)
    while start < L:
        end = min(start + max_chars, L)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == L:
            break
        start = max(0, end - overlap)
    return chunks

def build_docs(data_glob=DATA_GLOB):
    docs = []
    for path in glob.glob(data_glob):
        try:
            with open(path, "r", encoding="utf-8") as f:
                obj = json.load(f)
        except Exception:
            continue
        q = obj.get("data", {}).get("question", {})
        title = q.get("translatedTitle") or q.get("title") or ""
        content = q.get("translatedContent") or q.get("content") or ""
        text = title + "\n\n" + html_to_text(content)
        chunks = chunk_text(text)
        for i, chunk in enumerate(chunks):
            docs.append({
                "id": f"{os.path.basename(path)}::{i}",
                "title": title,
                "text": chunk,
                "source": path,
                "qid": q.get("questionId")
            })
    return docs

def save_metadata(docs, out_path="D:/interview_agent_fs/rag_service/metadata.jsonl"):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as out:
        for d in docs:
            out.write(json.dumps(d, ensure_ascii=False) + "\n")

def build_fake_embeddings(n, dim=768, seed=42):
    rng = np.random.RandomState(seed)
    embs = rng.randn(n, dim).astype("float32")
    # normalize
    norms = np.linalg.norm(embs, axis=1, keepdims=True)
    embs = embs / (norms + 1e-9)
    return embs

def build_faiss_index(embs, out_index_path="D:/interview_agent_fs/rag_service/leetcode_faiss.index"):
    if not FAISS_AVAILABLE:
        print("faiss not available: skipping index creation. Save embeddings only.")
        return
    d = embs.shape[1]
    index = faiss.IndexFlatIP(d)
    faiss.normalize_L2(embs)
    index.add(embs)
    faiss.write_index(index, out_index_path)

def main(mode="dry"):
    docs = build_docs()
    if not docs:
        print("No documents found under leetcode-cn/originData. Exiting.")
        return
    save_metadata(docs)
    if mode == "dry":
        print(f"Dry run: creating fake embeddings for {len(docs)} docs")
        embs = build_fake_embeddings(len(docs))
        np.save("D:/interview_agent_fs/rag_service/embeddings.npy", embs)
        build_faiss_index(embs)
        print("Wrote metadata.jsonl, embeddings.npy and leetcode_faiss.index (fake).")
    else:
        # Attempt to use sentence-transformers if available
        try:
            from sentence_transformers import SentenceTransformer
            model = SentenceTransformer("all-mpnet-base-v2")
            texts = [d["text"] for d in docs]
            embs = model.encode(texts, show_progress_bar=True, convert_to_numpy=True)
            np.save("D:/interview_agent_fs/rag_service/embeddings.npy", embs.astype("float32"))
            build_faiss_index(embs.astype("float32"))
            print("Built real embeddings and index.")
        except Exception as e:
            print("Failed to build real embeddings:", e)
            print("Fallback: create fake embeddings instead.")
            embs = build_fake_embeddings(len(docs))
            np.save("D:/interview_agent_fs/rag_service/embeddings.npy", embs)
            build_faiss_index(embs)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["dry", "local"], default="dry")
    args = p.parse_args()
    main(mode=args.mode)
