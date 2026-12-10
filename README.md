# DocuMind – RAG-Based Document Q&A Assistant

DocuMind is a beginner-friendly, modular full-stack Retrieval-Augmented Generation (RAG) application. Users can register and log in securely, upload PDF, DOCX, and TXT documents, ask questions grounded in their uploaded content, and receive answers with filename and page-number source citations—with strict per-user document and vector search isolation.

> **Status (Phases 1–4 Complete):** Full-stack application complete with FastAPI + MongoDB + FAISS backend, JWT authentication, per-user isolation, and a responsive light-theme React frontend for auth, dashboard, document management, and AI chat with citations.

---

## Features

- **Secure Authentication:** Registration and login pages connected to `POST /api/auth/register` and `POST /api/auth/login` with `bcrypt` password hashing, JWT Bearer tokens, `GET /api/auth/me` session verification, protected routes, and expired-token handling.
- **Dashboard & Navigation:** Responsive light-theme UI with sidebar navigation, personalized welcome card, document/page/chunk metrics, and quick upload/chat actions.
- **Multi-Format Document Management:** Upload `.pdf` (PyMuPDF), `.docx` (`python-docx`), and `.txt` files, view uploaded metadata, and delete documents from MongoDB, disk, and FAISS.
- **Overlapping Text Chunking:** Configurable `CHUNK_SIZE` and `CHUNK_OVERLAP` per page so citations always retain accurate page numbers.
- **Semantic Vector Search:** Generates L2-normalized embeddings with `Sentence-Transformers` and searches with `FAISS` (`IndexFlatIP`).
- **AI Document Chat with Citations:** Interactive Q&A chat interface displaying grounded answers with `[filename, page_number]` citation cards and snippets, plus clear notices when an answer is not supported by uploaded documents.
- **Per-User Isolation:** Each user's files (`backend/storage/uploads/<user_id>/`), MongoDB metadata, and FAISS index (`backend/storage/faiss_indexes/<user_id>/`) are strictly isolated, with ownership validation on every request.

---

## Tech Stack

- **Frontend:** React 19, Vite, React Router, JavaScript, Tailwind CSS v4, Vitest + React Testing Library
- **Backend:** Python 3.12, FastAPI, Uvicorn, Pydantic Settings
- **Database & Auth:** MongoDB (`pymongo`), JWT (`PyJWT`), `bcrypt`
- **RAG Pipeline:** PyMuPDF (`pymupdf`), `python-docx`, `sentence-transformers`, `faiss-cpu`, `openai`

---

## Project Structure

```text
DocuMind/
├── .env.example                          # Environment variable template (copy to .env)
├── .gitignore                            # Git ignore rules
├── README.md                             # Project documentation
├── backend/
│   ├── requirements.txt                  # Python dependencies
│   ├── app/
│   │   ├── main.py                       # FastAPI app entry point, CORS, lifespan & routers
│   │   ├── core/
│   │   │   ├── config.py                 # Pydantic settings loaded from root .env
│   │   │   └── security.py               # bcrypt hashing, JWT helpers & get_current_user
│   │   ├── db/
│   │   │   └── mongodb.py                # MongoDB client, index creation & health check
│   │   ├── models/
│   │   │   ├── auth.py                   # Register, login, user & token schemas
│   │   │   ├── document.py               # Document metadata, list & delete schemas
│   │   │   └── rag.py                    # Upload, question & citation schemas
│   │   ├── routes/
│   │   │   ├── auth.py                   # /api/auth/* endpoints
│   │   │   ├── documents.py              # /api/documents/* endpoints
│   │   │   ├── health.py                 # /api/health endpoint
│   │   │   └── qa.py                     # /api/qa/ask endpoint
│   │   └── services/
│   │       ├── document_extractor.py     # PDF, DOCX & TXT text extraction
│   │       ├── text_chunker.py           # Overlapping page-aware text chunking
│   │       ├── embedding_service.py      # Sentence-Transformers embedding service
│   │       ├── vector_store.py           # FAISS index storage, search & deletion
│   │       ├── llm_service.py            # Grounded LLM prompt & API client
│   │       └── rag_service.py            # End-to-end RAG orchestration service
│   ├── storage/
│   │   ├── uploads/                      # Per-user uploaded files (gitignored)
│   │   └── faiss_indexes/                # Per-user FAISS indexes (gitignored)
│   └── tests/
│       ├── test_rag_pipeline.py          # Extraction, chunking, FAISS & citation tests
│       └── test_auth_and_isolation.py    # Auth, ownership, isolation & deletion tests
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js                    # Vite + Tailwind v4 config (reads root .env)
    ├── vitest.config.js                  # Vitest + jsdom test configuration
    └── src/
        ├── api/client.js                 # Backend API client with JWT & 401 handling
        ├── components/                   # ProtectedRoute, GuestRoute, SidebarLayout, Upload, List, ChatMessage
        ├── context/AuthContext.jsx       # Auth state, /api/auth/me check & logout
        ├── hooks/useDocuments.js         # Document listing, upload & deletion hook
        ├── pages/                        # Login, Register, Dashboard, Documents & Chat pages
        ├── tests/                        # Vitest + React Testing Library test suite
        ├── App.jsx                       # Application routes & AuthProvider
        ├── index.css                     # Tailwind CSS entry
        └── main.jsx                      # React DOM entry point
```

