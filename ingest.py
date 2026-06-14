"""
Ingest a website into a vector index.

Usage:
    # specific pages
    python ingest.py https://example.com/page1 https://example.com/page2

    # from a sitemap
    python ingest.py --sitemap https://example.com/sitemap.xml

    # auto-crawl a whole site from one starting URL (same domain only)
    python ingest.py --crawl https://example.com
    python ingest.py --crawl https://example.com --max 30
"""
import sys
import json
import time
from urllib.parse import urljoin, urlparse, urldefrag

import numpy as np
import faiss
import requests
from bs4 import BeautifulSoup

from common import fetch_text, chunk, embed, INDEX_PATH, RECORDS_PATH

HEADERS = {"User-Agent": "AskMySiteBot/1.0"}
SKIP_EXT = (".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg", ".zip", ".mp4",
            ".mp3", ".css", ".js", ".ico", ".woff", ".woff2", ".xml")


def urls_from_sitemap(sitemap_url: str, limit: int = 40):
    xml = requests.get(sitemap_url, timeout=20, headers=HEADERS).text
    soup = BeautifulSoup(xml, "xml")
    locs = [loc.get_text().strip() for loc in soup.find_all("loc")]
    return locs[:limit]


def crawl(start_url: str, max_pages: int = 25):
    """Breadth-first crawl, staying on the start URL's domain."""
    domain = urlparse(start_url).netloc
    seen, queue, pages = set(), [start_url], []

    while queue and len(pages) < max_pages:
        url = urldefrag(queue.pop(0))[0]  # drop #fragments
        if url in seen:
            continue
        seen.add(url)

        path = urlparse(url).path.lower()
        if path.endswith(SKIP_EXT):
            continue

        try:
            resp = requests.get(url, timeout=15, headers=HEADERS)
            ctype = resp.headers.get("content-type", "")
            if "text/html" not in ctype:
                continue
            html = resp.text
        except Exception as e:
            print(f"  skip {url}: {e}")
            continue

        pages.append((url, html))
        print(f"  [{len(pages)}/{max_pages}] {url}")

        # collect same-domain links
        soup = BeautifulSoup(html, "html.parser")
        for a in soup.find_all("a", href=True):
            link = urldefrag(urljoin(url, a["href"]))[0]
            p = urlparse(link)
            if p.scheme in ("http", "https") and p.netloc == domain and link not in seen:
                if not p.path.lower().endswith(SKIP_EXT):
                    queue.append(link)
        time.sleep(0.3)  # be polite

    return pages


def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
        tag.decompose()
    import re
    return re.sub(r"\s+", " ", soup.get_text(" ")).strip()


def build(records):
    """Embed records and write the FAISS index + records.json."""
    if not records:
        print("No content ingested. Check your URLs.")
        sys.exit(1)

    print(f"Embedding {len(records)} chunks...")
    vectors = []
    BATCH = 64
    for i in range(0, len(records), BATCH):
        batch = [r["text"] for r in records[i:i + BATCH]]
        vectors.extend(embed(batch))

    vecs = np.array(vectors, dtype="float32")
    faiss.normalize_L2(vecs)
    index = faiss.IndexFlatIP(vecs.shape[1])
    index.add(vecs)

    faiss.write_index(index, INDEX_PATH)
    json.dump(records, open(RECORDS_PATH, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"Done. Index: {INDEX_PATH}  Records: {RECORDS_PATH}  ({len(records)} chunks)")


def main(argv):
    if not argv:
        print(__doc__)
        sys.exit(1)

    records = []  # [{text, url}]

    if argv[0] == "--crawl":
        start = argv[1]
        max_pages = 25
        if "--max" in argv:
            max_pages = int(argv[argv.index("--max") + 1])
        print(f"Crawling {start} (max {max_pages} pages, same domain)...")
        for url, html in crawl(start, max_pages):
            for piece in chunk(html_to_text(html)):
                records.append({"text": piece, "url": url})

    elif argv[0] == "--sitemap":
        urls = urls_from_sitemap(argv[1])
        print(f"Ingesting {len(urls)} page(s) from sitemap...")
        for url in urls:
            try:
                text = fetch_text(url)
            except Exception as e:
                print(f"  skip {url}: {e}")
                continue
            pieces = chunk(text)
            for p in pieces:
                records.append({"text": p, "url": url})
            print(f"  {url} -> {len(pieces)} chunks")

    else:  # explicit list of URLs
        urls = argv
        print(f"Ingesting {len(urls)} page(s)...")
        for url in urls:
            try:
                text = fetch_text(url)
            except Exception as e:
                print(f"  skip {url}: {e}")
                continue
            pieces = chunk(text)
            for p in pieces:
                records.append({"text": p, "url": url})
            print(f"  {url} -> {len(pieces)} chunks")

    build(records)


if __name__ == "__main__":
    main(sys.argv[1:])
