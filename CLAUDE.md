# CLAUDE.md

## Project Goals

Moodify is a music recommendation app (FastAPI backend, React frontend) that returns 10 songs for a seed track or a mood description.

**Current priority (set 2026-12-15): data engineering.** Nathan is targeting data engineering internships for Summer 2027 at consumer entertainment and engagement companies. Build an event pipeline on top of Moodify in `pipeline/`: event schema and simulator, dbt + DuckDB, Airflow, data quality and CI, a Snowflake port, real app events, Kafka, then Spark. Dates are flexible; a step ends when its check passes. **Follow [docs/data_engineering_plan.md](docs/data_engineering_plan.md).**

**On hold:** the DS/ML roadmap (RAG/vector DB, PyTorch embedding model, remaining MLflow work) and the earlier SWE roadmap (auth, system design write-up). Do not work on them unless Nathan asks.

The React frontend is unfrozen only for what the plan needs: anonymous and session IDs, event sending, and like/dislike buttons. The A/B split and `POST /feedback` are not built yet; do not describe them as working.

**How to help Nathan on this project:** teach the data engineering concept and its tradeoffs before writing code, then help him break it, read the logs, and explain it back. He writes the dbt SQL and the deduplication logic. He needs to defend every decision in an interview.

---

## Architecture Overview

FastAPI backend + PostgreSQL database running in Docker. Annoy index for fast similarity search — candidate for replacement/augmentation by a real vector DB, see Project Goals. Claude API for mood translation and explanation generation, with the mood-translation step a candidate for restructuring into an actual RAG pipeline. A React + TypeScript frontend serves as the product-facing demo UI — feature- and styling-complete; changes limited to what the data engineering plan needs. The Streamlit app remains an internal metrics/demo dashboard.

```
spotify-song-recommender/
├── app/
│   ├── main.py              # FastAPI app, all routes (A/B group currently hardcoded to "A"); CORSMiddleware added for the Vite dev origin
│   ├── models.py            # SQLAlchemy table definitions
│   ├── schemas.py           # Pydantic request/response models
│   ├── database.py          # Engine, SessionLocal, Base, get_db
│   ├── auth.py              # API key validation
│   ├── limiter.py           # Rate limiting
│   ├── recommender.py       # Retrieval logic (Annoy index)
│   ├── ranker.py            # ranker_a: cosine on 9 features (live in API); ranker_b: cosine on 8 features + popularity boost (eval-only, not wired into the API)
│   ├── mood.py              # Claude mood → audio features
│   ├── explainer.py         # Claude explanation generation
│   └── utils.py             # empty placeholder — no current use
├── scripts/
│   ├── seed_catalog.py      # Populate tracks table from Kaggle CSV
│   ├── build_index.py       # Build and save Annoy index
│   ├── create_api_key.py    # Generate an API key and assign its A/B group
│   ├── test_recommender.py  # Manual smoke test for recommender.py (not a pytest test)
│   ├── eval_queries.py      # Fixed evaluation set: 6 MoodQuery + 6 TrackQuery frozen dataclasses (the run-comparison test set) + FEATURE_ORDER
│   ├── freeze_mood_features.py # One-time generator: median of 5 translate_mood calls per mood string → eval_mood_features.json
│   ├── eval_mood_features.json # Frozen mood→8-feature vectors used by the eval (deterministic; logged as an MLflow artifact)
│   ├── run_config.py        # RunConfig dataclass (validated) + RUNS registry of named run configs + build_ranker / config_params; the run is picked by name on the CLI
│   └── evaluate_pipeline.py # Offline eval harness + MLflow run logging: avg similarity, latency, avg popularity over the eval set (run: python3 -m scripts.evaluate_pipeline)
├── models/                  # Committed: annoy_index.ann, scaler.pkl, track_id_map.json (ranker_b.pkl not built)
├── data/                    # dataset.csv — Kaggle catalog for seed_catalog.py (gitignored, local-only)
├── frontend/                # Streamlit dashboard (legacy, kept as internal metrics view — app.py)
├── frontend-react/          # React + TypeScript product UI (Vite, CSS Modules) — complete, frozen
│   ├── .env                 # VITE_API_KEY — dev-only, gitignored (see Current Status re: known gap, not being resolved)
│   ├── index.html           # Google Fonts <link> (Fraunces / Karla / JetBrains Mono), page title, meta
│   ├── public/favicon.svg   # custom mark (dark tile, sage record rings, green spindle)
│   └── src/
│       ├── App.tsx          # mode/songs/strategy/hasSearched/isLoading/error state, handleSearch, composes everything below
│       ├── App.module.css   # page shell + the dark "console" panel that groups the controls
│       ├── index.css        # design tokens (colour/type/motion), reset, sage page ground + grain overlay
│       └── components/      # every component has a matching .module.css
│           ├── Heading.tsx
│           ├── ModeToggle.tsx
│           ├── SearchForm.tsx
│           ├── SongCard.tsx
│           └── ResultsList.tsx
├── pipeline/                # data engineering pipeline — own venv (pipeline/venv) and requirements.txt
│   ├── events/schema.py     # Pydantic event schema v1: shared envelope + typed properties for 5 event types
│   ├── simulator/           # seeded fake traffic: behavior.py (users, sessions, planted variant B lift), delivery.py (duplicates, late arrivals), run.py (CLI)
│   ├── data/                # generated, gitignored: raw/received_date=YYYY-MM-DD/events.jsonl, answer_key.json, moodify.duckdb
│   ├── moodify_dbt/         # dbt project on DuckDB: models/staging/stg_events.sql (dedupe) + _sources.yml + _stg_events.yml (tests)
│   ├── practice/            # Nathan's hand-written SQL exercises (01_dedupe.sql)
│   └── tests/               # pytest — test_schema.py, test_simulator.py (16 tests)
├── alembic/                 # Migration environment and versions
├── tests/                   # app tests — test_health.py, test_recommend.py, both empty
├── .env                     # Never commit
├── alembic.ini
├── render.yaml              # Render Blueprint (API + Postgres)
├── Dockerfile
├── docker-compose.yml
└── requirements.txt

Planned, not yet created (see docs/data_engineering_plan.md):
  more dbt models            # sessions, funnel, user and track dimensions (step 2)
  Airflow DAG                # daily runs with partitions, retries, backfill (step 3)
  .github/workflows/         # CI: pytest and dbt build (step 4; the folder exists but is empty)
```

