# NBA Playoff Bracket Predictor

An end-to-end app that fetches **live NBA stats and news** from the internet, then uses **Claude AI** to predict the full 2025-26 playoff bracket and champion.

## Features

- **Live standings** — East & West conference standings from NBA.com
- **Team statistics** — PPG, OppPPG, Net Rating, Win%, Rebounds, Assists (sortable)
- **Injury report** — Real-time injury data from ESPN
- **NBA news feed** — Latest headlines from ESPN
- **Full bracket prediction** — Claude predicts all 15 series (R1, Semis, Conf Finals, Finals)
- **Champion pick** — Detailed reasoning + key factors + risk factors
- **30-min cache** — Predictions cached server-side so re-visits are instant

## Quick Start

### 1. Backend setup

```bash
cd Desktop/nba-predictor/backend
python -m venv venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

pip install -r requirements.txt

# Create .env from example
copy .env.example .env   # Windows
cp .env.example .env     # Mac/Linux

# Edit .env and set your Anthropic API key:
# ANTHROPIC_API_KEY=sk-ant-...
```

### 2. Frontend setup

```bash
cd Desktop/nba-predictor/frontend
npm install
```

### 3. Run (two terminals)

**Terminal 1 — Backend:**
```bash
cd Desktop/nba-predictor/backend
venv\Scripts\activate   # or source venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — Frontend:**
```bash
cd Desktop/nba-predictor/frontend
npm run dev
```

Visit **http://localhost:5173**

### 4. API Documentation

FastAPI auto-generates interactive API docs at **http://localhost:8000/docs**

## Usage

1. **Dashboard page** (`/`) — loads live standings, stats, and news automatically
2. **Bracket page** (`/bracket`) — click **Refresh Predictions** to run Claude's analysis (~15-30 sec)
3. The full bracket + champion prediction populates with reasoning for every series

## Architecture

```
┌─────────────────────────────────────────────────┐
│                   Frontend (React)               │
│  Dashboard: Standings | Stats | News | Injuries  │
│  Bracket:   Champion Card | Full Bracket View     │
└───────────────────────┬─────────────────────────┘
                        │ HTTP (Axios)
┌───────────────────────▼─────────────────────────┐
│               Backend (FastAPI)                   │
│  /api/standings   → nba_api (NBA.com)             │
│  /api/team-stats  → nba_api (NBA.com)             │
│  /api/news        → ESPN unofficial API           │
│  /api/predict     → Claude claude-sonnet-4-5-20250929     │
└─────────────────────────────────────────────────┘
```

## Tech Stack

- **Backend**: Python + FastAPI + uvicorn
- **AI**: Anthropic Claude API (claude-sonnet-4-5-20250929)
- **NBA Data**: nba_api package (free, no API key)
- **News/Injuries**: ESPN unofficial public API
- **Frontend**: React 18 + TypeScript + Vite
- **HTTP**: Axios
