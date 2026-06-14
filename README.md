# Between — AI Relationship Copilot

Between is a full-stack, privacy-conscious assistant for understanding conversations and drafting replies. It imports WhatsApp-style text, suggests three short replies in distinct tones, learns the user's observable texting style, remembers useful details with RAG, summarizes conversations, and tracks sentiment.

It **never sends messages**. Suggestions are copied by the user and remain under their control.

## Stack

- **Frontend:** Next.js 15, React 19, TypeScript, Tailwind CSS, ShadCN-compatible components
- **Backend:** FastAPI, SQLAlchemy async, Pydantic
- **AI:** OpenAI Responses API with structured outputs, LangChain-ready service boundary
- **Data:** PostgreSQL for source-of-truth data, ChromaDB for memory retrieval
- **Auth:** JWT bearer tokens with bcrypt password hashing
- **Infrastructure:** Docker Compose

## Quick start with Docker

1. Copy `.env.example` to `.env`.
2. Set a strong `JWT_SECRET` (at least 32 random characters).
3. Add `OPENAI_API_KEY` for model-powered features. Without it, the app remains usable with local development fallbacks.
4. Start the stack:

```bash
docker compose up --build
```

Open [http://localhost:3000](http://localhost:3000). API docs are at [http://localhost:8000/docs](http://localhost:8000/docs), and health status is at [http://localhost:8000/health](http://localhost:8000/health).

## Local development

### Database and vector store

```bash
docker compose up postgres chroma -d
```

The PostgreSQL container initializes from `database/schema.sql`.

### Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env  # use cp on macOS/Linux
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
copy .env.example .env.local  # use cp on macOS/Linux
npm run dev
```

The frontend includes an **Explore preview** option on the sign-in screen. It demonstrates the complete interface without a backend or account.

## Environment variables

| Variable | Purpose | Default |
|---|---|---|
| `DATABASE_URL` | Async PostgreSQL connection URL | Local `relationship_copilot` database |
| `JWT_SECRET` | Signs authentication tokens | Must be changed outside development |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime | `1440` |
| `OPENAI_API_KEY` | Enables model inference and embeddings | Empty |
| `OPENAI_MODEL` | Model used for structured AI tasks | `gpt-4.1-mini` |
| `CHROMA_HOST` / `CHROMA_PORT` | Chroma service address | `localhost:8001` |
| `FRONTEND_URL` | Allowed CORS origin | `http://localhost:3000` |
| `NEXT_PUBLIC_API_URL` | Browser API base URL | `http://localhost:8000/api/v1` |

## API

All routes except registration, login, and health require `Authorization: Bearer <token>`.

| Method | Route | Purpose |
|---|---|---|
| `POST` | `/api/v1/auth/register` | Create an account |
| `POST` | `/api/v1/auth/login` | Obtain a JWT |
| `POST` | `/api/v1/chat/import` | Create or append to a conversation |
| `GET` | `/api/v1/chat/conversations` | List conversations |
| `GET` | `/api/v1/chat/conversations/{id}` | Read a conversation |
| `POST` | `/api/v1/chat/reply-suggestions` | Generate casual, caring, and funny replies |
| `POST` | `/api/v1/chat/summarize` | Create a daily or weekly summary |
| `POST` | `/api/v1/chat/sentiment` | Analyze recent conversational mood |
| `POST` | `/api/v1/memory/extract` | Extract and embed durable memories |
| `GET` | `/api/v1/memory/list` | List structured memories |
| `POST` | `/api/v1/style/train` | Build a texting style profile |
| `GET` | `/api/v1/dashboard` | Aggregate dashboard data |

## Architecture

```text
frontend/                 Next.js app and reusable UI primitives
backend/app/api/          Thin authenticated route handlers
backend/app/services/     AI, conversation, and vector boundaries
backend/app/models.py     SQLAlchemy persistence models
backend/app/schemas.py    Request and response contracts
database/schema.sql       PostgreSQL schema and indexes
vector_store/             Chroma persistence documentation/data
docs/                     Architecture and safety notes
```

PostgreSQL is the authorization and metadata source of truth. Chroma stores only memory documents, vector representations, and a user ownership tag. Retrieved vector results are scoped by `user_id`; conversation and memory rows are also checked against the authenticated owner in PostgreSQL.

## Verification

```bash
cd backend && pytest
cd frontend && npm run build
```

## Production checklist

- Put TLS in front of both services and use a managed PostgreSQL instance.
- Store secrets in a secret manager, rotate `JWT_SECRET`, and shorten token lifetime if required.
- Pin and scan container images; back up PostgreSQL and configure Chroma persistence.
- Add rate limiting at the gateway and an application-level request quota for AI endpoints.
- Replace development `create_all` behavior with versioned Alembic migrations.
- Define retention/deletion policies for conversation text and embeddings.
- Add observability without logging raw chat content or generated replies.