---

## API Endpoints

Interactive Swagger documentation is available at `http://127.0.0.1:8000/docs` when the backend is running.

### Health & Root
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | No | Welcome response with links to `/docs` and `/api/health` |
| `GET` | `/api/health` | No | Service status and MongoDB connectivity check |

### Authentication
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register` | No | Register a new user (`name`, `email`, `password`) and return a JWT token |
| `POST` | `/api/auth/login` | No | Authenticate an existing user (`email`, `password`) and return a JWT token |
| `GET` | `/api/auth/me` | Bearer JWT | Return the currently authenticated user's profile |

### Documents (User-Isolated)
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/documents/upload` | Bearer JWT | Upload a `.pdf`, `.docx`, or `.txt` file, index chunks in the user's FAISS store, and save metadata in MongoDB |
| `GET` | `/api/documents` | Bearer JWT | List only the authenticated user's uploaded documents and chunk count |
| `DELETE` | `/api/documents/{document_id}` | Bearer JWT | Delete a user-owned document from MongoDB, local disk, and the user's FAISS index |

### Q&A (RAG)
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/qa/ask` | Bearer JWT | Query only the authenticated user's documents and return a grounded answer with `[filename, page_number]` citations |

---

## Environment Variables & Configuration

Copy `.env.example` to `.env` in the repository root (`DocuMind/.env`) and fill in your values. Never commit `.env`.

| Variable | Default / Example | Purpose |
| :--- | :--- | :--- |
| `APP_NAME` | `DocuMind` | FastAPI application title |
| `APP_ENV` | `development` | Environment label (`development`, `production`, etc.) |
| `BACKEND_HOST` | `127.0.0.1` | Host address for the backend server |
| `BACKEND_PORT` | `8000` | Port for the backend server |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed frontend origins |
| `MONGODB_URI` | `mongodb://localhost:27017` | MongoDB connection string |
| `MONGODB_DB_NAME` | `documind` | MongoDB database name |
| `JWT_SECRET_KEY` | *(required — no default)* | Secret key used to sign/verify JWTs |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | JWT expiration time in minutes |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence-Transformers model name |
| `CHUNK_SIZE` | `500` | Maximum characters per chunk |
| `CHUNK_OVERLAP` | `100` | Overlapping characters between consecutive chunks |
| `TOP_K_RESULTS` | `4` | Default number of chunks retrieved from FAISS |
| `SIMILARITY_THRESHOLD` | `0.25` | Minimum cosine similarity required to answer |
| `LLM_API_KEY` | *(required for Q&A)* | API key for the OpenAI-compatible LLM provider |
| `LLM_BASE_URL` | `https://api.openai.com/v1` | Base URL for the LLM API |
| `LLM_MODEL` | `gpt-4o-mini` | LLM chat model name |
| `UPLOAD_DIR` | `backend/storage/uploads` | Directory for uploaded documents |
| `FAISS_DIR` | `backend/storage/faiss_indexes` | Directory for FAISS index files |
| `MAX_UPLOAD_SIZE_MB` | `20` | Maximum allowed upload size per file (MB) |
| `VITE_API_BASE_URL` | `http://127.0.0.1:8000` | Backend URL used by the Vite React frontend |

