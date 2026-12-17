# Moodify — Project Context for Claude

## Who I Am

- Name: Nathan Nguyen
- Student: Data Science major at UC San Diego, GPA 3.95, graduating March 2028
- Most recent: Data Science Intern, Naval Information Warfare Center Pacific (Jun–Aug 2026)
- Goal: Data engineering internship for Summer 2027 at a consumer entertainment or engagement company or startup
- Current priority: [data_engineering_plan.md](data_engineering_plan.md). Earlier roadmaps are on hold.

---

## Project Evolution — Three Pivots

This project started as a two-stage retrieval-ranking recommendation pipeline, and that ML core is done: Annoy-based retrieval, cosine-similarity ranking, Claude-based mood translation and explanation generation, and request logging. An A/B testing framework was designed but not finished: API keys get a group by MD5 hash at creation, but every request is logged as group `A`, and there is no feedback endpoint or metrics view.

**Pivot 1 (historical):** I originally leaned toward an "ML" career identity because I'm good at math and it seemed like the obvious path, then reconsidered and pivoted this project toward SWE internship recruiting — closing gaps like a React frontend, auth, testing/CI-CD, and a system design write-up. Of that list, only the **React frontend actually got built** (mood + track-search flows, fully styled). Auth, testing/CI-CD, and the system design write-up were never implemented.

**Pivot 2 (on hold):** I then aimed the project at Data Science, Data Analyst, and Machine Learning internships, since most of my existing skills sat in that track. A gap analysis against current DS/ML/MLE internship postings surfaced concrete, specific gaps: no MLOps/experiment tracking, no RAG/vector-database work, no applied deep learning project despite listing PyTorch as a skill. The plan was to close those gaps in this order (only the first was built):

1. MLOps / experiment tracking — instrument the existing A/B pipeline with MLflow or Weights & Biases
2. A real RAG / vector database component — replace or supplement Annoy with Pinecone or FAISS; restructure Claude mood translation as an actual RAG pipeline
3. A defensible deep learning component — a learned embedding model (PyTorch) replacing the hand-engineered audio features
4. (Stretch) Airflow orchestration for the data ingestion/feature pipeline

**Pivot 3 (current, 2026-12-15):** data engineering internships at consumer entertainment and engagement companies and startups. The recommender stays as the application that produces events, and the work goes into the pipeline around it: event schema and simulator, dbt + DuckDB, Airflow, data quality and CI, a Snowflake port, real app events, Kafka, then Spark. The React frontend is unfrozen only for what that needs. See [data_engineering_plan.md](data_engineering_plan.md).

Full detail on the Pivot 2 items lives in `docs/project_spec.md`, Part 4 (Sections 29–32). Part 3 (Sections 24–28) documents the abandoned SWE-focused pivot — Section 24 (React frontend) is an accurate record of what was built and kept; Sections 25–28 are not being pursued.

**How I want Claude to help:** prioritize teaching the underlying data engineering fundamentals while building — not just producing working code. I dislike "vibe coding" parts I don't understand, so explain the *why* behind pipeline, modeling, orchestration and streaming patterns as we go. Treat this as a resume/interview-defensible project: I should be able to confidently explain any architectural decision in a technical interview.

---

## What This Project Is

A full-stack music recommendation product that serves as the event source for a data engineering pipeline. Three ideas shaped the recommender:

1. **Natural language mood input** — user types "late night drive feeling nostalgic", Claude translates it into audio feature targets, system returns matching songs
2. **Explainability** — every mood recommendation includes a plain English explanation of why it fits (track searches return none)
3. **A/B testing framework** — intended design only: requests are logged, but every request uses Strategy A and there are no live metrics yet

The pitch is the data platform built around that product: versioned events, deduplicated and sessionized dbt models, scheduled and backfillable runs, data quality checks in CI, and streaming ingestion. So far only the event schema and traffic simulator exist, in `pipeline/`. This is built to demonstrate data engineering skill to internship interviewers, with the recommender and its MLflow evaluation as supporting context.

---

## Career Context

**Target role:** Data Engineering Intern — Summer 2027
**Why this project now:** the recommender works but produces little usable event data. Building the pipeline around it practices what data engineering postings ask for: SQL and data modeling, orchestration, data quality, streaming and Spark.

---

## Tech Stack

