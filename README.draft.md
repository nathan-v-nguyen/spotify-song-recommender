# Moodify — Mood-Based Music Recommendation with Experiment Tracking

> I built a song recommendation engine that runs on a two-stage retrieval-and-ranking pipeline over 89,740 tracks, tuned and evaluated with MLflow. I discovered that a larger retrieval pool lifted average track popularity from 68 to 78 at about 0.002 similarity cost.

## Demo

> TODO: link to your demo video (YouTube unlisted or Loom), then a GIF under it.
> Video plan (60–90 s): one mood search and one track search in the React UI, then the MLflow compare view.

[Watch the demo video](TODO-link)

![Moodify demo](docs/images/demo.gif)

## What it does

Describe how you're feeling — "late night drive feeling nostalgic" or "high energy workout" — and Moodify translates your mood into audio feature targets using Claude, searches a catalog of 89,000+ Spotify tracks using approximate nearest neighbor search, and returns the 10 best matches with a one-sentence explanation for each.

Enter the name of a song and Moodify uses the same pipeline to return the 10 most similar songs.

![Moodify results page](docs/images/ui-results.png)

## Key terms

- **Valence:** a Spotify audio feature that measures how positive a track sounds, from 0 (sad, dark, angry) to 1 (happy, cheerful, euphoric).
- **Approximate nearest neighbor search:** a way to find the items closest to a query without comparing against every item in the catalog. It trades a small chance of missing the exact closest items for a large speedup. Moodify uses Annoy, which builds a forest of trees (50 here) that split the audio-feature space into regions, so a search only has to look in the right region.
- **Cosine similarity:** a score for how closely two feature vectors point in the same direction. For these features it ranges from 0 to 1, and 1 means an identical profile.

## Architecture

> TODO: add a diagram (draw.io, Excalidraw, or Mermaid) showing the flow below, then explain in your own words *why* it is two stages.

Facts to cover:
- Mood string → Claude translates it into 8 audio features (energy, valence, danceability, tempo, acousticness, instrumentalness, loudness, speechiness); the popularity feature is added as a target.
- Stage 1, retrieval: Annoy (angular distance, 50 trees) returns a pool of candidate tracks from the 9-feature index.
- Stage 2, ranking: cosine similarity over the candidates picks the top 10.
- Claude then writes a one-sentence explanation per track (mood mode).
- FastAPI + PostgreSQL in Docker; React + TypeScript frontend; API-key auth and per-IP rate limiting.

## Experiment tracking and results

I used MLflow to compare configurations of my pipeline. Each time I evaluate a configuration, MLflow records what I ran, how it scored, and the files needed to reproduce it, so I can compare configurations side by side instead of remembering numbers.

A "run" is one pipeline configuration evaluated on the whole evaluation set. If two things differ in how the system is set up, they are two different runs. Each run has three kinds of content:
- Parameters: the inputs that define the run, such as the ranker (A or B), popularity weight, popularity target, candidate pool size, `n_trees`, and the index hash
- Metrics: the results I compare. There are six per run: similarity, latency, and popularity, each calculated separately for mood queries and for track queries
- Artifacts: the files that make the run reproducible, such as the scaler, the evaluation queries, the frozen mood features, and the Annoy index

### Metrics

Each metric is an average across the evaluation queries (six mood descriptions, or six seed tracks), not a per-query result. For every query I take the top 10 recommendations and measure:

- **Similarity:** the average cosine similarity between the query's audio-feature profile and each recommended track, after scaling every feature to the same 0–1 range. Scores here sit very close to 1 (0.96–0.99), so differences are small in absolute terms.
- **Popularity:** the average of Spotify's 0–100 popularity score across the 10 recommended tracks.
- **Latency:** the time in seconds for the retrieval search and the ranking step, which includes fetching the candidate tracks from the database. It does not include the Claude call, because the evaluation uses frozen mood translations.

### The evaluation set

To compare two configurations fairly, they have to face identical inputs. I wrote 6 mood descriptions and chose 6 seed tracks to use as constant inputs for every run. They cover the valence/energy quadrants (happy and energetic, calm, sad, angry), plus high speechiness and high instrumentalness/acousticness, so a configuration is less likely to look good just because it suits one kind of query.

I also froze the mood translations. Claude's answers vary from call to call (for the same description, tempo moved by as much as 10 BPM), and that is enough to reshuffle borderline tracks in the top 10. I saved the median of five translations per description, so any difference between runs comes from what I changed.

### What I tested

I evaluated several configurations to investigate the tradeoffs between popularity, similarity, and latency. My goal was to recommend more popular songs while limiting the cost in similarity and latency. My assumption, which I haven't tested, is that familiar songs are more likely to land with users.

I compared two rankers. The baseline scores each candidate track on all nine audio features, popularity included. The second ranker removes popularity from that similarity score and adds it back as a separate boost: final score = similarity + weight × popularity. The weight controls how much popularity matters, and a larger weight pushes more popular songs up the list.

I tried weights of 0.05, 0.1, 0.2 and 0.5. Compared with the baseline, the boosted ranker raised average popularity by about 21 points for mood (59.75 to 80.85 at weight 0.5) and about 19 for track (50.67 to 69.65). Within the sweep, each increase in weight added less popularity than the one before, and similarity fell a little (0.986 to 0.961 for mood, 0.992 to 0.983 for track). For track, most of the gain appeared at the smallest weight (50.67 to 63.07), partly because the baseline anchors to the seed track's own popularity and the boosted ranker does not.

