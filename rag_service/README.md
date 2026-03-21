# RAG service (local dry-run)

快速说明：本目录提供一个轻量可测的 RAG 演示：

- `vectorize.py`：扫描 `leetcode-cn/originData/*.json` 并生成 `metadata.jsonl`，默认 `--mode dry` 会生成假向量并创建 FAISS 索引，便于本地测试；若安装 `sentence-transformers`，可使用 `--mode local` 生成真实 embeddings。
- `api_rag.py`：FastAPI 服务，读取 `metadata.jsonl` 和 FAISS 索引，提供 `/rag` 接口（当前用简单 deterministic embedding + LLM stub，便于本地测试）。
- `call_rag_client.py`：示例后端调用客户端，模拟后端如何向 RAG 服务发起请求。

快速运行（在 workspace 根目录下）：

```bash
pip install -r rag_service/requirements.txt
python rag_service/vectorize.py --mode dry
uvicorn rag_service.api_rag:app --reload --host 0.0.0.0 --port 8000
# 在另一终端运行：
python rag_service/call_rag_client.py
```

要替换为真实 LLM/embeddings：
- 安装 `sentence-transformers` 并运行 `python rag_service/vectorize.py --mode local` 生成真实 embeddings（注意可能下载大模型）。
- 在 `api_rag.py` 中替换 `call_llm_stub` 为真实的 LLM 请求（OpenAI/本地模型/企业模型），并把 `deterministic_query_emb` 改为使用相同的 embedding 模型。

后端接入建议：你的后端只需做一次 HTTP POST 到 `/rag` 即可（示例见 `call_rag_client.py`），返回包含 `retrieved`（来源片段）和 `answer`（LLM 输出）的 JSON。
