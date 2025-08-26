# Grants Chatbot — India Schemes Finder

A Streamlit-based RAG chatbot that helps Indian startups/MSMEs discover **official government schemes** and explains **how to avail them**. It crawls trusted *.gov.in* (and related) portals, builds a vector index, retrieves relevant pages for a user’s query, and optionally uses **Google Gemini** to summarize each match into clean, actionable cards.

---

## ✨ Features

* **Chat UI** (Streamlit): simple, fast, and local-first.
* **Seed crawler**: respectful HTML crawler with domain allowlist, optional URL keyword filter, and robots.txt handling.
* **RAG index**:

  * Primary: **SentenceTransformers** (`all-MiniLM-L6-v2`) on CPU.
  * Fallback: **TF‑IDF** (no PyTorch dependency).
  * ANN: **FAISS** if available, else **sklearn**; otherwise direct similarity.
* **Summaries**: per-result **Gemini** summarization (`gemini-1.5-flash`) with strict JSON parsing; graceful local fallback when Gemini is unavailable.
* **Persistence**: save / load index to disk (embeddings + metadata). Optional **AUTOLOAD** on app start.
* **Uploads**: build an index from **CSV/JSONL/JSON** (columns: `title, url, body`).
* **Diagnostics**: sidebar **Crawl report** and **Index overview** (domains, docs, chunks).
* **One-click test**: fetch & add a single URL to quickly bootstrap an index.

---

## 🧱 Tech Stack

