# # from __future__ import annotations

# # # ---------- Robust runtime defaults (set BEFORE other imports) ----------
# # import os
# # # stop Streamlit from poking torch.classes
# # os.environ.setdefault("STREAMLIT_SERVER_FILE_WATCHER_TYPE", "none")
# # # keep inference simple and reliable on all machines
# # os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")          # disable CUDA if present
# # os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")  # macOS: allow CPU fallback
# # os.environ.setdefault("TRANSFORMERS_NO_ADVISORY_WARNINGS", "1")

# # import re
# # import io
# # import json
# # import time
# # import hashlib
# # import textwrap
# # from dataclasses import dataclass, asdict
# # from typing import List, Dict, Any, Optional, Tuple

# # import requests
# # from bs4 import BeautifulSoup
# # from urllib.parse import urljoin, urlparse
# # from urllib.robotparser import RobotFileParser

# # import numpy as np
# # import streamlit as st

# # # ---- MUST be the first Streamlit call on the page ----
# # st.set_page_config(
# #     page_title="Grants Chatbot — India Schemes Finder",
# #     page_icon="🪙",
# #     layout="wide"
# # )

# # # Optional device handle (kept CPU for stability)
# # try:
# #     import torch  # noqa
# # except Exception:
# #     torch = None  # type: ignore
# # TARGET_DEVICE = "cpu"

# # # Optional ANN backends
# # try:
# #     import faiss  # type: ignore
# #     FAISS_AVAILABLE = True
# # except Exception:
# #     FAISS_AVAILABLE = False

# # try:
# #     from sklearn.neighbors import NearestNeighbors
# #     SK_AVAILABLE = True
# # except Exception:
# #     SK_AVAILABLE = False

# # # Embeddings
# # try:
# #     from sentence_transformers import SentenceTransformer
# #     ST_AVAILABLE = True
# # except Exception:
# #     ST_AVAILABLE = False

# # from sklearn.feature_extraction.text import TfidfVectorizer
# # import joblib

# # # ---------- .env (load from this file’s folder explicitly) ----------
# # try:
# #     from dotenv import load_dotenv
# #     from pathlib import Path
# #     load_dotenv(dotenv_path=Path(__file__).with_name(".env"), override=True)
# # except Exception:
# #     pass

# # # Gemini
# # try:
# #     import google.generativeai as genai
# #     GEMINI_AVAILABLE = True
# # except Exception:
# #     GEMINI_AVAILABLE = False


# # # ============================ Env-driven defaults ============================
# # def env_list(name: str, default: str) -> List[str]:
# #     raw = os.environ.get(name, default)
# #     parts = []
# #     for tok in raw.replace("\n", ",").split(","):
# #         t = tok.strip()
# #         if t:
# #             parts.append(t)
# #     return parts

# # DEFAULT_ALLOWED_DOMAINS = env_list(
# #     "ALLOWED_DOMAINS",
# #     "startupindia.gov.in, msme.gov.in, sidbi.in, mygov.in, dpiit.gov.in, nrdc.in, investindia.gov.in, nsic.co.in"
# # )
# # DEFAULT_SEED_URLS = env_list(
# #     "SEED_URLS",
# #     "https://www.startupindia.gov.in/content/sih/en/government-schemes.html,https://msme.gov.in/en/schemes,https://nsic.co.in/Schemes,https://dpiit.gov.in/whats-new,https://www.investindia.gov.in/team-india-blogs?field_tags_target_id=420"
# # )
# # DEFAULT_MAX_PAGES = int(os.environ.get("MAX_PAGES", "120"))
# # DEFAULT_INDEX_PATH = os.environ.get("INDEX_PATH", "./data/index")
# # GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")


# # # ============================== Data structures =============================
# # @dataclass
# # class SchemeDoc:
# #     id: str
# #     url: str
# #     title: str
# #     body: str
# #     state: Optional[str] = None
# #     ministry: Optional[str] = None
# #     sector: Optional[str] = None
# #     eligibility: Optional[str] = None
# #     benefits: Optional[str] = None
# #     how_to_apply: Optional[str] = None
# #     source: Optional[str] = None  # domain label

# #     def to_text_block(self) -> str:
# #         parts = [
# #             f"Title: {self.title}",
# #             f"URL: {self.url}",
# #         ]
# #         if self.state: parts.append(f"State: {self.state}")
# #         if self.ministry: parts.append(f"Ministry: {self.ministry}")
# #         if self.sector: parts.append(f"Sector: {self.sector}")
# #         if self.eligibility: parts.append(f"Eligibility: {self.eligibility}")
# #         if self.benefits: parts.append(f"Benefits: {self.benefits}")
# #         if self.how_to_apply: parts.append(f"How to apply: {self.how_to_apply}")
# #         parts.append("Body:\n" + self.body)
# #         return "\n".join(parts)


# # @dataclass
# # class Chunk:
# #     doc_id: str
# #     chunk_id: str
# #     text: str
# #     url: str
# #     title: str


# # # ================================== Utils ===================================
# # def normspace(s: str) -> str:
# #     return re.sub(r"\s+", " ", s or "").strip()


# # def hash_id(s: str) -> str:
# #     return hashlib.sha1(s.encode("utf-8")).hexdigest()[:16]


# # # Hardened headers for fewer 403s and better HTML detection
# # HTTP_HEADERS = {
# #     "User-Agent": (
# #         "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
# #         "AppleWebKit/537.36 (KHTML, like Gecko) "
# #         "Chrome/124.0.0.0 Safari/537.36"
# #     ),
# #     "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
# #     "Accept-Language": "en-IN,en;q=0.9",
# #     "Connection": "keep-alive",
# # }

# # def safe_get(url: str, timeout: int = 25) -> Optional[requests.Response]:
# #     try:
# #         r = requests.get(
# #             url,
# #             timeout=timeout,
# #             headers=HTTP_HEADERS,
# #             allow_redirects=True,
# #         )
# #         ctype = r.headers.get("Content-Type", "")
# #         if r.status_code == 200 and "text/html" in ctype.lower():
# #             return r
# #         return None
# #     except Exception:
# #         return None


# # def get_robots_allowed(url: str, permissive_fallback: bool = True) -> bool:
# #     """
# #     Returns True if robots.txt allows fetch. If robots cannot be fetched,
# #     returns permissive_fallback (True by default).
# #     """
# #     try:
# #         parsed = urlparse(url)
# #         robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
# #         rp = RobotFileParser()
# #         rp.set_url(robots_url)
# #         rp.read()
# #         return rp.can_fetch("*", url)
# #     except Exception:
# #         return permissive_fallback


# # def extract_text_from_html(html: str) -> str:
# #     soup = BeautifulSoup(html, "html.parser")
# #     for tag in soup(["script", "style", "noscript", "header", "footer", "nav", "aside"]):
# #         tag.extract()
# #     texts = []
# #     for el in soup.find_all(["h1", "h2", "h3", "h4", "p", "li", "table"]):
# #         t = el.get_text(" ", strip=True)
# #         if t:
# #             texts.append(t)
# #     return normspace("\n".join(texts))


# # def guess_fields_from_text(title: str, text: str) -> Dict[str, Optional[str]]:
# #     def section(patterns: List[str]) -> Optional[str]:
# #         lines = text.split("\n")
# #         for i, line in enumerate(lines):
# #             for pat in patterns:
# #                 if re.search(pat, line, flags=re.I):
# #                     sec = []
# #                     for j in range(i + 1, min(i + 12, len(lines))):
# #                         if re.match(r"^[A-Z].{0,50}$", lines[j]):
# #                             break
# #                         sec.append(lines[j])
# #                     out = normspace("\n".join(sec))
# #                     return out or None
# #         return None

# #     return {
# #         "eligibility": section([r"eligibility", r"who can apply", r"applicant criteria"]),
# #         "benefits": section([r"benefits", r"incentive", r"support", r"funding"]),
# #         "how_to_apply": section([r"how to apply", r"application process", r"steps to apply", r"procedure"]),
# #         "sector": None,
# #         "ministry": None,
# #         "state": None,
# #     }


# # # ================================ Scraper ===================================
# # def crawl_schemes(
# #     seed_urls: List[str],
# #     allowed_domains: Optional[List[str]] = None,
# #     max_pages: int = 40,
# #     only_keywords: Tuple[str, ...] = ("scheme", "grant", "subsidy", "yojana", "msme"),
# #     permissive_robots: bool = True,
# # ) -> List[SchemeDoc]:
# #     """
# #     Small respectful crawler with diagnostics:
# #     - Stays within allowed_domains (if provided)
# #     - Optionally filters child links by only_keywords (empty tuple means 'no filter')
# #     - Logs statuses, adds, and child enqueues to st.session_state["crawl_log"]
# #     """
# #     visited = set()
# #     queue: List[str] = []
# #     for u in seed_urls:
# #         if u not in visited:
# #             queue.append(u)
# #             visited.add(u)

# #     results: List[SchemeDoc] = []
# #     pages_seen = 0
# #     crawl_log: List[Dict[str, Any]] = []

# #     while queue and pages_seen < max_pages:
# #         url = queue.pop(0)
# #         if allowed_domains:
# #             netloc = urlparse(url).netloc
# #             if not any(netloc.endswith(dom) for dom in allowed_domains):
# #                 crawl_log.append({"url": url, "skip": "domain"})
# #                 continue
# #         if not get_robots_allowed(url, permissive_fallback=permissive_robots):
# #             crawl_log.append({"url": url, "skip": "robots"})
# #             continue

# #         resp = safe_get(url)
# #         status = getattr(resp, "status_code", None)
# #         pages_seen += 1

# #         if not resp:
# #             crawl_log.append({"url": url, "status": status or "ERR", "added": False, "reason": "no_html_or_error"})
# #             continue

# #         html = resp.text
# #         soup = BeautifulSoup(html, "html.parser")
# #         title = soup.title.get_text(strip=True) if soup.title else url
# #         text = extract_text_from_html(html)

# #         added = False
# #         if any(k in url.lower() for k in only_keywords) or re.search(r"scheme|grant|subsidy|yojana|msme", title, flags=re.I):
# #             fields = guess_fields_from_text(title, text)
# #             results.append(SchemeDoc(
# #                 id=hash_id(url),
# #                 url=url,
# #                 title=normspace(title)[:300],
# #                 body=text,
# #                 state=fields.get("state"),
# #                 ministry=fields.get("ministry"),
# #                 sector=fields.get("sector"),
# #                 eligibility=fields.get("eligibility"),
# #                 benefits=fields.get("benefits"),
# #                 how_to_apply=fields.get("how_to_apply"),
# #                 source=urlparse(url).netloc,
# #             ))
# #             added = True

# #         # Enqueue child links (same domain; obey optional keyword filter)
# #         enqueued = 0
# #         for a in soup.find_all("a", href=True):
# #             href = a["href"].strip()
# #             child = urljoin(url, href)
# #             if child.startswith(("mailto:", "tel:")):
# #                 continue
# #             netloc = urlparse(child).netloc
# #             same_domain = (not allowed_domains) or any(netloc.endswith(dom) for dom in allowed_domains)
# #             kw_ok = (not only_keywords) or any(k in child.lower() for k in only_keywords)
# #             if child not in visited and same_domain and kw_ok:
# #                 visited.add(child)
# #                 queue.append(child)
# #                 enqueued += 1

# #         crawl_log.append({
# #             "url": url,
# #             "status": status,
# #             "title": normspace(title)[:120],
# #             "added": added,
# #             "children_enqueued": enqueued
# #         })
# #         time.sleep(0.5)  # be gentle

# #     # Deduplicate by URL
# #     seen = set()
# #     unique: List[SchemeDoc] = []
# #     for d in results:
# #         if d.url not in seen:
# #             seen.add(d.url)
# #             unique.append(d)

# #     # expose the log to the UI
# #     st.session_state["crawl_log"] = crawl_log
# #     return unique


# # # =========================== Chunking & Embeddings ==========================
# # def chunk_text(s: str, max_chars: int = 900, overlap: int = 120) -> List[str]:
# #     s = s or ""
# #     s = re.sub(r"\s+", " ", s).strip()
# #     chunks = []
# #     i = 0
# #     while i < len(s):
# #         chunks.append(s[i:i + max_chars])
# #         i += max_chars - overlap
# #     return chunks


# # class VectorIndex:
# #     """
# #     Two backends:
# #       1) SentenceTransformer (MiniLM) — preferred
# #       2) TF-IDF fallback — zero PyTorch, always works

# #     We persist:
# #       - meta.jsonl (chunks)
# #       - embeddings.npy (for either backend)
# #       - tfidf.pkl (only when using TF-IDF)
# #       - backend.txt ("st" or "tfidf")
# #     """
# #     def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
# #         self.model_name = model_name
# #         self.model = None  # SentenceTransformer or None
# #         self.backend = None  # "st" or "tfidf"
# #         self.embeddings: Optional[np.ndarray] = None
# #         self.meta: List[Chunk] = []
# #         self.faiss_index = None
# #         self.nn: Optional[NearestNeighbors] = None if SK_AVAILABLE else None
# #         self.tfidf: Optional[TfidfVectorizer] = None  # only for tfidf backend

# #     # ---------- ST backend ----------
# #     def _try_init_st(self) -> bool:
# #         if not ST_AVAILABLE:
# #             return False
# #         try:
# #             self.model = SentenceTransformer(self.model_name, device="cpu")
# #             self.backend = "st"
# #             return True
# #         except Exception as e:
# #             st.sidebar.warning(f"SentenceTransformer failed; falling back to TF-IDF. ({e})")
# #             self.model = None
# #             return False

# #     # ---------- TF-IDF backend ----------
# #     def _init_tfidf(self):
# #         self.tfidf = TfidfVectorizer(
# #             ngram_range=(1, 2),
# #             min_df=1,
# #             max_df=0.95,
# #             stop_words=None,
# #             norm="l2"
# #         )
# #         self.backend = "tfidf"

# #     def _encode_st(self, texts: List[str]) -> np.ndarray:
# #         embs = self.model.encode(
# #             texts, show_progress_bar=False, batch_size=64,
# #             convert_to_numpy=True, normalize_embeddings=True
# #         )
# #         return embs.astype("float32")

# #     def _fit_transform_tfidf(self, texts: List[str]) -> np.ndarray:
# #         X = self.tfidf.fit_transform(texts)
# #         arr = X.astype(np.float32).toarray()
# #         norms = np.linalg.norm(arr, axis=1, keepdims=True) + 1e-9
# #         return (arr / norms).astype("float32")

# #     def _transform_tfidf(self, texts: List[str]) -> np.ndarray:
# #         X = self.tfidf.transform(texts)
# #         arr = X.astype(np.float32).toarray()
# #         norms = np.linalg.norm(arr, axis=1, keepdims=True) + 1e-9
# #         return (arr / norms).astype("float32")

# #     # ---------- Build/Search ----------
# #     def build(self, chunks: List[Chunk]):
# #         texts = [c.text for c in chunks]
# #         self.meta = chunks

# #         # Prefer ST; fallback to TF-IDF
# #         if self._try_init_st():
# #             self.embeddings = self._encode_st(texts)
# #         else:
# #             self._init_tfidf()
# #             self.embeddings = self._fit_transform_tfidf(texts)

# #         # ANN helper
# #         if FAISS_AVAILABLE and self.embeddings.shape[0] > 0:
# #             idx = faiss.IndexFlatIP(self.embeddings.shape[1])
# #             idx.add(self.embeddings)
# #             self.faiss_index = idx
# #         elif SK_AVAILABLE and self.embeddings.shape[0] > 0:
# #             nn = NearestNeighbors(metric="cosine", algorithm="brute")
# #             nn.fit(self.embeddings)
# #             self.nn = nn