---

## Tech Stack

| Layer | Tool |
|---|---|
| API | FastAPI + Uvicorn |
| Validation | Pydantic v2 |
| ORM | SQLAlchemy 2.0 |
| Migrations | Alembic |
| Database | PostgreSQL 15 (Docker) |
| Similarity search | Annoy — candidate for replacement/augmentation by a vector DB, see Project Goals |
| Ranking | numpy (`ranker_a` live; `ranker_b` popularity-boost ranker, eval-only); LightGBM ranker not built — not currently scheduled, see Current Status |
| LLM | Anthropic SDK — claude-haiku-4-5-20251001 (mood translation), claude-sonnet-5-5 (explanations) |
| Spotify client | spotipy |
| Rate limiting | slowapi |
| Testing | pytest + httpx |
| Frontend (product UI) | React + Vite + TypeScript, CSS Modules — complete; only data engineering plan changes |
| Frontend (legacy dashboard) | Streamlit |
| Experiment tracking | MLflow 3.16.1 (chosen over W&B: open source, self-hosted, generalist DS association) — Priority 1, live: runs logged to local SQLite (`mlflow.db`) + `mlruns/` artifacts |
| Vector search / RAG | Pinecone or FAISS — Priority 2, not yet built |
| Deep learning | PyTorch — learned embedding model — Priority 3, not yet built |
| Orchestration (stretch) | Airflow — Priority 4, not yet built |
| Deployment | Render |

---

## Design & Code Style

**Code quality is the top priority.**

- Every function has type hints on all parameters and return values
- Every module has a one-line docstring describing its purpose
- No function longer than 40 lines — split if needed
- No raw SQL — SQLAlchemy ORM only
- No hardcoded secrets — all from environment variables via `python-dotenv`
- All API errors return consistent JSON: `{"error": "message", "code": 422}`
- No commented-out code committed to main

**Frontend styling conventions (`frontend-react/`):**
- One `.module.css` per component, colocated. No global class names except the design tokens in `index.css`.
- Never hardcode a colour, font, radius, or easing curve in a component stylesheet — use the `:root` custom properties from `index.css` (`--sage`, `--ink-panel`, `--cream`, `--green`, `--font-display`, `--radius`, `--ease`, …).
- Green (`--green`) is the only accent and means *signal* — active state, similarity, primary action, external link. Don't spend it on decoration.
- Layout that positions siblings belongs to the parent that composes them, not inside the children.
- Animate `transform`/`opacity`, not `width`/`height`/`top`. Pass per-item values (index, percentage) into CSS as custom properties and keep the animation itself in the stylesheet.
- Every interactive element must be a real `<button>`/`<a>` and reachable by keyboard; rely on the global `:focus-visible` ring rather than removing outlines.
- Every animation must be covered by the `prefers-reduced-motion` block in `index.css`.

**API patterns:**
- Auth header: `X-API-Key`
- Rate limit: 10 requests per minute per IP
- Errors: 401 missing key, 404 not found, 422 validation, 429 rate limit, 503 DB down

---

## Constraints & Policies

**Security — MUST follow:**
- NEVER expose API keys to the client — server-side only
- ALWAYS use environment variables for secrets
- NEVER commit `.env` to git
- Validate and sanitize all user input before passing to Claude