* **Python** 3.10–3.12
* **Streamlit** (UI)
* **requests + BeautifulSoup** (scraping)
* **sentence-transformers** (embeddings) with **torch** (CPU) — auto-fallback to **TF‑IDF**
* **FAISS**/**sklearn** (nearest neighbors)
* **google-generativeai** (Gemini), optional
* **python-dotenv**, **joblib**, **numpy**

---

## 📦 Project Structure

```
.
├─ app.py                      # Main Streamlit app (UI + crawler + RAG + Gemini)
├─ requirements.txt
├─ .env.example                # Copy to .env and fill values
├─ data/
│  └─ index/                   # Default index path (configurable)
│     ├─ meta.jsonl            # One JSON per chunk (doc_id, chunk_id, text, url, title)
│     ├─ embeddings.npy        # Float32 matrix (N x D)
│     ├─ backend.txt           # "st" or "tfidf"
│     ├─ tfidf.pkl             # Only when TF‑IDF backend was used
│     └─ ../index_meta_docs.jsonl  # (sibling to index/) cached SchemeDoc objects
└─ README.md
```

---

## ⚙️ Configuration (.env)

Create `.env` next to `app.py`:

```
# Core
AUTOLOAD_INDEX=1                 # Auto-load saved index on start (if present)
INDEX_PATH=./data/index          # Folder for saved index
MAX_PAGES=120                    # Crawl budget (sidebar can override)

# Crawling defaults (sidebar can override)
SEED_URLS=https://msme.gov.in/en/schemes,https://nsic.co.in/Schemes,https://www.sidbi.in/en/schemes,https://www.startupindia.gov.in/content/sih/en/government-schemes.html,https://dpiit.gov.in/whats-new,https://www.mygov.in/group-issue/government-schemes/
ALLOWED_DOMAINS=msme.gov.in, nsic.co.in, sidbi.in, startupindia.gov.in, dpiit.gov.in, mygov.in

# Gemini (optional)
GOOGLE_API_KEY=__REPLACE_ME__
GEMINI_MODEL=gemini-1.5-flash
```

> Keep keys **unquoted**, and rotate if a key is ever pasted into the UI during demos.

---

## 🚀 Quickstart

1. **Create venv & install**

   ```bash
   # macOS/Linux
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt

   # Windows PowerShell
   python -m venv .venv; .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. **Configure**: copy `.env.example` → `.env`, set `GOOGLE_API_KEY` (optional), and review seeds/domains.
3. **Run**:

   ```bash
   streamlit run app.py
   ```
4. **Build an index** (sidebar → *Seed crawl & build index*):

   * Leave **URL keyword filter** empty initially.
   * Turn **Permissive robots fallback** ON.
   * Set **Max pages** \~120.
   * Watch **Crawl report** for 200s and `"added": true` rows.
5. **Chat**: ask for schemes (e.g., *“women-led D2C in Karnataka at MVP stage”*).

> Tip: If pages are slow to add, use **Test a single URL** (e.g., `https://nsic.co.in/Schemes`) to force an initial index.

---

## 🧠 How It Works (Flow)

1. **Scrape**: Seeds → respectful crawl → HTML → text extraction → simple heuristics to pull `eligibility/benefits/how_to_apply`.
2. **Chunk**: each page → overlapping \~900‑char chunks (priority text first).
3. **Embed**: SentenceTransformers on CPU; if it fails, TF‑IDF fallback.
4. **Index**: FAISS or sklearn NN; saved to disk with metadata.
5. **Retrieve**: user query → top‑k chunks.
6. **Summarize** (optional): Gemini JSON per chunk → normalized bullets; fallback to raw snippet if Gemini is unavailable.
7. **Display**: clean “scheme cards” with match score.

---

## 📥 Building from Uploads

You can bypass crawling by uploading **CSV/JSONL/JSON** in the sidebar. Minimum columns:

* `title` (string)
* `url` (string)
* `body` (string, long text)

Optional columns: `state, ministry, sector, eligibility, benefits, how_to_apply`.

---

## 🧪 Test Prompts

**System/Chat Prompt (drop‑in)** and **Summarizer Prompt** (strict JSON) are provided in the docs/conversation. For a quick smoke test without scraping, use the **synthetic fixtures** described in the test kit (women‑led D2C, Karnataka).

---

## 🔧 Troubleshooting

### “Please build or load an index first”

No index in memory. Build one via crawl/upload, or enable **AUTOLOAD\_INDEX=1** and keep a saved index in `INDEX_PATH`.

### Gemini error: 400 API\_KEY\_INVALID

Rotate the key in Google AI Studio, update `.env` (`GOOGLE_API_KEY=...`), restart. Ensure no extra quotes or spaces.

### Torch / meta tensor error (macOS MPS)

We force **CPU** for SentenceTransformers. If you pinned different libs and see:

> `NotImplementedError: Cannot copy out of meta tensor...`
> Then ensure ST uses `device="cpu"` (the app already does) and update `torch`/`sentence-transformers` versions per `requirements.txt`.

### `set_page_config()` can only be called once

It must be the **first Streamlit call**. This app calls it at the top. If you moved code, restore it to the top.

### “Scraped 0 scheme‑like pages”

* Leave **URL keyword filter** empty to allow internal navigation.
* Raise **Max pages** (e.g., 120–200).
* Prefer server‑rendered seeds: `msme.gov.in`, `nsic.co.in`, `sidbi.in`.
* Use **Test a single URL** to bootstrap.
* Check **Crawl report** for blocked domains/robots or non‑HTML pages.

### Autoload not working

* Ensure `meta.jsonl` and `embeddings.npy` exist under `INDEX_PATH`.
* Confirm checkbox **Disable autoload existing index** is **unchecked**.
* `AUTOLOAD_INDEX=1` in `.env`.

### Irrelevant results (e.g., venues like IICC)

* Tighten **Allowed domains** to scheme pages.
* Add URL keywords (`scheme, grant, subsidy, yojana, msme`).
* Ask the user for **state, stage, sector, women‑led** to improve ranking.

### Permission errors writing index

Pick a writable `INDEX_PATH` (e.g., `./data/index`) and create the folder.

---

## 🔐 Security & Ethics

* Treat API keys as secrets; rotate if leaked. Avoid committing `.env`.
* Crawl politely; keep the built‑in delay and respect domain allowlists.
* The bot is **not** legal/financial advice. Users should verify details on official portals.

---

## 📝 License

MIT — see `LICENSE` (or replace with your preferred license).

---

## 🙌 Acknowledgements

* SentenceTransformers team for `all‑MiniLM‑L6‑v2`.
* FAISS and sklearn communities.
* Streamlit for the rapid UI framework.
* Government portals that publish scheme information for public benefit.

---

## 📈 Roadmap (nice‑to‑have)

* Faceted search in UI (State, Stage, Sector, Women‑led).
* Rule‑based ranking boosts (state/stage/women keyword boosts combined with vector score).
* Deduplicate/merge chunks belonging to the same scheme.
* PDF parsing (tables) for detailed eligibility/benefits extraction.
* Engine badge (“Gemini vs Local fallback”) toggle for transparency.


<!-- # Grants Chatbot — Auto-load & Demo Fallback

This build will either:
1) **Auto-load** an existing index from `./data/index` (if present), or
2) **Demo mode**: auto-load 3 sample schemes so you can test immediately, or
3) Let you **upload** CSV/JSONL and build a real index, or **crawl** sources from `.env`.

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Tips
- Sidebar has a **Force-build DEMO index to disk** button (writes index to `./data/index`) so you can click **Load existing index** later.
- File watcher disabled to avoid PyTorch `torch.classes` warnings.
- Model defaults to `gemini-1.5-flash` (free tier friendly). -->
# Grants-Chatbot-India-Schemes-Finder