# #     def search(self, query: str, k: int = 5) -> List[Tuple[float, Chunk]]:
# #         if self.embeddings is None or len(self.meta) == 0:
# #             return []

# #         if self.backend == "st":
# #             q = self._encode_st([query])
# #         else:
# #             q = self._transform_tfidf([query])

# #         if self.faiss_index is not None:
# #             D, I = self.faiss_index.search(q, min(k, len(self.meta)))
# #             scores = D[0].tolist()
# #             idxs = I[0].tolist()
# #         elif self.nn is not None:
# #             distances, idxs = self.nn.kneighbors(q, n_neighbors=min(k, len(self.meta)))
# #             scores = [1.0 - float(d) for d in distances[0]]
# #             idxs = idxs[0].tolist()
# #         else:
# #             sims = (self.embeddings @ q[0]).tolist()
# #             idxs = np.argsort(sims)[::-1][:k].tolist()
# #             scores = [sims[i] for i in idxs]
# #         return [(float(score), self.meta[i]) for score, i in zip(scores, idxs)]

# #     # ---------- Persistence ----------
# #     def save(self, path: str):
# #         os.makedirs(path, exist_ok=True)
# #         meta_path = os.path.join(path, "meta.jsonl")
# #         npy_path = os.path.join(path, "embeddings.npy")
# #         backend_path = os.path.join(path, "backend.txt")
# #         with open(meta_path, "w", encoding="utf-8") as f:
# #             for m in self.meta:
# #                 f.write(json.dumps({
# #                     "doc_id": m.doc_id,
# #                     "chunk_id": m.chunk_id,
# #                     "text": m.text,
# #                     "url": m.url,
# #                     "title": m.title,
# #                 }, ensure_ascii=False) + "\n")
# #         if self.embeddings is not None:
# #             np.save(npy_path, self.embeddings)
# #         with open(backend_path, "w", encoding="utf-8") as f:
# #             f.write(self.backend or "st")
# #         if self.backend == "tfidf" and self.tfidf is not None:
# #             joblib.dump(self.tfidf, os.path.join(path, "tfidf.pkl"))

# #     def load(self, path: str):
# #         meta_path = os.path.join(path, "meta.jsonl")
# #         npy_path = os.path.join(path, "embeddings.npy")
# #         backend_path = os.path.join(path, "backend.txt")
# #         if not (os.path.exists(meta_path) and os.path.exists(npy_path)):
# #             raise FileNotFoundError("Index files not found")
# #         meta: List[Chunk] = []
# #         with open(meta_path, "r", encoding="utf-8") as f:
# #             for line in f:
# #                 obj = json.loads(line)
# #                 meta.append(Chunk(**obj))
# #         self.meta = meta
# #         self.embeddings = np.load(npy_path)

# #         backend = "st"
# #         if os.path.exists(backend_path):
# #             backend = open(backend_path, "r", encoding="utf-8").read().strip()
# #         self.backend = backend

# #         if backend == "st":
# #             if not self._try_init_st():
# #                 st.sidebar.warning("Saved index used ST, but ST init failed now. Falling back approximately.")
# #                 self._init_tfidf()
# #                 texts = [c.text for c in self.meta]
# #                 _ = self._fit_transform_tfidf(texts)
# #         else:
# #             tfidf_path = os.path.join(path, "tfidf.pkl")
# #             if os.path.exists(tfidf_path):
# #                 self.tfidf = joblib.load(tfidf_path)
# #             else:
# #                 self._init_tfidf()
# #                 texts = [c.text for c in self.meta]
# #                 _ = self._fit_transform_tfidf(texts)

# #         if FAISS_AVAILABLE and self.embeddings.shape[0] > 0:
# #             idx = faiss.IndexFlatIP(self.embeddings.shape[1])
# #             idx.add(self.embeddings.astype("float32"))
# #             self.faiss_index = idx
# #         elif SK_AVAILABLE and self.embeddings.shape[0] > 0:
# #             nn = NearestNeighbors(metric="cosine", algorithm="brute")
# #             nn.fit(self.embeddings)
# #             self.nn = nn


# # # ============================== Gemini summarize ============================
# # def configure_gemini(api_key: Optional[str]):
# #     if not GEMINI_AVAILABLE:
# #         raise RuntimeError("google-generativeai package not installed. See requirements.txt")
# #     key = api_key or os.environ.get("GOOGLE_API_KEY")
# #     if not key:
# #         raise RuntimeError("Missing Google API key. Set GOOGLE_API_KEY or provide in sidebar.")
# #     genai.configure(api_key=key)


# # def gemini_summarize(user_query: str, chunk: Chunk, full_doc: Optional[SchemeDoc] = None) -> Dict[str, Any]:
# #     system = textwrap.dedent(
# #         """
# #         You are a grants analyst for Indian government schemes. Summarize the scheme factually and concisely for a startup/SME founder.
# #         Always produce strict JSON with these fields:
# #         - scheme_title
# #         - official_url
# #         - fit_reason (1-3 bullet-like sentences)
# #         - what_it_offers (bullets)
# #         - eligibility (bullets)
# #         - how_to_apply (bullets)
# #         - key_dates (bullets, if any)
# #         - risks_or_caveats (bullets)
# #         - relevance_score (0-100)
# #         - source_snippet (<= 600 chars from provided text)

# #         Rules:
# #         - Base the answer ONLY on the provided text. If unsure, write "Unknown".
# #         - Keep bullets compact; no markdown.
# #         - Prefer figures/amounts/dates that appear in text; else "Unknown".
# #         - Relevance should reflect how well the scheme matches the user's described needs.
# #         """
# #     )
# #     context_parts = [f"[CHUNK_TITLE] {chunk.title}", f"[CHUNK_URL] {chunk.url}", f"[CHUNK_TEXT]\n{chunk.text}"]
# #     if full_doc:
# #         context_parts.append("[DOC_FIELDS]\n" + json.dumps({
# #             "eligibility": full_doc.eligibility,
# #             "benefits": full_doc.benefits,
# #             "how_to_apply": full_doc.how_to_apply,
# #             "sector": full_doc.sector,
# #             "state": full_doc.state,
# #             "ministry": full_doc.ministry,
# #         }, ensure_ascii=False))

# #     prompt = system + "\n\n" + "\n\n".join(context_parts) + "\n\n" + f"[USER_NEEDS]\n{user_query}"
# #     model = genai.GenerativeModel(GEMINI_MODEL)
# #     resp = model.generate_content(prompt)
# #     text = resp.text or "{}"
# #     try:
# #         m = re.search(r"\{[\s\S]*\}", text)
# #         if m:
# #             text = m.group(0)
# #         data = json.loads(text)
# #     except Exception:
# #         data = {
# #             "scheme_title": chunk.title,
# #             "official_url": chunk.url,
# #             "fit_reason": "Model could not parse JSON; showing fallback.",
# #             "what_it_offers": [],
# #             "eligibility": [],
# #             "how_to_apply": [],
# #             "key_dates": [],
# #             "risks_or_caveats": [],
# #             "relevance_score": 0,
# #             "source_snippet": chunk.text[:600],
# #         }
# #     return data


# # # ======================= Bullet normalization helpers =======================
# # def _listify(x):
# #     """Coerce Gemini outputs to clean bullet lists."""
# #     if x is None:
# #         return []
# #     if isinstance(x, (list, tuple)):
# #         return [str(i).strip() for i in x if str(i).strip()]
# #     if isinstance(x, str):
# #         s = x.strip()
# #         # If it contains newlines or • bullets, split on them.
# #         if "\n" in s or "•" in s:
# #             parts = [p.strip("•-–— ").strip() for p in re.split(r"[\n\r•]+", s) if p.strip()]
# #             # If we accidentally split letters (tons of 1-char tokens), join them back.
# #             if parts and sum(1 for p in parts if len(p) == 1) > len(parts) // 2:
# #                 return ["".join(parts)]
# #             return parts
# #         return [s]
# #     return [str(x).strip()]

# # def _normalize_summary(d):
# #     """Make sure all list-y fields are real lists; strip empties."""
# #     for key in ["what_it_offers", "eligibility", "how_to_apply", "key_dates", "risks_or_caveats"]:
# #         d[key] = _listify(d.get(key))
# #     if isinstance(d.get("fit_reason"), str):
# #         d["fit_reason"] = " ".join(d["fit_reason"].split())
# #     return d


# # # ============================== Build from docs =============================
# # def build_index_from_docs(docs: List[SchemeDoc]) -> "VectorIndex":
# #     chunks: List[Chunk] = []
# #     for d in docs:
# #         priority = "\n".join(filter(None, [d.eligibility, d.benefits, d.how_to_apply]))
# #         base = (priority + "\n\n" + d.to_text_block()).strip()
# #         for i, ch in enumerate(chunk_text(base)):
# #             chunks.append(Chunk(doc_id=d.id, chunk_id=f"{d.id}_{i}", text=ch, url=d.url, title=d.title))
# #     index = VectorIndex()
# #     index.build(chunks)
# #     return index


# # # ================================ Demo docs =================================
# # DEMO_DOCS = [
# #     SchemeDoc(
# #         id="demo1",
# #         url="https://example.org/demo/women-entrepreneur-support",
# #         title="DEMO — Women Entrepreneur Support Scheme",
# #         body="Demo content: grant-style support for women-led startups at MVP stage. Benefits may include seed assistance and application mentoring. Use for testing only.",
# #         state="Karnataka",
# #         ministry="Demo Ministry",
# #         sector="D2C, Sustainable",
# #         eligibility="Women-led startup; MSME registration; MVP ready.",
# #         benefits="Seed support; mentorship; possible interest subvention (demo).",
# #         how_to_apply="Apply on official portal; submit pitch deck and KYC (demo).",
# #         source="example.org",
# #     ),
# #     SchemeDoc(
# #         id="demo2",
# #         url="https://example.org/demo/green-products-innovation",
# #         title="DEMO — Green Products Innovation Program",
# #         body="Demo content: supports eco-friendly products and sustainable materials. Can include prototype grants. Use for testing only.",
# #         state="Pan-India",
# #         ministry="Demo Innovation Dept",
# #         sector="Sustainability",
# #         eligibility="Early-stage startups building eco-friendly products.",
# #         benefits="Prototype grant up to a demo amount; accelerator access.",
# #         how_to_apply="Portal application with problem statement and BOM (demo).",
# #         source="example.org",
# #     ),
# #     SchemeDoc(
# #         id="demo3",
# #         url="https://example.org/demo/msme-market-access",
# #         title="DEMO — MSME Market Access Program",
# #         body="Demo content: assistance for trade fairs, e-commerce onboarding, and branding. Use for testing only.",
# #         state="Pan-India",
# #         ministry="Demo MSME Dept",
# #         sector="MSME",
# #         eligibility="Registered MSMEs with GSTIN.",
# #         benefits="Reimbursement for marketing events; listing support (demo).",
# #         how_to_apply="Fill application; upload invoices and GST certificate (demo).",
# #         source="example.org",
# #     ),
# # ]


# # # ============================== Autoload index ==============================
# # def try_autoload_index(index_path: str) -> bool:
# #     meta = os.path.join(index_path, "meta.jsonl")
# #     embs = os.path.join(index_path, "embeddings.npy")
# #     if os.path.exists(meta) and os.path.exists(embs):
# #         try:
# #             idx = VectorIndex()
# #             idx.load(index_path)
# #             st.session_state["index"] = idx
# #             # optional doc cache
# #             possible_meta_docs = os.path.join(index_path, "..", "index_meta_docs.jsonl")
# #             docs_cache: Dict[str, SchemeDoc] = {}
# #             if os.path.exists(possible_meta_docs):
# #                 with open(possible_meta_docs, "r", encoding="utf-8") as f:
# #                     for line in f:
# #                         d = SchemeDoc(**json.loads(line))
# #                         docs_cache[d.id] = d
# #             if docs_cache:
# #                 st.session_state["docs"] = docs_cache
# #             st.sidebar.success(f"Auto-loaded index ({idx.backend}).")
# #             return True
# #         except Exception as e:
# #             st.sidebar.error(f"Autoload failed: {e}")
# #     return False


# # # ================================ Streamlit UI ==============================
# # def init_state():
# #     if "messages" not in st.session_state:
# #         st.session_state["messages"] = []
# #     if "index" not in st.session_state:
# #         st.session_state["index"] = None
# #     if "docs" not in st.session_state:
# #         st.session_state["docs"] = {}


# # def sidebar():
# #     st.sidebar.header("⚙️ Settings")
# #     api_key = st.sidebar.text_input("Google API Key (Gemini)", value=os.environ.get("GOOGLE_API_KEY", ""), type="password")
# #     if (api_key or os.environ.get("GOOGLE_API_KEY")):
# #         loaded = api_key or os.environ.get("GOOGLE_API_KEY")
# #         masked = loaded[:4] + "…" + loaded[-4:]
# #         st.sidebar.caption(f"Using key: {masked}")
# #     else:
# #         st.sidebar.warning("No GOOGLE_API_KEY found yet.")

# #     st.sidebar.subheader("📚 Data")
# #     seeds_input = st.sidebar.text_area("Seed URLs (one per line)", value="\n".join(DEFAULT_SEED_URLS), height=140)
# #     allowed_domains = st.sidebar.text_input("Allowed domains (comma-separated)", value=", ".join(DEFAULT_ALLOWED_DOMAINS))
# #     max_pages = st.sidebar.slider("Max pages to crawl", 5, 200, int(DEFAULT_MAX_PAGES))
# #     # crawler tuning
# #     permissive_robots = st.sidebar.checkbox("Permissive robots fallback (crawl even if robots.txt not reachable)", value=True)
# #     url_keyword_csv = st.sidebar.text_input("URL keyword filter (comma; leave blank for ALL links)", value="scheme,grant,subsidy,yojana,msme")

# #     do_crawl = st.sidebar.button("Seed crawl & build index")

# #     st.sidebar.markdown("---")
# #     st.sidebar.markdown("**Or upload CSV/JSONL** with columns at least: title, url, body")
# #     up = st.sidebar.file_uploader("Upload CSV or JSONL", type=["csv", "jsonl", "json"])
# #     build_from_upload = st.sidebar.button("Build index from upload")

# #     st.sidebar.markdown("---")
# #     persist = st.sidebar.checkbox(f"Persist index to {DEFAULT_INDEX_PATH}", value=True)
# #     load_existing = st.sidebar.button("Load existing index")

# #     st.sidebar.markdown("---")
# #     demo_mode = st.sidebar.checkbox("Enable Demo mode (auto-load sample schemes if no index)", value=True)

# #     # Emergency: write a demo index to disk so loading works without network
# #     if st.sidebar.button("Force-build DEMO index to disk"):
# #         demo_docs = DEMO_DOCS
# #         idx = build_index_from_docs(demo_docs)
# #         os.makedirs(DEFAULT_INDEX_PATH, exist_ok=True)
# #         idx.save(DEFAULT_INDEX_PATH)
# #         # also write doc cache
# #         meta_path = os.path.join(DEFAULT_INDEX_PATH, "..", "index_meta_docs.jsonl")
# #         with open(meta_path, "w", encoding="utf-8") as f:
# #             for d in demo_docs:
# #                 f.write(json.dumps(asdict(d), ensure_ascii=False) + "\n")
# #         st.sidebar.success(f"Demo index saved to {DEFAULT_INDEX_PATH}. Click 'Load existing index'.")

# #     only_keywords = tuple(k.strip().lower() for k in url_keyword_csv.split(",") if k.strip()) if url_keyword_csv.strip() else tuple()