I then kept the weight at 0.2 and varied the candidate pool size, which is how many tracks the retrieval stage passes to the ranker. I evaluated pool sizes of 500 (the default), 1,000, 2,000 and 5,000. For track queries, a bigger pool raised popularity more than a bigger weight did (77.62 at pool 5,000 vs 69.65 at weight 0.5), at almost no similarity cost. For mood queries, popularity was tied (80.87 vs 80.85), but the larger pool had better similarity (0.968 vs 0.961). This suggests retrieval was limiting what the ranker could choose from. The cost is latency, though my latency measurements are noisy (see Limitations).

### Popularity weight sweep (candidate pool 500)

| Weight | Mood: popularity / similarity | Track: popularity / similarity |
|---|---|---|
| baseline (no boost) | 59.75 / 0.984 | 50.67 / 0.993 |
| 0.05 | 61.28 / 0.986 | 63.07 / 0.992 |
| 0.1 | 70.88 / 0.979 | 66.25 / 0.989 |
| 0.2 | 77.65 / 0.970 | 68.27 / 0.986 |
| 0.5 | 80.85 / 0.961 | 69.65 / 0.983 |

*Similarity in the baseline row is not directly comparable with the other rows: the baseline uses nine features and the boosted ranker uses eight.*

![Popularity vs similarity, weight sweep](docs/images/mlflow-weight-sweep.png)

> TODO (your words): what the tradeoff curve shows (diminishing returns, knee around 0.1–0.2).

### Candidate pool sweep (weight 0.2)

| Pool size | Mood: popularity / similarity | Track: popularity / similarity |
|---|---|---|
| 500 (default) | 77.65 / 0.970 | 68.27 / 0.986 |
| 1000 | 78.60 / 0.969 | 71.45 / 0.985 |
| 2000 | 79.78 / 0.968 | 73.57 / 0.985 |
| 5000 | 80.87 / 0.968 | 77.62 / 0.984 |

![Candidate pool sweep](docs/images/mlflow-pool-sweep.png)

> TODO (your words): the headline finding. A larger retrieval pool raised popularity more than a larger ranking weight did, at almost no similarity cost, which suggests retrieval was the bottleneck. Mention the latency tradeoff, and that latency measurements are noisy (see Limitations).

![MLflow run comparison](docs/images/mlflow-compare.png)

## Engineering lessons

> TODO: write each of these as a short paragraph in your own voice. These are the parts interviewers will ask about.

1. **A silent failure that looked like valid results.** The mood module never loaded `.env`, so every Claude call failed, hit a bare `except`, and returned a neutral fallback vector. All six mood queries were identical. Clues: mood popularity was an exact integer, similarity was identical to 16 digits across runs, and no raw-output lines printed. How you caught it (the drift check showed every spread was exactly 0.0) and what you changed.
2. **Freezing the LLM's output for a fair evaluation.** Claude's translations drift between calls (tempo ±4–10 BPM, loudness up to 1.6 dB), which is about the size of the gaps between candidate scores. You froze the median of 5 translations so runs differ only by what you changed.
3. **Making mislabeled runs impossible.** Hand-editing a script between runs nearly mislabeled runs several times; a validated config object and name-based CLI replaced that.

## Tech stack

FastAPI · PostgreSQL · SQLAlchemy · Alembic · Annoy · NumPy · scikit-learn · Claude API · MLflow · React + TypeScript (Vite) · Streamlit (internal metrics dashboard) · Docker · pytest

## Run it locally

> TODO: verify every command below on a clean checkout before publishing.

```bash
git clone <repo-url> && cd spotify-song-recommender
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# .env needs: DATABASE_URL (postgresql://...@localhost:5432/recsys) and ANTHROPIC_API_KEY
docker compose up db
alembic upgrade head

# download the Kaggle Spotify audio-features dataset to data/dataset.csv (TODO: link the dataset)
python3 -m scripts.seed_catalog

python3 -m scripts.create_api_key
uvicorn app.main:app --reload

# frontend (put the key in frontend-react/.env as VITE_API_KEY)
cd frontend-react && npm install && npm run dev
```

Reproduce the experiments:

```bash
python3 -m scripts.evaluate_pipeline baseline     # --help lists all configs
mlflow ui                                         # then open http://localhost:5000
```

## Limitations

> TODO: keep this section; stating limits plainly builds credibility.

- Results are single measurements on a 12-query evaluation set, with no variance estimate; treat them as directional.
- Latency is noisy (cold starts, single timings), so the pool-size latency curve is not reliable.
- Similarity scores are comparable within a sweep (same features) but not between the 9-feature baseline and the 8-feature boosted ranker.
- The popularity-boost ranker is evaluated offline only; it is not wired into the API.
- The app is not publicly deployed; the demo video shows it running.

## Roadmap (planned, not built)

The project's current direction is data engineering: an event pipeline built on top of this app, in `pipeline/`. See [docs/data_engineering_plan.md](docs/data_engineering_plan.md).

- A versioned event schema, and a seeded traffic simulator that produces duplicates and late-arriving events on purpose.
- dbt models on DuckDB: staging, sessions, a funnel, and user and track dimensions.
- Airflow orchestration with partitions, retries and backfill, plus dbt data quality tests in GitHub Actions.
- Instrumentation of the real app: anonymous and session IDs, an event collector, and a feedback endpoint.
- Kafka ingestion writing date-partitioned Parquet, and a Spark batch job compared against the dbt models.

On hold (the earlier DS/ML roadmap): a vector database / RAG restructuring of the mood translation, and a learned embedding model in PyTorch to replace the hand-engineered audio features.