**Dependencies:**
- Do not add libraries not already in `requirements.txt` without asking
- Use SQLAlchemy ORM — never raw SQL strings
- Mock all Anthropic and Spotify API calls in tests — no real API calls in CI

---

## Repository Etiquette

**Branching:**
- Always create a feature branch before starting major changes
- Never commit directly to `main`
- Branch naming: `feature/description` or `fix/description`

**Git workflow:**
1. `git checkout -b feature/your-feature-name`
2. Develop and commit on the feature branch
3. Test locally before pushing — `docker compose up` must work cleanly
4. `git push -u origin feature/your-feature-name`
5. Create a PR to merge into `main`

**Commits:**
- Write clear commit messages describing the change
- Keep commits focused on a single change
- Never force push to `main`

---

## Local Dev Commands

```bash
# Start database only
docker compose up db

# Start full stack
docker compose up

# Run alembic or any script outside Docker (venv active). .env points DATABASE_URL at
# localhost; docker-compose.yml overrides it to the `db` host for the app container.
alembic upgrade head
python3 -m scripts.evaluate_pipeline boost-w0.2   # logs one MLflow run for a named config from scripts/run_config.py (--help lists names); add new configs to the RUNS registry, commit before running

# MLflow UI — run from the project root (mlflow.db is relative to cwd), then open http://localhost:5000
# Use the "Model training" toggle (top-left), not GenAI, then Runs tab → tick runs → Compare
mlflow ui

# Permanently purge soft-deleted experiments/runs (UI delete is soft and keeps the name reserved)
mlflow gc --backend-store-uri sqlite:///mlflow.db --tracking-uri sqlite:///mlflow.db

# Run tests
pytest tests/ -v

# Activate venv
source venv/bin/activate

# --- Data engineering pipeline (separate venv: pipeline/venv, deps in pipeline/requirements.txt) ---
source pipeline/venv/bin/activate
python -m pipeline.simulator.run          # regenerate pipeline/data/ (seed 42, 500 users, 14 days); prints the answer key
python -m pytest pipeline/tests -q        # schema + simulator tests
cd pipeline/moodify_dbt && dbt build      # build models and run their tests (run dbt from this folder: paths are relative)
dbt show --inline "select count(*) from {{ ref('stg_events') }}"   # expect 40,740 with the default seed
```

Only one process can open `pipeline/data/moodify.duckdb` for writing: close the DuckDB UI (`CALL start_ui()`) before running dbt.

**Important:** Homebrew PostgreSQL conflicts with Docker on port 5432. Stop it before working:
```bash
brew services stop postgresql@15
```

---

## Current Status

**Completed:**
- Project folder structure
- Docker + PostgreSQL running
- `app/database.py` — complete
- `app/models.py` — complete (Track, RecommendationLog, Feedback, ApiKey)
- Alembic initialized — first migration applied, all 4 tables verified in PostgreSQL
- `docker-compose.yml`, `Dockerfile`, `requirements.txt` — complete
- `.env` configured with all secrets
- GitHub repo created
- `app/main.py` — complete: FastAPI app with lifespan startup (`Base.metadata.create_all`), `GET /health` with DB connectivity check, rate limiter wired in, catch-all 500 handler
- `app/limiter.py` — complete: slowapi Limiter keyed by client IP, 10 req/min per route
- `app/auth.py` — complete: `require_api_key` dependency validates `X-API-Key` header against `api_keys` table, returns `ApiKey` record for A/B group access

- `scripts/seed_catalog.py` — complete: loads tracks from Kaggle CSV dataset (Spotify audio features API deprecated in 2024), deduplicates on `spotify_id`, writes to `tracks` table. Includes `popularity` as an additional feature.
- `scripts/build_index.py` — complete: loads 89,740 tracks from DB, normalizes 9 audio features with `MinMaxScaler` (saved to `models/scaler.pkl`), builds Annoy index with 50 trees using `angular` distance, saves index to `models/annoy_index.ann` and position → spotify_id list to `models/track_id_map.json`. Verified with sanity check — nearest neighbor queries return valid spotify_ids with expected low distances.

