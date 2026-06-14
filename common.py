"""Shared helpers: config, OpenAI client, text fetch/chunk, embeddings."""
import os
import re
import requests
from bs4 import BeautifulSoup
from openai import OpenAI

# Load .env if python-dotenv is available; otherwise rely on real env vars.
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-small")
CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-4o-mini")

# --- Provider config (works with any OpenAI-compatible API) ---
# Chat client: defaults to OpenAI; set OPENAI_BASE_URL to use DeepSeek/SiliconFlow/etc.
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("OPENAI_BASE_URL") or None,
)

# Embedding client: defaults to the same provider as chat, but can be a different one
# (useful if your chat provider, e.g. DeepSeek, has no embeddings endpoint).
embed_client = OpenAI(
    api_key=os.getenv("EMBED_API_KEY") or os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("EMBED_BASE_URL") or os.getenv("OPENAI_BASE_URL") or None,
)

INDEX_PATH = "index.faiss"
RECORDS_PATH = "records.json"


def fetch_text(url: str) -> str:
    """Download a page and return cleaned visible text."""
    html = requests.get(url, timeout=20, headers={"User-Agent": "AskMySiteBot/1.0"}).text
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
        tag.decompose()
    return re.sub(r"\s+", " ", soup.get_text(" ")).strip()


def chunk(text: str, size: int = 800, overlap: int = 150):
    """Split text into overlapping word windows so context isn't cut mid-sentence."""
    words = text.split()
    chunks, i = [], 0
    while i < len(words):
        piece = " ".join(words[i:i + size]).strip()
        if piece:
            chunks.append(piece)
        i += size - overlap
    return chunks


def embed(texts):
    """Return a list of embedding vectors for a list of strings."""
    resp = embed_client.embeddings.create(model=EMBED_MODEL, input=texts)
    return [d.embedding for d in resp.data]