# #     return {
# #         "api_key": (api_key.strip() or None),
# #         "seeds": [s.strip() for s in seeds_input.splitlines() if s.strip()],
# #         "allowed_domains": [d.strip() for d in allowed_domains.split(",") if d.strip()],
# #         "max_pages": max_pages,
# #         "permissive_robots": permissive_robots,
# #         "only_keywords": only_keywords,
# #         "do_crawl": do_crawl,
# #         "upload": up,
# #         "build_from_upload": build_from_upload,
# #         "persist": persist,
# #         "load_existing": load_existing,
# #         "index_path": DEFAULT_INDEX_PATH,
# #         "demo_mode": demo_mode,
# #     }


# # def load_docs_from_upload(file) -> List[SchemeDoc]:
# #     name = file.name.lower()
# #     data: List[Dict[str, Any]] = []
# #     if name.endswith(".csv"):
# #         import pandas as pd
# #         df = pd.read_csv(file)
# #         data = df.to_dict(orient="records")
# #     elif name.endswith(".jsonl"):
# #         data = [json.loads(line) for line in io.TextIOWrapper(file, encoding="utf-8")]  # type: ignore
# #     else:  # .json
# #         data = json.load(file)

# #     docs: List[SchemeDoc] = []
# #     for r in data:
# #         title = normspace(str(r.get("title") or r.get("name") or "Untitled"))
# #         url = str(r.get("url") or r.get("link") or "")
# #         body = normspace(str(r.get("body") or r.get("text") or ""))
# #         if not (title and url and body):
# #             continue
# #         d = SchemeDoc(
# #             id=hash_id(url), url=url, title=title, body=body,
# #             state=r.get("state"), ministry=r.get("ministry"), sector=r.get("sector"),
# #             eligibility=r.get("eligibility"), benefits=r.get("benefits"), how_to_apply=r.get("how_to_apply"),
# #             source=urlparse(url).netloc,
# #         )
# #         docs.append(d)
# #     return docs


# # def handle_data_ops(cfg):
# #     # Try autoload first (if nothing in session)
# #     if st.session_state.get("index") is None:
# #         try_autoload_index(cfg["index_path"])

# #     # Load existing index (manual)
# #     if cfg["load_existing"]:
# #         try:
# #             idx = VectorIndex()
# #             idx.load(cfg["index_path"])
# #             st.session_state["index"] = idx
# #             meta_path = os.path.join(cfg["index_path"], "..", "index_meta_docs.jsonl")
# #             docs_cache: Dict[str, SchemeDoc] = {}
# #             if os.path.exists(meta_path):
# #                 with open(meta_path, "r", encoding="utf-8") as f:
# #                     for line in f:
# #                         d = SchemeDoc(**json.loads(line))
# #                         docs_cache[d.id] = d
# #             st.session_state["docs"] = docs_cache
# #             st.sidebar.success(f"Loaded existing index ({idx.backend}).")
# #         except Exception as e:
# #             st.sidebar.error(f"Failed to load index: {e}")

# #     # Build from upload
# #     if cfg["build_from_upload"] and cfg["upload"] is not None:
# #         try:
# #             docs = load_docs_from_upload(cfg["upload"])
# #             if not docs:
# #                 st.sidebar.warning("No valid rows found in uploaded file.")
# #                 return
# #             idx = build_index_from_docs(docs)
# #             st.session_state["index"] = idx
# #             st.session_state["docs"] = {d.id: d for d in docs}
# #             if cfg["persist"]:
# #                 os.makedirs(cfg["index_path"], exist_ok=True)
# #                 idx.save(cfg["index_path"])
# #                 meta_path = os.path.join(cfg["index_path"], "..", "index_meta_docs.jsonl")
# #                 with open(meta_path, "w", encoding="utf-8") as f:
# #                     for d in docs:
# #                         f.write(json.dumps(asdict(d), ensure_ascii=False) + "\n")
# #             st.sidebar.success(f"Indexed {len(docs)} documents ({idx.backend}).")
# #         except Exception as e:
# #             st.sidebar.error(f"Upload/index error: {e}")

# #     # Crawl & build
# #     if cfg["do_crawl"]:
# #         try:
# #             with st.spinner("Crawling… This is a small, respectful crawl."):
# #                 docs = crawl_schemes(
# #                     cfg["seeds"],
# #                     cfg["allowed_domains"],
# #                     cfg["max_pages"],
# #                     only_keywords=cfg["only_keywords"],
# #                     permissive_robots=cfg["permissive_robots"],
# #                 )
# #             st.sidebar.info(f"Scraped {len(docs)} scheme-like pages.")

# #             # Show diagnostic crawl log
# #             log = st.session_state.get("crawl_log", [])
# #             with st.sidebar.expander("Crawl report", expanded=True):
# #                 if not log:
# #                     st.write("No crawl log.")
# #                 else:
# #                     # Show last ~30 entries
# #                     for row in log[-30:]:
# #                         st.write(row)

# #             if not docs:
# #                 return
# #             idx = build_index_from_docs(docs)
# #             st.session_state["index"] = idx
# #             st.session_state["docs"] = {d.id: d for d in docs}
# #             if cfg["persist"]:
# #                 os.makedirs(cfg["index_path"], exist_ok=True)
# #                 idx.save(cfg["index_path"])
# #                 meta_path = os.path.join(cfg["index_path"], "..", "index_meta_docs.jsonl")
# #                 with open(meta_path, "w", encoding="utf-8") as f:
# #                     for d in docs:
# #                         f.write(json.dumps(asdict(d), ensure_ascii=False) + "\n")
# #             st.sidebar.success(f"Index built and saved ({idx.backend}).")
# #         except Exception as e:
# #             st.sidebar.error(f"Crawl/index error: {e}")


# # def scheme_card(summary: Dict[str, Any]):
# #     title = summary.get("scheme_title") or "Untitled Scheme"
# #     url = summary.get("official_url") or ""
# #     score = summary.get("relevance_score", 0)
# #     fit = summary.get("fit_reason")

# #     # ALWAYS listify
# #     offers  = _listify(summary.get("what_it_offers"))
# #     elig    = _listify(summary.get("eligibility"))
# #     apply   = _listify(summary.get("how_to_apply"))
# #     dates   = _listify(summary.get("key_dates"))
# #     caveats = _listify(summary.get("risks_or_caveats"))

# #     with st.container(border=True):
# #         st.markdown(f"### {title}")
# #         if url:
# #             st.markdown(f"**Official link:** [{url}]({url})")
# #         st.markdown(f"**Match score:** {int(score)} / 100")
# #         if fit:
# #             st.markdown("**Why this fits your need**")
# #             st.write(fit)
# #         if offers:
# #             st.markdown("**What it offers**")
# #             for x in offers:
# #                 st.write(f"• {x}")
# #         if elig:
# #             st.markdown("**Eligibility**")
# #             for x in elig:
# #                 st.write(f"• {x}")
# #         if apply:
# #             st.markdown("**How to apply**")
# #             for x in apply:
# #                 st.write(f"• {x}")
# #         if dates:
# #             st.markdown("**Important dates**")
# #             for x in dates:
# #                 st.write(f"• {x}")
# #         if caveats:
# #             st.markdown("**Caveats**")
# #             for x in caveats:
# #                 st.write(f"• {x}")


# # def chat_ui(cfg):
# #     st.title("Grants Chatbot — India Schemes Finder")
# #     st.caption("Describe your business and the grants/schemes you’re seeking. We’ll suggest matches and summarize how to avail them.")

# #     # Demo mode: in-memory index if none present
# #     if st.session_state.get("index") is None and cfg.get("demo_mode"):
# #         st.info("Demo mode enabled — loading sample schemes so you can try queries right away.")
# #         idx = build_index_from_docs(DEMO_DOCS)
# #         st.session_state["index"] = idx
# #         st.session_state["docs"] = {d.id: d for d in DEMO_DOCS}

# #     for msg in st.session_state["messages"]:
# #         with st.chat_message(msg["role"]):
# #             st.markdown(msg["content"])
# #             if msg.get("cards"):
# #                 for c in msg["cards"]:
# #                     scheme_card(c)

# #     user_input = st.chat_input("Tell me about your business and the grants you want…")
# #     if user_input:
# #         st.session_state["messages"].append({"role": "user", "content": user_input})
# #         with st.chat_message("user"):
# #             st.markdown(user_input)

# #         idx: Optional[VectorIndex] = st.session_state.get("index")
# #         if idx is None:
# #             with st.chat_message("assistant"):
# #                 st.warning("Please build or load an index first (see sidebar).")
# #             return

# #         st.caption(f"Retrieval backend: **{idx.backend or 'st'}**")

# #         hits = idx.search(user_input, k=6)
# #         top_hits = hits[:3]
# #         docs_map: Dict[str, SchemeDoc] = st.session_state.get("docs", {})

# #         cards = []
# #         try:
# #             configure_gemini(cfg["api_key"])
# #             for score, ch in top_hits:
# #                 full = docs_map.get(ch.doc_id)
# #                 s = gemini_summarize(user_input, ch, full)
# #                 s = _normalize_summary(s)  # normalize bullets
# #                 if not s.get("scheme_title"): s["scheme_title"] = ch.title
# #                 if not s.get("official_url"): s["official_url"] = ch.url
# #                 if "relevance_score" not in s or s["relevance_score"] is None:
# #                     s["relevance_score"] = int(score * 100)
# #                 cards.append(s)
# #         except Exception as e:
# #             st.error(f"Gemini error: {e}")  # show actual cause
# #             for score, ch in top_hits:
# #                 s = {
# #                     "scheme_title": ch.title,
# #                     "official_url": ch.url,
# #                     "fit_reason": f"(Gemini unavailable) {e}",
# #                     "what_it_offers": [],
# #                     "eligibility": [],
# #                     "how_to_apply": [],
# #                     "key_dates": [],
# #                     "risks_or_caveats": [],
# #                     "relevance_score": int(score * 100),
# #                     "source_snippet": ch.text[:600],
# #                 }
# #                 cards.append(_normalize_summary(s))

# #         assistant_text = "Here are the top schemes I found. Want me to refine by state, stage (idea/MVP/scale), or sector (agri, EV, SaaS, etc.)?"
# #         st.session_state["messages"].append({"role": "assistant", "content": assistant_text, "cards": cards})
# #         with st.chat_message("assistant"):
# #             st.markdown(assistant_text)
# #             for c in cards:
# #                 scheme_card(c)


# # def main():
# #     with st.sidebar:
# #         st.caption(f"Env: torch={'yes' if torch else 'no'} | FAISS={'yes' if FAISS_AVAILABLE else 'no'} | SK={'yes' if SK_AVAILABLE else 'no'} | ST={'yes' if ST_AVAILABLE else 'no'}")
# #     if "messages" not in st.session_state:
# #         init_state()
# #     cfg = sidebar()
# #     handle_data_ops(cfg)
# #     chat_ui(cfg)


# # if __name__ == "__main__":
# #     main()
# from __future__ import annotations

# # ---------- Robust runtime defaults (set BEFORE other imports) ----------
# import os
# # stop Streamlit from poking torch.classes
# os.environ.setdefault("STREAMLIT_SERVER_FILE_WATCHER_TYPE", "none")
# # keep inference simple and reliable on all machines
# os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")          # disable CUDA if present
# os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")  # macOS: allow CPU fallback
# os.environ.setdefault("TRANSFORMERS_NO_ADVISORY_WARNINGS", "1")

# import re
# import io
# import json
# import time
# import shutil
# import hashlib
# import textwrap
# from dataclasses import dataclass, asdict
# from typing import List, Dict, Any, Optional, Tuple
# from collections import Counter

# import requests
# from bs4 import BeautifulSoup
# from urllib.parse import urljoin, urlparse
# from urllib.robotparser import RobotFileParser

# import numpy as np
# import streamlit as st

# # ---- MUST be the first Streamlit call on the page ----
# st.set_page_config(
#     page_title="Grants Chatbot — India Schemes Finder",
#     page_icon="🪙",
#     layout="wide"
# )

# # Optional device handle (kept CPU for stability)
# try:
#     import torch  # noqa
# except Exception:
#     torch = None  # type: ignore
# TARGET_DEVICE = "cpu"

# # Optional ANN backends
# try:
#     import faiss  # type: ignore
#     FAISS_AVAILABLE = True
# except Exception:
#     FAISS_AVAILABLE = False

# try:
#     from sklearn.neighbors import NearestNeighbors
#     SK_AVAILABLE = True
# except Exception:
#     SK_AVAILABLE = False

# # Embeddings
# try:
#     from sentence_transformers import SentenceTransformer
#     ST_AVAILABLE = True
# except Exception:
#     ST_AVAILABLE = False

# from sklearn.feature_extraction.text import TfidfVectorizer
# import joblib

# # ---------- .env (load from this file’s folder explicitly) ----------
# try:
#     from dotenv import load_dotenv
#     from pathlib import Path
#     load_dotenv(dotenv_path=Path(__file__).with_name(".env"), override=True)
# except Exception:
#     pass

# # Gemini
# try:
#     import google.generativeai as genai
#     GEMINI_AVAILABLE = True
# except Exception:
#     GEMINI_AVAILABLE = False


# # ============================ Env-driven defaults ============================
# def env_list(name: str, default: str) -> List[str]:
#     raw = os.environ.get(name, default)
#     parts = []
#     for tok in raw.replace("\n", ",").split(","):
#         t = tok.strip()
#         if t:
#             parts.append(t)
#     return parts

# DEFAULT_ALLOWED_DOMAINS = env_list(
#     "ALLOWED_DOMAINS",
#     "startupindia.gov.in, msme.gov.in, sidbi.in, mygov.in, dpiit.gov.in, nrdc.in, investindia.gov.in, nsic.co.in, karnataka.gov.in, kstart.karnataka.gov.in"
# )
# DEFAULT_SEED_URLS = env_list(
#     "SEED_URLS",
#     "https://msme.gov.in/en/schemes,https://nsic.co.in/Schemes,https://www.startupindia.gov.in/content/sih/en/government-schemes.html,https://www.investindia.gov.in/team-india-blogs?field_tags_target_id=420,https://dpiit.gov.in/whats-new,https://www.mygov.in/group-issue/government-schemes/,https://www.sidbi.in/en/schemes,https://kstart.karnataka.gov.in/english"
# )
# DEFAULT_MAX_PAGES = int(os.environ.get("MAX_PAGES", "120"))
# DEFAULT_INDEX_PATH = os.environ.get("INDEX_PATH", "./data/index")
# GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")


# # ============================== Data structures =============================
# @dataclass
# class SchemeDoc:
#     id: str
#     url: str
#     title: str
#     body: str
#     state: Optional[str] = None
#     ministry: Optional[str] = None
#     sector: Optional[str] = None
#     eligibility: Optional[str] = None
#     benefits: Optional[str] = None
#     how_to_apply: Optional[str] = None
#     source: Optional[str] = None  # domain label

#     def to_text_block(self) -> str:
#         parts = [
#             f"Title: {self.title}",
#             f"URL: {self.url}",
#         ]
#         if self.state: parts.append(f"State: {self.state}")
#         if self.ministry: parts.append(f"Ministry: {self.ministry}")
#         if self.sector: parts.append(f"Sector: {self.sector}")
#         if self.eligibility: parts.append(f"Eligibility: {self.eligibility}")
#         if self.benefits: parts.append(f"Benefits: {self.benefits}")
#         if self.how_to_apply: parts.append(f"How to apply: {self.how_to_apply}")
#         parts.append("Body:\n" + self.body)
#         return "\n".join(parts)


# @dataclass
# class Chunk:
#     doc_id: str
#     chunk_id: str
#     text: str
#     url: str
#     title: str


# # ================================== Utils ===================================
# def normspace(s: str) -> str:
#     return re.sub(r"\s+", " ", s or "").strip()


# def hash_id(s: str) -> str:
#     return hashlib.sha1(s.encode("utf-8")).hexdigest()[:16]


