\# Project: ContractIQ — Intelligent Contract \& Document Intelligence Platform



\## What this project is

An AI-powered platform that helps companies manage, search, understand, and draft contracts. Companies upload their PDFs/DOCX contracts, and the system extracts structured data (parties, dates, clauses, obligations), classifies clause types, scores risk, and lets users ask natural language questions about their entire contract portfolio.



\## The real-world problem

Startups and mid-sized companies (50-500 employees) manage hundreds of contracts using scattered Google Drive folders, email attachments, and spreadsheets. They miss renewal deadlines (losing $100k+), can't find specific clauses when needed (taking hours of manual PDF reading), and have zero visibility into contractual risk during fundraising or audits. Enterprise CLM tools cost $50k+/year. ContractIQ fills the gap.



\## Full architecture (4 layers)



\### Layer 1 — Frontend (React + Next.js 14 App Router + TypeScript + Tailwind)

\- Dashboard: contract portfolio health, expiration timelines, risk heatmaps (Recharts)

\- Chat UI: RAG-powered natural language queries with streaming SSE responses

\- Document viewer: PDF rendering with highlighted annotations for extracted entities/clauses

\- Upload interface: drag-and-drop PDF/DOCX with processing status

\- State: React Query (server), Zustand (client)



\### Layer 2 — Backend (FastAPI + Python)

\- Auth: JWT + OAuth2, role-based access (admin, legal, viewer)

\- Ingestion API: async document processing via Celery + Redis queue

\- Query API: search + chat endpoints with streaming

\- Webhooks: Slack/email alerts for upcoming deadlines

\- ORM: SQLAlchemy + Alembic migrations

\- Validation: Pydantic models for all request/response schemas



\### Layer 3 — ML + Agent Pipeline

\- Document parsing: PyMuPDF + pdfplumber (PDF), python-docx (DOCX), layout-aware chunking

\- NER: spaCy/HuggingFace transformer fine-tuned on legal entities (parties, dates, amounts, jurisdiction)

\- Clause classification: BERT-base fine-tuned multi-label classifier (termination, liability, IP, payment, auto-renewal, confidentiality, indemnification, non-compete)

\- Risk scoring: anomaly detection on clause deviations from corpus baseline

\- Embeddings: sentence-transformers → Qdrant vector store

\- RAG: LangChain/LlamaIndex, hybrid search (dense + BM25), cross-encoder reranking

\- Agents: extraction agent (structured data from docs), comparison agent (cross-doc diff), drafting agent (clause library assembly)

\- Orchestrator: shared state manifest, no direct agent-to-agent communication



\### Layer 4 — Data

\- PostgreSQL: contracts metadata, users, organizations, obligations, audit logs

\- Qdrant: vector embeddings for semantic search

\- Redis: caching + Celery task queue

\- S3/MinIO: raw file storage (original PDFs/DOCX)



\## Project structure

contractiq/

├── docker-compose.yml

├── .env.example

├── README.md

├── backend/

│   ├── app/

│   │   ├── main.py              # FastAPI app entry

│   │   ├── config.py            # Settings via pydantic-settings

│   │   ├── database.py          # SQLAlchemy engine + session

│   │   ├── api/

│   │   │   ├── routes/

│   │   │   │   ├── auth.py

│   │   │   │   ├── documents.py

│   │   │   │   ├── search.py

│   │   │   │   └── chat.py

│   │   │   └── dependencies.py

│   │   ├── models/              # SQLAlchemy models

│   │   │   ├── user.py

│   │   │   ├── document.py

│   │   │   ├── clause.py

│   │   │   └── obligation.py

│   │   ├── schemas/             # Pydantic schemas

│   │   ├── services/

│   │   │   ├── ingestion.py     # Document parsing + processing

│   │   │   ├── embedding.py     # Vector generation + storage

│   │   │   ├── extraction.py    # NER + clause classification

│   │   │   └── search.py        # Hybrid search logic

│   │   ├── ml/

│   │   │   ├── ner/             # Named entity recognition

│   │   │   ├── classifier/      # Clause classifier

│   │   │   └── embeddings/      # Sentence transformer wrapper

│   │   ├── agents/

│   │   │   ├── orchestrator.py

│   │   │   ├── extraction.py

│   │   │   ├── comparison.py

│   │   │   └── drafting.py

│   │   └── workers/

│   │       └── tasks.py         # Celery tasks

│   ├── alembic/

│   ├── tests/

│   ├── requirements.txt

│   └── Dockerfile

├── frontend/

│   ├── src/

│   │   ├── app/                 # Next.js App Router

│   │   ├── components/

│   │   │   ├── dashboard/

│   │   │   ├── chat/

│   │   │   ├── documents/

│   │   │   └── upload/

│   │   ├── lib/

│   │   │   ├── api.ts           # API client

│   │   │   └── store.ts         # Zustand store

│   │   └── types/

│   ├── package.json

│   ├── tailwind.config.ts

│   └── Dockerfile

└── scripts/

└── seed\_sample\_contracts.py



\## Phased build plan

\- Phase 1: Foundation (Docker, DB, ingestion pipeline, basic upload UI, document CRUD)

\- Phase 2: ML pipeline (NER, clause classification, extraction agent, metadata dashboard)

\- Phase 3: RAG + chat (hybrid search, chat UI with streaming, citations)

\- Phase 4: Advanced agents + polish (comparison, risk scoring, alerts, drafting agent)



\## My background

Data Science and ML focused. This project is meant to showcase full-stack + ML + LLM/RAG + agent skills in one coherent product that solves a real business problem.



\## Coding preferences

\- Always write tests alongside implementation

\- Use type hints everywhere in Python

\- Prefer explicit over implicit

\- Keep functions small and single-purpose

\- Use async where it makes sense (FastAPI endpoints, DB queries)

\- Docker Compose for local dev — everything should work with `docker compose up`

