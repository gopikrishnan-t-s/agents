# ⚡ Infra Runbook Assistant

**AI-Powered Enterprise SRE Incident Remediation & Runbook Lookup Assistant**  
*100% Local, Air-Gapped Hybrid RAG powered by Ollama (`qwen2.5:3b` & `nomic-embed-text`), ChromaDB, and BM25.*

---

## 📖 Overview

**Infra Runbook Assistant** is a privacy-first, air-gapped Retrieval-Augmented Generation (RAG) platform built for Site Reliability Engineering (SRE) and IT Operations teams. It ingests complex multi-page enterprise runbooks (`.docx`, `.md`, `.txt`)—preserving document hierarchy, converting Word tables into Markdown, and extracting inline architecture diagrams—and enables engineers to query incident remediation steps in real time with zero external data egress.

### ✨ Key Features

- **🔒 100% Air-Gapped & Private:** Runs entirely on local infrastructure using Ollama. No runbook data, IP addresses, or credentials ever leave your network.
- **🔍 Precision Hybrid Search:** Combines **Exact Substring & Filename Matching**, **BM25 Lexical Search** (for exact error codes like `ORA-12170`, `CrashLoopBackOff`, or KB IDs), and **Dense Vector Search** (`nomic-embed-text` via ChromaDB) with procedural re-ranking.
- **📄 Multi-Modal `.docx` Ingestion:** Parses 60+ page Word runbooks while preserving `Heading 1/2/3` boundaries, converting tables into clean Markdown tables, and extracting embedded diagrams to `assets/images/` for inline rendering.
- **⚡ Incremental SHA-256 Delta Indexing:** Tracks file hashes in `ingestion_manifest.json` so only new or modified runbooks are re-indexed, completing updates in seconds.
- **🖥️ Dual Frontend Options:**
  1. **FastAPI + Native HTML/CSS/JS (`server.py`):** Ultra-fast NDJSON token streaming with a custom dark theme, dynamic top bar, and one-click CLI copy buttons.
  2. **Streamlit Enterprise UI (`ui.py`):** Clean, single-file Python dashboard with a unified bottom action bar and collapsible retrieval diagnostics.

---

## 🧠 Model Architecture

| Component | Model / Engine | Role in Pipeline |
| :--- | :--- | :--- |
| **Generative LLM** | `qwen2.5:3b` (via Ollama) | Lightweight 3B Small Language Model (SLM) configured with `temperature=0.0` for deterministic, non-hallucinated extraction of step-by-step CLI procedures. |
| **Dense Embeddings** | `nomic-embed-text` (via Ollama) | High-dimensional semantic embedding model (8192 context length) for conceptual symptom matching stored in ChromaDB. |
| **Lexical Index** | `BM25Okapi` (`rank_bm25`) | Pre-computed keyword index (`bm25_cache.pkl`) for instant exact-match lookups on error strings, flags, and service names. |

---

## 📂 Project Directory Structure

```text
infra-runbook-assistant/
├── ingest_doc.py                # Incremental SHA-256 document parser & hybrid indexer
├── server.py                    # FastAPI backend with NDJSON streaming & hybrid search
├── ui.py                        # Standalone Streamlit chat interface
├── requirements.txt             # Python package dependencies
├── static/                      # Native Web Frontend (HTML, CSS, JS)
│   ├── index.html
│   ├── style.css
│   └── app.js
├── assets/images/               # Extracted inline diagrams from .docx runbooks
└── Knowledge/                   # Source Runbooks organized by Team subfolder
    ├── Database/
    ├── Kubernetes/
    └── Middleware/


🚀 Prerequisites & Installation

1. Install Ollama & Pull Required Models

Download and install Ollama, ensure the service is running on port 11434, and pull the required models:

# Pull the 3B generative model for fast CPU/GPU inference
ollama pull qwen2.5:3b

# Pull the embedding model for vector indexing
ollama pull nomic-embed-text


2. Clone the Repository & Create a Virtual Environment

⚠️ Windows Corporate Laptop Note: Avoid creating your virtual environment inside a real-time synced OneDrive folder (which can trigger file locks). Use a local directory such as C:\Developer\infra-runbook-assistant.

git clone https://github.com/<your-org>/infra-runbook-assistant.git
cd infra-runbook-assistant

# Create virtual environment
python -m venv venv

# Activate on Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# Activate on Linux / macOS / WSL2
source venv/bin/activate


3. Install Python Dependencies

pip install --upgrade pip
pip install -r requirements.txt


📚 Step 1: Add Runbooks & Run Ingestion

Place your .docx, .md, or .txt runbooks inside the Knowledge/ folder, grouped by team subfolder (e.g., Knowledge/Database/MySQL_Runbook.docx, Knowledge/Kubernetes/Pod_Runbook.md).

Run the ingestion script to chunk documents, extract inline diagrams, build the ChromaDB vector store, and cache the BM25 index:

python ingest_doc.py


Note: Subsequent runs of python ingest_doc.py will automatically skip unchanged files using SHA-256 hash verification.

💻 Step 2: Launch the Application

You can run the assistant using either the FastAPI Web App or the Streamlit UI:

Option A: Run the FastAPI + Native Web UI (Recommended)

uvicorn server:app --reload --port 8000


Open your browser to http://localhost:8000.

Option B: Run the Streamlit Interface

streamlit run ui.py


Open your browser to http://localhost:8501.

🛠️ API Endpoints (server.py)

Method

Endpoint

Description

GET

/

Serves the native web interface (static/index.html).

GET

/api/info

Returns active LLM model, embedding model, description, and greeting metadata.

GET

/api/teams

Returns dynamically discovered team partitions from the indexed metadata.

POST

/api/chat

Executes hybrid search and streams NDJSON events (meta, token, done, error).

🔧 Troubleshooting Common Issues

WinError 10061: No connection could be made because the target machine actively refused it

Cause: The local Ollama server is not running.

Fix: Launch Ollama from your Start Menu or run ollama serve in a separate terminal, and verify http://localhost:11434 shows "Ollama is running".

Fatal error in launcher: Unable to create process using ... venv\Scripts\python.exe

Cause: The project folder or venv was moved or renamed after creation.

Fix: Delete the venv folder (rm -rf venv or Remove-Item -Recurse -Force .\venv), recreate it with python -m venv venv, and run pip install -r requirements.txt.

Force a Full Re-Index:

If you change chunk sizes in ingest_doc.py, delete chroma_db/, bm25_cache.pkl, and ingestion_manifest.json, then run python ingest_doc.py again.


---

## 5. Quick Git Commands to Push Your Project

Once you have created `.gitignore`, `requirements.txt`, and `README.md` in your project root, run these commands in your terminal to push to GitHub:

```bash
# 1. Initialize Git repository
git init

# 2. Create the .gitkeep file so the assets/images directory structure is tracked
New-Item -ItemType File -Path .\assets\images\.gitkeep -Force

# 3. Stage all files (gitignore will automatically exclude venv/ and chroma_db/)
git add .

# 4. Verify that venv/ and chroma_db/ are NOT staged
git status

# 5. Commit and push to your remote GitHub repository
git commit -m "Initial commit: Air-gapped SRE Runbook Assistant with Hybrid RAG"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo-name>.git
git push -u origin main