# # Hardened headers for fewer 403s and better HTML detection
# HTTP_HEADERS = {
#     "User-Agent": (
#         "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
#         "AppleWebKit/537.36 (KHTML, like Gecko) "
#         "Chrome/124.0.0.0 Safari/537.36"
#     ),
#     "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
#     "Accept-Language": "en-IN,en;q=0.9",
#     "Connection": "keep-alive",
# }

# def safe_get(url: str, timeout: int = 25) -> Optional[requests.Response]:
#     try:
#         r = requests.get(
#             url,
#             timeout=timeout,
#             headers=HTTP_HEADERS,
#             allow_redirects=True,
#         )
#         ctype = r.headers.get("Content-Type", "")
#         if r.status_code == 200 and "text/html" in ctype.lower():
#             return r
#         return None
#     except Exception:
#         return None


# def get_robots_allowed(url: str, permissive_fallback: bool = True) -> bool:
#     """
#     Returns True if robots.txt allows fetch. If robots cannot be fetched,
#     returns permissive_fallback (True by default).
#     """
#     try:
#         parsed = urlparse(url)
#         robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
#         rp = RobotFileParser()
#         rp.set_url(robots_url)
#         rp.read()
#         return rp.can_fetch("*", url)
#     except Exception:
#         return permissive_fallback


# def extract_text_from_html(html: str) -> str:
#     soup = BeautifulSoup(html, "html.parser")
#     for tag in soup(["script", "style", "noscript", "header", "footer", "nav", "aside"]):
#         tag.extract()
#     texts = []
#     for el in soup.find_all(["h1", "h2", "h3", "h4", "p", "li", "table"]):
#         t = el.get_text(" ", strip=True)
#         if t:
#             texts.append(t)
#     return normspace("\n".join(texts))


# def guess_fields_from_text(title: str, text: str) -> Dict[str, Optional[str]]:
#     def section(patterns: List[str]) -> Optional[str]:
#         lines = text.split("\n")
#         for i, line in enumerate(lines):
#             for pat in patterns:
#                 if re.search(pat, line, flags=re.I):
#                     sec = []
#                     for j in range(i + 1, min(i + 12, len(lines))):
#                         if re.match(r"^[A-Z].{0,50}$", lines[j]):
#                             break
#                         sec.append(lines[j])
#                     out = normspace("\n".join(sec))
#                     return out or None
#         return None

#     return {
#         "eligibility": section([r"eligibility", r"who can apply", r"applicant criteria"]),
#         "benefits": section([r"benefits", r"incentive", r"support", r"funding"]),
#         "how_to_apply": section([r"how to apply", r"application process", r"steps to apply", r"procedure"]),
#         "sector": None,
#         "ministry": None,
#         "state": None,
#     }


# # ================================ Scraper ===================================
# def crawl_schemes(
#     seed_urls: List[str],
#     allowed_domains: Optional[List[str]] = None,
#     max_pages: int = 40,
#     only_keywords: Tuple[str, ...] = (),  # default: follow ALL site links
#     permissive_robots: bool = True,
# ) -> List[SchemeDoc]:
#     """
#     Small respectful crawler with diagnostics:
#     - Stays within allowed_domains (if provided)
#     - Optionally filters child links by only_keywords (empty tuple means 'no filter')
#     - Logs statuses, adds, and child enqueues to st.session_state["crawl_log"]
#     """
#     visited = set()
#     queue: List[str] = []
#     for u in seed_urls:
#         if u not in visited:
#             queue.append(u)
#             visited.add(u)

#     results: List[SchemeDoc] = []
#     pages_seen = 0
#     crawl_log: List[Dict[str, Any]] = []

#     while queue and pages_seen < max_pages:
#         url = queue.pop(0)
#         if allowed_domains:
#             netloc = urlparse(url).netloc
#             if not any(netloc.endswith(dom) for dom in allowed_domains):
#                 crawl_log.append({"url": url, "skip": "domain"})
#                 continue
#         if not get_robots_allowed(url, permissive_fallback=permissive_robots):
#             crawl_log.append({"url": url, "skip": "robots"})
#             continue

#         resp = safe_get(url)
#         status = getattr(resp, "status_code", None)
#         pages_seen += 1

#         if not resp:
#             crawl_log.append({"url": url, "status": status or "ERR", "added": False, "reason": "no_html_or_error"})
#             continue

#         html = resp.text
#         soup = BeautifulSoup(html, "html.parser")
#         title = soup.title.get_text(strip=True) if soup.title else url
#         text = extract_text_from_html(html)

#         added = False
#         # choose either URL/title heuristics to "add" as a scheme-like page
#         add_heur = (
#             re.search(r"scheme|grant|subsidy|yojana|msme|startup|entrepreneur", title, flags=re.I)
#             or re.search(r"scheme|grant|subsidy|yojana|msme", url, flags=re.I)
#         )
#         if add_heur:
#             fields = guess_fields_from_text(title, text)
#             results.append(SchemeDoc(
#                 id=hash_id(url),
#                 url=url,
#                 title=normspace(title)[:300],
#                 body=text,
#                 state=fields.get("state"),
#                 ministry=fields.get("ministry"),
#                 sector=fields.get("sector"),
#                 eligibility=fields.get("eligibility"),
#                 benefits=fields.get("benefits"),
#                 how_to_apply=fields.get("how_to_apply"),
#                 source=urlparse(url).netloc,
#             ))
#             added = True

#         # Enqueue child links (same domain; obey optional keyword filter)
#         enqueued = 0
#         for a in soup.find_all("a", href=True):
#             href = a["href"].strip()
#             child = urljoin(url, href)
#             if child.startswith(("mailto:", "tel:")):
#                 continue
#             netloc = urlparse(child).netloc
#             same_domain = (not allowed_domains) or any(netloc.endswith(dom) for dom in allowed_domains)
#             kw_ok = (not only_keywords) or any(k in child.lower() for k in only_keywords)
#             if child not in visited and same_domain and kw_ok:
#                 visited.add(child)
#                 queue.append(child)
#                 enqueued += 1

#         crawl_log.append({
#             "url": url,
#             "status": status,
#             "title": normspace(title)[:120],
#             "added": added,
#             "children_enqueued": enqueued
#         })
#         time.sleep(0.5)  # be gentle

#     # Deduplicate by URL
#     seen = set()
#     unique: List[SchemeDoc] = []
#     for d in results:
#         if d.url not in seen:
#             seen.add(d.url)
#             unique.append(d)

#     # expose the log to the UI
#     st.session_state["crawl_log"] = crawl_log
#     return unique


# # =========================== Chunking & Embeddings ==========================
# def chunk_text(s: str, max_chars: int = 900, overlap: int = 120) -> List[str]:
#     s = s or ""
#     s = re.sub(r"\s+", " ", s).strip()
#     chunks = []
#     i = 0
#     while i < len(s):
#         chunks.append(s[i:i + max_chars])
#         i += max_chars - overlap
#     return chunks


# class VectorIndex:
#     """
#     Two backends:
#       1) SentenceTransformer (MiniLM) — preferred
#       2) TF-IDF fallback — zero PyTorch, always works

#     We persist:
#       - meta.jsonl (chunks)
#       - embeddings.npy (for either backend)
#       - tfidf.pkl (only when using TF-IDF)
#       - backend.txt ("st" or "tfidf")
#     """
#     def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
#         self.model_name = model_name
#         self.model = None  # SentenceTransformer or None
#         self.backend = None  # "st" or "tfidf"
#         self.embeddings: Optional[np.ndarray] = None
#         self.meta: List[Chunk] = []
#         self.faiss_index = None
#         self.nn: Optional[NearestNeighbors] = None if SK_AVAILABLE else None
#         self.tfidf: Optional[TfidfVectorizer] = None  # only for tfidf backend

#     # ---------- ST backend ----------
#     def _try_init_st(self) -> bool:
#         if not ST_AVAILABLE:
#             return False
#         try:
#             self.model = SentenceTransformer(self.model_name, device="cpu")
#             self.backend = "st"
#             return True
#         except Exception as e:
#             st.sidebar.warning(f"SentenceTransformer failed; falling back to TF-IDF. ({e})")
#             self.model = None
#             return False

#     # ---------- TF-IDF backend ----------
#     def _init_tfidf(self):
#         self.tfidf = TfidfVectorizer(
#             ngram_range=(1, 2),
#             min_df=1,
#             max_df=0.95,
#             stop_words=None,
#             norm="l2"
#         )
#         self.backend = "tfidf"

#     def _encode_st(self, texts: List[str]) -> np.ndarray:
#         embs = self.model.encode(
#             texts, show_progress_bar=False, batch_size=64,
#             convert_to_numpy=True, normalize_embeddings=True
#         )
#         return embs.astype("float32")

#     def _fit_transform_tfidf(self, texts: List[str]) -> np.ndarray:
#         X = self.tfidf.fit_transform(texts)
#         arr = X.astype(np.float32).toarray()
#         norms = np.linalg.norm(arr, axis=1, keepdims=True) + 1e-9
#         return (arr / norms).astype("float32")

#     def _transform_tfidf(self, texts: List[str]) -> np.ndarray:
#         X = self.tfidf.transform(texts)
#         arr = X.astype(np.float32).toarray()
#         norms = np.linalg.norm(arr, axis=1, keepdims=True) + 1e-9
#         return (arr / norms).astype("float32")

#     # ---------- Build/Search ----------
#     def build(self, chunks: List[Chunk]):
#         texts = [c.text for c in chunks]
#         self.meta = chunks

#         # Prefer ST; fallback to TF-IDF
#         if self._try_init_st():
#             self.embeddings = self._encode_st(texts)
#         else:
#             self._init_tfidf()
#             self.embeddings = self._fit_transform_tfidf(texts)

#         # ANN helper
#         if FAISS_AVAILABLE and self.embeddings.shape[0] > 0:
#             idx = faiss.IndexFlatIP(self.embeddings.shape[1])
#             idx.add(self.embeddings)
#             self.faiss_index = idx
#         elif SK_AVAILABLE and self.embeddings.shape[0] > 0:
#             nn = NearestNeighbors(metric="cosine", algorithm="brute")
#             nn.fit(self.embeddings)
#             self.nn = nn

#     def search(self, query: str, k: int = 5) -> List[Tuple[float, Chunk]]:
#         if self.embeddings is None or len(self.meta) == 0:
#             return []

#         if self.backend == "st":
#             q = self._encode_st([query])
#         else:
#             q = self._transform_tfidf([query])

#         if self.faiss_index is not None:
#             D, I = self.faiss_index.search(q, min(k, len(self.meta)))
#             scores = D[0].tolist()
#             idxs = I[0].tolist()
#         elif self.nn is not None:
#             distances, idxs = self.nn.kneighbors(q, n_neighbors=min(k, len(self.meta)))
#             scores = [1.0 - float(d) for d in distances[0]]
#             idxs = idxs[0].tolist()
#         else:
#             sims = (self.embeddings @ q[0]).tolist()
#             idxs = np.argsort(sims)[::-1][:k].tolist()
#             scores = [sims[i] for i in idxs]
#         return [(float(score), self.meta[i]) for score, i in zip(scores, idxs)]

#     # ---------- Persistence ----------
#     def save(self, path: str):
#         os.makedirs(path, exist_ok=True)
#         meta_path = os.path.join(path, "meta.jsonl")
#         npy_path = os.path.join(path, "embeddings.npy")
#         backend_path = os.path.join(path, "backend.txt")
#         with open(meta_path, "w", encoding="utf-8") as f:
#             for m in self.meta:
#                 f.write(json.dumps({
#                     "doc_id": m.doc_id,
#                     "chunk_id": m.chunk_id,
#                     "text": m.text,
#                     "url": m.url,
#                     "title": m.title,
#                 }, ensure_ascii=False) + "\n")
#         if self.embeddings is not None:
#             np.save(npy_path, self.embeddings)
#         with open(backend_path, "w", encoding="utf-8") as f:
#             f.write(self.backend or "st")
#         if self.backend == "tfidf" and self.tfidf is not None:
#             joblib.dump(self.tfidf, os.path.join(path, "tfidf.pkl"))

#     def load(self, path: str):
#         meta_path = os.path.join(path, "meta.jsonl")
#         npy_path = os.path.join(path, "embeddings.npy")
#         backend_path = os.path.join(path, "backend.txt")
#         if not (os.path.exists(meta_path) and os.path.exists(npy_path)):
#             raise FileNotFoundError("Index files not found")
#         meta: List[Chunk] = []
#         with open(meta_path, "r", encoding="utf-8") as f:
#             for line in f:
#                 obj = json.loads(line)
#                 meta.append(Chunk(**obj))
#         self.meta = meta
#         self.embeddings = np.load(npy_path)

#         backend = "st"
#         if os.path.exists(backend_path):
#             backend = open(backend_path, "r", encoding="utf-8").read().strip()
#         self.backend = backend

#         if backend == "st":
#             if not self._try_init_st():
#                 st.sidebar.warning("Saved index used ST, but ST init failed now. Falling back approximately.")
#                 self._init_tfidf()
#                 texts = [c.text for c in self.meta]
#                 _ = self._fit_transform_tfidf(texts)
#         else:
#             tfidf_path = os.path.join(path, "tfidf.pkl")
#             if os.path.exists(tfidf_path):
#                 self.tfidf = joblib.load(tfidf_path)
#             else:
#                 self._init_tfidf()
#                 texts = [c.text for c in self.meta]
#                 _ = self._fit_transform_tfidf(texts)

#         if FAISS_AVAILABLE and self.embeddings.shape[0] > 0:
#             idx = faiss.IndexFlatIP(self.embeddings.shape[1])
#             idx.add(self.embeddings.astype("float32"))
#             self.faiss_index = idx
#         elif SK_AVAILABLE and self.embeddings.shape[0] > 0:
#             nn = NearestNeighbors(metric="cosine", algorithm="brute")
#             nn.fit(self.embeddings)
#             self.nn = nn


# # ============================== Gemini summarize ============================
# def configure_gemini(api_key: Optional[str]):
#     if not GEMINI_AVAILABLE:
#         raise RuntimeError("google-generativeai package not installed. See requirements.txt")
#     key = api_key or os.environ.get("GOOGLE_API_KEY")
#     if not key:
#         raise RuntimeError("Missing Google API key. Set GOOGLE_API_KEY or provide in sidebar.")
#     genai.configure(api_key=key)


# def gemini_summarize(user_query: str, chunk: Chunk, full_doc: Optional[SchemeDoc] = None) -> Dict[str, Any]:
#     system = textwrap.dedent(
#         """
#         You are a grants analyst for Indian government schemes. Summarize the scheme factually and concisely for a startup/SME founder.
#         Always produce strict JSON with these fields:
#         - scheme_title
#         - official_url
#         - fit_reason (1-3 bullet-like sentences)
#         - what_it_offers (bullets)
#         - eligibility (bullets)
#         - how_to_apply (bullets)
#         - key_dates (bullets, if any)
#         - risks_or_caveats (bullets)
#         - relevance_score (0-100)
#         - source_snippet (<= 600 chars from provided text)

#         Rules:
#         - Base the answer ONLY on the provided text. If unsure, write "Unknown".
#         - Keep bullets compact; no markdown.
#         - Prefer figures/amounts/dates that appear in text; else "Unknown".
#         - Relevance should reflect how well the scheme matches the user's described needs.
#         """
#     )
#     context_parts = [f"[CHUNK_TITLE] {chunk.title}", f"[CHUNK_URL] {chunk.url}", f"[CHUNK_TEXT]\n{chunk.text}"]
#     if full_doc:
#         context_parts.append("[DOC_FIELDS]\n" + json.dumps({
#             "eligibility": full_doc.eligibility,
#             "benefits": full_doc.benefits,
#             "how_to_apply": full_doc.how_to_apply,
#             "sector": full_doc.sector,
#             "state": full_doc.state,
#             "ministry": full_doc.ministry,
#         }, ensure_ascii=False))

