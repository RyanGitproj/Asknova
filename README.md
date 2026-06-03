# AskNova — AI-Powered Data Analysis

![Python 3.11](https://img.shields.io/badge/Python-3.11-blue?logo=python&logoColor=white)
![React 18](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.3-3178C6?logo=typescript&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110-009688?logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)

**AskNova** is an open-source, self-hosted AI data-analysis tool that lets you
upload CSV, Excel, or PDF files and instantly ask natural-language questions
about your data. It combines SQL-on-the-fly for tabular data with Retrieval-
Augmented Generation (RAG) for documents, backed by pluggable LLM providers
so you can choose the model that fits your budget and latency needs.

Whether you are a data analyst who wants quick answers without writing SQL, a
researcher who needs to search across PDF papers, or a team that wants a
private ChatGPT-style interface over internal datasets — AskNova gives you a
production-ready stack that runs entirely on your own infrastructure. No data
leaves your machine unless you explicitly configure an external LLM provider.

The application ships with a modern React frontend featuring drag-and-drop
upload, real-time conversation history, syntax-highlighted SQL display, and
cited source passages for PDF answers. The FastAPI backend exposes a clean
REST API with automatic OpenAPI documentation, async database access, and a
layered architecture (routers → services → repositories → models) that is easy
to extend and maintain.

---

## Table of Contents

- [Architecture Diagram](#architecture-diagram)
- [Tech Stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Getting Free API Keys](#getting-free-api-keys)
- [Running Without Docker](#running-without-docker)
- [Running Tests](#running-tests)
- [How It Works](#how-it-works)
- [Project Structure](#project-structure)
- [API Endpoints](#api-endpoints)
- [Environment Variables](#environment-variables)
- [Database Migrations](#database-migrations)
- [Production Deployment](#production-deployment)
- [Security Considerations](#security-considerations)
- [License](#license)

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────┐
│                    React + TypeScript                     │
│                  (Vite + Tailwind CSS)                    │
└────────────────────────┬────────────────────────────────┘
                         │ HTTP / WebSocket
┌────────────────────────▼────────────────────────────────┐
│                     FastAPI Backend                       │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐   │
│  │ Routers   │ │ Services │ │ Repos    │ │ Models   │   │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘   │
│       │            │            │             │          │
│  ┌────▼────────────▼────────────▼─────────────▼─────┐   │
│  │              SQLAlchemy + Alembic                  │   │
│  └─────────────────────┬───────────────────────────┘   │
│                        │                                │
│  ┌─────────────┐ ┌─────▼──────┐ ┌──────────────────┐   │
│  │ DuckDB SQL  │ │ PostgreSQL │ │  FAISS + RAG     │   │
│  │  Engine     │ │            │ │  (PDF Search)    │   │
│  └─────────────┘ └────────────┘ └──────────────────┘   │
│                                                         │
│  ┌─────────────────────────────────────────────────┐    │
│  │         LLM Providers (Groq/Gemini/Ollama)      │    │
│  └─────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────┘
```

---

## Tech Stack

| Layer | Technology | Why |
|-------|-----------|-----|
| **Analytical SQL** | [DuckDB](https://duckdb.org/) | In-process, zero-config OLAP database. Loads CSV/XLSX into memory and runs analytical SQL in milliseconds — no separate server or ETL pipeline required. |
| **Vector Search** | [FAISS](https://github.com/facebookresearch/faiss) | Facebook's efficient similarity search library. Runs locally on CPU, no cloud dependency or per-query cost. Perfect for RAG over PDFs. |
| **LLM Abstraction** | [LangChain](https://www.langchain.com/) | Unified interface across Groq, Gemini, and Ollama. Handles prompt templating, provider switching, and RAG orchestration without vendor lock-in. |
| **Relational DB** | [PostgreSQL 16](https://www.postgresql.org/) | Battle-tested, production-grade relational database with full ACID compliance, UUID support, and excellent concurrency. Stores all application metadata. |
| **Backend** | [FastAPI](https://fastapi.tiangolo.com/) | Async-first Python web framework with automatic OpenAPI docs, Pydantic validation, and type-safe request/response schemas. |
| **ORM & Migrations** | [SQLAlchemy 2](https://www.sqlalchemy.org/) + [Alembic](https://alembic.sqlalchemy.org/) | Industry-standard Python ORM with async support. Alembic provides reliable, versioned schema migrations. |
| **Frontend** | [React 18](https://react.dev/) + [TypeScript](https://www.typescriptlang.org/) | Component architecture with full type safety. React Query for server state, Zustand for client state, Tailwind CSS for styling. |
| **Embeddings** | [Sentence-Transformers](https://www.sbert.net/) | High-quality local embeddings (`all-MiniLM-L6-v2`) with no API key required. 384-dimensional vectors, fast inference on CPU. |
| **PDF Extraction** | [PyMuPDF](https://pymupdf.readthedocs.io/) | Fast, reliable PDF text extraction with page-level tracking for accurate citation. |
| **Containerization** | [Docker](https://www.docker.com/) + Docker Compose | One-command dev setup with hot-reload for both frontend and backend. Production configs with multi-stage builds, health checks, and resource limits. |

---

## Prerequisites

**Option A — Docker (recommended)**

- [Docker](https://docs.docker.com/get-docker/) 24+
- [Docker Compose](https://docs.docker.com/compose/install/) v2+
- A Groq API key (free — see [Getting Free API Keys](#getting-free-api-keys))

**Option B — Local development**

- Python 3.11+
- Node.js 20+ and npm 9+
- PostgreSQL 16
- A Groq API key (free — see [Getting Free API Keys](#getting-free-api-keys))

---

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/yourusername/asknova.git
cd asknova

# 2. Configure environment variables
cp backend/.env.example backend/.env
# Edit backend/.env and add your GROQ_API_KEY

# 3. Start all services
docker compose up --build

# 4. Open the application
# Frontend:  http://localhost:3000
# Backend:   http://localhost:8000
# API docs:  http://localhost:8000/docs
```

On first launch the backend will automatically:

1. Connect to the PostgreSQL database.
2. Run any pending Alembic migrations to create the required tables.
3. Start accepting requests on port 8000.

Upload a CSV or PDF from the home page, then start asking questions!

---

## Getting Free API Keys

AskNova supports multiple LLM providers. You need at least one API key to use
the application. Both free tiers are generous enough for personal use.

### Groq (recommended)

Groq provides ultra-fast LLM inference using LPU hardware. The free tier
supports the LLaMA 3.3 70B model with generous rate limits.

1. Visit [https://console.groq.com](https://console.groq.com)
2. Sign up with your GitHub or Google account
3. Navigate to **API Keys** in the left sidebar
4. Click **Create API Key** and copy the value
5. Set `GROQ_API_KEY` in your `backend/.env`

### Google Gemini

Google's Gemini 2.0 Flash model is fast and capable, with a free tier available
through Google AI Studio.

1. Visit [https://aistudio.google.com](https://aistudio.google.com)
2. Sign in with your Google account
3. Click **Get API Key** in the left sidebar
4. Create a new project or select an existing one
5. Copy the API key and set `GEMINI_API_KEY` in your `backend/.env`
6. Change `LLM_PROVIDER=gemini` in your `backend/.env`

### Ollama (fully local)

If you want zero cloud dependency, run a local LLM with Ollama:

1. Install Ollama: [https://ollama.com](https://ollama.com)
2. Pull a model: `ollama pull qwen2.5:7b`
3. Set `LLM_PROVIDER=ollama` in your `backend/.env`
4. Ensure Ollama is running on `http://localhost:11434`

---

## Running Without Docker

If you prefer to run the services directly on your machine:

### Backend

```bash
# Create and activate a virtual environment
cd backend
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Set up PostgreSQL database
createdb asknova

# Run database migrations
alembic upgrade head

# Start the development server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start the development server
npm run dev
```

The frontend dev server runs on `http://localhost:5173` by default and proxies
API requests to the backend on port 8000.

---

## Running Tests

### Inside Docker

```bash
# Run the full test suite
docker compose exec backend pytest -v

# Run with coverage reporting
docker compose exec backend pytest --cov=app tests/

# Run only unit tests
docker compose exec backend pytest tests/unit/ -v

# Run only integration tests
docker compose exec backend pytest tests/integration/ -v

# Run a specific test file
docker compose exec backend pytest tests/unit/services/test_sql_service.py -v
```

### Locally

```bash
cd backend
source .venv/bin/activate

# Run the full test suite
pytest -v

# Run with coverage
pytest --cov=app tests/

# Run with verbose output and no header
pytest -v --no-header tests/unit/services/test_llm_service.py
```

The test suite uses `pytest-asyncio` for async service tests and includes both
unit tests (with mocked dependencies) and integration tests (with a test
database).

---

## How It Works

### Routing Logic — SQL vs. RAG

When a user asks a question about a dataset, AskNova automatically selects the
correct processing pipeline based on the file type:

```
Dataset file type?
├── CSV / XLSX  →  SQL Pipeline  (DuckDB + LLM-generated SQL)
└── PDF         →  RAG Pipeline   (FAISS semantic search + LLM answer)
```

This decision is made in the `QueryService.ask()` method and requires no
configuration from the user.

### CSV / XLSX Pipeline (SQL-first)

1. **Upload** — The file is saved to disk and loaded into an in-memory DuckDB
   table named `data`. Schema information (column names, types, sample rows) is
   extracted and stored in the `datasets.schema_info` column.
2. **Question** — The user's natural-language question is combined with the
   table schema and sent to the LLM with instructions to generate DuckDB-
   compatible SQL.
3. **SQL Extraction** — The LLM response is parsed to extract the SQL from a
   fenced code block (` ```sql ... ``` `).
4. **Execution** — The generated SQL is executed against the DuckDB table. If
   execution fails, a detailed error is returned.
5. **Answer Generation** — The SQL query, result rows, and original question
   are sent back to the LLM, which produces a natural-language summary with
   specific numbers and values from the result.
6. **Persistence** — Both the user question and the assistant answer are saved
   as messages in the conversation, with the SQL query and result count stored
   in the assistant message's `metadata_json` field.

### PDF Pipeline (RAG)

1. **Upload** — The PDF is processed page by page using PyMuPDF. Each page's
   text is extracted with page number tracking.
2. **Chunking** — Page text is split into ~2000-character chunks with 200-
   character overlap (~500 tokens per chunk), preserving page attribution.
3. **Embedding** — All chunks are embedded using Sentence-Transformers
   (`all-MiniLM-L6-v2`), producing 384-dimensional normalized vectors.
4. **Indexing** — A FAISS `IndexFlatIP` (inner-product / cosine similarity)
   index is built and persisted to disk alongside a JSON metadata file mapping
   vector positions to text and page numbers.
5. **Question** — The user's question is embedded and searched against the
   FAISS index. The top-5 most similar passages are retrieved.
6. **Answer Generation** — Retrieved passages (with page citations) are
   provided as context to the LLM, which generates an answer referencing
   specific page numbers.
7. **Persistence** — The exchange is saved as messages with source passage
   metadata stored in `metadata_json`.

### LLM Provider Abstraction

AskNova uses a provider abstraction (`LLMProvider` ABC) with three concrete
implementations:

| Provider | Class | Key Config | Best For |
|----------|-------|-----------|----------|
| **Groq** | `GroqProvider` | `GROQ_API_KEY` | Fastest inference, free tier, production workloads |
| **Gemini** | `GeminiProvider` | `GEMINI_API_KEY` | Google ecosystem, long context, multimodal |
| **Ollama** | `OllamaProvider` | `OLLAMA_BASE_URL` | Fully local, air-gapped environments, no API key |

Switch providers by changing `LLM_PROVIDER` in your `.env`, or override
per-request via the `llm_provider` field in query requests.

---

## Project Structure

```
asknova/
├── backend/
│   ├── alembic/                    # Database migrations
│   │   ├── versions/               # Migration scripts
│   │   │   └── 001_initial_tables.py
│   │   ├── env.py                  # Async Alembic environment
│   │   └── script.py.mako          # Migration template
│   ├── alembic.ini                 # Alembic configuration
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI app factory & lifespan
│   │   ├── config.py               # Pydantic settings (env vars)
│   │   ├── database.py             # Async engine, session factory, Base
│   │   ├── exceptions/             # Custom exceptions & handlers
│   │   │   ├── __init__.py
│   │   │   └── handlers.py
│   │   ├── middleware/             # Logging, rate limiting
│   │   │   ├── __init__.py
│   │   │   ├── logging.py
│   │   │   └── rate_limit.py
│   │   ├── models/                 # SQLAlchemy ORM models
│   │   │   ├── __init__.py
│   │   │   ├── dataset.py
│   │   │   ├── conversation.py
│   │   │   └── message.py
│   │   ├── repositories/           # Data access layer
│   │   │   ├── __init__.py
│   │   │   ├── dataset_repo.py
│   │   │   ├── conversation_repo.py
│   │   │   └── message_repo.py
│   │   ├── routers/                # FastAPI route handlers
│   │   │   ├── __init__.py
│   │   │   ├── health.py
│   │   │   ├── datasets.py
│   │   │   ├── conversations.py
│   │   │   ├── query.py
│   │   │   └── llm.py
│   │   ├── schemas/                # Pydantic request/response models
│   │   │   ├── __init__.py
│   │   │   ├── dataset.py
│   │   │   ├── conversation.py
│   │   │   ├── message.py
│   │   │   └── query.py
│   │   └── services/               # Business logic layer
│   │       ├── __init__.py
│   │       ├── dataset_service.py
│   │       ├── conversation_service.py
│   │       ├── query_service.py
│   │       ├── sql_service.py       # DuckDB SQL pipeline
│   │       ├── rag_service.py       # FAISS RAG pipeline
│   │       ├── ingestion_service.py
│   │       └── llm_service.py       # LLM provider abstraction
│   ├── data/
│   │   ├── sample/                 # Sample data files
│   │   │   └── sales_data.csv
│   │   ├── uploads/                # User-uploaded files (gitignored)
│   │   └── faiss_indexes/          # Persisted FAISS indexes (gitignored)
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py
│   │   ├── unit/
│   │   │   ├── __init__.py
│   │   │   └── services/
│   │   │       ├── __init__.py
│   │   │       ├── test_sql_service.py
│   │   │       ├── test_rag_service.py
│   │   │       ├── test_llm_service.py
│   │   │       ├── test_dataset_service.py
│   │   │       └── test_conversation_service.py
│   │   └── integration/
│   │       ├── __init__.py
│   │       ├── test_health_api.py
│   │       ├── test_datasets_api.py
│   │       └── test_query_api.py
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── pytest.ini
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── main.tsx                # React entry point
│   │   ├── App.tsx                 # Route definitions
│   │   ├── index.css               # Tailwind base styles
│   │   ├── lib/
│   │   │   └── api.ts              # Axios API client
│   │   ├── store/
│   │   │   └── index.ts            # Zustand store
│   │   ├── types/
│   │   │   └── index.ts            # TypeScript type definitions
│   │   ├── components/             # Shared UI components
│   │   │   ├── Layout.tsx
│   │   │   ├── Navbar.tsx
│   │   │   ├── Button.tsx
│   │   │   ├── Input.tsx
│   │   │   ├── FileDropzone.tsx
│   │   │   ├── ResultTable.tsx
│   │   │   ├── SqlDisplay.tsx
│   │   │   ├── SourcePassages.tsx
│   │   │   ├── LoadingSpinner.tsx
│   │   │   ├── LoadingSkeleton.tsx
│   │   │   └── ErrorMessage.tsx
│   │   ├── features/               # Feature-based modules
│   │   │   ├── upload/
│   │   │   │   ├── UploadSection.tsx
│   │   │   │   └── useUpload.ts
│   │   │   ├── datasets/
│   │   │   │   ├── DatasetList.tsx
│   │   │   │   ├── DatasetCard.tsx
│   │   │   │   └── useDatasets.ts
│   │   │   ├── conversations/
│   │   │   │   ├── ConversationSidebar.tsx
│   │   │   │   └── useConversations.ts
│   │   │   └── chat/
│   │   │       ├── ChatInterface.tsx
│   │   │       ├── ChatMessage.tsx
│   │   │       ├── ChatInput.tsx
│   │   │       └── useChat.ts
│   │   └── pages/                  # Route-level pages
│   │       ├── Home.tsx
│   │       ├── Chat.tsx
│   │       └── Datasets.tsx
│   ├── public/
│   ├── index.html
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   ├── Dockerfile
│   ├── Dockerfile.dev
│   ├── nginx.conf
│   └── .env.example
├── docker-compose.yml              # Development Docker Compose
├── docker-compose.prod.yml         # Production Docker Compose override
└── README.md
```

---

## API Endpoints

All endpoints are prefixed with `/api` unless noted. The full interactive API
documentation is available at `http://localhost:8000/docs` (Swagger UI) or
`http://localhost:8000/redoc` (ReDoc) when the backend is running.

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check — returns `{status, version}` |
| `POST` | `/api/datasets/` | Upload a new dataset file (CSV, XLSX, or PDF). Accepts `multipart/form-data` with a `file` field. |
| `GET` | `/api/datasets/` | List all datasets (paginated with `skip` and `limit` query params). |
| `GET` | `/api/datasets/{dataset_id}` | Get detailed information about a dataset, including its conversations. |
| `DELETE` | `/api/datasets/{dataset_id}` | Delete a dataset and all associated resources (conversations, messages, files, FAISS indexes). |
| `POST` | `/api/datasets/{dataset_id}/ask` | Ask a question about a dataset. Body: `{question, conversation_id?, llm_provider?}`. Routes to SQL or RAG pipeline automatically. |
| `POST` | `/api/ask/free` | Free-form chat without a dataset context. Body: `{question, llm_provider?}`. |
| `GET` | `/api/datasets/{dataset_id}/conversations` | List all conversations for a dataset. |
| `GET` | `/api/conversations/{conversation_id}/messages` | Get all messages for a conversation in chronological order. |
| `DELETE` | `/api/conversations/{conversation_id}` | Delete a conversation and all its messages. |
| `GET` | `/api/llm/providers` | List available LLM providers with their status and configured model. |

### Example Request

```bash
# Upload a CSV file
curl -X POST http://localhost:8000/api/datasets/ \
  -F "file=@sales_data.csv"

# Ask a question
curl -X POST http://localhost:8000/api/datasets/{dataset_id}/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the average revenue by region?"}'

# Free-form chat
curl -X POST http://localhost:8000/api/ask/free \
  -H "Content-Type: application/json" \
  -d '{"question": "Explain the difference between INNER JOIN and LEFT JOIN"}'
```

---

## Environment Variables

All configuration is managed through environment variables, loaded from a
`.env` file in the `backend/` directory. Copy `.env.example` to get started:

```bash
cp backend/.env.example backend/.env
```

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql+asyncpg://postgres:postgres@localhost:5432/asknova` | PostgreSQL connection string (async driver) |
| `SECRET_KEY` | `super-secret-key-change-in-production` | Secret key for signing tokens — **change in production** |
| `LLM_PROVIDER` | `groq` | Active LLM provider: `groq`, `gemini`, or `ollama` |
| `GROQ_API_KEY` | — | Groq API key (get one free at console.groq.com) |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Groq model to use |
| `GEMINI_API_KEY` | — | Google Gemini API key |
| `GEMINI_MODEL` | `gemini-2.0-flash` | Gemini model to use |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_MODEL` | `qwen2.5:7b` | Ollama model to use |
| `EMBEDDINGS_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Sentence-transformers model for embeddings |
| `FAISS_INDEX_PATH` | `./data/faiss_indexes` | Directory for persisted FAISS indexes |
| `MAX_FILE_SIZE_MB` | `50` | Maximum upload file size in megabytes |
| `RATE_LIMIT_PER_MINUTE` | `20` | API rate limit per minute per client |
| `UPLOAD_DIR` | `./data/uploads` | Directory for uploaded files |

---

## Database Migrations

AskNova uses Alembic for database schema migrations. The migration environment
is configured for async SQLAlchemy with `asyncpg`.

### Running Migrations

```bash
# Apply all pending migrations
alembic upgrade head

# Check current migration version
alembic current

# View migration history
alembic history --verbose

# Rollback the last migration
alembic downgrade -1

# Rollback to a specific revision
alembic downgrade 001

# Generate a new migration (autogenerate from model changes)
alembic revision --autogenerate -m "add_new_column"
```

### Inside Docker

```bash
docker compose exec backend alembic upgrade head
docker compose exec backend alembic current
```

### Migration Structure

The initial migration (`001_initial_tables.py`) creates three tables:

- **datasets** — Stores uploaded file metadata (name, type, path, row/page
  counts, schema JSON, timestamps).
- **conversations** — Groups messages by dataset, with a title and timestamps.
  Foreign key to `datasets.id` with `ON DELETE CASCADE`.
- **messages** — Individual user/assistant messages with role, content, and
  optional metadata JSON (SQL queries, source passages). Foreign key to
  `conversations.id` with `ON DELETE CASCADE`.

All primary keys are PostgreSQL UUIDs (auto-generated). Timestamps use
`TIMESTAMP WITH TIME ZONE` with `server_default=now()`.

---

## Production Deployment

### Option A: Docker Compose (single server)

```bash
# Build and start production containers
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

The production compose file:

- Runs the backend with `--workers 4` (no hot-reload)
- Builds the frontend into a static SPA served by Nginx with API proxy
- Adds health checks and `unless-stopped` restart policies
- Sets memory limits (2 GB backend, 512 MB PostgreSQL)
- Uses named Docker volumes for persistent data

### Option B: Railway (backend) + Vercel (frontend)

**Backend on Railway:**

1. Create a new Railway project and connect your GitHub repository.
2. Set the root directory to `backend`.
3. Add a PostgreSQL plugin to the project.
4. Set the following environment variables:

```
DATABASE_URL=<provided by Railway PostgreSQL plugin>
SECRET_KEY=<generate a strong random string>
LLM_PROVIDER=groq
GROQ_API_KEY=<your key>
```

5. Deploy. Railway auto-detects the Dockerfile.

**Frontend on Vercel:**

1. Import the repository into Vercel.
2. Set the root directory to `frontend`.
3. Set the build command to `npm run build`.
4. Set the output directory to `dist`.
5. Set the environment variable:

```
VITE_API_URL=https://your-railway-backend.up.railway.app
```

6. Deploy.

### Option C: Bare Metal / VPS

```bash
# 1. Install dependencies
sudo apt update && sudo apt install -y python3.11 python3.11-venv nodejs npm postgresql-16

# 2. Set up the database
sudo -u postgres createdb asknova
sudo -u postgres createuser -P asknova_user

# 3. Backend setup
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head

# 4. Run with Gunicorn + Uvicorn workers
gunicorn app.main:app -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000 --workers 4

# 5. Frontend build
cd ../frontend
npm install
npm run build
# Serve the dist/ directory with Nginx, proxying /api to the backend
```

### Docker Production Build

The backend `Dockerfile` uses a multi-stage build:

1. **Builder stage** — Installs Python dependencies into a virtual environment.
2. **Runtime stage** — Copies the venv and application code into a slim image,
   runs as a non-root user.

The frontend `Dockerfile` also uses a multi-stage build:

1. **Builder stage** — Installs npm dependencies and runs `vite build`.
2. **Runtime stage** — Copies the built assets into an Nginx image with a
   custom `nginx.conf` that proxies `/api` requests to the backend.

---

## Security Considerations

- **SQL Injection**: Generated SQL is executed against DuckDB (in-memory, not
  PostgreSQL). The DuckDB connection is sandboxed — it only has access to the
  `data` table for that specific dataset. Destructive DDL statements (DROP,
  ALTER, CREATE) are not supported by the query execution layer.
- **API Keys**: Never commit `.env` files to version control. The `.env.example`
  file contains only placeholder values.
- **CORS**: The development configuration allows all origins (`*`). In
  production, set specific allowed origins in the FastAPI CORS middleware.
- **Rate Limiting**: A configurable per-IP rate limit (`RATE_LIMIT_PER_MINUTE`)
  is enforced via custom middleware.
- **File Uploads**: Maximum file size is configurable (`MAX_FILE_SIZE_MB`).
  Only CSV, XLSX, and PDF MIME types are accepted.
- **SECRET_KEY**: Change the default secret key before deploying to production.
  Generate one with: `python -c "import secrets; print(secrets.token_urlsafe(32))"`
- **Database**: Use strong, unique passwords for PostgreSQL in production. The
  default credentials in `docker-compose.yml` are for development only.
- **HTTPS**: Always serve the application over HTTPS in production. Use a
  reverse proxy (Nginx, Caddy, Cloudflare) to terminate TLS.

---

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file
for details.

```
MIT License

Copyright (c) 2025 AskNova Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
