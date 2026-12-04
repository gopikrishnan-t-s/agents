# 🤖 Enterprise AI Agents (agents)

Welcome to the `agents` repository! This monorepo serves as a central hub for modular, enterprise-ready AI agents and intelligent automation tools built for IT operations, Site Reliability Engineering (SRE), infrastructure management, and developer productivity.

Each agent in this repository is designed as a self-contained project inside its own directory—complete with its own data ingestion pipeline, retrieval/reasoning engine, and user interface—so teams can explore, clone, and run individual agents independently.

---

## 🌟 Core Engineering Pillars
* 🔒 Air-Gapped & Privacy-First: Engineered to run 100% locally using Small Language Models (SLMs) via Ollama (such as Qwen 2.5) and local vector stores (ChromaDB), ensuring sensitive runbooks, logs, and enterprise data never leave your environment.
* ⚡ Hybrid Retrieval-Augmented Generation (RAG): Combines lexical keyword search (BM25), metadata filtering, and dense vector embeddings (nomic-embed-text) to capture both exact error codes/CLI commands and conceptual incident symptoms.
* 🖥️ Dual-Interface Flexibility: Agents support both modern web frontends (FastAPI + HTML/CSS/JS with real-time token streaming) and rapid Python dashboards (Streamlit).
* 🛡️ Deterministic Guardrails: Zero-temperature generation and strict system prompts ensure responses remain grounded strictly in verified internal documentation without hallucinating commands.

## 🗂️ Available & Upcoming Agents
| Agent Folder | Agent Name | Focus Area & Capabilities | Tech Stack | Status |
| ------------ | ---------- | ------------------------- | ---------- | ------ |
| [./knowledge-assistant-agent](https://github.com/gopikrishnan-t-s/agents/tree/main/knowledge-assistant-agent) | Infra Runbook Assistant | AI-powered runbook lookup assistant. Parses multi-team .docx & .md runbooks (preserving headings, tables, and inline diagrams) to return step-by-step CLI fixes. | Python <br> Ollama (qwen2.5:3b, nomic-embed-text) <br> ChromaDB <br> BM25 <br> FastAPI <br> Streamlit | ✅ Active |