#     prompt = system + "\n\n" + "\n\n".join(context_parts) + "\n\n" + f"[USER_NEEDS]\n{user_query}"
#     model = genai.GenerativeModel(GEMINI_MODEL)
#     resp = model.generate_content(prompt)
#     text = resp.text or "{}"
#     try:
#         m = re.search(r"\{[\s\S]*\}", text)
#         if m:
#             text = m.group(0)
#         data = json.loads(text)
#     except Exception:
#         data = {
#             "scheme_title": chunk.title,
#             "official_url": chunk.url,
#             "fit_reason": "Model could not parse JSON; showing fallback.",
#             "what_it_offers": [],
#             "eligibility": [],
#             "how_to_apply": [],
#             "key_dates": [],
#             "risks_or_caveats": [],
#             "relevance_score": 0,
#             "source_snippet": chunk.text[:600],
#         }
#     return data


# # ======================= Bullet normalization helpers =======================
# def _listify(x):
#     """Coerce Gemini outputs to clean bullet lists."""
#     if x is None:
#         return []
#     if isinstance(x, (list, tuple)):
#         return [str(i).strip() for i in x if str(i).strip()]
#     if isinstance(x, str):
#         s = x.strip()
#         # If it contains newlines or • bullets, split on them.
#         if "\n" in s or "•" in s:
#             parts = [p.strip("•-–— ").strip() for p in re.split(r"[\n\r•]+", s) if p.strip()]
#             # If we accidentally split letters (tons of 1-char tokens), join them back.
#             if parts and sum(1 for p in parts if len(p) == 1) > len(parts) // 2:
#                 return ["".join(parts)]
#             return parts
#         return [s]
#     return [str(x).strip()]

# def _normalize_summary(d):
#     """Make sure all list-y fields are real lists; strip empties."""
#     for key in ["what_it_offers", "eligibility", "how_to_apply", "key_dates", "risks_or_caveats"]:
#         d[key] = _listify(d.get(key))
#     if isinstance(d.get("fit_reason"), str):
#         d["fit_reason"] = " ".join(d["fit_reason"].split())
#     return d


# # ============================== Build from docs =============================
# def build_index_from_docs(docs: List[SchemeDoc]) -> "VectorIndex":
#     chunks: List[Chunk] = []
#     for d in docs:
#         priority = "\n".join(filter(None, [d.eligibility, d.benefits, d.how_to_apply]))
#         base = (priority + "\n\n" + d.to_text_block()).strip()
#         for i, ch in enumerate(chunk_text(base)):
#             chunks.append(Chunk(doc_id=d.id, chunk_id=f"{d.id}_{i}", text=ch, url=d.url, title=d.title))
#     index = VectorIndex()
#     index.build(chunks)
#     return index


# # ================================ Demo docs =================================
# DEMO_DOCS = [
#     SchemeDoc(
#         id="demo1",
#         url="https://example.org/demo/women-entrepreneur-support",
#         title="DEMO — Women Entrepreneur Support Scheme",
#         body="Demo content: grant-style support for women-led startups at MVP stage. Benefits may include seed assistance and application mentoring. Use for testing only.",
#         state="Karnataka",
#         ministry="Demo Ministry",
#         sector="D2C, Sustainable",
#         eligibility="Women-led startup; MSME registration; MVP ready.",
#         benefits="Seed support; mentorship; possible interest subvention (demo).",
#         how_to_apply="Apply on official portal; submit pitch deck and KYC (demo).",
#         source="example.org",
#     ),
#     SchemeDoc(
#         id="demo2",
#         url="https://example.org/demo/green-products-innovation",
#         title="DEMO — Green Products Innovation Program",
#         body="Demo content: supports eco-friendly products and sustainable materials. Can include prototype grants. Use for testing only.",
#         state="Pan-India",
#         ministry="Demo Innovation Dept",
#         sector="Sustainability",
#         eligibility="Early-stage startups building eco-friendly products.",
#         benefits="Prototype grant up to a demo amount; accelerator access.",
#         how_to_apply="Portal application with problem statement and BOM (demo).",
#         source="example.org",
#     ),
#     SchemeDoc(
#         id="demo3",
#         url="https://example.org/demo/msme-market-access",
#         title="DEMO — MSME Market Access Program",
#         body="Demo content: assistance for trade fairs, e-commerce onboarding, and branding. Use for testing only.",
#         state="Pan-India",
#         ministry="Demo MSME Dept",
#         sector="MSME",
#         eligibility="Registered MSMEs with GSTIN.",
#         benefits="Reimbursement for marketing events; listing support (demo).",
#         how_to_apply="Fill application; upload invoices and GST certificate (demo).",
#         source="example.org",
#     ),
# ]


# # ============================== Autoload index ==============================
# def try_autoload_index(index_path: str) -> bool:
#     meta = os.path.join(index_path, "meta.jsonl")
#     embs = os.path.join(index_path, "embeddings.npy")
#     if os.path.exists(meta) and os.path.exists(embs):
#         try:
#             idx = VectorIndex()
#             idx.load(index_path)
#             st.session_state["index"] = idx
#             # optional doc cache
#             possible_meta_docs = os.path.join(index_path, "..", "index_meta_docs.jsonl")
#             docs_cache: Dict[str, SchemeDoc] = {}
#             if os.path.exists(possible_meta_docs):
#                 with open(possible_meta_docs, "r", encoding="utf-8") as f:
#                     for line in f:
#                         d = SchemeDoc(**json.loads(line))
#                         docs_cache[d.id] = d
#             if docs_cache:
#                 st.session_state["docs"] = docs_cache
#             st.sidebar.success(f"Auto-loaded index ({idx.backend}).")
#             return True
#         except Exception as e:
#             st.sidebar.error(f"Autoload failed: {e}")
#     return False


# # ================================ Streamlit UI ==============================
# def init_state():
#     if "messages" not in st.session_state:
#         st.session_state["messages"] = []
#     if "index" not in st.session_state:
#         st.session_state["index"] = None
#     if "docs" not in st.session_state:
#         st.session_state["docs"] = {}


# def index_overview():
#     idx = st.session_state.get("index")
#     docs_map: Dict[str, SchemeDoc] = st.session_state.get("docs", {})
#     with st.sidebar.expander("Index overview", expanded=True):
#         if idx is None:
#             st.write("No index loaded.")
#             return
#         n_chunks = len(getattr(idx, "meta", []))
#         if docs_map:
#             n_docs = len(docs_map)
#             domains = Counter([d.source or urlparse(d.url).netloc for d in docs_map.values()])
#         else:
#             # derive doc count from chunk doc_ids if needed
#             doc_ids = set(c.doc_id for c in idx.meta)
#             n_docs = len(doc_ids)
#             domains = Counter(urlparse(c.url).netloc for c in idx.meta[:500])
#         st.write({"backend": idx.backend, "docs": n_docs, "chunks": n_chunks})
#         for dom, cnt in domains.most_common(10):
#             st.write(f"{dom}: {cnt}")


# def sidebar():
#     st.sidebar.header("⚙️ Settings")
#     api_key = st.sidebar.text_input("Google API Key (Gemini)", value=os.environ.get("GOOGLE_API_KEY", ""), type="password")
#     if (api_key or os.environ.get("GOOGLE_API_KEY")):
#         loaded = api_key or os.environ.get("GOOGLE_API_KEY")
#         masked = loaded[:4] + "…" + loaded[-4:]
#         st.sidebar.caption(f"Using key: {masked}")
#     else:
#         st.sidebar.warning("No GOOGLE_API_KEY found yet.")

#     st.sidebar.subheader("📚 Data")
#     seeds_input = st.sidebar.text_area("Seed URLs (one per line)", value="\n".join(DEFAULT_SEED_URLS), height=160)
#     allowed_domains = st.sidebar.text_input("Allowed domains (comma-separated)", value=", ".join(DEFAULT_ALLOWED_DOMAINS))
#     max_pages = st.sidebar.slider("Max pages to crawl", 10, 300, int(DEFAULT_MAX_PAGES))
#     # crawler tuning
#     permissive_robots = st.sidebar.checkbox("Permissive robots fallback (crawl even if robots.txt not reachable)", value=True)
#     url_keyword_csv = st.sidebar.text_input("URL keyword filter (comma; leave blank for ALL links)", value="")

#     do_crawl = st.sidebar.button("Seed crawl & build index")

#     st.sidebar.markdown("---")
#     st.sidebar.markdown("**Or upload CSV/JSONL** with columns at least: title, url, body")
#     up = st.sidebar.file_uploader("Upload CSV or JSONL", type=["csv", "jsonl", "json"])
#     build_from_upload = st.sidebar.button("Build index from upload")

#     st.sidebar.markdown("---")
#     persist = st.sidebar.checkbox(f"Persist index to {DEFAULT_INDEX_PATH}", value=True)
#     disable_autoload = st.sidebar.checkbox("Disable autoload existing index", value=True)
#     load_existing = st.sidebar.button("Load existing index")
#     clear_session_idx = st.sidebar.button("Clear session index")
#     delete_disk_idx = st.sidebar.button("Delete on-disk index")

#     st.sidebar.markdown("---")
#     demo_mode = st.sidebar.checkbox("Enable Demo mode (load sample schemes if no index)", value=False)

#     st.sidebar.markdown("---")
#     test_url = st.sidebar.text_input("Test a single URL (fetch & add)")
#     test_fetch_add = st.sidebar.button("Fetch & add URL to index")

#     # Index overview live
#     index_overview()

#     # Emergency: write a demo index to disk so loading works without network
#     if st.sidebar.button("Force-build DEMO index to disk"):
#         demo_docs = DEMO_DOCS
#         idx = build_index_from_docs(demo_docs)
#         os.makedirs(DEFAULT_INDEX_PATH, exist_ok=True)
#         idx.save(DEFAULT_INDEX_PATH)
#         # also write doc cache
#         meta_path = os.path.join(DEFAULT_INDEX_PATH, "..", "index_meta_docs.jsonl")
#         with open(meta_path, "w", encoding="utf-8") as f:
#             for d in demo_docs:
#                 f.write(json.dumps(asdict(d), ensure_ascii=False) + "\n")
#         st.sidebar.success(f"Demo index saved to {DEFAULT_INDEX_PATH}. Click 'Load existing index'.")

#     only_keywords = tuple(k.strip().lower() for k in url_keyword_csv.split(",") if k.strip()) if url_keyword_csv.strip() else tuple()

#     return {
#         "api_key": (api_key.strip() or None),
#         "seeds": [s.strip() for s in seeds_input.splitlines() if s.strip()],
#         "allowed_domains": [d.strip() for d in allowed_domains.split(",") if d.strip()],
#         "max_pages": max_pages,
#         "permissive_robots": permissive_robots,
#         "only_keywords": only_keywords,
#         "do_crawl": do_crawl,
#         "upload": up,
#         "build_from_upload": build_from_upload,
#         "persist": persist,
#         "load_existing": load_existing,
#         "disable_autoload": disable_autoload,
#         "clear_session_idx": clear_session_idx,
#         "delete_disk_idx": delete_disk_idx,
#         "index_path": DEFAULT_INDEX_PATH,
#         "demo_mode": demo_mode,
#         "test_url": test_url.strip(),
#         "test_fetch_add": test_fetch_add,
#     }


# def load_docs_from_upload(file) -> List[SchemeDoc]:
#     name = file.name.lower()
#     data: List[Dict[str, Any]] = []
#     if name.endswith(".csv"):
#         import pandas as pd
#         df = pd.read_csv(file)
#         data = df.to_dict(orient="records")
#     elif name.endswith(".jsonl"):
#         data = [json.loads(line) for line in io.TextIOWrapper(file, encoding="utf-8")]  # type: ignore
#     else:  # .json
#         data = json.load(file)

#     docs: List[SchemeDoc] = []
#     for r in data:
#         title = normspace(str(r.get("title") or r.get("name") or "Untitled"))
#         url = str(r.get("url") or r.get("link") or "")
#         body = normspace(str(r.get("body") or r.get("text") or ""))
#         if not (title and url and body):
#             continue
#         d = SchemeDoc(
#             id=hash_id(url), url=url, title=title, body=body,
#             state=r.get("state"), ministry=r.get("ministry"), sector=r.get("sector"),
#             eligibility=r.get("eligibility"), benefits=r.get("benefits"), how_to_apply=r.get("how_to_apply"),
#             source=urlparse(url).netloc,
#         )
#         docs.append(d)
#     return docs


# def handle_data_ops(cfg):
#     # Clear session index
#     if cfg["clear_session_idx"]:
#         st.session_state["index"] = None
#         st.session_state["docs"] = {}
#         st.sidebar.success("Session index cleared.")

#     # Delete on-disk index
#     if cfg["delete_disk_idx"]:
#         try:
#             if os.path.exists(cfg["index_path"]):
#                 shutil.rmtree(cfg["index_path"])
#                 st.sidebar.success(f"Deleted on-disk index at {cfg['index_path']}.")
#             else:
#                 st.sidebar.info("No on-disk index found.")
#         except Exception as e:
#             st.sidebar.error(f"Delete failed: {e}")

#     # Try autoload first (if nothing in session) and not disabled
#     if st.session_state.get("index") is None and not cfg["disable_autoload"]:
#         try_autoload_index(cfg["index_path"])

#     # Load existing index (manual)
#     if cfg["load_existing"]:
#         try:
#             idx = VectorIndex()
#             idx.load(cfg["index_path"])
#             st.session_state["index"] = idx
#             meta_path = os.path.join(cfg["index_path"], "..", "index_meta_docs.jsonl")
#             docs_cache: Dict[str, SchemeDoc] = {}
#             if os.path.exists(meta_path):
#                 with open(meta_path, "r", encoding="utf-8") as f:
#                     for line in f:
#                         d = SchemeDoc(**json.loads(line))
#                         docs_cache[d.id] = d
#             st.session_state["docs"] = docs_cache
#             st.sidebar.success(f"Loaded existing index ({idx.backend}).")
#         except Exception as e:
#             st.sidebar.error(f"Failed to load index: {e}")

#     # Build from upload
#     if cfg["build_from_upload"] and cfg["upload"] is not None:
#         try:
#             docs = load_docs_from_upload(cfg["upload"])
#             if not docs:
#                 st.sidebar.warning("No valid rows found in uploaded file.")
#                 return
#             idx = build_index_from_docs(docs)
#             st.session_state["index"] = idx
#             st.session_state["docs"] = {d.id: d for d in docs}
#             if cfg["persist"]:
#                 os.makedirs(cfg["index_path"], exist_ok=True)
#                 idx.save(cfg["index_path"])
#                 meta_path = os.path.join(cfg["index_path"], "..", "index_meta_docs.jsonl")
#                 with open(meta_path, "w", encoding="utf-8") as f:
#                     for d in docs:
#                         f.write(json.dumps(asdict(d), ensure_ascii=False) + "\n")
#             st.sidebar.success(f"Indexed {len(docs)} documents ({idx.backend}).")
#         except Exception as e:
#             st.sidebar.error(f"Upload/index error: {e}")

#     # Crawl & build
#     if cfg["do_crawl"]:
#         try:
#             with st.spinner("Crawling… This is a small, respectful crawl."):
#                 docs = crawl_schemes(
#                     cfg["seeds"],
#                     cfg["allowed_domains"],
#                     cfg["max_pages"],
#                     only_keywords=cfg["only_keywords"],
#                     permissive_robots=cfg["permissive_robots"],
#                 )
#             st.sidebar.info(f"Scraped {len(docs)} scheme-like pages.")