- `app/recommender.py` — complete: loads Annoy index, scaler, and id map at module level (once at startup). Exposes `track_to_vector(track) -> list[float]` to extract features from a Track ORM object, and `get_candidates(query_vector, n=500) -> list[str]` to normalize a raw feature vector and return nearest spotify_ids. Verified with manual smoke test — returns valid candidates with seed track as its own nearest neighbor.
- `app/ranker.py` — complete: Strategy A cosine similarity ranker. `ranker_a(query_vector, candidate_ids, db, n=10)` fetches candidate Track objects from DB, scales raw features with saved MinMaxScaler, computes cosine similarity via numpy unit-vector dot product, returns top n `(Track, float)` tuples sorted descending.
- `app/schemas.py` — complete: `TrackRecommendationRequest` (spotify_id, limit with ge=1/le=50), `TrackRecommendation` (single track with from_attributes=True for ORM compatibility), `RecommendationResponse` (full envelope with recommendations list, experiment_group, strategy, log_id).
- `app/main.py` — updated: `POST /recommend/track` wired end-to-end. Seed track lookup with 404 on missing spotify_id, full retrieval → ranking pipeline, returns `RecommendationResponse`. Rate limited and auth protected. Tested and verified with live request.
- `scripts/create_api_key.py` — complete: generates cryptographically secure key with `secrets.token_hex(32)`, deterministically assigns A/B group via MD5 hash (consistent with request-time assignment), inserts into `api_keys` table via ORM.
- `app/mood.py` — complete: sends mood string to Claude, parses JSON response into audio feature dict, returns neutral fallback on any failure.
- `app/explainer.py` — complete: batches all 10 tracks in one Claude call, returns list of explanation strings (null on failure).
- `POST /recommend/mood` in `app/main.py` — complete: validates mood input, calls `mood.py` → `get_candidates` → `ranker_a` → `explainer.py`, returns `RecommendationResponse` with explanations.
- `recommendation_logs` insert — complete: both `/recommend/track` and `/recommend/mood` write to `recommendation_logs` and return real `log_id`.
- `frontend/app.py` (Streamlit, "Moodify") — complete: mood/track toggle, song cards with similarity bars and Claude explanations, hover-reveal Spotify links and A/B badges, `GET /search/tracks` autocomplete backing track search. Now the internal metrics/demo dashboard, not the product-facing UI going forward.
- `GET /search/tracks` — complete: autocomplete on track name/artist, ILIKE + popularity order, top 10, no auth, 30 req/min.
- Render deployment prep — complete (repo-side): `render.yaml` Blueprint, Dockerfile honors `$PORT`, `database.py` normalizes `postgres://`, `models/` artifacts committed. Remaining (manual): provision on Render, seed prod DB, set `ANTHROPIC_API_KEY`. Runbook in `docs/project_spec.md` Section 21.
- `frontend-react/` — scaffolded with Vite + React + TypeScript; styling via CSS Modules (one `.module.css` per component, e.g. `ModeToggle.module.css`).
- `Heading`, `ModeToggle`, `SearchForm`, `SongCard`, `ResultsList` — built and composed in `App.tsx`. Built static-first (hardcoded fake data, no state), then wired with real state per component below.
- `mode` state (`"mood" | "track"`) — lives in `App` (lifted up, since both `ModeToggle` and `SearchForm` need it), passed down as a prop; `ModeToggle` calls `setMode` via a prop on click rather than owning any state itself.
- `query` state — controlled input (`value` + `onChange`) local to `SearchForm`; `handleSubmit` calls `onSearch(mode, query)`, a callback passed down from `App` (named `handleSearch` there, per the `onX`/`handleX` naming convention).
- Real API integration — `App.tsx`'s `handleSearch` is async: builds the correct endpoint (`/recommend/mood` vs `/recommend/track`) and body (`mood_string` vs `spotify_id`) from `mode`, fetches with the `X-API-Key` header, and updates `songs` state from the response's `recommendations` array. Verified working end-to-end — live recommendations render in `ResultsList`.
- `app/main.py` — added `CORSMiddleware` (`allow_origins=["http://localhost:5173"]`) so the Vite dev server's requests aren't blocked; without it the browser's automatic `OPTIONS` preflight got a 405 (no OPTIONS route existed) and the real POST never ran.
- `.gitignore` — added `frontend-react/node_modules/`.
- **Known gap, not being resolved:** the frontend authenticates to `/recommend/*` using a dev API key read from `frontend-react/.env` (`VITE_API_KEY`, gitignored). This is a real, called-out violation of the "never expose API keys client-side" rule above, acceptable only because this is local-only dev traffic on a frozen demo frontend. Auth work to fix this properly is out of scope after the DS/ML pivot (see Project Goals) — if this frontend is ever put in front of real users, this needs revisiting first.
- `isLoading`/`error` state — added to `App`'s `handleSearch` (`setIsLoading`/`setError` around a `try/catch/finally`, with `error` reset at the start of every call so a stale message can't linger into a new attempt) and threaded down to `SearchForm` as props. `SearchForm` shows "Loading..." and disables the submit button while a request is in flight, and renders the error message inline.
- Track-search autocomplete — `SearchForm` has a debounced `useEffect` (`[query, mode]` dependency array, 300ms `setTimeout` + `clearTimeout` cleanup) that calls `GET /search/tracks` while in track mode and renders a clickable suggestion dropdown. Selecting a suggestion sets the displayed text (`query`) and the actual `spotify_id` to submit (`selectedTrackId`) as two separate pieces of state, since what's shown to the user isn't what the API needs. `handleSubmit` validates before submitting in track mode — "Please choose from the dropdown" if suggestions exist but none was picked, "Song not found" if nothing matched. This is the first real use of `useEffect` in the project; the mood-flow submit fetch correctly still doesn't use one, since it's triggered by an event, not a changing value to sync with.
- Input clearing — `SearchForm` resets `query` and `selectedTrackId` after a successful submit.
- **Full styling pass — complete.** Design direction: a record sleeve. Sage-green "sleeve stock" page ground (carried over from the Streamlit build) with dark ink panels printed on top and Spotify green as the single accent, reserved for signal (active mode, meter fill, submit, Spotify link). Typography is Fraunces (variable display serif, `opsz`/`SOFT`/`WONK` axes) for the wordmark and track titles, Karla for body, JetBrains Mono for numerics and kickers — loaded via a `<link>` with `preconnect` in `index.html` rather than a CSS `@import`, so the font request starts during parse instead of waiting on the stylesheet.
- Design tokens — all colour, type, radius, and easing values live as CSS custom properties on `:root` in `index.css`; no component hardcodes a colour. This is what makes a future theme swap (or a dark/light toggle) a one-file change.
- Page ground — sage base plus two `radial-gradient`s for depth, and a fixed film-grain overlay drawn by an inline SVG `feTurbulence` data URI (`body::before`, `mix-blend-mode: overlay`) — texture with zero extra network requests.
- Layout ownership — `App.module.css` owns the page column and the `.console` panel that visually groups `ModeToggle` + `SearchForm`. The grouping box lives in `App` (the composer) rather than inside either child, so neither component assumes anything about what it's rendered next to.
- `ModeToggle` — segmented control with a pill "thumb" that slides between the two options. Driven entirely by CSS: the container carries `data-mode={mode}` and the stylesheet does `transform: translateX(100%)` on the thumb, so there's no measuring DOM nodes in JS. Buttons carry `aria-pressed`.
- `SearchForm` — input and submit share one pill "field" that lights up together via `:focus-within`; placeholder and helper text now switch per mode; the submit button shows an inline spinner and reads "Finding" while a request is in flight. Autocomplete rows are real `<button>`s inside the `<li>`s (previously an `onClick` on the `<li>`, which was mouse-only and unreachable by keyboard). The status line has a reserved `min-height` so an appearing error doesn't shove the results down.
- `SongCard` — rebuilt as a numbered tracklist row (mono rank, Fraunces title, artist, similarity meter, Claude explanation as an italic liner note). Album + "Open in Spotify" reveal on hover/focus using `grid-template-rows: 0fr → 1fr`, which animates to the content's natural height — no guessed `max-height` to overflow, unlike the Streamlit version. The meter animates with `transform: scaleX()` rather than `width`, so it stays on the compositor instead of forcing layout every frame.
- Staggered entrance — `ResultsList` passes each row's index down as a CSS custom property (`--i`), and the stylesheet computes `animation-delay: calc(var(--i) * 45ms)`. The animation stays entirely in CSS; React only supplies the index.
- `ResultsList` — gained a section header (`TRACKLIST` + track count + strategy), a shimmer skeleton for the loading state that matches the real row rhythm so the layout doesn't jump, and two distinct empty states ("your tracklist is empty" before any search vs. "nothing came back" after one). `App` now tracks `strategy` and `hasSearched` to support these; the hardcoded `fakeSongs` seed data was removed so a fresh page shows the real empty state.
- Accessibility/motion — one global `:focus-visible` ring (keyboard-only, not on mouse click), `role="meter"` with `aria-valuenow` on the similarity bar, and a `prefers-reduced-motion` block that drops all animation while keeping layout intact.
- Two behaviour fixes made during the pass (both pre-existing, both in `SearchForm`): (a) editing the input after picking a suggestion now clears `selectedTrackId`, which previously left the form submitting the *old* track's `spotify_id` while displaying different text; (b) the debounced effect no longer calls `setSuggestions` in its body — dropdown visibility is derived at render time (`showSuggestions`) instead. That removed a cascading re-render (flagged by `eslint-plugin-react-hooks`' `set-state-in-effect`, which was failing `npm run lint`) and also stopped the dropdown from reopening 300ms after every selection.
- Dead code removed — `src/App.css` (unused Vite scaffold boilerplate, never imported).
- Verified: `npm run build` (tsc + vite) and `npm run lint` both pass clean.

