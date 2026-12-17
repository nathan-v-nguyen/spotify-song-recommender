# Data Engineering Plan (current priority, set 2026-12-15)

This plan supersedes every earlier roadmap in this repo. The DS/ML and SWE plans are on hold.

## Goal

A data engineering internship for Summer 2027 at a consumer entertainment or engagement company or startup.
Events from a simulator, then from Moodify itself, flow into tested dbt models scheduled by Airflow,
later through Kafka, and Nathan can explain every piece without notes. Spark is the last step.

The aim is to learn the most important skills as fast as possible. Dates are flexible: important work
is pushed back, never cut. Less important work that nothing later needs goes to the end.

Code goes in a new `pipeline/` folder and gets its own resume entry.

## Starting point

| Piece | Today | Needed |
|---|---|---|
| Recommendation logging | Rows in `recommendation_logs`; mood text no longer saved, older rows still have it | Versioned events with no free text |
| Feedback | Table only, no endpoint or buttons | `POST /feedback` and like/dislike buttons |
| A/B test | Group hardcoded to `A`; `ranker_b` is offline only | Assignment by hashed anonymous ID, `ranker_b` live as variant B |
| Users and sessions | None; one shared API key | Anonymous ID and session ID from the browser |
| Tests and CI | App: two empty test files. Pipeline: 16 pytest tests and 3 dbt tests, run by hand. No workflow | pytest and dbt build in GitHub Actions |
| README | Rewritten 2026-12-15 to claim only what runs today | Pipeline section added as each piece runs |

## Progress

- **Step 1, done.** Event schema in `pipeline/events/`; simulator in `pipeline/simulator/` (default seed: 41,499 rows,
  40,740 unique events, 759 duplicates, 540 events at least an hour late). Same seed gives identical files.
- **Step 2, started.** dbt project in `pipeline/moodify_dbt/`: a source for the raw files and `stg_events`, which keeps
  the first-received copy of each event (40,740 rows), with `unique`, `not_null` and `accepted_values` tests. Next:
  unpack `properties` into columns, then sessions, funnel, and user and track dimensions.

## Steps

Work in order, one tool at a time. A step ends when its check passes, not on a date.

| Step | Build | Learn | Done when |
|---|---|---|---|
| 1 | Event schema (Pydantic); seeded simulator with duplicates and late events, written to files | Event design, idempotent writes | The same seed gives identical files; every event validates |
| 2 | dbt with DuckDB: staging, sessions, funnel, user and track dimensions | Grain, star schema, window functions | Duplicates removed; sessionization SQL written by hand and matches the simulator's session IDs, with any differences explained |
| 3 | Airflow daily DAG with partitions, retries, backfill | Orchestration | Rerunning a day gives identical rows |
| 4 | dbt tests for keys, accepted values, freshness, volume; GitHub Actions | Data quality, CI | Bad data fails the run |
| 5 | Snowflake: run the same dbt project there on a free trial, started only at this step | Loading files, separate storage and compute, cost | Same results as DuckDB; the SQL that had to change is written down |
| 6 | Real app events: anonymous and session IDs, `POST /events`, `POST /feedback`, like/dislike buttons | Instrumentation, joining client and server events | One search and one like appear as valid events and flow through dbt |
| 7 | Kafka in Docker: collector produces, consumer writes date-partitioned Parquet to local folders | Partitions, offsets, consumer groups, at-least-once delivery | Killing the consumer mid-run loses no events |
| 8 | Spark batch job for sessions, compared with dbt; README and design note | Shuffles, partitioning, lazy evaluation | Both produce the same session counts |

The simulator comes before the real app events because every later step only needs events to exist, and
the app work is mostly React and API code. Until step 6 the pipeline runs on simulated data only; say so.

**At the end, if wanted (nothing depends on them):** live A/B split, MinIO, frontend polish.

**Alongside:** 30 minutes of SQL practice and one coding problem a day, and internship applications, which
do not wait for the pipeline.

## Design decisions

- Event fields: `event_id`, `event_type`, `schema_version`, `anonymous_id`, `session_id`, `event_time`,
  `received_time`, `source` (app or simulator), `variant`, `properties`.
- Events: search submitted, recommendations served, track opened, feedback submitted, session started.
  Never include the mood text.
- Each event type has one owner. The browser sends session started, search submitted and track opened to
  `POST /events`; the API records recommendations served and feedback submitted. Anonymous ID, session ID
  and `log_id` join the two. Browser events go missing more often, so rates built on them read slightly low.
- The browser assigns `session_id`: a new one after 30 idle minutes, kept in `localStorage` so tabs share it.
  `event_time` and `anonymous_id` are always stored, so sessions can be re-derived. The sessionization SQL
  in step 2 is an exercise checked against those IDs; the pipeline does not depend on it.
- The app does not store mood text either. `recommendation_logs` keeps the 8 translated features.
- Delivery is at-least-once, so staging models keep one row per `event_id`.
- Raw files are partitioned by arrival date, modeled tables by event date. Each run rebuilds the last
  3 days; later arrivals are counted.
- Variant B is `ranker_b` at weight 0.2 and pool size 500. Until the live split is built, real app events are
  all variant A and only the simulator produces both.
- The simulated A/B effect is planted, so finding it tests the pipeline, not the ranker.
- DuckDB comes before Snowflake because it is free and local, and the SQL and dbt skills carry over. If target
  postings mostly ask for BigQuery, use that instead.
- The data does not need Spark. Describe it as a comparison built to learn it.
- New dependencies (`duckdb`, `dbt-duckdb`, `pyarrow`, `confluent-kafka`, Airflow, `pyspark`) stay in
  `pipeline/`, apart from the app's requirements.

## Learning routine

For each tool: concept and tradeoffs first, scaffold, break it on purpose, read the logs, write an
explanation, get quizzed. Nathan writes the dbt SQL and the deduplication logic.

## Later

Spark Structured Streaming, S3 with Terraform, pipeline health dashboard, design doc.
A tool goes on the resume only once it runs, with measured numbers.