| Layer | Tool | Purpose |
|---|---|---|
| Frontend (legacy) | Streamlit | Internal metrics/demo dashboard — no longer the product-facing UI |
| Frontend (product) | React + Vite + TypeScript, CSS Modules | Mood and track-search flows working end-to-end, fully styled. Built during the earlier SWE pivot; now changed only for what the data engineering plan needs (IDs, event sending, like/dislike buttons) |
| API framework | FastAPI | Main API layer |
| Validation | Pydantic | Request/response schemas |
| Rate limiting | slowapi | Max 10 req/min per IP |
| Auth | Custom middleware (API key only) | API key validation — JWT user auth was explored and abandoned, see Project Evolution |
| ML — similarity | Annoy | ANN index for fast track retrieval |
| ML — ranking | numpy | `ranker_a` (cosine similarity, live); `ranker_b` (popularity boost, offline only until it goes live as variant B) |
| LLM | Anthropic SDK (claude-haiku-4-5-20251001 for mood, claude-sonnet-5-5 for explanations) | Mood translation + explanations |
| Feature processing | numpy, pandas | Audio feature vectors |
| Database | PostgreSQL 15 | Main data store |
| ORM | SQLAlchemy | Database models and queries |
| Migrations | Alembic | Schema version control |
| Spotify client | spotipy | Spotify API wrapper |
| Containerization | Docker + docker-compose | Run everything with one command |
| Testing | pytest + httpx | App test files are empty; the pipeline has 16 pytest tests and 3 dbt tests; CI is step 4 of the plan |
| Experiment tracking | MLflow 3.16.1 (chosen over W&B) | Live — runs logged from `scripts/evaluate_pipeline.py` to local SQLite (`mlflow.db`) + `mlruns/` artifacts; remaining work on hold |
| Event schema | Pydantic | Built — versioned events with no free text (`pipeline/events/`), plus a traffic simulator (`pipeline/simulator/`) |
| Data modeling | dbt + DuckDB | In progress — `stg_events` (dedupe) with tests built; sessions, funnel, user and track dimensions next |
| Orchestration | Airflow | Planned — daily DAG with partitions, retries, backfill |
| Data quality / CI | dbt tests + GitHub Actions | Planned — keys, accepted values, freshness, volume |
| Cloud warehouse | Snowflake | Planned — the same dbt project, moved from DuckDB |
| Streaming | Kafka | Planned — collector produces, consumer writes Parquet |
| Object storage | MinIO | Optional, at the end — Parquet goes to local folders first |
| Batch processing | Spark | Planned, last — sessions job compared with dbt |
| Vector search / RAG, deep learning | Pinecone or FAISS, PyTorch | On hold, not built |
| Deployment | Render | Config is in the repo; nothing is provisioned |

---

## Project File Structure

```
spotify-song-recommender/
├── app/
│   ├── main.py              # FastAPI app, all route definitions (A/B group hardcoded to "A")
│   ├── models.py            # SQLAlchemy database models (tables)
│   ├── schemas.py           # Pydantic request/response shapes
│   ├── database.py          # DB engine, session factory, Base, get_db
│   ├── auth.py              # API key validation middleware
│   ├── limiter.py           # Rate limiting setup
│   ├── recommender.py       # Core recommendation logic (retrieval)
│   ├── ranker.py            # ranker_a (cosine, live); ranker_b (popularity boost, offline only)
│   ├── mood.py              # Claude mood → audio feature targets
│   ├── explainer.py         # Claude explanation generation per track
│   └── utils.py             # empty placeholder — no current use
├── scripts/
│   ├── seed_catalog.py      # Load tracks from Kaggle CSV, populate DB
│   ├── build_index.py       # Build and save Annoy index from DB
│   ├── create_api_key.py    # Generate an API key and assign its A/B group
│   └── test_recommender.py  # Manual smoke test for recommender.py (not a pytest test)
├── models/                  # Committed so Render can load them at startup
│   ├── annoy_index.ann      # Saved Annoy index
│   ├── scaler.pkl           # Fitted MinMaxScaler
│   └── track_id_map.json    # Annoy position → spotify_id list
│                            # (ranker_b.pkl — Strategy B model — not built)
├── data/                    # dataset.csv — Kaggle catalog for seed_catalog.py (gitignored, local-only)
├── frontend/
│   └── app.py               # Streamlit app — now the internal metrics/demo dashboard, not the product UI
├── frontend-react/          # React + TypeScript product UI (Vite, CSS Modules)
│   ├── .env                 # VITE_API_KEY — dev-only, gitignored (temporary; see the auth gap note below)
│   ├── index.html           # Google Fonts <link> (Fraunces / Karla / JetBrains Mono), title, meta
│   ├── public/favicon.svg   # custom mark
│   └── src/
│       ├── App.tsx          # all page-level state + handleSearch; composes the components below
│       ├── App.module.css   # page shell + the dark control "console"
│       ├── index.css        # design tokens, reset, sage page ground + grain overlay
│       └── components/      # Heading / ModeToggle / SearchForm / SongCard / ResultsList
│                            # (each with a colocated .module.css)
├── alembic/                 # Migration environment and versions
├── tests/
│   ├── test_health.py       # empty
│   └── test_recommend.py    # empty
├── .env                     # Secrets — never commit this
├── .gitignore
├── alembic.ini
├── render.yaml              # Render Blueprint (API + Postgres)
├── Dockerfile
├── docker-compose.yml
└── requirements.txt

Planned, not yet created (see data_engineering_plan.md):
  pipeline/                  # events/, simulator/ and moodify_dbt/ exist; Airflow DAG, Kafka, Spark do not;
                             # its dependencies stay separate from the app's requirements.txt
  .github/workflows/         # CI: pytest and dbt build (the folder exists but is empty)
```