**MLOps groundwork (Priority 1) — complete so far:**
- Run definition — a "run" is one distinct pipeline configuration, not one API request. Real knobs today: Annoy `n_trees` (50, build-time), features included in the 9-feature vector, popularity target (hardcoded 75 in the mood flow), candidate pool size (`n=500` in `get_candidates`, query-time). These are now consolidated in one `RunConfig` (`scripts/run_config.py`).
- `scripts/eval_queries.py` — fixed evaluation set so runs are comparable: 6 mood strings and 6 seed tracks (spotify_ids), chosen to cover the valence/energy quadrants (happy/energetic, calm/content, sad, angry/tense) plus high speechiness and high instrumentalness/acousticness.
- `scripts/evaluate_pipeline.py` — `evaluate_mood_queries` / `evaluate_track_queries` return a frozen `EvalMetrics` (average_similarity, average_latency, average_popularity); shared averaging lives in `calc_eval_metrics`. Latency is timed with `time.perf_counter()` around `get_candidates` + the ranker callable only (excludes the seed DB lookup; mood query vectors come from frozen features, so there is no Claude call in the eval). Runs end-to-end.
- Metric caveats (know these for interviews): average top-10 cosine similarity saturates near 1.0 (non-negative scaled features, candidates pre-selected by the same angular geometry) and isn't comparable across runs that change the feature set; latency is noisy run to run; average popularity is the hypothesis-matched metric for the planned popularity change. Track mode uses the seed's own popularity in the query vector while mood mode hardcodes 75 — a known confound.
- Env — `.env` `DATABASE_URL` points at `@localhost` so scripts run outside Docker; `docker-compose.yml` overrides it to the `db` host for the app container. `mlflow==3.16.1` added to `requirements.txt` (2.19.0 conflicts with `pandas==3.0.2`).
- MLflow wired in `evaluate_pipeline.py` (`run(config)`, config chosen by name on the CLI) — one run per pipeline configuration (mood and track evaluations share a run; metrics prefixed `mood_`/`track_`). Params: `n_trees`, `popularity_target`, `candidate_pool_size`, `index_hash`, `ranker`, `popularity_weight` (`"N/A"` for ranker A). All but `index_hash` are logged straight from the `RunConfig` via `config_params`. Metrics: the 6 values. Artifacts: `scaler.pkl`, `eval_queries.py`, and `eval_mood_features.json` every run; `annoy_index.ann` only when its SHA-256 hash (`file_hash`) hasn't been stored by an earlier run (`index_already_logged` via `mlflow.search_runs`; search happens before `start_run` so a run can't match itself). MLflow 3.x default backend is SQLite `mlflow.db`; both it and `mlruns/` are gitignored. Run `mlflow ui` and the script from the project root.
- `ranker_b` (`app/ranker.py`) — cosine similarity on the first 8 scaled features (popularity sliced off *before* unit-normalizing), ranks by `similarity + popularity_weight * scaled_popularity`, returns pure cosine similarity. Retrieval still uses the 9-feature Annoy index, so candidates are still popularity-influenced (a later run could rebuild on 8 features). `evaluate_*` take a `ranker` callable; `functools.partial` binds the weight.
- **Bug found and fixed (know this story for interviews):** the first mood results were invalid. `app/mood.py` read `ANTHROPIC_API_KEY` at import time without loading `.env` (only `app/database.py` called `load_dotenv()`, and `mood.py` was imported first), so every `translate_mood` call failed, hit the bare `except`, and silently returned the neutral fallback vector — all six mood queries were identical. Clues in hindsight: mood popularity was an exact integer (73), mood similarity was identical to 16 digits across runs, and no `MOOD TRANSLATOR RAW` lines printed. Caught by the drift check (every spread exactly 0.0). Fixed with `load_dotenv()` in `mood.py` and `explainer.py`. Lesson: silent fallbacks in an eval pipeline hide failures — assert on them.
- Mood-translation drift (measured: 5 calls per string at default temperature): per-feature std ≈ 0.02–0.07 on the 0–1 features, 3.7–10 BPM on tempo, up to 1.6 dB on loudness, rap speechiness ranging 0.65–0.85. That is about the size of the gaps between candidate cosine scores, so it can reshuffle borderline top-10 tracks. Fix: freeze the translations. `scripts/freeze_mood_features.py` takes the median of 5 calls per mood string (raises if any call falls back to neutral) and writes `scripts/eval_mood_features.json`; `evaluate_mood_queries` reads it and builds each vector via `FEATURE_ORDER` (defined once in `eval_queries.py`) plus the popularity target 75. An edited or missing mood string raises `KeyError`, forcing a regenerate. The eval no longer calls Claude (deterministic, free, no API key needed). The JSON is logged as an artifact every run.
- Corrected results (6 mood + 6 track queries; single measurement, directional only; each entry is popularity / similarity). Baseline `ranker_a`: mood 59.75 / 0.984; track 50.67 / 0.993 (track identical to the pre-fix run, since that path never touched Claude). Weight sweep with `ranker_b` (cosine on 8 features):
  - `w=0.05`: mood 61.28 / 0.986; track 63.07 / 0.992
  - `w=0.1`: mood 70.88 / 0.979; track 66.25 / 0.989
  - `w=0.2`: mood 77.65 / 0.970; track 68.27 / 0.986
  - `w=0.5`: mood 80.85 / 0.961; track 69.65 / 0.983
  - Reading: a monotonic popularity-vs-similarity tradeoff with diminishing returns (mood: +9.6 popularity for −0.007 similarity going 0.05→0.1, but only +3.2 for −0.009 going 0.2→0.5); knee ≈ 0.1–0.2. Popularity plateaus (~81 mood, ~70 track) at large weights, consistent with a retrieval ceiling (`ranker_b` only reorders the 500 Annoy candidates) — confirmed by the pool-size sweep below. At w=0.05 mood barely moved (+1.5 vs baseline) because the baseline already pulled mood toward the 75 target; the track gain (+12) partly reflects removing the baseline's anchor to the seed's own popularity, not only the boost. Similarity is comparable within the sweep (same 8 features) but not against the baseline (9 vs 8 features). Latency is noise (baseline mood 0.204 s was a cold first run).
