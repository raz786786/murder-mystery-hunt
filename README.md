# The Crimson Gala — Murder Mystery Society Hunt Web App

An interactive, Murder Mystery–themed campus scavenger hunt web app built for **Vercel (Frontend)**, **Hugging Face Spaces (FastAPI Docker Backend)**, and **Supabase (PostgreSQL + Storage)**.

---

## Features

- **Murder Mystery Noir UI**: Mobile-first dark dossier interface with case file progression, stamps (`ACTIVE LEAD`, `PENDING REVIEW`, `VERIFIED`, `CLASSIFIED`, `ELIMINATED`), and live scoreboards.
- **Interconnected Clues & Minigames**:
  - **General Knowledge / Trivia** challenges
  - **Famous Personality Photo Match** grids (upload portraits right from Admin HQ)
  - **PIN / Secret Code** locks (great for physical campus clues or **Faculty Member / Organizer Witnesses**!)
- **Manual Photo Proof Verification**: Teams snap/upload a selfie with their physical clue or faculty witness. Admins review photos in real time, **Approve** (auto-awards speed points & unlocks next clue) or **Reject** with custom feedback.
- **Time-Based Scoring & Elimination**: Faster clue completion earns more points (`base_points - elapsed_minutes * decay_per_min`, floored at `min_points`). Admins can **Eliminate** (or reinstate) lowest-scoring squads between rounds.
- **Event Join Code Self-Registration**: Teams sign up on event day using your configurable Join Code (default: `NOIR2026`).
- **Final Accusation**: Unlocks once all clues are verified so teams can connect the evidence and unmask the killer.

---

## 1. Run Locally (Zero-Setup Demo Mode)

You can test the entire app locally in under 60 seconds using the built-in in-memory Demo Mode (pre-loaded with *"The Crimson Gala"* 4-clue mystery):

### Start Backend (Port `7860`)
```bash
cd backend
.\.venv\Scripts\uvicorn app.main:app --reload --port 7860
```

### Start Frontend (Port `5173`)
```bash
cd frontend
npm run dev
```

Open `http://localhost:5173`:
- **Default Admin Login**: `admin` / `crimson-admin-2026`
- **Default Event Join Code** (for registering teams): `NOIR2026`

---

## 2. Production Deployment Guide

### Step A — Database & Storage on Supabase
1. Create a free project at [supabase.com](https://supabase.com).
2. Open **SQL Editor → New Query**, paste the entire contents of `supabase/schema.sql`, and click **Run**.
   - This creates all tables, storage buckets (`clue-proofs`, `minigame-assets`), public read policies, and the 4-clue seed story.
3. Go to **Project Settings → API** and copy:
   - **Project URL** (`SUPABASE_URL`)
   - **`service_role` secret key** (`SUPABASE_SERVICE_KEY`)

### Step B — FastAPI Backend on Vercel (100% Free, Recommended)
1. Push this repo to GitHub and import it in [vercel.com](https://vercel.com) as a new project (e.g. `murder-mystery-api`).
2. Set **Root Directory** to `backend` (Vercel automatically detects `backend/vercel.json` and `backend/api/index.py`).
3. Add these **Environment Variables** in Vercel Project Settings:
   - `SUPABASE_URL` = your Supabase Project URL
   - `SUPABASE_SERVICE_KEY` = your Supabase `service_role` key
   - `DEMO_MODE` = `false` *(required on Vercel so data persists in Supabase)*
   - `JWT_SECRET` = any long random secret string
   - `ADMIN_USERNAME` = `admin`
   - `ADMIN_PASSWORD` = your chosen strong admin password
   - `ALLOWED_ORIGINS` = `https://your-frontend.vercel.app` (or `*` while testing)
4. Click **Deploy**! Verify by opening `https://your-api.vercel.app/health`.

*(Alternative: `backend/Dockerfile` is also included if you ever prefer deploying to Render or a Docker host.)*

### Step C — React Frontend on Vercel
1. Import the same GitHub repo in [vercel.com](https://vercel.com) as a second project (e.g. `murder-mystery-hunt`).
2. Set **Root Directory** to `frontend`.
3. Add Environment Variable:
   - `VITE_API_URL` = `https://your-api.vercel.app` (your backend Vercel URL, no trailing slash)
4. Click **Deploy**!

---

## Project Structure

```text
Murder-Mystery/
├── supabase/
│   └── schema.sql          # PostgreSQL tables, Storage buckets & seed Murder Mystery
├── backend/                # FastAPI + Docker (Hugging Face Spaces)
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app/
│   └── tests/
└── frontend/               # React + Vite + TypeScript + Tailwind CSS (Vercel)
    ├── vercel.json
    └── src/
```