---

## Database Schema

### tracks table
Stores every song in the catalog with audio features sourced from a Kaggle dataset (Spotify deprecated their audio features API in 2024).

```python
id              Integer, primary key, auto-increment
spotify_id      String, unique, indexed, not null
name            String, not null
artist          String, not null
album           String
energy          Float        # 0.0–1.0, intensity and activity
valence         Float        # 0.0–1.0, musical positivity
danceability    Float        # 0.0–1.0, how suitable for dancing
tempo           Float        # BPM
acousticness    Float        # 0.0–1.0, acoustic vs electric
instrumentalness Float       # 0.0–1.0, predicts no vocals
loudness        Float        # dB, typically -60 to 0
speechiness     Float        # 0.0–1.0, spoken word presence
popularity      Integer      # 0–100, Spotify popularity score
created_at      DateTime, server default now()
```

### recommendation_logs table
Logs every request for monitoring and A/B experiment data.

```python
id              Integer, primary key, auto-increment
request_type    String       # "track" or "mood"
input_data      String       # track: spotify_id; mood: JSON of the 8 translated features (never the text)
experiment_group String      # always "A" today
strategy_used   String       # always "cosine_similarity" today
recommendations String       # JSON array of returned spotify_ids
created_at      DateTime, server default now()
```

### feedback table
Thumbs up/down tied to specific recommendation logs. Nothing writes to it yet: `POST /feedback` is not built.

```python
id              Integer, primary key, auto-increment
log_id          Integer, foreign key → recommendation_logs.id
spotify_id      String       # which track was rated
rating          Integer      # 1 = thumbs up, -1 = thumbs down
created_at      DateTime, server default now()
```

### api_keys table
Stores valid API keys and their experiment group assignment.

```python
id              Integer, primary key, auto-increment
key             String, unique, indexed   # stored in plaintext — known gap, see project_spec.md Section 4
experiment_group String      # "A" or "B", assigned at key creation
created_at      DateTime, server default now()
```

---

## API Endpoints

Implemented (live in `app/main.py`):
```
GET  /health                     → system health check, no auth required
GET  /search/tracks              → autocomplete: song name → up to 10 matching tracks, no auth required
POST /recommend/track            → seed track in, top 10 similar tracks out
POST /recommend/mood             → natural language mood → top 10 tracks with explanations
```

Planned / not yet built (design contract in project_spec.md Section 6):
```
GET  /recommend/explain/{id}     → explanation for a specific recommendation log
POST /feedback                   → thumbs up/down on a specific track recommendation   (data engineering plan, step 6)
GET  /experiments/results        → live A/B metrics comparing Strategy A vs B           (on hold)
GET  /catalog/stats              → total tracks, audio feature distributions
GET  /track/{spotify_id}         → details on a specific track
```

The `/recommend/*` endpoints require `X-API-Key` header. Rate limited to 10 requests per minute per IP (`/search/tracks` allows 30/min to support typing).

---

## How the Recommendation Pipeline Works

### Offline (run once to set up)
1. `scripts/seed_catalog.py` — loads tracks from Kaggle CSV dataset (Spotify audio features API deprecated in 2024), stores audio features + popularity in `tracks` table
2. `scripts/build_index.py` — loads all audio feature vectors from DB, builds Annoy index, saves to `models/annoy_index.ann`
3. Train Strategy B model — fit a weighted ranking model on audio features, save to `models/ranker_b.pkl` *(not built, on hold)*

### Online (every user request)
> **Current reality:** steps 5–7 are the intended design but are *not yet wired* — `experiment_group` is hardcoded to `"A"` in `main.py` and every request runs Strategy A. The data engineering plan replaces this design: assignment by hashed anonymous ID, with the popularity-boost `ranker_b` as variant B.

1. Request arrives at FastAPI → rate limiter checks → auth validates API key
2. If mood endpoint: send mood text to Claude → get back structured audio feature targets as JSON
3. Convert input to query vector (9 audio features: 8 original + popularity)
4. Search Annoy index → retrieve top 500 candidate tracks
5. Hash API key → assign user to Group A or Group B deterministically *(not yet wired — hardcoded to A)*
6. Group A: rank 500 candidates by cosine similarity (Strategy A)
7. Group B: rank 500 candidates using mood-weighted model (Strategy B) *(not built)*
8. Top 10 tracks selected
9. For each track: call Claude to generate one-sentence explanation
10. Log full request to `recommendation_logs` table
11. Return top 10 tracks with explanations and experiment group metadata

---

## The A/B Testing Framework

> **Original design, not working code.** The data engineering plan assigns variants by hashed anonymous ID instead of API key and uses `ranker_b` (popularity boost, weight 0.2, pool 500) as variant B instead of a trained model.

### Assignment
```python
import hashlib
group = "A" if int(hashlib.md5(api_key.encode()).hexdigest(), 16) % 2 == 0 else "B"
```
Same API key always gets same group. Deterministic, no randomness at request time.