- Workflow lessons: commit before each run (MLflow records params, not code, and auto-tags the git commit); never log a `partial` object as a param (its repr contains a memory address); change one variable per run (hand-editing `__main__` between runs nearly mislabeled runs several times, which is what the config object now prevents).

- Config object + CLI (built; `scripts/run_config.py`): a frozen `RunConfig` (`run_name`, `ranker` "A"/"B", `popularity_weight`, `popularity_target` = 75, `candidate_pool_size` = 500, `n_trees` = 50 — the last describes the built index; `build_index.py` still builds with a literal 50). `__post_init__` rejects contradictory configs (ranker A with a weight, ranker B without one, unknown label), so a mislabeled run can't be created. `build_ranker(config)` maps the label to the callable (`partial` for B), `config_params(config)` produces the MLflow params (`None` → `"N/A"`, `run_name` excluded), and `RUNS` is a registry of named configs built from a list (duplicate names raise). `evaluate_*` now take `popularity_target` / `candidate_pool_size` from the config, so the logged pool size is the one actually passed to `get_candidates(n=...)`. Select a run with `python3 -m scripts.evaluate_pipeline <name>` (`argparse` `choices=` validates and lists names). Registered: `baseline`, `boost-w0.05`, `boost-w0.1`, `boost-w0.2`, `boost-w0.5`, `boost-w0.2-pool1000`, `boost-w0.2-pool2000`, `boost-w0.2-pool5000` (all run).
- Correction found while building the config: `popularity_target` (75) is not "N/A" for ranker B. In mood mode the query vector's popularity slot feeds Annoy retrieval (`get_candidates` uses all 9 features) for *both* rankers; ranker B only ignores it in the ranking step. The first five runs logged `popularity_target` as `"N/A"` for the boost runs, which was inaccurate (retrieval was identical across them, so the comparisons stand). New runs log 75 for every config. This also means mood retrieval pools are anchored at popularity 75, relevant to the retrieval-ceiling hypothesis.

