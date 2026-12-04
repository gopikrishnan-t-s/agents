# 🤖 AI Agents

Welcome to the `agents` repository! This monorepo serves as a central hub for building, experimenting with, and showcasing modular AI agents across a wide variety of domains—ranging from personal productivity, research assistants, and developer workflows to data analysis and enterprise automation.

Each agent in this repository is designed as a self-contained project inside its own directory—complete with its own logic, tools, model integrations, and user interface—so anyone can explore, clone, and run individual agents independently.

---

## 🌟 What You'll Find Here
* 🧩 Modular, Self-Contained Projects: Every agent lives in its own folder with dedicated dependencies (`requirements.txt`) and documentation (`README.md`), making it easy to test or adopt a single agent without installing the entire repo.
* 🧠 Diverse Architectures & Use Cases: Includes RAG (Retrieval-Augmented Generation) assistants, task-automation agents, tool-calling workflows, and domain-specific copilots.
*  Flexible Model Backends: Supports both local, privacy-first Small Language Models (SLMs) via Ollama and cloud/API-based LLMs depending on the agent's specific use case.
* 🖥️ Clean User Interfaces: Agents feature modern web frontends (FastAPI + HTML/CSS/JS), interactive Python dashboards (Streamlit), or lightweight CLI/API interfaces.

## 🗂️ Available & Upcoming Agents
| Agent Folder | Agent Name | Focus Area & Capabilities | Tech Stack | Status |
| ------------ | ---------- | ------------------------- | ---------- | ------ |
| [./knowledge-assistant-agent](https://github.com/gopikrishnan-t-s/agents/tree/main/knowledge-assistant-agent) | Infra Runbook Assistant | AI-powered runbook lookup assistant. Parses multi-team .docx & .md runbooks (preserving headings, tables, and inline diagrams) to return step-by-step CLI fixes. | Python <br> Ollama (qwen2.5:3b, nomic-embed-text) <br> ChromaDB <br> BM25 <br> FastAPI <br> Streamlit | ✅ Active |
