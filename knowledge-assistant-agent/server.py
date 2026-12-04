import os
import re
import time
import json
import pickle
import ollama
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import OllamaEmbeddings

app = FastAPI(
    title="Infra Runbook Assistant API",
    description=(
        "Air-gapped Enterprise SRE Runbook Assistant powered by local Qwen 2.5 (3B) "
        "for deterministic remediation synthesis and nomic-embed-text + BM25 for hybrid retrieval."
    )
)

# --- CONFIGURATION & MODEL METADATA ---
PERSIST_DIRECTORY = "./chroma_db"
BM25_CACHE_FILE = "./bm25_cache.pkl"
DEFAULT_MODEL = "qwen2.5:3b"
EMBEDDING_MODEL = "nomic-embed-text"
MODEL_DESCRIPTION = (
    "AI-powered infrastructure incident remediation and runbook lookup assistant "
    "(Powered by local Qwen 2.5:3B & nomic-embed-text + BM25 Hybrid RAG)."
)
DEFAULT_GREETING = "Hello there 👋. How can I help you"
CONTEXT_CHUNKS = 4

# Load ChromaDB & BM25 once at server startup
print("Loading Vector DB & BM25 Cache...")
embeddings = OllamaEmbeddings(
    model=EMBEDDING_MODEL,
    model_kwargs={"keep_alive": "1h"}
)
vector_store = Chroma(
    persist_directory=PERSIST_DIRECTORY,
    embedding_function=embeddings
)

with open(BM25_CACHE_FILE, "rb") as f:
    cache = pickle.load(f)

bm25 = cache["bm25"]
raw_texts = cache["texts"]
raw_metas = cache["metas"]
print(f"Loaded {len(raw_texts)} chunks successfully!")

