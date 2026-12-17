# Moodify — Mood-Based Music Recommendation

Moodify takes either a natural language mood description or the name of a song and returns 10 song recommendations. Mood searches also get a one-sentence explanation of why each song fits.

It is also the application layer under an event data pipeline currently being built in `pipeline/` — see [docs/data_engineering_plan.md](docs/data_engineering_plan.md).

**Live demo:** offline. The Streamlit Community Cloud deployment has expired and the Render services were never provisioned. Run it locally with the steps below.

## What it does

Describe how you're feeling — "late night drive feeling nostalgic" or "high energy workout" — and Moodify translates that mood into audio feature targets using Claude, searches a catalog of 89,740 tracks with approximate nearest neighbor search, and returns the 10 best matches with an explanation for each.

Enter the name of a song and the same retrieval and ranking steps return the 10 most similar songs, without explanations.

## How it's built

- **Backend:** FastAPI + PostgreSQL 15, containerized with Docker. API-key auth (`X-API-Key` header) and per-IP rate limiting (10 req/min, 30 for autocomplete).
- **Retrieval → ranking:** two stages. Annoy (angular distance, 50 trees) over a 9-feature index narrows 89,740 tracks to 500 candidates; cosine similarity then ranks the top 10.
- **LLM integration:** Claude translates the mood string into audio feature targets, and writes all 10 explanations in a single batched call. Both calls fall back rather than failing the request.
- **Offline evaluation:** a frozen 12-query evaluation set (6 mood strings, 6 seed tracks) with every pipeline configuration logged to MLflow — parameters, metrics, and the artifacts needed to reproduce it. A popularity-weight sweep and a candidate-pool-size sweep are logged and comparable side by side.
- **Frontends:** a React + TypeScript product UI (`frontend-react/`) and a Streamlit dashboard (`frontend/`) kept as an internal metrics view.

## What is not built

Listed plainly so this README matches the code:

- **A/B testing.** Every request is logged with an `experiment_group`, but it is hardcoded to `"A"` and every request runs the cosine-similarity ranker. The popularity-boost ranker (`ranker_b`) is evaluated offline only and is not served.
- **Feedback.** The `feedback` table exists; `POST /feedback` and the like/dislike buttons do not.
- **Experiment metrics.** `GET /experiments/results` is a designed contract, not an implementation.
- **Tests and CI.** `tests/` holds two empty files and there is no GitHub Actions workflow.
- **Deployment.** The repo is prepped for Render (`render.yaml`, a `$PORT`-aware Dockerfile, committed model artifacts), but nothing is provisioned.

## Catalog

89,740 tracks from a Kaggle Spotify audio-features dataset (Spotify deprecated its own audio-features endpoint in 2024), covering 125+ genres, with 9 features per track: energy, valence, danceability, tempo, acousticness, instrumentalness, loudness, speechiness, popularity.

## Run it locally

Homebrew PostgreSQL conflicts with the Docker database on port 5432 — stop it first with `brew services stop postgresql@15`.

```bash
git clone <repo-url> && cd spotify-song-recommender
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# .env needs DATABASE_URL (postgresql://...@localhost:5432/recsys) and ANTHROPIC_API_KEY
docker compose up db
alembic upgrade head

# place the Kaggle Spotify audio-features dataset at data/dataset.csv
python3 -m scripts.seed_catalog     # loads the catalog
python3 -m scripts.build_index      # builds the Annoy index into models/
python3 -m scripts.create_api_key   # prints a key — the frontend needs it

docker compose up                   # API on http://localhost:8000 (/docs for OpenAPI)

# frontend: put the key in frontend-react/.env as VITE_API_KEY
cd frontend-react && npm install && npm run dev
```

Reproduce the offline experiments:

```bash
python3 -m scripts.evaluate_pipeline baseline   # --help lists every named config
mlflow ui                                       # then open http://localhost:5000
```

## What's next

An event data pipeline built on top of this app: a versioned event schema and traffic simulator, dbt models on DuckDB, Airflow orchestration with partitions and backfill, data quality tests in CI, instrumentation of the real app, Kafka ingestion to date-partitioned Parquet, and a Spark job compared against the dbt models.

Built so far, on simulated data only: the event schema, a seeded simulator that plants duplicates and late events, and a dbt staging model on DuckDB that removes duplicates, with tests. Plan: [docs/data_engineering_plan.md](docs/data_engineering_plan.md).
