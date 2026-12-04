# 🌐 Infra Runbook Assistant — FastAPI + Native Web UI

This directory contains the **FastAPI Backend (`server.py`)** and **Native HTML/CSS/JS Frontend (`static/`)** for the Infra Runbook Assistant. It provides real-time NDJSON token streaming, custom dark-purple glassmorphism styling, and zero-reload interactions.

---

## 📸 UI Screenshots

### 1. Landing Screen & Initial Greeting
<img width="1357" height="930" alt="Landing page" src="https://github.com/user-attachments/assets/f5c9096f-52ba-42c4-9dde-4a3010cb1b9f" />

### 2. Real-Time Streaming Remediation & Diagnostics
<img width="1357" height="930" alt="User query" src="https://github.com/user-attachments/assets/b9453573-d01e-4a79-9766-51eb87d40870" />

---

## ✨ Key UI & Backend Highlights

- **Real-Time NDJSON Streaming (`POST /api/chat`):** Streams retrieval metadata first (`search_time`, matched sources), followed by live LLM tokens from `qwen2.5:3b`.
- **Dynamic Header Transition:** Displays a centered title on launch that smoothly transitions into a fixed top navigation bar with a **New Chat 🔄** button once a conversation begins.
- **Left / Right Conversational Layout:** User queries align to the right with a lavender avatar (`#B9A7E6`), while assistant remediation steps align to the left with a volt-accent avatar (`#E8FF3A`).
- **Precision Hybrid Search:** Combines exact substring matching, runbook filename boosting, BM25 lexical search, and ChromaDB dense vector search (`nomic-embed-text`).

---

## 📂 Folder Contents

```text
static_ui/
├── README.md            # Documentation for the FastAPI + Web UI
└── static/
    ├── index.html       # Semantic layout (Top bar, chat viewport, floating bottom bar)
    ├── style.css        # Custom dark purple (#241B3A), lavender (#B9A7E6) & volt (#E8FF3A) styles
    └── app.js           # Fetch stream reader, Markdown renderer (Marked.js) & state logic
```

---

## 🚀 How to Run

From the **root** repository directory (`infra-runbook-assistant/`), ensure `python ingest_doc.py` has been run at least once, then start Uvicorn:

```bash
uvicorn static_ui.server:app --reload --port 8000
```

*(Note: If running directly inside the `static_ui/` folder, ensure `static` mount path and `PERSIST_DIRECTORY` point to the parent root folder).*

Open your browser at: **`http://localhost:8000`**
