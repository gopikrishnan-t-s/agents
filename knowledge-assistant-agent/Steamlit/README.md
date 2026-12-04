# ⚡ Infra Runbook Assistant — Streamlit Enterprise UI

This directory contains the standalone, single-file **Streamlit Application (`ui.py`)** for the Infra Runbook Assistant. It features a clean, business-ready light green theme, collapsible diagnostic metrics, one-click code copy buttons, and a unified single-line bottom bar.

---

## 📸 UI Screenshots

### 1. Clean Enterprise Landing View
<img width="1357" height="930" alt="Landing view" src="https://github.com/user-attachments/assets/0a0c4d0e-7ba1-4f1e-8b59-857f3e8eb3f7" />

### 2. Step-by-Step CLI Remediation & Source Citations
<img width="1357" height="930" alt="Query Output" src="https://github.com/user-attachments/assets/741af543-5ca7-4c6c-9067-255c107785dd" />

---

## ✨ Key Features

- **Unified 3-Column Bottom Bar:** Combines the **Team Selector Dropdown**, **Symptom/Error Prompt Input**, and **New Chat 🔄** button into a single, aligned bottom bar (`#f4f6f4` with `#81c784` border).
- **Resource Caching (`@st.cache_resource`):** Loads ChromaDB (`nomic-embed-text`) and the pre-computed `bm25_cache.pkl` index into memory once at startup for sub-second retrieval latency.
- **Collapsible Diagnostics & Source Inspection:** Tucks retrieval latency (`⚡ Diagnostics & Retrieval Metrics`) and raw document chunks (`🔍 View Retrieved Sources`) into clean, unexpanded dropdown drawers.
- **Inline Diagram Rendering:** Automatically parses `[LOCAL_IMAGE: ...]` anchors from `.docx` runbooks and renders the extracted images inline.

---

## 📂 Folder Contents

```text
streamlit_ui/
├── README.md            # Documentation for the Streamlit UI
└── ui.py                # Complete Streamlit frontend & hybrid RAG controller
```

---

## 🚀 How to Run

From the **root** repository directory (`infra-runbook-assistant/`), ensure `python ingest_doc.py` has been run, then launch Streamlit:

```bash
streamlit run streamlit_ui/ui.py
```

Open your browser at: **`http://localhost:8501`**
