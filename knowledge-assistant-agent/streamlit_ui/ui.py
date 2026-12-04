import os
import re
import time
import pickle
import streamlit as st
import streamlit.components.v1 as components
import ollama
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import OllamaEmbeddings

# Configure Page Layout
st.set_page_config(page_title="Infra Runbook Assistant", layout="wide")

# --- CUSTOM CSS: GREEN ACCENTS & SINGLE-LINE UNIFIED BOTTOM BAR ---
st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
        
        html, body, [class*="css"], .stApp {
            font-family: 'Inter', 'Segoe UI', Helvetica, Arial, sans-serif !important;
            background-color: #ffffff !important;
            color: #1e293b !important;
        }

        :root {
            --primary-color: #2e7d32;
            --background-color: #ffffff;
            --secondary-background-color: #e8f5e9;
        }

        .block-container {
            padding-top: 2.5rem !important;
            padding-bottom: 130px !important;
        }
        
        div[data-testid="stChatMessage"] {
            border-radius: 16px !important;
            padding: 15px !important;
            margin-bottom: 10px !important;
            border: 1px solid #c8e6c9 !important;
            background-color: #ffffff !important;
        }
        
        div[data-testid="stChatMessage"]:has(div[aria-label="chat message by assistant"]) {
            background-color: #f1f8e9 !important;
        }

        div[data-testid="stExpander"] {
            border-radius: 12px !important;
            border: 1px solid #c8e6c9 !important;
            background-color: transparent !important;
            box-shadow: none !important;
            margin-bottom: 10px !important;
        }

        div[data-testid="stExpander"] p {
            color: #1b5e20 !important;
            font-weight: 500 !important;
        }
        
        div[data-testid="stCodeBlock"] {
            border-radius: 10px !important;
            overflow: hidden;
            border: 1px solid #a5d6a7 !important;
            background-color: #f8fafc !important;
        }

        div[data-testid="stCodeBlock"] pre,
        div[data-testid="stCodeBlock"] code,
        div[data-testid="stCodeBlock"] span {
            color: #1b5e20 !important;
            background-color: transparent !important;
            font-family: 'Consolas', 'Monaco', 'Courier New', monospace !important;
        }

        .diagnostic-text {
            font-size: 0.82rem !important;
            color: #1b5e20 !important;
            margin: 0px !important;
            padding: 5px 0px !important;
            font-weight: 400 !important;
        }

        div[data-testid="stBottomBlockContainer"] {
            padding-bottom: 18px !important;
            padding-top: 8px !important;
            background-color: #ffffff !important;
        }

        div[data-testid="stBottomBlockContainer"] div[data-testid="stHorizontalBlock"] {
            background-color: #f4f6f4 !important;
            border: 1.5px solid #81c784 !important;
            border-radius: 16px !important;
            padding: 8px 12px !important;
            box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05) !important;
            gap: 10px !important;
            align-items: center !important;
        }

        div[data-testid="stBottomBlockContainer"] div[data-baseweb="select"] > div:first-child,
        div[data-testid="stBottomBlockContainer"] div[data-baseweb="input"] > div:first-child {
            border-radius: 10px !important;
            border: 1px solid #c8e6c9 !important;
            background-color: #ffffff !important;
            min-height: 40px !important;
            height: 40px !important;
            box-shadow: none !important;
            align-items: center !important;
        }

        div[data-testid="stBottomBlockContainer"] div[data-baseweb="select"] span,
        div[data-testid="stBottomBlockContainer"] div[data-baseweb="select"] div,
        div[data-testid="stBottomBlockContainer"] div[data-baseweb="input"] input {
            color: #1b5e20 !important;
            -webkit-text-fill-color: #1b5e20 !important;
            font-weight: 500 !important;
            font-size: 0.9rem !important;
        }

        div[data-testid="stBottomBlockContainer"] div[data-testid="stButton"] > button {
            border-radius: 10px !important;
            border: 1px solid #81c784 !important;
            background-color: #ffffff !important;
            color: #1b5e20 !important;
            font-weight: 600 !important;
            font-size: 0.9rem !important;
            height: 40px !important;
            min-height: 40px !important;
            width: 100% !important;
            padding: 0 12px !important;
            transition: all 0.2s ease !important;
        }

        div[data-testid="stBottomBlockContainer"] div[data-testid="stButton"] > button:hover {
            background-color: #2e7d32 !important;
            color: #ffffff !important;
            border-color: #2e7d32 !important;
        }

        div[data-testid="stBottomBlockContainer"] div[data-testid="stButton"] > button:hover p,
        div[data-testid="stBottomBlockContainer"] div[data-testid="stButton"] > button:hover span {
            color: #ffffff !important;
            -webkit-text-fill-color: #ffffff !important;
        }
    </style>
