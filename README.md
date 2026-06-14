# AskMySite

An embeddable AI assistant that answers questions using **only a website's own content** —
with source citations, hallucination guardrails, streaming responses, and a one-line install.

Built with Retrieval-Augmented Generation (RAG): FAISS vector search + OpenAI embeddings +
a grounded chat prompt, served over a streaming FastAPI endpoint and a vanilla-JS widget.

```
 ┌─────────────┐  crawl   ┌──────────┐  embed   ┌──────────────┐
 │  Website    │ ───────► │  Chunks  │ ───────► │ FAISS index  │
 └─────────────┘          └──────────┘          └──────┬───────┘
                                                        │ top-k retrieve
 Visitor question ─embed─────────────────────────────► │
                                                        ▼
                                    ┌───────────────────────────────┐
                                    │ grounded prompt + context      │
                                    │ "answer only from context"     │
                                    └───────────────┬───────────────┘
                                                    ▼
                                    LLM (streamed) ──► chat widget on the page
```

## Why it's good

- **No hallucinations** — the model is constrained to answer only from retrieved context, and says "I don't have that" otherwise.
- **Source citations** — every answer lists the pages it came from.
- **Streaming** — answers appear token-by-token (typewriter effect) via Server-Sent-style streaming.
- **One-line install** — clients paste a single `<script>` tag; the API base auto-detects.

## Tech stack

Python · FastAPI · OpenAI (`text-embedding-3-small`, `gpt-4o-mini`) · FAISS · BeautifulSoup · vanilla JS

## Quick start

```bash
# 1. install
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. set your key
cp .env.example .env        # then edit .env and paste your OPENAI_API_KEY
#   (or: export OPENAI_API_KEY=sk-...)

# 3. ingest a site
python ingest.py --crawl https://example.com            # auto-crawl the whole site (same domain)
#   python ingest.py --crawl https://example.com --max 30
#   python ingest.py https://example.com/about https://example.com/faq   # specific pages
#   python ingest.py --sitemap https://example.com/sitemap.xml           # from a sitemap

# 4. run
uvicorn app:app --reload --port 8000
# open http://localhost:8000 — paste a URL to crawl live, then click the 💬 bubble
```

The demo page also lets you **paste any URL and crawl it live** from the browser (no CLI needed),
then ask questions about it immediately.

> `.env` loading is optional — if you don't have `python-dotenv` installed, just export
> `OPENAI_API_KEY` in your shell instead.

## Files

| File | Purpose |
|------|---------|
| `ingest.py` | Crawl pages (single / sitemap / same-domain crawl) → chunk → embed → build FAISS index |
| `common.py` | Shared config, OpenAI client, fetch/chunk/embed helpers |
| `app.py` | FastAPI server: `/ingest` (live crawl), `/ask` (streaming), `/widget.js`, `/` demo page |
| `static/widget.js` | Embeddable chat widget (vanilla JS) |
| `static/demo.html` | Demo page: paste a URL, crawl live, then chat |

## Deploy (Render / Railway)

1. Push this folder to a GitHub repo.
2. Create a new Web Service from the repo.
3. Build command: `pip install -r requirements.txt` · Start command: from `Procfile`.
4. Set env var `OPENAI_API_KEY`.
5. Commit your `index.faiss` + `records.json` (or run `ingest.py` as a one-off job).

## Security notes

- The OpenAI key lives **only on the server** — never in `widget.js`.
- `allow_origins=["*"]` is for the demo; restrict it to your client's domain in production.
- Consider adding rate limiting before going live.

## License

MIT