#             # Show diagnostic crawl log
#             log = st.session_state.get("crawl_log", [])
#             with st.sidebar.expander("Crawl report", expanded=True):
#                 if not log:
#                     st.write("No crawl log.")
#                 else:
#                     # Show last ~40 entries
#                     for row in log[-40:]:
#                         st.write(row)

#             if not docs:
#                 st.sidebar.warning("No usable pages added. Try clearing URL keyword filter, raising Max pages, or using 'Test a single URL'.")
#                 return
#             idx = build_index_from_docs(docs)
#             st.session_state["index"] = idx
#             st.session_state["docs"] = {d.id: d for d in docs}
#             if cfg["persist"]:
#                 os.makedirs(cfg["index_path"], exist_ok=True)
#                 idx.save(cfg["index_path"])
#                 meta_path = os.path.join(cfg["index_path"], "..", "index_meta_docs.jsonl")
#                 with open(meta_path, "w", encoding="utf-8") as f:
#                     for d in docs:
#                         f.write(json.dumps(asdict(d), ensure_ascii=False) + "\n")
#             st.sidebar.success(f"Index built and saved ({idx.backend}).")
#         except Exception as e:
#             st.sidebar.error(f"Crawl/index error: {e}")

#     # Test one URL: fetch and add to index
#     if cfg["test_fetch_add"] and cfg["test_url"]:
#         try:
#             u = cfg["test_url"]
#             r = safe_get(u)
#             if not r:
#                 st.sidebar.error("Fetch failed or not HTML.")
#             else:
#                 html = r.text
#                 title = BeautifulSoup(html, "html.parser").title
#                 title = title.get_text(strip=True) if title else u
#                 text = extract_text_from_html(html)
#                 fields = guess_fields_from_text(title, text)
#                 d = SchemeDoc(
#                     id=hash_id(u),
#                     url=u,
#                     title=normspace(title)[:300],
#                     body=text,
#                     state=fields.get("state"),
#                     ministry=fields.get("ministry"),
#                     sector=fields.get("sector"),
#                     eligibility=fields.get("eligibility"),
#                     benefits=fields.get("benefits"),
#                     how_to_apply=fields.get("how_to_apply"),
#                     source=urlparse(u).netloc,
#                 )
#                 # merge with existing docs in session (if any)
#                 docs_map: Dict[str, SchemeDoc] = st.session_state.get("docs", {})
#                 docs_map[d.id] = d
#                 st.session_state["docs"] = docs_map
#                 idx = build_index_from_docs(list(docs_map.values()))
#                 st.session_state["index"] = idx
#                 if cfg["persist"]:
#                     os.makedirs(cfg["index_path"], exist_ok=True)
#                     idx.save(cfg["index_path"])
#                     meta_path = os.path.join(cfg["index_path"], "..", "index_meta_docs.jsonl")
#                     with open(meta_path, "w", encoding="utf-8") as f:
#                         for doc in docs_map.values():
#                             f.write(json.dumps(asdict(doc), ensure_ascii=False) + "\n")
#                 st.sidebar.success(f"Added 1 URL and rebuilt index ({idx.backend}).")
#         except Exception as e:
#             st.sidebar.error(f"Test URL error: {e}")


# def scheme_card(summary: Dict[str, Any]):
#     title = summary.get("scheme_title") or "Untitled Scheme"
#     url = summary.get("official_url") or ""
#     score = summary.get("relevance_score", 0)
#     fit = summary.get("fit_reason")

#     # ALWAYS listify
#     offers  = _listify(summary.get("what_it_offers"))
#     elig    = _listify(summary.get("eligibility"))
#     apply   = _listify(summary.get("how_to_apply"))
#     dates   = _listify(summary.get("key_dates"))
#     caveats = _listify(summary.get("risks_or_caveats"))

#     with st.container(border=True):
#         st.markdown(f"### {title}")
#         if url:
#             st.markdown(f"**Official link:** [{url}]({url})")
#         st.markdown(f"**Match score:** {int(score)} / 100")
#         if fit:
#             st.markdown("**Why this fits your need**")
#             st.write(fit)
#         if offers:
#             st.markdown("**What it offers**")
#             for x in offers:
#                 st.write(f"• {x}")
#         if elig:
#             st.markdown("**Eligibility**")
#             for x in elig:
#                 st.write(f"• {x}")
#         if apply:
#             st.markdown("**How to apply**")
#             for x in apply:
#                 st.write(f"• {x}")
#         if dates:
#             st.markdown("**Important dates**")
#             for x in dates:
#                 st.write(f"• {x}")
#         if caveats:
#             st.markdown("**Caveats**")
#             for x in caveats:
#                 st.write(f"• {x}")


# def chat_ui(cfg):
#     st.title("Grants Chatbot — India Schemes Finder")
#     st.caption("Describe your business and the grants/schemes you’re seeking. We’ll suggest matches and summarize how to avail them.")

#     # Demo mode: in-memory index if none present
#     if st.session_state.get("index") is None and cfg.get("demo_mode"):
#         st.info("Demo mode enabled — loading sample schemes so you can try queries right away.")
#         idx = build_index_from_docs(DEMO_DOCS)
#         st.session_state["index"] = idx
#         st.session_state["docs"] = {d.id: d for d in DEMO_DOCS}

#     for msg in st.session_state["messages"]:
#         with st.chat_message(msg["role"]):
#             st.markdown(msg["content"])
#             if msg.get("cards"):
#                 for c in msg["cards"]:
#                     scheme_card(c)

#     user_input = st.chat_input("Tell me about your business and the grants you want…")
#     if user_input:
#         st.session_state["messages"].append({"role": "user", "content": user_input})
#         with st.chat_message("user"):
#             st.markdown(user_input)

#         idx: Optional[VectorIndex] = st.session_state.get("index")
#         if idx is None:
#             with st.chat_message("assistant"):
#                 st.warning("Please build or load an index first (see sidebar).")
#             return

#         st.caption(f"Retrieval backend: **{idx.backend or 'st'}**")

#         hits = idx.search(user_input, k=6)
#         top_hits = hits[:3]
#         docs_map: Dict[str, SchemeDoc] = st.session_state.get("docs", {})

#         cards = []
#         try:
#             configure_gemini(cfg["api_key"])
#             for score, ch in top_hits:
#                 full = docs_map.get(ch.doc_id)
#                 s = gemini_summarize(user_input, ch, full)
#                 s = _normalize_summary(s)  # normalize bullets
#                 if not s.get("scheme_title"): s["scheme_title"] = ch.title
#                 if not s.get("official_url"): s["official_url"] = ch.url
#                 if "relevance_score" not in s or s["relevance_score"] is None:
#                     s["relevance_score"] = int(score * 100)
#                 cards.append(s)
#         except Exception as e:
#             st.error(f"Gemini error: {e}")  # show actual cause
#             for score, ch in top_hits:
#                 s = {
#                     "scheme_title": ch.title,
#                     "official_url": ch.url,
#                     "fit_reason": f"(Gemini unavailable) {e}",
#                     "what_it_offers": [],
#                     "eligibility": [],
#                     "how_to_apply": [],
#                     "key_dates": [],
#                     "risks_or_caveats": [],
#                     "relevance_score": int(score * 100),
#                     "source_snippet": ch.text[:600],
#                 }
#                 cards.append(_normalize_summary(s))

#         assistant_text = "Here are the top schemes I found. Want me to refine by state, stage (idea/MVP/scale), or sector (agri, EV, SaaS, etc.)?"
#         st.session_state["messages"].append({"role": "assistant", "content": assistant_text, "cards": cards})
#         with st.chat_message("assistant"):
#             st.markdown(assistant_text)
#             for c in cards:
#                 scheme_card(c)


# def main():
#     with st.sidebar:
#         st.caption(f"Env: torch={'yes' if torch else 'no'} | FAISS={'yes' if FAISS_AVAILABLE else 'no'} | SK={'yes' if SK_AVAILABLE else 'no'} | ST={'yes' if ST_AVAILABLE else 'no'}")
#     if "messages" not in st.session_state:
#         init_state()
#     cfg = sidebar()
#     handle_data_ops(cfg)
#     chat_ui(cfg)


# if __name__ == "__main__":
#     main()
from __future__ import annotations

# ---------- Robust runtime defaults (set BEFORE other imports) ----------
import os
# stop Streamlit from poking torch.classes
os.environ.setdefault("STREAMLIT_SERVER_FILE_WATCHER_TYPE", "none")
# keep inference simple and reliable on all machines
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")          # disable CUDA if present
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")  # macOS: allow CPU fallback
os.environ.setdefault("TRANSFORMERS_NO_ADVISORY_WARNINGS", "1")

import re
import io
import json
import time
import shutil
import hashlib
import textwrap
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional, Tuple
from collections import Counter

import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import numpy as np
import streamlit as st

# ---- MUST be the first Streamlit call on the page ----
st.set_page_config(
    page_title="Grants Chatbot — India Schemes Finder",
    page_icon="🪙",
    layout="wide"
)

# -------------------- Auto-load toggle --------------------
AUTOLOAD_INDEX = os.getenv("AUTOLOAD_INDEX", "1") == "1"

# Optional device handle (kept CPU for stability)
try:
    import torch  # noqa
except Exception:
    torch = None  # type: ignore
TARGET_DEVICE = "cpu"

# Optional ANN backends
try:
    import faiss  # type: ignore
    FAISS_AVAILABLE = True
except Exception:
    FAISS_AVAILABLE = False

try:
    from sklearn.neighbors import NearestNeighbors
    SK_AVAILABLE = True
except Exception:
    SK_AVAILABLE = False

# Embeddings
try:
    from sentence_transformers import SentenceTransformer
    ST_AVAILABLE = True
except Exception:
    ST_AVAILABLE = False

from sklearn.feature_extraction.text import TfidfVectorizer
import joblib

# ---------- .env (load from this file’s folder explicitly) ----------
try:
    from dotenv import load_dotenv
    from pathlib import Path
    load_dotenv(dotenv_path=Path(__file__).with_name(".env"), override=True)
except Exception:
    pass

# Gemini
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except Exception:
    GEMINI_AVAILABLE = False


# ============================ Env-driven defaults ============================
def env_list(name: str, default: str) -> List[str]:
    raw = os.environ.get(name, default)
    parts = []
    for tok in raw.replace("\n", ",").split(","):
        t = tok.strip()
        if t:
            parts.append(t)
    return parts

DEFAULT_ALLOWED_DOMAINS = env_list(
    "ALLOWED_DOMAINS",
    "startupindia.gov.in, msme.gov.in, sidbi.in, mygov.in, dpiit.gov.in, nrdc.in, investindia.gov.in, nsic.co.in, karnataka.gov.in, kstart.karnataka.gov.in"
)
DEFAULT_SEED_URLS = env_list(
    "SEED_URLS",
    "https://msme.gov.in/en/schemes,https://nsic.co.in/Schemes,https://www.sidbi.in/en/schemes,https://www.startupindia.gov.in/content/sih/en/government-schemes.html,https://dpiit.gov.in/whats-new,https://www.mygov.in/group-issue/government-schemes/"
)
DEFAULT_MAX_PAGES = int(os.environ.get("MAX_PAGES", "120"))
DEFAULT_INDEX_PATH = os.environ.get("INDEX_PATH", "./data/index")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")


# ============================== Data structures =============================
@dataclass
class SchemeDoc:
    id: str
    url: str
    title: str
    body: str
    state: Optional[str] = None
    ministry: Optional[str] = None
    sector: Optional[str] = None
    eligibility: Optional[str] = None
    benefits: Optional[str] = None
    how_to_apply: Optional[str] = None
    source: Optional[str] = None  # domain label

    def to_text_block(self) -> str:
        parts = [
            f"Title: {self.title}",
            f"URL: {self.url}",
        ]
        if self.state: parts.append(f"State: {self.state}")
        if self.ministry: parts.append(f"Ministry: {self.ministry}")
        if self.sector: parts.append(f"Sector: {self.sector}")
        if self.eligibility: parts.append(f"Eligibility: {self.eligibility}")
        if self.benefits: parts.append(f"Benefits: {self.benefits}")
        if self.how_to_apply: parts.append(f"How to apply: {self.how_to_apply}")
        parts.append("Body:\n" + self.body)
        return "\n".join(parts)


@dataclass
class Chunk:
    doc_id: str
    chunk_id: str
    text: str
    url: str
    title: str


# ================================== Utils ===================================
def normspace(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def hash_id(s: str) -> str:
    return hashlib.sha1(s.encode("utf-8")).hexdigest()[:16]


# Hardened headers for fewer 403s and better HTML detection
HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-IN,en;q=0.9",
    "Connection": "keep-alive",
}

def safe_get(url: str, timeout: int = 25) -> Optional[requests.Response]:
    try:
        r = requests.get(
            url,
            timeout=timeout,
            headers=HTTP_HEADERS,
            allow_redirects=True,
        )
        ctype = r.headers.get("Content-Type", "")
        if r.status_code == 200 and "text/html" in ctype.lower():
            return r
        return None
    except Exception:
        return None


def get_robots_allowed(url: str, permissive_fallback: bool = True) -> bool:
    try:
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        rp = RobotFileParser()
        rp.set_url(robots_url)
        rp.read()
        return rp.can_fetch("*", url)
    except Exception:
        return permissive_fallback


def extract_text_from_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "header", "footer", "nav", "aside"]):
        tag.extract()
    texts = []
    for el in soup.find_all(["h1", "h2", "h3", "h4", "p", "li", "table"]):
        t = el.get_text(" ", strip=True)
        if t:
            texts.append(t)
    return normspace("\n".join(texts))


def guess_fields_from_text(title: str, text: str) -> Dict[str, Optional[str]]:
    def section(patterns: List[str]) -> Optional[str]:
        lines = text.split("\n")
        for i, line in enumerate(lines):
            for pat in patterns:
                if re.search(pat, line, flags=re.I):
                    sec = []
                    for j in range(i + 1, min(i + 12, len(lines))):
                        if re.match(r"^[A-Z].{0,50}$", lines[j]):
                            break
                        sec.append(lines[j])
                    out = normspace("\n".join(sec))
                    return out or None
        return None

    return {
        "eligibility": section([r"eligibility", r"who can apply", r"applicant criteria"]),
        "benefits": section([r"benefits", r"incentive", r"support", r"funding"]),
        "how_to_apply": section([r"how to apply", r"application process", r"steps to apply", r"procedure"]),
        "sector": None,
        "ministry": None,
        "state": None,
    }


