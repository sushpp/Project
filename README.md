# HCP CRM — AI-First Log Interaction Module

An AI-first Customer Relationship Management (CRM) system for life sciences field representatives, focused on logging and managing interactions with Healthcare Professionals (HCPs).

## Architecture Overview

```
hcp-crm-log-interaction/
├── backend/                 # FastAPI + LangGraph + Groq
│   └── app/
│       ├── agent/           # LangGraph agent & tools
│       ├── routers/         # REST API endpoints
│       ├── database.py      # PostgreSQL models (SQLAlchemy)
│       ├── schemas.py       # Pydantic schemas
│       └── main.py          # FastAPI entry point
├── frontend/                # React + Redux (Vite)
│   └── src/
│       ├── components/      # Log Interaction UI (Form + Chat)
│       ├── store/           # Redux state management
│       └── api/             # API client
└── docker-compose.yml       # PostgreSQL database
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, Redux Toolkit, Vite |
| Backend | Python 3.11+, FastAPI |
| AI Agent | LangGraph with tool-calling loop |
| LLM | Groq — `gemma2-9b-it` (primary), `llama-3.3-70b-versatile` (context) |
| Database | PostgreSQL 16 |
| Font | Google Inter |

## LangGraph Agent Role

The LangGraph agent acts as an **intelligent orchestrator** for field rep workflows:

1. **Understands natural language** — reps describe interactions conversationally instead of filling rigid forms
2. **Routes to the right tool** — decides whether to search HCPs, log interactions, schedule follow-ups, etc.
3. **Enriches data with LLM** — automatically summarizes notes, extracts entities (products, topics, concerns), and scores sentiment
4. **Maintains conversation context** — multi-turn sessions remember prior messages for follow-up questions
5. **Returns structured results** — tool outputs are JSON that update the CRM database and UI

### Agent Graph Flow

```
User Message → Agent (LLM) → [Tool Calls?] → Tools Node → Agent → Extract Results → Response
```

## LangGraph Tools (6 Sales-Related Tools)

### 1. `log_interaction` (Required)
Captures HCP interaction data from structured or conversational input.
- **LLM enrichment**: Summarizes free-text notes into professional summaries
- **Entity extraction**: Identifies products, topics, concerns, and action items
- **Sentiment scoring**: Classifies outcome as positive/neutral/negative/follow_up_required
- **Storage**: Persists to PostgreSQL `interactions` table

### 2. `edit_interaction` (Required)
Modifies previously logged interactions.
- Updates any field (type, duration, products, topics, notes, outcome)
- Optional `reprocess_with_llm` flag re-runs summarization after note changes
- Tracks `updated_at` timestamp for audit trail

### 3. `search_hcp`
Finds healthcare professionals by name, institution, NPI, specialty, or territory.
- Returns up to 10 matching HCPs with IDs for subsequent tool calls

### 4. `get_interaction_history`
Retrieves past interactions for an HCP to inform field strategy.
- Ordered by date descending, configurable limit
- Includes summaries, outcomes, and extracted entities

### 5. `schedule_follow_up`
Schedules follow-up visits or calls linked to an HCP (and optionally an interaction).
- Stores in `follow_ups` table with pending status

### 6. `suggest_next_action`
AI-powered recommendation engine using HCP profile + interaction history.
- Uses `llama-3.3-70b-versatile` for deeper context analysis
- Returns recommendation, priority, and rationale

## Prerequisites

- **Python 3.11+**
- **Node.js 18+**
- **Docker Desktop** (for PostgreSQL)
- **Groq API Key** — [Get one free at console.groq.com](https://console.groq.com)

## Quick Start

### 1. Start Database

**Option A — PostgreSQL (recommended for submission):**

```bash
docker compose up -d
```

**Option B — SQLite (quick local dev, no Docker):**

Set in `backend/.env`:
```
DATABASE_URL=sqlite:///./hcp_crm.db
```

### 2. Backend Setup

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

Edit `backend/.env` and set your Groq API key:

```
GROQ_API_KEY=gsk_your_key_here
```

Start the API server:

```bash
uvicorn app.main:app --reload --port 8000
```

API docs available at: http://localhost:8000/docs

### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

## Usage

### Structured Form Mode
1. Select an HCP from the dropdown
2. Fill in interaction details (type, date, products, notes)
3. Click **Log Interaction** — the backend uses Groq LLM to summarize and extract entities

### AI Chat Mode
1. Switch to **AI Chat** tab
2. Describe interactions naturally, e.g.:
   - *"I just had an in-person meeting with Dr. Sarah Chen about OncoDrug-X trial results"*
   - *"Search for cardiologists in the Midwest"*
   - *"Schedule a follow-up with Dr. Park next Friday"*
3. The LangGraph agent parses intent, calls tools, and confirms actions

### Tools Demo Panel
Scroll down to test each of the 6 LangGraph tools individually with pre-filled sample payloads.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| GET | `/api/hcps` | List all HCPs |
| GET | `/api/interactions` | List interactions |
| POST | `/api/interactions` | Log interaction (form mode) |
| PUT | `/api/interactions/{id}` | Edit interaction |
| POST | `/api/chat` | Chat with LangGraph agent |
| POST | `/api/tools/{name}` | Directly invoke a tool |

## Sample Data

On first startup, 5 sample HCPs are seeded:
- Dr. Sarah Chen (Oncology, Northeast)
- Dr. James Rodriguez (Cardiology, Midwest)
- Dr. Emily Watson (Neurology, West Coast)
- Dr. Michael Park (Endocrinology, Southeast)
- Dr. Lisa Thompson (Immunology, Northeast)

## Video Recording Checklist

For your 10–15 minute submission video, cover:

1. **Frontend walkthrough** — Form mode + Chat mode + Recent Interactions panel
2. **All 6 tools demo** — Use the Tools Demo panel at the bottom
3. **Code structure** — Show `backend/app/agent/` (graph.py, tools.py) and `frontend/src/`
4. **Task summary** — Explain the AI-first CRM concept for field reps

## License

MIT