""", unsafe_allow_html=True)

# --- SYSTEM CONFIGURATION ---
PERSIST_DIRECTORY = "./chroma_db"
BM25_CACHE_FILE = "./bm25_cache.pkl"
DEFAULT_MODEL = "qwen2.5:3b"
EMBEDDING_MODEL = "nomic-embed-text"
DEFAULT_GREETING = "Hello there 👋. How can I help you"
CONTEXT_CHUNKS = 4


@st.cache_resource
def load_search_engines():
    embeddings = OllamaEmbeddings(
        model=EMBEDDING_MODEL,
        model_kwargs={"keep_alive": "1h"}
    )
    vector_store = Chroma(persist_directory=PERSIST_DIRECTORY, embedding_function=embeddings)
    with open(BM25_CACHE_FILE, "rb") as f:
        cache = pickle.load(f)
    return vector_store, cache["bm25"], cache["texts"], cache["metas"]


try:
    vector_store, bm25, raw_texts, raw_metas = load_search_engines()
except Exception as e:
    st.error(f"Error loading indexes: {e}. Please run ingest_doc.py first.")
    st.stop()


def get_available_teams(metas):
    teams = set()
    for m in metas:
        t = m.get("team")
        if t and t != "Knowledge":
            teams.add(t)
    return ["All Teams"] + sorted(list(teams))


available_teams = get_available_teams(raw_metas)


def render_final_response(text):
    image_pattern = r"\[LOCAL_IMAGE:\s*(.*?)\]"
    parts = re.split(image_pattern, text)
    for idx, part in enumerate(parts):
        if idx % 2 == 0:
            if part.strip():
                st.markdown(part)
        else:
            img_path = part.strip()
            if os.path.exists(img_path):
                st.image(img_path, caption="Runbook Diagram Reference", width=600)
            else:
                st.caption(f"*(Missing image artifact: {img_path})*")


def extract_keywords(text: str) -> list[str]:
    stop_words = {
        "the", "is", "at", "which", "on", "in", "a", "an", "and", "or", "for",
        "to", "of", "how", "do", "i", "what", "are", "with", "from", "by"
    }
    tokens = re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", text.lower())
    return [t for t in tokens if t not in stop_words and len(t) > 1]


def is_broad_keyword_query(query: str) -> bool:
    words = query.strip().split()
    return len(words) <= 3 and not query.strip().endswith("?")


def hybrid_search(query: str, team_filter: str = "All Teams", top_k: int = 4):
    clean_query = query.strip()
    query_lower = clean_query.lower()
    query_tokens = extract_keywords(clean_query)
    if not query_tokens:
        query_tokens = clean_query.lower().split()

    filter_dict = {"team": team_filter} if team_filter and team_filter != "All Teams" else None
    bm25_scores = bm25.get_scores(query_tokens)

    vector_query = (
        f"{clean_query} troubleshooting remediation steps commands"
        if is_broad_keyword_query(clean_query)
        else clean_query
    )
    vector_docs = vector_store.similarity_search_with_relevance_scores(
        vector_query, k=top_k * 3, filter=filter_dict
    )
    vector_score_map = {doc.page_content: max(0.0, float(v_score)) for doc, v_score in vector_docs}

    scored_candidates = []
    seen_texts = set()

    for idx, text in enumerate(raw_texts):
        meta = raw_metas[idx] if idx < len(raw_metas) else {}
        if filter_dict and meta.get("team") != team_filter:
            continue
        if text in seen_texts:
            continue

        text_lower = text.lower()
        filename_lower = meta.get("filename", "Unknown").lower()
        team_lower = meta.get("team", "").lower()

        exact_phrase_hit = query_lower in text_lower
        filename_hit = any(tok in filename_lower or tok in team_lower for tok in query_tokens)
        token_hits = sum(1 for tok in query_tokens if tok in text_lower)

        b_score = float(bm25_scores[idx]) if idx < len(bm25_scores) else 0.0
        v_score = vector_score_map.get(text, 0.0)

        if not exact_phrase_hit and not filename_hit and token_hits == 0 and b_score <= 0 and v_score <= 0:
            continue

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
            match_sources.append("Keyword Match (BM25)")
        if v_score > 0:
            total_score += v_score * 6.0
            match_sources.append("Semantic Match (Vector)")

        if exact_phrase_hit or filename_hit or token_hits > 0:
            if any(m in text_lower for m in ["step ", "remediation", "resolution", "procedure"]):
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

    scored_candidates.sort(key=lambda x: x["score"], reverse=True)
    return scored_candidates[:top_k]


# --- USER INTERFACE & MODEL DESCRIPTION ---
st.title("Infra Runbook Assistant")
st.caption(f"AI-powered infrastructure incident remediation and runbook lookup assistant.")

if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": DEFAULT_GREETING}]

if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None


def submit_prompt_callback():
    val = st.session_state.get("user_prompt_widget", "").strip()
    if val:
        st.session_state.pending_prompt = val
        st.session_state.user_prompt_widget = ""


for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "assistant":
            render_final_response(msg["content"])
        else:
            st.markdown(msg["content"])

# --- SINGLE-LINE 3-ELEMENT BOTTOM BAR ---
with st.bottom:
    col_team, col_input, col_btn = st.columns([1.3, 7.3, 1.4], vertical_alignment="center")
    with col_team:
        selected_team = st.selectbox(
            "Team",
            options=available_teams,
            index=0,
            label_visibility="collapsed"
        )
    with col_input:
        st.text_input(
            "Prompt",
            key="user_prompt_widget",
            placeholder="Enter issue symptom, error code, or task (Press Enter to send)...",
            label_visibility="collapsed",
            on_change=submit_prompt_callback
        )
    with col_btn:
        new_chat_clicked = st.button("New Chat 🔄", use_container_width=True)

if new_chat_clicked:
    st.session_state.messages = [{"role": "assistant", "content": DEFAULT_GREETING}]
    st.session_state.pending_prompt = None
    st.rerun()

if st.session_state.pending_prompt:
    prompt = st.session_state.pending_prompt
    st.session_state.pending_prompt = None
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        t0 = time.time()
        with st.spinner("Searching database..."):
            matched_chunks = hybrid_search(prompt, team_filter=selected_team, top_k=CONTEXT_CHUNKS)
        search_time = time.time() - t0

        if not matched_chunks:
            response_text = f"No matching runbooks or remediation steps found for '{prompt}'."
            st.warning(response_text)
        else:
            with st.expander("⚡ Diagnostics & Retrieval Metrics", expanded=False):
                st.markdown(
                    f'<p class="diagnostic-text">✅ Retrieved {len(matched_chunks)} context sources ({selected_team}) in <b>{search_time:.3f}s</b>. Starting generation...</p>',
                    unsafe_allow_html=True
                )

            context = ""
            for i, item in enumerate(matched_chunks):
                fn = item['meta'].get('filename', 'Unknown')
                team_name = item['meta'].get('team', 'General')
                context += f"\n--- Source {i+1} | File: {fn} | Team: {team_name} ---\n{item['text'][:2500]}\n"

            system_prompt = (
                "You are an expert Enterprise SRE Runbook Assistant.\n"
                "Your job is to present accurate troubleshooting and remediation steps strictly from the provided runbook context.\n\n"
                "STRICT RULES:\n"
                "1. Use ONLY the provided Context. Never invent commands or steps not in the Context.\n"
                "2. NEVER say 'The runbook does not contain information about X' and then contradict yourself. "
                "Focus on what IS in the provided runbook context and present it clearly.\n"
                "3. Structure your response cleanly using Markdown:\n"
                "   - **Runbook / Issue Title & Metadata**\n"
                "   - **Step-by-Step Remediation Procedures** (numbered steps)\n"
                "   - **CLI Commands** wrapped in ```bash ... ``` code blocks\n"
                "   - **Source File Reference** at the end\n"
                "4. Preserve any [LOCAL_IMAGE: ...] tags verbatim."
            )

            if is_broad_keyword_query(prompt):
                user_prompt = (
                    f"Runbook Context:\n{context}\n\n"
                    f"Task: The user searched for the topic '{prompt}'. "
                    f"Present all relevant troubleshooting procedures, diagnostic checks, and step-by-step remediation commands "
                    f"related to '{prompt}' found in the Runbook Context above."
                )
            else:
                user_prompt = (
                    f"Runbook Context:\n{context}\n\n"
                    f"User Issue / Question: {prompt}\n\n"
                    f"Provide the exact remediation steps and commands from the Runbook Context above:"
                )

            stream_placeholder = st.empty()
            response_text = ""
            t_gen = time.time()

            try:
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
                    response_text += chunk["response"]
                    stream_placeholder.markdown(response_text + "▌")

                stream_placeholder.empty()
                render_final_response(response_text)

                gen_time = time.time() - t_gen
                st.caption(f"⏱️ *Response completed in **{gen_time:.1f}s** using `{DEFAULT_MODEL}`*")

            except Exception as e:
                st.error(f"Error during text generation: {e}. Ensure '{DEFAULT_MODEL}' is pulled in Ollama.")
                response_text = "Generation failed."

            with st.expander("🔍 View Retrieved Sources", expanded=False):
                for item in matched_chunks:
                    st.markdown(f"**File:** `{item['meta'].get('filename')}` | **Match Engine:** `{item['source']}`")
                    st.code(item["text"][:600] + ("..." if len(item["text"]) > 600 else ""))

        st.session_state.messages.append({"role": "assistant", "content": response_text})
