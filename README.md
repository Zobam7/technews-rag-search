# technews-rag-search
A production-style RAG pipeline that answers questions about the African 
tech ecosystem using articles scraped from TechCabal. Combines BM25 
keyword search and vector semantic search via Reciprocal Rank Fusion (RRF).

---
## Architecture

The pipeline is split into four independent stages, each checkpointing 
to disk so failures are recoverable without restarting from scratch.
scrape.py → data/raw_articles.json
chunk.py  → data/chunks.jsonl
index.py  → data/vector_index.pkl + data/bm25_index.pkl
query.py  → answers via Claude API

### Stage 1 — Scrape
Collects articles from TechCabal across five categories: fintech, 
startups, news, blog, and consumer tech. Reverse-engineers the site's 
AJAX pagination to retrieve all available articles beyond the initial 
page load.

**Output:** 269 articles with title, URL, date, and category.

### Stage 2 — Chunk
Fetches each article body and splits it into paragraph-level chunks. 
Resumable — tracks processed URLs so interrupted runs continue from 
where they left off.

**Output:** 4,845 chunks in JSONL format.

### Stage 3 — Index
Generates embeddings using Voyage AI (voyage-4-large) with batched API 
calls and rate limit handling. Builds a VectorIndex for semantic search 
and a BM25Index for keyword search.

**Output:** Two pickle files — one per index.

### Stage 4 — Query
Retrieves top-k chunks using hybrid RRF scoring across both indexes, 
formats them as context, and generates an answer via the Claude API.

---

## Key Design Decisions

- **Paragraph-level chunks** — prevents embedding dilution from long 
  documents
- **Separate pipeline stages** — each stage reads and writes to disk 
  independently, enabling partial reruns
- **JSONL for chunks** — append-only writes support resumable processing
- **`input_type="document"` for indexing, `input_type="query"` for 
  search** — Voyage AI optimises embeddings differently for each use case

---

## Stack

- Python
- BeautifulSoup
- Voyage AI
- Anthropic Claude API
- pickle / JSONL

---

## Setup

```bash
pip install -r requirements.txt

cp .env.example .env
# Add VOYAGE_API_KEY and ANTHROPIC_API_KEY

python scrape.py
python chunk.py
python index.py
python query.py
```

**Note:** Pickle files are not committed to the repository. 
Run `index.py` to regenerate them after cloning.