### Strategy A — Cosine similarity
Rank candidates by vector distance to query. Pure math, no model. Baseline.

### Strategy B — Mood-weighted ranking
sklearn model (start with GradientBoostingRegressor or LinearRegression) that weights audio features differently based on mood context. Trained on labeled mood-feature pairs.

### Metrics endpoint response shape
```json
{
  "strategy_a": {
    "total_requests": 142,
    "positive_feedback": 89,
    "negative_feedback": 23,
    "feedback_rate": 0.79
  },
  "strategy_b": {
    "total_requests": 138,
    "positive_feedback": 98,
    "negative_feedback": 19,
    "feedback_rate": 0.84
  },
  "winner": "strategy_b",
  "statistical_significance": false
}
```

---

## Claude API Usage

Models: `claude-haiku-4-5-20251001` (mood), `claude-sonnet-5-5` (explanations)  
Two uses:

### 1. Mood → audio feature targets (mood.py)
Send the user's natural language mood, get back structured JSON with target audio feature values.

Expected response shape:
```json
{
  "energy": 0.35,
  "valence": 0.25,
  "danceability": 0.40,
  "tempo": 85.0,
  "acousticness": 0.60,
  "instrumentalness": 0.20,
  "loudness": -12.0,
  "speechiness": 0.05
}
```

Always prompt Claude to respond with JSON only, no preamble. Parse with try/except — if Claude returns invalid JSON, fall back to neutral feature values.

### 2. Explanation generation (explainer.py)
For each recommended track, send mood description + track audio features, get back one sentence explaining why the track fits.

Keep explanations under 30 words. Batch all 10 tracks in one API call using a list in the prompt — don't make 10 separate calls.

---

## Environment Variables (.env)

```
SPOTIFY_CLIENT_ID=your_client_id
SPOTIFY_CLIENT_SECRET=your_client_secret
ANTHROPIC_API_KEY=your_key
DATABASE_URL=postgresql://postgres:password@localhost:5432/recsys
API_KEY=supersecretkey123
```

