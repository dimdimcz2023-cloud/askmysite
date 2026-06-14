"""
AskMySite API server.

Endpoints:
    POST /ingest       -> crawl a URL live and (re)build the index   {url, max_pages}
    POST /ask          -> stream a grounded answer                   {question}
    GET  /widget.js    -> the embeddable chat widget
    GET  /             -> a demo page (paste a URL, then ask)

Run:
    uvicorn app:app --reload --port 8000
"""
import os
import json
import numpy as np
import faiss
from fastapi import FastAPI
from fastapi.responses import StreamingResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from common import client, embed_client, CHAT_MODEL, EMBED_MODEL, INDEX_PATH, RECORDS_PATH, chunk, embed
from ingest import crawl, html_to_text

app = FastAPI(title="AskMySite")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mutable in-memory state so /ingest can rebuild the index at runtime.
STATE = {"index": None, "records": []}

# Load any pre-built index at startup.
if os.path.exists(INDEX_PATH) and os.path.exists(RECORDS_PATH):
    STATE["index"] = faiss.read_index(INDEX_PATH)
    STATE["records"] = json.load(open(RECORDS_PATH, encoding="utf-8"))

# Safety cap so a public demo can't be abused into crawling huge sites.
MAX_PAGES_CAP = 15

SYSTEM = (
    "You are a helpful assistant for this website. "
    "Answer ONLY using the provided context. "
    "If the answer is not in the context, say you don't have that information "
    "and suggest contacting the site directly. Be concise. "
    "Cite sources inline as [1], [2] matching the numbered context blocks."
)


class Ask(BaseModel):
    question: str


class Ingest(BaseModel):
    url: str
    max_pages: int = 10


def embed_one(text: str) -> np.ndarray:
    v = embed_client.embeddings.create(model=EMBED_MODEL, input=text).data[0].embedding
    arr = np.array([v], dtype="float32")
    faiss.normalize_L2(arr)
    return arr


def retrieve(question: str, k: int = 4):
    if STATE["index"] is None:
        return []
    _, idx = STATE["index"].search(embed_one(question), k)
    recs = STATE["records"]
    return [recs[i] for i in idx[0] if 0 <= i < len(recs)]


@app.post("/ingest")
def ingest(body: Ingest):
    url = body.url.strip()
    if not (url.startswith("http://") or url.startswith("https://")):
        return JSONResponse({"error": "Please enter a full URL starting with http(s)://"}, status_code=400)
    max_pages = max(1, min(body.max_pages, MAX_PAGES_CAP))

    pages = crawl(url, max_pages)
    if not pages:
        return JSONResponse({"error": "Couldn't read any pages from that URL."}, status_code=400)

    records = []
    for page_url, html in pages:
        for piece in chunk(html_to_text(html)):
            records.append({"text": piece, "url": page_url})
    if not records:
        return JSONResponse({"error": "No readable text found on that site."}, status_code=400)

    # embed + build a fresh in-memory index
    vectors = []
    BATCH = 64
    for i in range(0, len(records), BATCH):
        vectors.extend(embed([r["text"] for r in records[i:i + BATCH]]))
    vecs = np.array(vectors, dtype="float32")
    faiss.normalize_L2(vecs)
    index = faiss.IndexFlatIP(vecs.shape[1])
    index.add(vecs)

    STATE["index"] = index
    STATE["records"] = records

    return {"pages": len(pages), "chunks": len(records),
            "urls": list(dict.fromkeys(u for u, _ in pages))}


@app.post("/ask")
def ask(body: Ask):
    if STATE["index"] is None:
        return JSONResponse({"error": "No content yet. Ingest a URL first."}, status_code=400)

    ctx = retrieve(body.question)
    context = "\n\n".join(
        f"[{i+1}] (source: {c['url']})\n{c['text']}" for i, c in enumerate(ctx)
    )
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {body.question}"},
    ]

    def gen():
        stream = client.chat.completions.create(
            model=CHAT_MODEL, messages=messages, stream=True, temperature=0.2
        )
        for chunk_ in stream:
            tok = chunk_.choices[0].delta.content or ""
            if tok:
                yield tok
        sources = list(dict.fromkeys(c["url"] for c in ctx))
        if sources:
            yield "\n\nSources:\n" + "\n".join(f"- {u}" for u in sources)

    return StreamingResponse(gen(), media_type="text/plain; charset=utf-8")


@app.get("/widget.js")
def widget():
    return FileResponse("static/widget.js", media_type="application/javascript")


@app.get("/")
def home():
    return FileResponse("static/demo.html")