---

## Local Setup (Windows PowerShell)

### Prerequisites
- Python `3.12+`
- Node.js `20+` and `npm`
- MongoDB running locally on `mongodb://localhost:27017` (or a configured `MONGODB_URI`)

### 1. Configure Environment Variables

From the root `DocuMind/` folder:

```powershell
Copy-Item .env.example .env

# Generate a secure random JWT_SECRET_KEY to paste into .env:
python -c "import secrets; print(secrets.token_hex(32))"
```

Open `.env` and set `JWT_SECRET_KEY` and `LLM_API_KEY`.

### 2. Backend Setup & Run

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Backend URLs:
- API & Health Check: `http://127.0.0.1:8000/api/health`
- Swagger UI: `http://127.0.0.1:8000/docs`

### 3. Frontend Setup & Run

In a new terminal from the root `DocuMind/` folder:

```powershell
cd frontend
npm install
npm run dev
```

Frontend URL:
- App: `http://localhost:5173`

To create a frontend production build:

```powershell
npm --prefix frontend run build
```

---

## Running Tests

### Backend Tests
Make sure MongoDB is running locally, then run the full test suite from `backend/`:

```powershell
cd backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

> The authentication and isolation tests create a temporary `documind_test_*` database and temporary storage folders, then clean them up automatically without modifying real user data.

### Frontend Tests
From the root `DocuMind/` folder:

```powershell
npm --prefix frontend test
```

---

## Deployment Preparation & Requirements

Before deploying DocuMind to production (Phase 6), make sure the following infrastructure and security requirements are in place:

1. **Persistent File Storage (Critical for Documents & FAISS)**
   - DocuMind stores uploaded documents (`UPLOAD_DIR`) and per-user FAISS indexes (`FAISS_DIR`) on disk.
   - Cloud hosts with ephemeral filesystems (e.g., standard Render/Railway/Fly containers) wipe local files on redeploy or restart. Mount a **persistent disk/volume** at `backend/storage` (or point `UPLOAD_DIR` and `FAISS_DIR` to the mounted volume path).
   - Run the backend as a **single worker/instance** when using local disk FAISS indexes, or move vector storage to a shared vector database before scaling horizontally.

2. **Managed MongoDB**
   - Provision a hosted MongoDB cluster (such as MongoDB Atlas) and set `MONGODB_URI` and `MONGODB_DB_NAME` in your backend environment.
   - Restrict MongoDB network access / IP allowlists and enforce strong database user credentials.

3. **Production Environment Secrets & CORS**
   - Generate a strong `JWT_SECRET_KEY` (`python -c "import secrets; print(secrets.token_hex(32))"`).
   - Set a valid `LLM_API_KEY`, `LLM_BASE_URL`, and `LLM_MODEL`.
   - Set `CORS_ORIGINS` strictly to your deployed frontend origin(s) (e.g., `https://your-app.vercel.app`)—never use `*` in production.
   - Set `VITE_API_BASE_URL` at frontend build time to your deployed FastAPI HTTPS URL.

4. **Backend Compute & Memory**
   - `sentence-transformers` + PyTorch + `all-MiniLM-L6-v2` + `faiss-cpu` require roughly **1.5–2 GB RAM** (prefer at least a 2 GB RAM backend instance).
   - Pre-warm or cache the HuggingFace model (`~/.cache/huggingface`) during Docker/image build to avoid slow cold starts.

5. **Production Commands**
   - **Frontend build:** `npm --prefix frontend run build` (serves static assets from `frontend/dist/`).
   - **Backend server:** `uvicorn app.main:app --host 0.0.0.0 --port 8000` (inside `backend/`).