Note: `.env` uses `@localhost` so scripts, alembic, and `psql` work directly from your machine. The `app` service in `docker-compose.yml` overrides `DATABASE_URL` to `@db` (Docker's internal hostname) via its `environment:` block, which takes precedence over `env_file`. Render sets its own `DATABASE_URL` in `render.yaml`.

---

## Docker Setup

### docker-compose.yml services
- `db` — PostgreSQL 15, port 5432, volume for data persistence
- `app` — FastAPI app, port 8000, depends on db, mounts project directory

### Key commands
```bash
docker compose up db          # start database only
docker compose up             # start everything
docker compose up --build     # rebuild image and start
docker compose logs app       # see app logs
docker compose down           # stop everything
```

### Verify database is running
```bash
docker ps                     # should show db container as "Up"
docker compose logs db        # look for "ready to accept connections"
```

---

## Milestone Plan

> **On hold as of 2026-12-15.** The current plan is `docs/data_engineering_plan.md`. Kept for reference.

### MVP (build first — nothing else until this works)
- database.py and models.py complete and verified
- tracks and recommendation_logs tables created in PostgreSQL
- seed_catalog.py loads real tracks from the Kaggle CSV into DB
- Annoy index built from catalog
- POST /recommend/track works end to end
- GET /health works
- API key auth on protected endpoints
- Entire app runs with docker compose up

### v1
- POST /recommend/mood with Claude mood translation
- Explanation on every recommendation
- Rate limiting
- Request logging to DB
- Proper error handling (400, 401, 404, 422, 429)
- Strategy A cosine similarity ranker

### v2
- A/B testing framework complete
- POST /feedback endpoint
- GET /experiments/results with live metrics
- Cold start handling
- pytest suite (10+ tests)
- GitHub Actions CI

### Later
- Streamlit frontend deployed
- Render deployment (live public URL)
- GET /catalog/stats
- Mood history and drift detection

### Not in scope
- Real Spotify user OAuth
- Streaming responses
- Mobile app
- Real-time model retraining
- Payments

---

## Current Status

Completed:
- Spotify developer app created (Client ID and Secret obtained)
- Project folder structure created
- Docker Desktop installed and running
- docker-compose.yml written and validated
- Dockerfile written
- requirements.txt written
- .env file configured
- PostgreSQL running in Docker (verified with docker compose up db)
- app/database.py — complete (engine, SessionLocal, Base, get_db)
- app/models.py — complete (Track, RecommendationLog, Feedback, ApiKey)
- Alembic initialized — first migration applied, all 4 tables verified in PostgreSQL
- app/main.py — complete: FastAPI app with lifespan startup, GET /health with DB connectivity check, rate limiter wired in, catch-all 500 handler
- app/limiter.py — complete: slowapi Limiter keyed by client IP, 10 req/min per route
- app/auth.py — complete: require_api_key dependency validates X-API-Key header against api_keys table, returns ApiKey record for A/B group access
- scripts/seed_catalog.py — complete: loads tracks from Kaggle CSV (Spotify audio features API deprecated 2024), deduplicates on spotify_id, writes to tracks table with popularity as an additional feature. 89,740 tracks loaded.
- scripts/build_index.py — complete: fits MinMaxScaler on 9-feature matrix (energy, valence, danceability, tempo, acousticness, instrumentalness, loudness, speechiness, popularity), builds Annoy index (50 trees, angular distance), saves 3 artifacts to models/: annoy_index.ann (60MB), track_id_map.json (2.2MB), scaler.pkl (1KB). Verified — nearest neighbor queries return valid spotify_ids.
- app/recommender.py — complete: loads Annoy index, MinMaxScaler, and track_id_map at module level. `track_to_vector(track)` extracts 9 raw features from a Track ORM object. `get_candidates(query_vector, n=500)` normalizes via saved scaler and returns nearest spotify_ids. Verified with smoke test.
- app/ranker.py — complete: Strategy A cosine similarity ranker. `ranker_a(query_vector, candidate_ids, db, n=10)` fetches candidate Track objects from DB, scales raw feature vectors with saved MinMaxScaler, computes cosine similarity via numpy unit-vector dot product, returns top n `(Track, float)` tuples sorted by score descending.
- app/schemas.py — complete: `TrackRecommendationRequest` (spotify_id, limit with ge=1/le=50 validation), `TrackRecommendation` (single track response with from_attributes=True for ORM compatibility), `RecommendationResponse` (full envelope with recommendations list, experiment_group, strategy, log_id).
- app/main.py — updated: `POST /recommend/track` wired end-to-end. Seed track lookup with 404 on missing spotify_id, full retrieval → ranking pipeline, returns `RecommendationResponse`. Rate limited and auth protected. Tested and verified with live request.
- scripts/create_api_key.py — complete: generates cryptographically secure key with `secrets.token_hex(32)`, deterministically assigns A/B group using MD5 hash (consistent with request-time assignment), inserts into api_keys table via ORM.
- app/mood.py — complete: sends mood string to Claude (claude-haiku-4-5-20251001), parses JSON response into 8-feature audio feature dict, returns neutral fallback values on any Claude failure or JSON parse error.
- app/explainer.py — complete: batches all 10 tracks in a single Claude call, returns list of explanation strings ordered to match input tracks, returns list of nulls on any failure without failing the request.
- app/main.py — updated: `POST /recommend/mood` wired end-to-end. Validates mood input (1–500 chars), calls mood.py → get_candidates → ranker_a → explainer.py, returns RecommendationResponse with explanations. Rate limited and auth protected.
- recommendation_logs insert — complete: both `/recommend/track` and `/recommend/mood` write a RecommendationLog row and return the real generated log_id in the response envelope.
- frontend/app.py (Moodify) — complete: Streamlit single-page demo app. Dark minimal UI with olive green background (#6B8F71), Mood/Track mode toggle (st.radio styled as pills), text input, Find Music button, 10 song cards with similarity score bars and Claude explanations, hover-reveal Spotify links and A/B badges. Runs with `streamlit run frontend/app.py`.
- GET /search/tracks — complete: autocomplete endpoint. Case-insensitive ILIKE match on track name OR artist, ordered by popularity descending, capped at 10 results. No auth, rate limited 30/min. Backs the Track-mode search box in the frontend.
- frontend/app.py Track mode — updated: replaced the raw Spotify-ID field with a search-box → dropdown → Find Music flow. User types a song name, matches populate a styled selectbox as "Song — Artist", and the selected track's spotify_id is sent to /recommend/track. Search results cached with st.cache_data (5-min TTL). Track input wrapped in st.container(border=True) so it matches the mood form's white box. Note: Streamlit reruns on Enter/blur, not per keystroke, so the dropdown refreshes after typing + Enter rather than as a live typeahead.
- Render deployment prep — complete (repo-side): render.yaml Blueprint (API web service + free Postgres, DATABASE_URL auto-wired, ANTHROPIC_API_KEY as manual secret); Dockerfile CMD honors Render's $PORT; app/database.py normalizes postgres:// → postgresql:// and fails clearly if DATABASE_URL is unset; models/ artifacts un-ignored and committed so the API loads them at startup; frontend reads API_BASE/API_KEY from Streamlit secrets with localhost fallback. Remaining (manual): provision on Render, seed the prod DB from local, set ANTHROPIC_API_KEY, deploy frontend to Streamlit Community Cloud. Full runbook in PROJECT_SPEC Section 21.
- app/main.py — updated: added `CORSMiddleware` (`allow_origins=["http://localhost:5173"]`) so the Vite dev server's requests aren't blocked. Without it the browser's automatic `OPTIONS` preflight got a 405 (no OPTIONS route existed) and the real POST never ran.

**React frontend (complete, frozen — built during the earlier SWE pivot, kept as the demo layer):**
- frontend-react/ — scaffolded with Vite + React + TypeScript. Styling via CSS Modules, one colocated `.module.css` per component.
- Components — `Heading`, `ModeToggle`, `SearchForm`, `SongCard`, `ResultsList`, composed in `App`. Built static-first (hardcoded data, no state), then wired with real state one piece at a time.
- State — `mode` ("mood" | "track") is lifted to `App` because both `ModeToggle` and `SearchForm` need it; `query` stays local to `SearchForm` as a controlled input. `App` also holds `songs`, `strategy`, `hasSearched`, `isLoading`, and `error`. Callbacks follow the `onX` (prop) / `handleX` (implementation) naming convention.
- Mood flow — `App`'s async `handleSearch` builds the right endpoint (`/recommend/mood` vs `/recommend/track`) and body (`mood_string` vs `spotify_id`) from `mode`, fetches with the `X-API-Key` header, and renders the response's `recommendations`. Loading and error are handled with `setIsLoading`/`setError` around a `try/catch/finally`, with `error` cleared at the start of every call so a stale message can't linger.
- Track flow — `SearchForm` has a debounced `useEffect` (300ms `setTimeout` + `clearTimeout` cleanup, keyed on `[query, mode, selectedTrackId]`) calling `GET /search/tracks`, rendering a clickable suggestion dropdown. The displayed text (`query`) and the real `spotify_id` (`selectedTrackId`) are separate state, since what the user sees isn't what the API needs. `handleSubmit` validates that a track was actually picked, with distinct messages for "choose from the dropdown" vs "song not found". This is the project's first legitimate `useEffect` — the mood submit fetch correctly still doesn't use one, since it's triggered by an event, not a value to stay in sync with.
- Styling pass — complete. Design direction is a record sleeve: sage-green "sleeve stock" page ground carried over from the Streamlit build, dark ink panels printed on top, Spotify green as the single accent reserved for signal. Type is Fraunces (variable display serif) / Karla / JetBrains Mono, loaded via `preconnect` + `<link>` in `index.html`. All colour, type, radius, and easing values are CSS custom properties on `:root` in `index.css`; no component hardcodes a colour.
- Notable styling decisions (interview-defensible): the mode toggle's sliding pill is pure CSS driven off a `data-mode` attribute, with no DOM measurement in JS; hover-revealed album/Spotify details animate `grid-template-rows: 0fr → 1fr` so they expand to the content's natural height rather than a guessed `max-height`; the similarity meter animates `transform: scaleX()` instead of `width`, keeping it on the compositor; the staggered row entrance passes each index into CSS as a `--i` custom property and does the timing in `calc()`, so React only supplies data and CSS owns the motion.
- States — shimmer skeleton while loading (matching the real row rhythm so nothing jumps when data lands), distinct empty states for "before any search" and "search returned nothing", inline validation and error messages with a reserved `min-height` so appearing text doesn't shove the results down.
- Accessibility — one global `:focus-visible` ring, `aria-pressed` on the mode toggle, `role="meter"` + `aria-valuenow` on the similarity bar, autocomplete rows as real `<button>`s (previously `onClick` on an `<li>`, which was mouse-only), and a `prefers-reduced-motion` block that drops all animation.
- Two behaviour fixes made during the styling pass, both in `SearchForm`: editing the input after picking a suggestion now clears `selectedTrackId` (it previously kept submitting the old track's ID while showing different text), and dropdown visibility is now derived at render time instead of being cleared inside the effect — which removed a cascading re-render flagged by `eslint-plugin-react-hooks` and stopped the dropdown reopening 300ms after each selection.
- Verified — `npm run build` (tsc + vite) and `npm run lint` both pass clean.
- **Known gap, not being resolved:** the frontend authenticates to `/recommend/*` with a dev API key read from `frontend-react/.env` (`VITE_API_KEY`, gitignored). This is an explicitly called-out violation of "never expose API keys client-side", acceptable only for local-only dev traffic on a frozen demo frontend. Auth work to fix this properly was explored and abandoned in Pivot 2 (see Project Evolution) — if this frontend is ever put in front of real users, this needs revisiting first.

In progress:
- The event pipeline. Step 1 (event schema and simulator) is built. Step 2 (dbt + DuckDB) has started: a staging model (`stg_events`) with deduplication and tests, in `pipeline/moodify_dbt/`. Plan: [data_engineering_plan.md](data_engineering_plan.md). The React frontend is complete and changes only for what the plan needs. JWT auth was abandoned, unimplemented, in Pivot 2.

On hold (earlier DS/ML work, kept as a record):
- MLOps / experiment tracking: core done, remaining items optional. Built: a fixed evaluation set (`scripts/eval_queries.py` — 6 mood strings + 6 seed tracks covering the valence/energy quadrants, high speechiness, and high instrumentalness/acousticness) and an offline harness (`scripts/evaluate_pipeline.py`) reporting average top-10 similarity, latency, and average popularity for mood and track queries. MLflow is now wired into `evaluate_pipeline.py`: one run per pipeline configuration (mood and track evaluations share a run), logging params (`n_trees`, `popularity_target`, `candidate_pool_size`, `index_hash`, `ranker`, `popularity_weight`), the 6 metrics, and artifacts (`scaler.pkl`, `eval_queries.py`, and `eval_mood_features.json` every run; `annoy_index.ann` only when its content hash is new). Runs live in a local SQLite file (`mlflow.db`, MLflow 3.x default) plus `mlruns/` for artifacts, both gitignored; view with `mlflow ui` from the project root (use the "Model training" view, not GenAI). Mood query vectors are frozen (`scripts/eval_mood_features.json`, generated by `scripts/freeze_mood_features.py` as the median of 5 `translate_mood` calls per string) so the eval is deterministic and makes no Claude calls. Run definitions live in one place: `scripts/run_config.py` holds a frozen, validated `RunConfig` dataclass (contradictory configs, e.g. ranker A with a weight, can't be created), a registry of named configs, and `build_ranker` / `config_params` so the executed ranker and the logged params come from the same object. A run is launched by name: `python3 -m scripts.evaluate_pipeline boost-w0.2`. Note: `popularity_target` (75) also feeds Annoy retrieval in mood mode for *both* rankers (ranker B ignores it only in ranking); the first five runs logged it as "N/A" for ranker B, which was inaccurate, though retrieval was identical across them so the comparisons stand.
- Bug found and fixed: the first mood results were invalid. `app/mood.py` read `ANTHROPIC_API_KEY` at import time without loading `.env`, so every `translate_mood` call failed, hit the bare `except`, and silently returned the neutral fallback — all six mood queries were identical (clues: mood popularity an exact integer, similarity identical to 16 digits across runs, no raw-output lines printed). The drift check exposed it (every spread exactly 0.0). Fixed with `load_dotenv()` in `mood.py` and `explainer.py`. After the fix, measured translation drift (5 calls per string) was tempo ±3.7–10 BPM, loudness up to 1.6 dB, other features ±0.02–0.07 — about the size of the gaps between candidate cosine scores — which is why the translations were frozen.
- Corrected results (6 mood + 6 track queries; single measurement, directional only; popularity / similarity). Baseline `ranker_a` (cosine on 9 features): mood 59.75 / 0.984; track 50.67 / 0.993. Weight sweep with `ranker_b` (cosine on 8 features + weight × scaled popularity): w=0.05 → mood 61.28 / 0.986, track 63.07 / 0.992; w=0.1 → 70.88 / 0.979, 66.25 / 0.989; w=0.2 → 77.65 / 0.970, 68.27 / 0.986; w=0.5 → 80.85 / 0.961, 69.65 / 0.983. A monotonic popularity-vs-similarity tradeoff with diminishing returns; knee around 0.1–0.2. Popularity plateaus (~81 mood, ~70 track), consistent with a retrieval ceiling since `ranker_b` only reorders the 500 Annoy candidates — confirmed by the pool-size sweep below. At w=0.05 mood barely moved because the baseline already pulled mood toward its 75 target; the track gain partly reflects removing the baseline's anchor to the seed's own popularity.
- Pool-size sweep (w=0.2 fixed, candidate pool 500 / 1000 / 2000 / 5000; popularity / similarity): mood 77.65 / 0.970, 78.60 / 0.969, 79.78 / 0.968, 80.87 / 0.968; track 68.27 / 0.986, 71.45 / 0.985, 73.57 / 0.985, 77.62 / 0.984. The retrieval ceiling is real: popularity keeps rising with pool size (not saturated by 5000) at ≈0.002 similarity cost, and a bigger pool beats a bigger weight (track at pool 5000 / w=0.2 reaches 77.6 / 0.984 vs 69.7 / 0.983 at pool 500 / w=0.5). Track gains more than mood, plausibly because mood retrieval is anchored at popularity 75 while track retrieval is anchored at the seed's lower popularity (untested). Latency is the cost axis but the single cold-ish timings were non-monotonic (track 0.032 / 0.052 / 0.338 / 0.223 s), so they are unreliable until the harness adds a warm-up pass and repeated timings. As the pool nears the whole catalog Annoy stops adding value — pool size is the recall-vs-latency dial of the two-stage design.
- Caveats: similarity is comparable within the sweep (same 8 features) but not against the baseline (9 vs 8 features); latency is noise (the baseline's 0.204 s mood latency was a cold first run); retrieval still uses the 9-feature index, so candidates remain popularity-influenced. `ranker_b` is eval-only and not wired into the API.
- RAG/vector DB and the deep learning component were never started.
- The frontend styling has not yet been reviewed in a browser by Nathan — it's verified by a clean tsc/vite/eslint run, not by a screenshot.

**Moved into the data engineering plan:** `POST /feedback` (step 6) and a live A/B split (optional, at the end; currently hardcoded to "A"). **Still backlog:** `GET /experiments/results` and the LightGBM ranker. Full detail in `docs/project_spec.md` Section 3.

**Previous next steps (on hold; current plan is `data_engineering_plan.md`) — see `docs/project_spec.md` Part 4 for full detail on each:**
1. MLOps / experiment tracking (Section 29) — core done (baseline plus a four-point weight sweep on the corrected eval, compared in the MLflow UI). Config object, CLI selection, and the pool-size sweep are done. Optional: a trustworthy latency measurement (untimed warm-up plus repeated timings, median) with a rerun of the pool configs; per-query logging
2. RAG / vector database (Section 30) — replace or supplement Annoy with Pinecone or FAISS; restructure Claude mood translation as an actual RAG pipeline
3. Deep learning component (Section 31) — a learned embedding model (PyTorch) replacing the hand-engineered audio features, evaluated against that baseline
4. (Stretch) Airflow orchestration (Section 32) — orchestrate the data ingestion/feature pipeline instead of running the scripts manually

---

## Key Concepts to Know

### Data engineering (current focus)

**Grain** — what one row in a table stands for (one event, one session, one user per day). Decide it before writing the model; most wrong counts come from joining tables of different grain.

**Star schema** — fact tables record what happened (events, sessions); dimension tables describe who and what (users, tracks). Facts point to dimensions by key.

**Event time vs received time** — when something happened vs when the system got it. They differ when events arrive late. Here raw files are partitioned by arrival date and modeled tables by event date.

**At-least-once delivery** — a message is never lost but can arrive twice, for example when a consumer restarts before committing its offset. Something downstream must remove duplicates; here, staging keeps one row per `event_id`.

**Idempotency** — running the same job twice leaves the same result as running it once. It is what makes retries and backfills safe.

**Sessionization** — grouping a user's events into visits, usually by starting a new session after a gap in activity. Done with window functions (`LAG`, then a running `SUM`).

**Backfill** — rerunning a pipeline for past dates, after a bug fix or a late arrival. Needs partitioned, idempotent tasks.

**Data quality tests** — checks on the data rather than the code: unique keys, accepted values, freshness, row volume. A failure should stop the run.

**Partitions, offsets, consumer groups** — Kafka splits a topic into partitions (ordering holds only within one), tracks how far a consumer has read with an offset, and shares partitions across the consumers in a group.

**Shuffle** — Spark moving data between workers so that rows with the same key end up together. Usually the most expensive part of a job.

### Recommender and general

**Embeddings** — a list of numbers representing a song's audio characteristics. This project uses 9 numbers per track: 8 audio features plus popularity. Similar songs have similar numbers.

**ANN (Approximate Nearest Neighbor)** — fast similarity search. Instead of comparing a query vector against all 89,740 songs exactly, Annoy finds the ~500 closest songs approximately in milliseconds. Built by Spotify. Used via the `annoy` Python library.

**Retrieval → Ranking** — two stage pipeline. Retrieval (fast, approximate): narrow 89,740 songs to 500 candidates using Annoy. Ranking (slower, precise): score those 500 carefully and pick top 10.

**A/B testing** — run two strategies simultaneously on different users, measure which performs better via feedback. Assignment must be deterministic (same user always same group).

**Cold start** — what happens when a new user has no history. Handle by falling back to mood-only recommendation without personalization.

**JWT (JSON Web Token)** — a signed, stateless token proving who a user is without the server storing session state. An access token (short-lived) authorizes requests; a refresh token (longer-lived, httpOnly cookie) is used to get a new access token without re-logging-in. Not implemented in this project — this was explored during the abandoned auth pivot (project_spec.md Section 25) and kept here only as a concept reference.

**MLOps / experiment tracking** — logging not just requests but *runs*: each meaningfully different model/config version, with its parameters, metrics, and artifacts captured so runs can be compared later. Different from the existing `recommendation_logs` table, which logs individual requests, not model versions. See project_spec.md Section 29.

**RAG (Retrieval-Augmented Generation)** — grounding an LLM call in retrieved context (from a vector database) rather than letting it answer from the prompt alone. See project_spec.md Section 30.

**CI (Continuous Integration)** — automatically running the test suite on every push, so broken code is caught before it merges, not after it deploys.

**CD (Continuous Deployment)** — automatically deploying to production after CI passes on a merge to main. The thing that actually blocks a bad merge is a required status check via branch protection, not the deploy config itself.

**Concurrency vs parallelism** — concurrency is structuring a program to handle multiple in-flight operations (e.g. many requests, or streaming a response while other work continues); parallelism is literally running things at the same time on multiple cores. The Section 28 stretch goal is about concurrency (async I/O, streaming), not parallel computation.

---

## Code Style Preferences

- Keep files single-responsibility — one clear purpose per file
- Use type hints on all function signatures
- Pydantic models for all request and response shapes
- SQLAlchemy ORM for all database operations — no raw SQL strings
- Load all secrets from environment variables via python-dotenv — never hardcode
- All API errors should return meaningful messages, never raw 500s
- Write try/except around all Claude API calls with sensible fallbacks
- Comment architectural decisions, not obvious code
- Frontend: functional components + hooks only, one component per file, keep components presentational where possible (data fetching in a small api client module, not scattered inline)
- Every new backend endpoint ships with a pytest test in the same PR — not added later