import requests
import json

def call_rag(query, top_k=3, url="http://localhost:8000/rag"):
    payload = {"query": query, "top_k": top_k}
    r = requests.post(url, json=payload)
    try:
        return r.json()
    except Exception:
        return {"status_code": r.status_code, "text": r.text}

if __name__ == '__main__':
    q = "出一道解决三数之和的题目。"  #示例查询
    out = call_rag(q)
    print(json.dumps(out, ensure_ascii=False, indent=2))