- Pool-size sweep (w=0.2 fixed; `boost-w0.2` at pool 500, then `-pool1000`, `-pool2000`, `-pool5000`; each entry is popularity / similarity): mood 77.65 / 0.970, 78.60 / 0.969, 79.78 / 0.968, 80.87 / 0.968; track 68.27 / 0.986, 71.45 / 0.985, 73.57 / 0.985, 77.62 / 0.984. Reading: the retrieval-ceiling hypothesis is confirmed — popularity keeps rising with pool size and has not saturated by 5000 (≈ +1 point per doubling for mood, +9.4 total for track) at ≈0.002 similarity cost, so pool size is nearly free in similarity terms. A bigger pool beats a bigger weight: track at pool 5000 / w=0.2 (77.62 / 0.984) is far above pool 500 / w=0.5 (69.65 / 0.983), and mood at pool 5000 / w=0.2 (80.87 / 0.968) matches pool 500 / w=0.5 (80.85 / 0.961) with better similarity. Track gains more than mood — interpretation, untested: mood retrieval is anchored at popularity 75 so its pool already leans popular, while track retrieval is anchored at the seed's lower popularity. Latency is the cost axis but the measurements are unreliable: single cold-ish timings gave non-monotonic values (track 0.032 / 0.052 / 0.338 / 0.223 s; mood 0.058 / 0.173 / 0.137 / 0.455 s; the pool-2000 run came from an earlier session), so the direction is up but the curve's shape is unknown — fix with a warm-up pass and repeated timings (median) before quoting latency. Caveat: 5000 candidates ≈ 5.5% of the catalog; as the pool approaches the whole catalog Annoy stops adding value (pool size is the recall-vs-latency dial of the two-stage design). Single measurement, no variance estimate.