# Mount static frontend files and extracted runbook image directories
os.makedirs("./static", exist_ok=True)
os.makedirs("./assets/images", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/assets", StaticFiles(directory="assets"), name="assets")


class ChatRequest(BaseModel):
    query: str
    team: str = "All Teams"


# --- 1. CLEAN TOKENIZATION & QUERY CLASSIFICATION ---
def extract_keywords(text: str) -> list[str]:
    """Extracts clean alphanumeric tokens, stripping punctuation and underscores."""
    stop_words = {
        "the", "is", "at", "which", "on", "in", "a", "an", "and", "or", "for",
        "to", "of", "how", "do", "i", "what", "are", "with", "from", "by"
    }
    tokens = re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", text.lower())
    return [t for t in tokens if t not in stop_words and len(t) > 1]


def is_broad_keyword_query(query: str) -> bool:
    """Detects if the user typed a short topic/keyword (e.g., 'Kubernetes', 'MySQL') vs. a specific question."""
    words = query.strip().split()
    return len(words) <= 3 and not query.strip().endswith("?")


# --- 2. PRECISION HYBRID SEARCH (SUBSTRING + FILENAME + BM25 + VECTOR) ---
def hybrid_search(query: str, team_filter: str = "All Teams", top_k: int = 4):
    clean_query = query.strip()
    query_lower = clean_query.lower()
    query_tokens = extract_keywords(clean_query)
    if not query_tokens:
        query_tokens = clean_query.lower().split()

    filter_dict = {"team": team_filter} if team_filter and team_filter != "All Teams" else None

    # A. BM25 Lexical Score on the RAW user keywords
    bm25_scores = bm25.get_scores(query_tokens)

    # B. Dense Vector Search using rank-based scoring (avoids negative L2 distance clamping)
    vector_query = (
        f"{clean_query} troubleshooting remediation steps commands"
        if is_broad_keyword_query(clean_query)
        else clean_query
    )
    vector_docs = vector_store.similarity_search(
        vector_query, k=top_k * 3, filter=filter_dict
    )
    vector_score_map = {}
    for rank, doc in enumerate(vector_docs):
        if doc.page_content not in vector_score_map:
            # Top vector hit gets 6.0 points, decaying smoothly by rank
            vector_score_map[doc.page_content] = 6.0 / (rank + 1)

    # C. Unified Candidate Scoring across all valid chunks
    scored_candidates = []
    seen_texts = set()

    for idx, text in enumerate(raw_texts):
        meta = raw_metas[idx] if idx < len(raw_metas) else {}
        if filter_dict and meta.get("team") != team_filter:
            continue

        if text in seen_texts:
            continue

        text_lower = text.lower()
        filename = meta.get("filename", "Unknown")
        filename_lower = filename.lower()
        team_lower = meta.get("team", "").lower()

        # 1. Exact phrase / substring & filename matching
        exact_phrase_hit = query_lower in text_lower
        filename_hit = any(tok in filename_lower or tok in team_lower for tok in query_tokens)
        token_hits = sum(1 for tok in query_tokens if tok in text_lower)

        # 2. BM25 score & Vector rank score
        b_score = float(bm25_scores[idx]) if idx < len(bm25_scores) else 0.0
        v_score = vector_score_map.get(text, 0.0)

        # Skip chunks with zero lexical hits and not in top vector results
        if not exact_phrase_hit and not filename_hit and token_hits == 0 and b_score <= 0 and v_score <= 0:
            continue

        # 3. Calculate composite relevance score
        total_score = 0.0
        match_sources = []

        if exact_phrase_hit:
            total_score += 15.0
            match_sources.append("Exact Match")
        if filename_hit:
            total_score += 12.0
            match_sources.append("Runbook Title Match")
        if token_hits > 0:
            total_score += (token_hits / len(query_tokens)) * 8.0
        if b_score > 0:
            total_score += min(b_score * 2.0, 10.0)
            if "Keyword Match (BM25)" not in match_sources:
                match_sources.append("Keyword Match (BM25)")
        if v_score > 0:
            total_score += v_score
            match_sources.append("Semantic Match (Vector)")

        # 4. Procedural content bonus (applied when chunk matches the topic)
        if exact_phrase_hit or filename_hit or token_hits > 0:
            if any(m in text_lower for m in ["step ", "remediation", "resolution", "procedure", "key procedures"]):
                total_score += 3.0
            if "```" in text or "kubectl" in text_lower or "mysql" in text_lower or "systemctl" in text_lower:
                total_score += 2.0

        seen_texts.add(text)
        scored_candidates.append({
            "text": text,
            "meta": meta,
            "source": " + ".join(match_sources[:2]) if match_sources else "Hybrid Match",
            "score": total_score
        })

    # Sort descending by composite relevance score
    scored_candidates.sort(key=lambda x: x["score"], reverse=True)
    return scored_candidates[:top_k]


# --- 3. ENDPOINTS ---
@app.get("/")
async def serve_home():
    return FileResponse("static/index.html")


@app.get("/api/info")
async def get_model_info():
    return {
        "llm_model": DEFAULT_MODEL,
        "embedding_model": EMBEDDING_MODEL,
        "description": MODEL_DESCRIPTION,
        "greeting": DEFAULT_GREETING
    }


@app.get("/api/teams")
async def get_teams():
    teams = sorted(list({
        m.get("team") for m in raw_metas
        if m.get("team") and m.get("team") != "Knowledge"
    }))
    return {"teams": ["All Teams"] + teams}


@app.post("/api/chat")
async def chat_stream(req: ChatRequest):
    t0 = time.time()
    matched_chunks = hybrid_search(req.query, team_filter=req.team, top_k=CONTEXT_CHUNKS)
    search_time = round(time.time() - t0, 3)

    async def event_generator():
        if not matched_chunks:
            yield json.dumps({
                "type": "error",
                "content": f"No matching runbooks or remediation steps found for '{req.query}'."
            }) + "\n"
            return

        # Send metadata and source references first
        sources_payload = [
            {
                "filename": c["meta"].get("filename", "Unknown"),
                "source": c["source"],
                "snippet": c["text"][:500]
            }
            for c in matched_chunks
        ]
        yield json.dumps({
            "type": "meta",
            "search_time": search_time,
            "count": len(matched_chunks),
            "team": req.team,
            "sources": sources_payload
        }) + "\n"

        # Build context from top ranked chunks
        context = ""
        for i, item in enumerate(matched_chunks):
            fn = item["meta"].get("filename", "Unknown")
            team_name = item["meta"].get("team", "General")
            context += f"\n--- Source {i+1} | File: {fn} | Team: {team_name} ---\n{item['text'][:2500]}\n"

        # Clear, non-contradictory system prompt
        system_prompt = (
            "You are an expert Enterprise SRE Runbook Assistant.\n"
            "Your job is to present accurate troubleshooting and remediation steps strictly from the provided runbook context.\n\n"
            "STRICT RULES:\n"
            "1. Use ONLY the provided Context. Never invent commands or steps not in the Context.\n"
            "2. NEVER say 'The runbook does not contain information about X' and then contradict yourself. "
            "Focus on what IS in the provided runbook context and present it clearly.\n"
            "3. Structure your response cleanly using Markdown:\n"
            "   - **Runbook / Issue Title & Metadata** (KB ID, Team, Affected Service if present)\n"
            "   - **Step-by-Step Remediation Procedures** (numbered steps)\n"
            "   - **CLI Commands** wrapped in ```bash ... ``` code blocks\n"
            "   - **Source File Reference** at the end\n"
            "4. Preserve any [LOCAL_IMAGE: ...] tags verbatim."
        )

        # Dynamically frame broad keyword searches so the 3B model knows to summarize the runbook
        if is_broad_keyword_query(req.query):
            user_prompt = (
                f"Runbook Context:\n{context}\n\n"
                f"Task: The user searched for the topic '{req.query}'. "
                f"Present all relevant troubleshooting procedures, diagnostic checks, and step-by-step remediation commands "
                f"related to '{req.query}' found in the Runbook Context above."
            )
        else:
            user_prompt = (
                f"Runbook Context:\n{context}\n\n"
                f"User Issue / Question: {req.query}\n\n"
                f"Provide the exact remediation steps and commands from the Runbook Context above:"
            )

        t_gen = time.time()
        stream = ollama.generate(
            model=DEFAULT_MODEL,
            system=system_prompt,
            prompt=user_prompt,
            stream=True,
            keep_alive="1h",
            options={
                "num_ctx": 4096,
                "num_predict": 700,
                "temperature": 0.0
            }
        )

        for chunk in stream:
            yield json.dumps({"type": "token", "content": chunk["response"]}) + "\n"

        gen_time = round(time.time() - t_gen, 1)
        yield json.dumps({
            "type": "done",
            "gen_time": gen_time,
            "model": DEFAULT_MODEL,
            "model_description": MODEL_DESCRIPTION
        }) + "\n"

    return StreamingResponse(event_generator(), media_type="application/x-ndjson")