# ================================ Scraper ===================================
def crawl_schemes(
    seed_urls: List[str],
    allowed_domains: Optional[List[str]] = None,
    max_pages: int = 40,
    only_keywords: Tuple[str, ...] = (),  # default: follow ALL site links
    permissive_robots: bool = True,
) -> List[SchemeDoc]:
    """
    Small respectful crawler with diagnostics.
    """
    visited = set()
    queue: List[str] = []
    for u in seed_urls:
        if u not in visited:
            queue.append(u)
            visited.add(u)

    results: List[SchemeDoc] = []
    pages_seen = 0
    crawl_log: List[Dict[str, Any]] = []

    while queue and pages_seen < max_pages:
        url = queue.pop(0)
        if allowed_domains:
            netloc = urlparse(url).netloc
            if not any(netloc.endswith(dom) for dom in allowed_domains):
                crawl_log.append({"url": url, "skip": "domain"})
                continue
        if not get_robots_allowed(url, permissive_fallback=permissive_robots):
            crawl_log.append({"url": url, "skip": "robots"})
            continue

        resp = safe_get(url)
        status = getattr(resp, "status_code", None)
        pages_seen += 1

        if not resp:
            crawl_log.append({"url": url, "status": status or "ERR", "added": False, "reason": "no_html_or_error"})
            continue

        html = resp.text
        soup = BeautifulSoup(html, "html.parser")
        title = soup.title.get_text(strip=True) if soup.title else url
        text = extract_text_from_html(html)

        added = False
        add_heur = (
            re.search(r"scheme|grant|subsidy|yojana|msme|startup|entrepreneur", title, flags=re.I)
            or re.search(r"scheme|grant|subsidy|yojana|msme", url, flags=re.I)
        )
        if add_heur:
            fields = guess_fields_from_text(title, text)
            results.append(SchemeDoc(
                id=hash_id(url),
                url=url,
                title=normspace(title)[:300],
                body=text,
                state=fields.get("state"),
                ministry=fields.get("ministry"),
                sector=fields.get("sector"),
                eligibility=fields.get("eligibility"),
                benefits=fields.get("benefits"),
                how_to_apply=fields.get("how_to_apply"),
                source=urlparse(url).netloc,
            ))
            added = True

        enqueued = 0
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            child = urljoin(url, href)
            if child.startswith(("mailto:", "tel:")):
                continue
            netloc = urlparse(child).netloc
            same_domain = (not allowed_domains) or any(netloc.endswith(dom) for dom in allowed_domains)
            kw_ok = (not only_keywords) or any(k in child.lower() for k in only_keywords)
            if child not in visited and same_domain and kw_ok:
                visited.add(child)
                queue.append(child)
                enqueued += 1

        crawl_log.append({
            "url": url,
            "status": status,
            "title": normspace(title)[:120],
            "added": added,
            "children_enqueued": enqueued
        })
        time.sleep(0.5)  # be gentle

    seen = set()
    unique: List[SchemeDoc] = []
    for d in results:
        if d.url not in seen:
            seen.add(d.url)
            unique.append(d)

    st.session_state["crawl_log"] = crawl_log
    return unique


# =========================== Chunking & Embeddings ==========================
def chunk_text(s: str, max_chars: int = 900, overlap: int = 120) -> List[str]:
    s = s or ""
    s = re.sub(r"\s+", " ", s).strip()
    chunks = []
    i = 0
    while i < len(s):
        chunks.append(s[i:i + max_chars])
        i += max_chars - overlap
    return chunks


class VectorIndex:
    """
    Two backends:
      1) SentenceTransformer (MiniLM)
      2) TF-IDF fallback
    """
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.model = None
        self.backend = None  # "st" or "tfidf"
        self.embeddings: Optional[np.ndarray] = None
        self.meta: List[Chunk] = []
        self.faiss_index = None
        self.nn: Optional[NearestNeighbors] = None if SK_AVAILABLE else None
        self.tfidf: Optional[TfidfVectorizer] = None

    def _try_init_st(self) -> bool:
        if not ST_AVAILABLE:
            return False
        try:
            self.model = SentenceTransformer(self.model_name, device="cpu")
            self.backend = "st"
            return True
        except Exception as e:
            st.sidebar.warning(f"SentenceTransformer failed; falling back to TF-IDF. ({e})")
            self.model = None
            return False

    def _init_tfidf(self):
        self.tfidf = TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=1,
            max_df=0.95,
            stop_words=None,
            norm="l2"
        )
        self.backend = "tfidf"

    def _encode_st(self, texts: List[str]) -> np.ndarray:
        embs = self.model.encode(
            texts, show_progress_bar=False, batch_size=64,
            convert_to_numpy=True, normalize_embeddings=True
        )
        return embs.astype("float32")

    def _fit_transform_tfidf(self, texts: List[str]) -> np.ndarray:
        X = self.tfidf.fit_transform(texts)
        arr = X.astype(np.float32).toarray()
        norms = np.linalg.norm(arr, axis=1, keepdims=True) + 1e-9
        return (arr / norms).astype("float32")

    def _transform_tfidf(self, texts: List[str]) -> np.ndarray:
        X = self.tfidf.transform(texts)
        arr = X.astype(np.float32).toarray()
        norms = np.linalg.norm(arr, axis=1, keepdims=True) + 1e-9
        return (arr / norms).astype("float32")

    def build(self, chunks: List[Chunk]):
        texts = [c.text for c in chunks]
        self.meta = chunks

        if self._try_init_st():
            self.embeddings = self._encode_st(texts)
        else:
            self._init_tfidf()
            self.embeddings = self._fit_transform_tfidf(texts)

        if FAISS_AVAILABLE and self.embeddings.shape[0] > 0:
            idx = faiss.IndexFlatIP(self.embeddings.shape[1])
            idx.add(self.embeddings)
            self.faiss_index = idx
        elif SK_AVAILABLE and self.embeddings.shape[0] > 0:
            nn = NearestNeighbors(metric="cosine", algorithm="brute")
            nn.fit(self.embeddings)
            self.nn = nn

    def search(self, query: str, k: int = 5) -> List[Tuple[float, Chunk]]:
        if self.embeddings is None or len(self.meta) == 0:
            return []

        if self.backend == "st":
            q = self._encode_st([query])
        else:
            q = self._transform_tfidf([query])

        if self.faiss_index is not None:
            D, I = self.faiss_index.search(q, min(k, len(self.meta)))
            scores = D[0].tolist()
            idxs = I[0].tolist()
        elif self.nn is not None:
            distances, idxs = self.nn.kneighbors(q, n_neighbors=min(k, len(self.meta)))
            scores = [1.0 - float(d) for d in distances[0]]
            idxs = idxs[0].tolist()
        else:
            sims = (self.embeddings @ q[0]).tolist()
            idxs = np.argsort(sims)[::-1][:k].tolist()
            scores = [sims[i] for i in idxs]
        return [(float(score), self.meta[i]) for score, i in zip(scores, idxs)]

    def save(self, path: str):
        os.makedirs(path, exist_ok=True)
        meta_path = os.path.join(path, "meta.jsonl")
        npy_path = os.path.join(path, "embeddings.npy")
        backend_path = os.path.join(path, "backend.txt")
        with open(meta_path, "w", encoding="utf-8") as f:
            for m in self.meta:
                f.write(json.dumps({
                    "doc_id": m.doc_id,
                    "chunk_id": m.chunk_id,
                    "text": m.text,
                    "url": m.url,
                    "title": m.title,
                }, ensure_ascii=False) + "\n")
        if self.embeddings is not None:
            np.save(npy_path, self.embeddings)
        with open(backend_path, "w", encoding="utf-8") as f:
            f.write(self.backend or "st")
        if self.backend == "tfidf" and self.tfidf is not None:
            joblib.dump(self.tfidf, os.path.join(path, "tfidf.pkl"))

    def load(self, path: str):
        meta_path = os.path.join(path, "meta.jsonl")
        npy_path = os.path.join(path, "embeddings.npy")
        backend_path = os.path.join(path, "backend.txt")
        if not (os.path.exists(meta_path) and os.path.exists(npy_path)):
            raise FileNotFoundError("Index files not found")
        meta: List[Chunk] = []
        with open(meta_path, "r", encoding="utf-8") as f:
            for line in f:
                obj = json.loads(line)
                meta.append(Chunk(**obj))
        self.meta = meta
        self.embeddings = np.load(npy_path)

        backend = "st"
        if os.path.exists(backend_path):
            backend = open(backend_path, "r", encoding="utf-8").read().strip()
        self.backend = backend

        if backend == "st":
            if not self._try_init_st():
                st.sidebar.warning("Saved index used ST, but ST init failed now. Falling back approximately.")
                self._init_tfidf()
                texts = [c.text for c in self.meta]
                _ = self._fit_transform_tfidf(texts)
        else:
            tfidf_path = os.path.join(path, "tfidf.pkl")
            if os.path.exists(tfidf_path):
                self.tfidf = joblib.load(tfidf_path)
            else:
                self._init_tfidf()
                texts = [c.text for c in self.meta]
                _ = self._fit_transform_tfidf(texts)

        if FAISS_AVAILABLE and self.embeddings.shape[0] > 0:
            idx = faiss.IndexFlatIP(self.embeddings.shape[1])
            idx.add(self.embeddings.astype("float32"))
            self.faiss_index = idx
        elif SK_AVAILABLE and self.embeddings.shape[0] > 0:
            nn = NearestNeighbors(metric="cosine", algorithm="brute")
            nn.fit(self.embeddings)
            self.nn = nn


# ============================== Gemini summarize ============================
def configure_gemini(api_key: Optional[str]):
    if not GEMINI_AVAILABLE:
        raise RuntimeError("google-generativeai package not installed. See requirements.txt")
    key = api_key or os.environ.get("GOOGLE_API_KEY")
    if not key:
        raise RuntimeError("Missing Google API key. Set GOOGLE_API_KEY or provide in sidebar.")
    genai.configure(api_key=key)


def gemini_summarize(user_query: str, chunk: Chunk, full_doc: Optional[SchemeDoc] = None) -> Dict[str, Any]:
    system = textwrap.dedent(
        """
        You are a grants analyst for Indian government schemes. Summarize the scheme factually and concisely for a startup/SME founder.
        Always produce strict JSON with these fields:
        - scheme_title
        - official_url
        - fit_reason (1-3 bullet-like sentences)
        - what_it_offers (bullets)
        - eligibility (bullets)
        - how_to_apply (bullets)
        - key_dates (bullets, if any)
        - risks_or_caveats (bullets)
        - relevance_score (0-100)
        - source_snippet (<= 600 chars from provided text)

        Rules:
        - Base the answer ONLY on the provided text. If unsure, write "Unknown".
        - Keep bullets compact; no markdown.
        - Prefer figures/amounts/dates that appear in text; else "Unknown".
        - Relevance should reflect how well the scheme matches the user's described needs.
        """
    )
    context_parts = [f"[CHUNK_TITLE] {chunk.title}", f"[CHUNK_URL] {chunk.url}", f"[CHUNK_TEXT]\n{chunk.text}"]
    if full_doc:
        context_parts.append("[DOC_FIELDS]\n" + json.dumps({
            "eligibility": full_doc.eligibility,
            "benefits": full_doc.benefits,
            "how_to_apply": full_doc.how_to_apply,
            "sector": full_doc.sector,
            "state": full_doc.state,
            "ministry": full_doc.ministry,
        }, ensure_ascii=False))

    prompt = system + "\n\n" + "\n\n".join(context_parts) + "\n\n" + f"[USER_NEEDS]\n{user_query}"
    model = genai.GenerativeModel(GEMINI_MODEL)
    resp = model.generate_content(prompt)
    text = resp.text or "{}"
    try:
        m = re.search(r"\{[\s\S]*\}", text)
        if m:
            text = m.group(0)
        data = json.loads(text)
    except Exception:
        data = {
            "scheme_title": chunk.title,
            "official_url": chunk.url,
            "fit_reason": "Model could not parse JSON; showing fallback.",
            "what_it_offers": [],
            "eligibility": [],
            "how_to_apply": [],
            "key_dates": [],
            "risks_or_caveats": [],
            "relevance_score": 0,
            "source_snippet": chunk.text[:600],
        }
    return data


# ======================= Bullet normalization helpers =======================
def _listify(x):
    if x is None:
        return []
    if isinstance(x, (list, tuple)):
        return [str(i).strip() for i in x if str(i).strip()]
    if isinstance(x, str):
        s = x.strip()
        if "\n" in s or "•" in s:
            parts = [p.strip("•-–— ").strip() for p in re.split(r"[\n\r•]+", s) if p.strip()]
            if parts and sum(1 for p in parts if len(p) == 1) > len(parts) // 2:
                return ["".join(parts)]
            return parts
        return [s]
    return [str(x).strip()]

def _normalize_summary(d):
    for key in ["what_it_offers", "eligibility", "how_to_apply", "key_dates", "risks_or_caveats"]:
        d[key] = _listify(d.get(key))
    if isinstance(d.get("fit_reason"), str):
        d["fit_reason"] = " ".join(d["fit_reason"].split())
    return d


# ============================== Build from docs =============================
def build_index_from_docs(docs: List[SchemeDoc]) -> "VectorIndex":
    chunks: List[Chunk] = []
    for d in docs:
        priority = "\n".join(filter(None, [d.eligibility, d.benefits, d.how_to_apply]))
        base = (priority + "\n\n" + d.to_text_block()).strip()
        for i, ch in enumerate(chunk_text(base)):
            chunks.append(Chunk(doc_id=d.id, chunk_id=f"{d.id}_{i}", text=ch, url=d.url, title=d.title))
    index = VectorIndex()
    index.build(chunks)
    return index


# ================================ Demo docs =================================
DEMO_DOCS = [
    SchemeDoc(
        id="demo1",
        url="https://example.org/demo/women-entrepreneur-support",
        title="DEMO — Women Entrepreneur Support Scheme",
        body="Demo content: grant-style support for women-led startups at MVP stage. Benefits may include seed assistance and application mentoring. Use for testing only.",
        state="Karnataka",
        ministry="Demo Ministry",
        sector="D2C, Sustainable",
        eligibility="Women-led startup; MSME registration; MVP ready.",
        benefits="Seed support; mentorship; possible interest subvention (demo).",
        how_to_apply="Apply on official portal; submit pitch deck and KYC (demo).",
        source="example.org",
    ),
    SchemeDoc(
        id="demo2",
        url="https://example.org/demo/green-products-innovation",
        title="DEMO — Green Products Innovation Program",
        body="Demo content: supports eco-friendly products and sustainable materials. Can include prototype grants. Use for testing only.",
        state="Pan-India",
        ministry="Demo Innovation Dept",
        sector="Sustainability",
        eligibility="Early-stage startups building eco-friendly products.",
        benefits="Prototype grant up to a demo amount; accelerator access.",
        how_to_apply="Portal application with problem statement and BOM (demo).",
        source="example.org",
    ),
    SchemeDoc(
        id="demo3",
        url="https://example.org/demo/msme-market-access",
        title="DEMO — MSME Market Access Program",
        body="Demo content: assistance for trade fairs, e-commerce onboarding, and branding. Use for testing only.",
        state="Pan-India",
        ministry="Demo MSME Dept",
        sector="MSME",
        eligibility="Registered MSMEs with GSTIN.",
        benefits="Reimbursement for marketing events; listing support (demo).",
        how_to_apply="Fill application; upload invoices and GST certificate (demo).",
        source="example.org",
    ),
]


# ============================== Cached autoloaders ==========================
@st.cache_resource(show_spinner=False)
def load_index_cached(path: str):
    meta = os.path.join(path, "meta.jsonl")
    embs = os.path.join(path, "embeddings.npy")
    if not (os.path.exists(meta) and os.path.exists(embs)):
        return None
    idx = VectorIndex()
    idx.load(path)
    return idx

@st.cache_resource(show_spinner=False)
def load_docs_cache(path: str) -> Dict[str, SchemeDoc]:
    cache_path = os.path.join(path, "..", "index_meta_docs.jsonl")
    docs: Dict[str, SchemeDoc] = {}
    if os.path.exists(cache_path):
        with open(cache_path, "r", encoding="utf-8") as f:
            for line in f:
                d = SchemeDoc(**json.loads(line))
                docs[d.id] = d
    return docs


# ================================ Streamlit UI ==============================
def init_state():
    if "messages" not in st.session_state:
        st.session_state["messages"] = []
    if "index" not in st.session_state:
        st.session_state["index"] = None
    if "docs" not in st.session_state:
        st.session_state["docs"] = {}


