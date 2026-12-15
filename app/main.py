#!/usr/bin/env python3
"""AI知识库客服 - 一键部署包
FastAPI + 本地TF-IDF向量检索 + OpenAI兼容LLM接口（支持国内模型/离线mock）
"""
import os, re, json, math, hashlib, urllib.request
from collections import Counter
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

DATA_DIR = Path(os.getenv("DATA_DIR", "/data" if Path("/data").exists() else "./data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
STORE = DATA_DIR / "kb.json"
LLM_BASE = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
LLM_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "change-me-please")

app = FastAPI(title="AI知识库客服", version="1.0.0")

def load():
    if STORE.exists():
        return json.loads(STORE.read_text(encoding="utf-8"))
    return {"chunks": []}

def save(db):
    STORE.write_text(json.dumps(db, ensure_ascii=False), encoding="utf-8")

def chunk_text(text, size=500, overlap=80):
    text = re.sub(r"\n{3,}", "\n\n", text.strip())
    if len(text) <= size:
        return [text] if text else []
    out, i = [], 0
    while i < len(text):
        out.append(text[i:i+size])
        i += size - overlap
    return out

def tokenize(s):
    s = s.lower()
    toks = re.findall(r"[a-z0-9]+", s)
    zh = re.findall(r"[\u4e00-\u9fff]", s)
    toks += zh + ["".join(zh[i:i+2]) for i in range(len(zh)-1)]
    return toks

def search(query, top_k=4):
    db = load()
    chunks = db["chunks"]
    if not chunks:
        return []
    docs_tokens = [tokenize(c["text"]) for c in chunks]
    n = len(docs_tokens)
    df = Counter()
    for t in docs_tokens:
        for w in set(t):
            df[w] += 1
    idf = {w: math.log((n+1)/(c+1))+1 for w, c in df.items()}
    vecs = []
    for t in docs_tokens:
        tf = Counter(t)
        v = {w: (c/len(t))*idf.get(w, 1) for w, c in tf.items()} if t else {}
        norm = math.sqrt(sum(x*x for x in v.values())) or 1
        vecs.append({w: x/norm for w, x in v.items()})
    qt = tokenize(query)
    tf = Counter(qt)
    qv = {w: (c/len(qt))*idf.get(w, math.log(n+1)+1) for w, c in tf.items()} if qt else {}
    norm = math.sqrt(sum(x*x for x in qv.values())) or 1
    qv = {w: x/norm for w, x in qv.items()}
    scored = []
    for c, v in zip(chunks, vecs):
        score = sum(qv.get(w, 0)*x for w, x in v.items())
        scored.append((score, c))
    scored.sort(key=lambda x: -x[0])
    return [{"score": round(s, 4), "source": c["source"], "text": c["text"]}
            for s, c in scored[:top_k] if s > 0.01]

def llm_answer(question, contexts):
    ctx = "\n\n---\n\n".join(f"【{c['source']}】{c['text']}" for c in contexts) or "（知识库暂无相关内容）"
    if not LLM_KEY:
        if contexts:
            return "根据知识库资料：" + contexts[0]["text"][:300]
        return "抱歉，知识库里暂时没有相关信息，请联系人工客服。"
    payload = json.dumps({
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": "你是企业客服。只根据提供的知识库资料回答，资料没有就说不知道并建议联系人工。回答简洁友好。"},
            {"role": "user", "content": f"知识库资料：\n{ctx}\n\n客户问题：{question}"},
        ],
        "temperature": 0.3,
    }).encode()
    req = urllib.request.Request(f"{LLM_BASE}/chat/completions", data=payload,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {LLM_KEY}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read())
        return data["choices"][0]["message"]["content"]
    except Exception as e:
        return f"模型接口调用失败（{e}），请检查 LLM_BASE_URL / LLM_API_KEY / LLM_MODEL 配置。"

class ChatIn(BaseModel):
    question: str
    top_k: int = 4

class DocIn(BaseModel):
    title: str
    content: str
    token: str = ""

@app.get("/health")
def health():
    db = load()
    return {"ok": True, "chunks": len(db["chunks"]),
            "llm_configured": bool(LLM_KEY), "model": LLM_MODEL}

@app.post("/api/chat")
def chat(inp: ChatIn):
    if not inp.question.strip():
        raise HTTPException(400, "question 不能为空")
    hits = search(inp.question, inp.top_k)
    return {"answer": llm_answer(inp.question, hits),
            "sources": [{"source": h["source"], "score": h["score"]} for h in hits]}

@app.post("/api/docs/text")
def add_text(inp: DocIn):
    if inp.token != ADMIN_TOKEN:
        raise HTTPException(401, "token 错误")
    db = load()
    parts = chunk_text(inp.content)
    for p in parts:
        db["chunks"].append({"source": inp.title, "text": p,
                              "id": hashlib.md5(p.encode()).hexdigest()[:12]})
    save(db)
    return {"added_chunks": len(parts), "total_chunks": len(db["chunks"])}

@app.post("/api/docs/upload")
async def upload(file: UploadFile = File(...), token: str = ""):
    if token != ADMIN_TOKEN:
        raise HTTPException(401, "token 错误")
    raw = await file.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("gbk", errors="ignore")
    db = load()
    parts = chunk_text(text)
    for p in parts:
        db["chunks"].append({"source": file.filename, "text": p,
                              "id": hashlib.md5(p.encode()).hexdigest()[:12]})
    save(db)
    return {"file": file.filename, "added_chunks": len(parts),
            "total_chunks": len(db["chunks"])}

@app.get("/api/docs")
def list_docs():
    db = load()
    return {"total_chunks": len(db["chunks"]),
            "sources": sorted(set(c["source"] for c in db["chunks"]))}

HTML_PAGE = open(Path(__file__).parent / "index.html", encoding="utf-8").read() \
    if (Path(__file__).parent / "index.html").exists() else "<h1>AI知识库客服</h1>"

@app.get("/", response_class=HTMLResponse)
def index():
    return HTML_PAGE

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