**ML v2 backlog (accurate gap, not currently scheduled ahead of the roadmap below):**
- `POST /feedback`, `GET /experiments/results` — not built
- Strategy B (LightGBM ranker) — not built (the name `ranker_b` is now used by the popularity-boost ranker, which is eval-only and not an A/B arm)
- A/B assignment — both endpoints hardcode `experiment_group="A"`; not wired to the API-key hash yet

**Data engineering pipeline (current priority):**
- Plan reordered 2026-12-17 by skill value, no fixed dates (see the plan doc). Design decisions recorded there: event ownership split between browser and API, browser-assigned session IDs (Nathan still writes the sessionization SQL as an exercise), no mood text anywhere.
- Step 1 done: `pipeline/events/schema.py` (unknown fields rejected; `hide_input_in_errors` set on the `TypeAdapter`, because setting it on the models did not stop rejected values from appearing in errors) and the simulator. Default run: 41,499 rows, 40,740 unique events, 759 duplicates, 540 events at least 1 hour late (215 over 3 days), variant B open rate about 1.26 vs A about 1.02 per list. Same seed gives identical files. 16 pytest tests pass in `pipeline/venv`.
- Step 2 started: dbt + DuckDB project `pipeline/moodify_dbt/`. Nathan wrote the dedupe (`ROW_NUMBER() OVER (PARTITION BY event_id ORDER BY received_time)`, keep 1) and the source; `stg_events` returns 40,740 rows; tests `unique`/`not_null` on `event_id` and `accepted_values` on `event_type` pass, and `unique` failed with 759 when dedupe was switched off. Next: select explicit columns and unpack `properties` in staging (drop `row_number`), grain, then sessions, funnel, user and track dimensions.
- App changes made for the plan: mood requests now log the 8 translated features in `recommendation_logs.input_data` (never the text; older rows unchanged); explainer moved to `claude-sonnet-5-5` (Sonnet 4 was retired 2026-06-15, so explanations had been silently null since the Sep 8 commit); missing `X-API-Key` returns 401; `limit` is honored.

**In progress:**
- The data engineering pipeline above. The React frontend changes only for what the plan needs (step 6). The JWT auth work that was briefly started (users table design, `/auth/*` contracts) was abandoned when the project pivoted back to DS/ML; none of that was implemented and none of it carries forward.
- MLOps / experiment tracking (Priority 1) is mostly done: on the corrected eval (frozen mood vectors), `baseline` plus a four-point popularity-weight sweep (0.05 / 0.1 / 0.2 / 0.5) are logged and compared in the MLflow UI, with params, metrics, and artifacts captured (definition of done met; scatter plots of popularity vs similarity available in the compare view). The config object and CLI selection are built (`scripts/run_config.py`). The pool-size sweep (500 / 1000 / 2000 / 5000 at w=0.2) is done and confirmed the retrieval ceiling. Remaining (all optional): a trustworthy latency measurement (untimed warm-up + repeated timings, median) and a rerun of the pool configs, per-query logging, and cleanups (`evaluate_*` slightly exceed the 40-line guideline — relaxed for this script).
- RAG/vector DB and the deep learning component were never started (on hold).

**Next steps:** step 2 in `docs/data_engineering_plan.md` — tidy `stg_events`, then grain and the sessions model.

**Previous DS/ML next steps (on hold as of 2026-12-15):**
1. MLOps / experiment tracking — finish up: (a) optional: make latency trustworthy — add an untimed warm-up pass and time each query several times (median), then rerun the pool configs, since latency is now the cost axis of the pool-size tradeoff and the current single cold-ish measurements are non-monotonic (track 0.032 / 0.052 / 0.338 / 0.223 s across pools 500 / 1000 / 2000 / 5000); (b) optionally log per-query values to see which query drives each metric. Tracking belongs in offline scripts, not the live request path
2. RAG / vector database — replace or supplement Annoy with a proper vector database (Pinecone or FAISS); restructure the Claude mood-translation step (`app/mood.py`) as an actual retrieval-augmented pipeline
3. Deep learning component — a learned embedding model (PyTorch) replacing the hand-engineered 9 audio features, giving a real project behind "PyTorch" rather than a listed-but-unproven skill
4. (Stretch) Airflow — orchestrate the data ingestion/feature pipeline (`scripts/seed_catalog.py` → `scripts/build_index.py`) instead of running it manually

---

## Documentation

- [Overview](docs/overview.md) — full project context, career goals, background
- [Project Spec](docs/project_spec.md) — detailed requirements, API contract, architecture decisions; Part 3 (Sections 24–28) documents the earlier SWE-focused roadmap (React frontend built during that phase and kept; auth/testing-CI-CD/system-design-writeup sections describe abandoned work, not a plan) — see Section 0 in that file for the current DS/ML direction
- Update files in docs folder after major milestones and major additions to the project