def index_overview():
    idx = st.session_state.get("index")
    docs_map: Dict[str, SchemeDoc] = st.session_state.get("docs", {})
    with st.sidebar.expander("Index overview", expanded=True):
        if idx is None:
            st.write("No index loaded.")
            return
        n_chunks = len(getattr(idx, "meta", []))
        if docs_map:
            n_docs = len(docs_map)
            domains = Counter([d.source or urlparse(d.url).netloc for d in docs_map.values()])
        else:
            doc_ids = set(c.doc_id for c in idx.meta)
            n_docs = len(doc_ids)
            domains = Counter(urlparse(c.url).netloc for c in idx.meta[:500])
        st.write({"backend": idx.backend, "docs": n_docs, "chunks": n_chunks})
        for dom, cnt in domains.most_common(10):
            st.write(f"{dom}: {cnt}")


def sidebar():
    st.sidebar.header("⚙️ Settings")
    api_key = st.sidebar.text_input("Google API Key (Gemini)", value=os.environ.get("GOOGLE_API_KEY", ""), type="password")
    if (api_key or os.environ.get("GOOGLE_API_KEY")):
        loaded = api_key or os.environ.get("GOOGLE_API_KEY")
        masked = loaded[:4] + "…" + loaded[-4:]
        st.sidebar.caption(f"Using key: {masked}")
    else:
        st.sidebar.warning("No GOOGLE_API_KEY found yet.")

    st.sidebar.subheader("📚 Data")
    seeds_input = st.sidebar.text_area("Seed URLs (one per line)", value="\n".join(DEFAULT_SEED_URLS), height=160)
    allowed_domains = st.sidebar.text_input("Allowed domains (comma-separated)", value=", ".join(DEFAULT_ALLOWED_DOMAINS))
    max_pages = st.sidebar.slider("Max pages to crawl", 10, 300, int(DEFAULT_MAX_PAGES))
    permissive_robots = st.sidebar.checkbox("Permissive robots fallback (crawl even if robots.txt not reachable)", value=True)
    url_keyword_csv = st.sidebar.text_input("URL keyword filter (comma; leave blank for ALL links)", value="")

    do_crawl = st.sidebar.button("Seed crawl & build index")

    st.sidebar.markdown("---")
    st.sidebar.markdown("**Or upload CSV/JSONL** with columns at least: title, url, body")
    up = st.sidebar.file_uploader("Upload CSV or JSONL", type=["csv", "jsonl", "json"])
    build_from_upload = st.sidebar.button("Build index from upload")

    st.sidebar.markdown("---")
    persist = st.sidebar.checkbox(f"Persist index to {DEFAULT_INDEX_PATH}", value=True)
    disable_autoload = st.sidebar.checkbox("Disable autoload existing index", value=False)
    load_existing = st.sidebar.button("Load existing index")
    clear_session_idx = st.sidebar.button("Clear session index")
    delete_disk_idx = st.sidebar.button("Delete on-disk index")

    st.sidebar.markdown("---")
    demo_mode = st.sidebar.checkbox("Enable Demo mode (load sample schemes if no index)", value=False)

    st.sidebar.markdown("---")
    test_url = st.sidebar.text_input("Test a single URL (fetch & add)")
    test_fetch_add = st.sidebar.button("Fetch & add URL to index")

    index_overview()

    if st.sidebar.button("Force-build DEMO index to disk"):
        demo_docs = DEMO_DOCS
        idx = build_index_from_docs(demo_docs)
        os.makedirs(DEFAULT_INDEX_PATH, exist_ok=True)
        idx.save(DEFAULT_INDEX_PATH)
        meta_path = os.path.join(DEFAULT_INDEX_PATH, "..", "index_meta_docs.jsonl")
        with open(meta_path, "w", encoding="utf-8") as f:
            for d in demo_docs:
                f.write(json.dumps(asdict(d), ensure_ascii=False) + "\n")
        st.sidebar.success(f"Demo index saved to {DEFAULT_INDEX_PATH}. Click 'Load existing index'.")

    only_keywords = tuple(k.strip().lower() for k in url_keyword_csv.split(",") if k.strip()) if url_keyword_csv.strip() else tuple()

    return {
        "api_key": (api_key.strip() or None),
        "seeds": [s.strip() for s in seeds_input.splitlines() if s.strip()],
        "allowed_domains": [d.strip() for d in allowed_domains.split(",") if d.strip()],
        "max_pages": max_pages,
        "permissive_robots": permissive_robots,
        "only_keywords": only_keywords,
        "do_crawl": do_crawl,
        "upload": up,
        "build_from_upload": build_from_upload,
        "persist": persist,
        "load_existing": load_existing,
        "disable_autoload": disable_autoload,
        "clear_session_idx": clear_session_idx,
        "delete_disk_idx": delete_disk_idx,
        "index_path": DEFAULT_INDEX_PATH,
        "demo_mode": demo_mode,
        "test_url": test_url.strip(),
        "test_fetch_add": test_fetch_add,
    }


def load_docs_from_upload(file) -> List[SchemeDoc]:
    name = file.name.lower()
    data: List[Dict[str, Any]] = []
    if name.endswith(".csv"):
        import pandas as pd
        df = pd.read_csv(file)
        data = df.to_dict(orient="records")
    elif name.endswith(".jsonl"):
        data = [json.loads(line) for line in io.TextIOWrapper(file, encoding="utf-8")]  # type: ignore
    else:  # .json
        data = json.load(file)

    docs: List[SchemeDoc] = []
    for r in data:
        title = normspace(str(r.get("title") or r.get("name") or "Untitled"))
        url = str(r.get("url") or r.get("link") or "")
        body = normspace(str(r.get("body") or r.get("text") or ""))
        if not (title and url and body):
            continue
        d = SchemeDoc(
            id=hash_id(url), url=url, title=title, body=body,
            state=r.get("state"), ministry=r.get("ministry"), sector=r.get("sector"),
            eligibility=r.get("eligibility"), benefits=r.get("benefits"), how_to_apply=r.get("how_to_apply"),
            source=urlparse(url).netloc,
        )
        docs.append(d)
    return docs


def handle_data_ops(cfg):
    # Clear session index
    if cfg["clear_session_idx"]:
        st.session_state["index"] = None
        st.session_state["docs"] = {}
        st.sidebar.success("Session index cleared.")

    # Delete on-disk index
    if cfg["delete_disk_idx"]:
        try:
            if os.path.exists(cfg["index_path"]):
                shutil.rmtree(cfg["index_path"])
                st.sidebar.success(f"Deleted on-disk index at {cfg['index_path']}.")
            else:
                st.sidebar.info("No on-disk index found.")
        except Exception as e:
            st.sidebar.error(f"Delete failed: {e}")

    # Auto-load from disk if nothing in session and autoload is enabled
    if st.session_state.get("index") is None and AUTOLOAD_INDEX and not cfg["disable_autoload"]:
        idx = load_index_cached(cfg["index_path"])
        if idx is not None:
            st.session_state["index"] = idx
            st.session_state["docs"] = load_docs_cache(cfg["index_path"])
            st.sidebar.success(f"Auto-loaded index from {cfg['index_path']} ({idx.backend}).")

    # Manual load
    if cfg["load_existing"]:
        try:
            idx = load_index_cached(cfg["index_path"])
            if idx is None:
                raise FileNotFoundError("No saved index at path.")
            st.session_state["index"] = idx
            st.session_state["docs"] = load_docs_cache(cfg["index_path"])
            st.sidebar.success(f"Loaded existing index ({idx.backend}).")
        except Exception as e:
            st.sidebar.error(f"Failed to load index: {e}")

    # Build from upload
    if cfg["build_from_upload"] and cfg["upload"] is not None:
        try:
            docs = load_docs_from_upload(cfg["upload"])
            if not docs:
                st.sidebar.warning("No valid rows found in uploaded file.")
                return
            idx = build_index_from_docs(docs)
            st.session_state["index"] = idx
            st.session_state["docs"] = {d.id: d for d in docs}
            if cfg["persist"]:
                os.makedirs(cfg["index_path"], exist_ok=True)
                idx.save(cfg["index_path"])
                meta_path = os.path.join(cfg["index_path"], "..", "index_meta_docs.jsonl")
                with open(meta_path, "w", encoding="utf-8") as f:
                    for d in docs:
                        f.write(json.dumps(asdict(d), ensure_ascii=False) + "\n")
            st.sidebar.success(f"Indexed {len(docs)} documents ({idx.backend}).")
        except Exception as e:
            st.sidebar.error(f"Upload/index error: {e}")

    # Crawl & build
    if cfg["do_crawl"]:
        try:
            with st.spinner("Crawling… This is a small, respectful crawl."):
                docs = crawl_schemes(
                    cfg["seeds"],
                    cfg["allowed_domains"],
                    cfg["max_pages"],
                    only_keywords=cfg["only_keywords"],
                    permissive_robots=cfg["permissive_robots"],
                )
            st.sidebar.info(f"Scraped {len(docs)} scheme-like pages.")

            # Diagnostic crawl log
            log = st.session_state.get("crawl_log", [])
            with st.sidebar.expander("Crawl report", expanded=True):
                if not log:
                    st.write("No crawl log.")
                else:
                    for row in log[-40:]:
                        st.write(row)

            if not docs:
                st.sidebar.warning("No usable pages added. Try clearing URL keyword filter, raising Max pages, or using 'Test a single URL'.")
                return
            idx = build_index_from_docs(docs)
            st.session_state["index"] = idx
            st.session_state["docs"] = {d.id: d for d in docs}
            if cfg["persist"]:
                os.makedirs(cfg["index_path"], exist_ok=True)
                idx.save(cfg["index_path"])
                meta_path = os.path.join(cfg["index_path"], "..", "index_meta_docs.jsonl")
                with open(meta_path, "w", encoding="utf-8") as f:
                    for d in docs:
                        f.write(json.dumps(asdict(d), ensure_ascii=False) + "\n")
            st.sidebar.success(f"Index built and saved ({idx.backend}).")
        except Exception as e:
            st.sidebar.error(f"Crawl/index error: {e}")

    # Test one URL: fetch and add to index
    if cfg["test_fetch_add"] and cfg["test_url"]:
        try:
            u = cfg["test_url"]
            r = safe_get(u)
            if not r:
                st.sidebar.error("Fetch failed or not HTML.")
            else:
                html = r.text
                title = BeautifulSoup(html, "html.parser").title
                title = title.get_text(strip=True) if title else u
                text = extract_text_from_html(html)
                fields = guess_fields_from_text(title, text)
                d = SchemeDoc(
                    id=hash_id(u),
                    url=u,
                    title=normspace(title)[:300],
                    body=text,
                    state=fields.get("state"),
                    ministry=fields.get("ministry"),
                    sector=fields.get("sector"),
                    eligibility=fields.get("eligibility"),
                    benefits=fields.get("benefits"),
                    how_to_apply=fields.get("how_to_apply"),
                    source=urlparse(u).netloc,
                )
                docs_map: Dict[str, SchemeDoc] = st.session_state.get("docs", {})
                docs_map[d.id] = d
                st.session_state["docs"] = docs_map
                idx = build_index_from_docs(list(docs_map.values()))
                st.session_state["index"] = idx
                if cfg["persist"]:
                    os.makedirs(cfg["index_path"], exist_ok=True)
                    idx.save(cfg["index_path"])
                    meta_path = os.path.join(cfg["index_path"], "..", "index_meta_docs.jsonl")
                    with open(meta_path, "w", encoding="utf-8") as f:
                        for doc in docs_map.values():
                            f.write(json.dumps(asdict(doc), ensure_ascii=False) + "\n")
                st.sidebar.success(f"Added 1 URL and rebuilt index ({idx.backend}).")
        except Exception as e:
            st.sidebar.error(f"Test URL error: {e}")


def scheme_card(summary: Dict[str, Any]):
    title = summary.get("scheme_title") or "Untitled Scheme"
    url = summary.get("official_url") or ""
    score = summary.get("relevance_score", 0)
    fit = summary.get("fit_reason")

    offers  = _listify(summary.get("what_it_offers"))
    elig    = _listify(summary.get("eligibility"))
    apply   = _listify(summary.get("how_to_apply"))
    dates   = _listify(summary.get("key_dates"))
    caveats = _listify(summary.get("risks_or_caveats"))

    with st.container(border=True):
        st.markdown(f"### {title}")
        if url:
            st.markdown(f"**Official link:** [{url}]({url})")
        st.markdown(f"**Match score:** {int(score)} / 100")
        if fit:
            st.markdown("**Why this fits your need**")
            st.write(fit)
        if offers:
            st.markdown("**What it offers**")
            for x in offers:
                st.write(f"• {x}")
        if elig:
            st.markdown("**Eligibility**")
            for x in elig:
                st.write(f"• {x}")
        if apply:
            st.markdown("**How to apply**")
            for x in apply:
                st.write(f"• {x}")
        if dates:
            st.markdown("**Important dates**")
            for x in dates:
                st.write(f"• {x}")
        if caveats:
            st.markdown("**Caveats**")
            for x in caveats:
                st.write(f"• {x}")


def chat_ui(cfg):
    st.title("Grants Chatbot — India Schemes Finder")
    st.caption("Describe your business and the grants/schemes you’re seeking. We’ll suggest matches and summarize how to avail them.")

    if st.session_state.get("index") is None and cfg.get("demo_mode"):
        st.info("Demo mode enabled — loading sample schemes so you can try queries right away.")
        idx = build_index_from_docs(DEMO_DOCS)
        st.session_state["index"] = idx
        st.session_state["docs"] = {d.id: d for d in DEMO_DOCS}

    for msg in st.session_state["messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("cards"):
                for c in msg["cards"]:
                    scheme_card(c)

    user_input = st.chat_input("Tell me about your business and the grants you want…")
    if user_input:
        st.session_state["messages"].append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        idx: Optional[VectorIndex] = st.session_state.get("index")
        if idx is None:
            with st.chat_message("assistant"):
                st.warning("Please build or load an index first (see sidebar).")
            return

        st.caption(f"Retrieval backend: **{idx.backend or 'st'}**")

        hits = idx.search(user_input, k=6)
        top_hits = hits[:3]
        docs_map: Dict[str, SchemeDoc] = st.session_state.get("docs", {})

        cards = []
        try:
            configure_gemini(cfg["api_key"])
            for score, ch in top_hits:
                full = docs_map.get(ch.doc_id)
                s = gemini_summarize(user_input, ch, full)
                s = _normalize_summary(s)
                if not s.get("scheme_title"): s["scheme_title"] = ch.title
                if not s.get("official_url"): s["official_url"] = ch.url
                if "relevance_score" not in s or s["relevance_score"] is None:
                    s["relevance_score"] = int(score * 100)
                cards.append(s)
        except Exception as e:
            st.error(f"Gemini error: {e}")
            for score, ch in top_hits:
                s = {
                    "scheme_title": ch.title,
                    "official_url": ch.url,
                    "fit_reason": f"(Gemini unavailable) {e}",
                    "what_it_offers": [],
                    "eligibility": [],
                    "how_to_apply": [],
                    "key_dates": [],
                    "risks_or_caveats": [],
                    "relevance_score": int(score * 100),
                    "source_snippet": ch.text[:600],
                }
                cards.append(_normalize_summary(s))

        assistant_text = "Here are the top schemes I found. Want me to refine by state, stage (idea/MVP/scale), or sector (agri, EV, SaaS, etc.)?"
        st.session_state["messages"].append({"role": "assistant", "content": assistant_text, "cards": cards})
        with st.chat_message("assistant"):
            st.markdown(assistant_text)
            for c in cards:
                scheme_card(c)


def main():
    with st.sidebar:
        st.caption(f"Env: torch={'yes' if torch else 'no'} | FAISS={'yes' if FAISS_AVAILABLE else 'no'} | SK={'yes' if SK_AVAILABLE else 'no'} | ST={'yes' if ST_AVAILABLE else 'no'}")
    if "messages" not in st.session_state:
        init_state()
    cfg = sidebar()
    handle_data_ops(cfg)
    chat_ui(cfg)


if __name__ == "__main__":
    main()
