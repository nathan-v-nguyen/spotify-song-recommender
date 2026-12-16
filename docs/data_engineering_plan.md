# Data Engineering Plan (current priority, set 2026-12-15)

This plan supersedes every earlier roadmap in this repo. The DS/ML and SWE plans are on hold.

## Goal

A data engineering internship for Summer 2027 at a consumer entertainment or engagement company or startup.
By 2027-01-05, events from Moodify and a simulator flow through Kafka into tested dbt models,
scheduled by Airflow, and Nathan can explain every piece without notes. Spark is the last step.

Code goes in a new `pipeline/` folder and gets its own resume entry.
Assumes about 5 focused hours a day, 5 days a week.

## Starting point

| Piece | Today | Needed |
|---|---|---|
| Recommendation logging | Rows in `recommendation_logs`, including raw mood text | Versioned events with no free text |
| Feedback | Table only, no endpoint or buttons | `POST /feedback` and like/dislike buttons |
| A/B test | Group hardcoded to `A`; `ranker_b` is offline only | Assignment by hashed anonymous ID, `ranker_b` live as variant B |
| Users and sessions | None; one shared API key | Anonymous ID and session ID from the browser |
| Tests and CI | Two empty test files, no workflow | pytest and dbt build in GitHub Actions |
| README | Rewritten 2026-12-15 to claim only what runs today | Pipeline section added as each piece runs |

## Schedule

Add one tool at a time and pass each block's check before starting the next.

| Dates | Build | Learn | Done when |
|---|---|---|---|
| Dec 16 | Send applications; match resume claims to the corrected README; confirm Docker runs | Setup | First round of applications sent (earliest target deadlines close in early January 2027) |
| Dec 17-19 | Event schema (Pydantic); anonymous and session IDs; live A/B split; feedback endpoint and buttons; events written to files | Event design, idempotent writes | One search and one like appear as valid events |
| Dec 20-23 | Seeded simulator with duplicates and late events; dbt with DuckDB: staging, sessions, funnel, user and track dimensions | Grain, star schema, window functions | Sessionization SQL written by hand |
| Dec 26-29 | Airflow daily DAG with partitions, retries, backfill; dbt tests for keys, accepted values, freshness, volume; GitHub Actions | Orchestration, data quality, CI | Rerunning a day gives identical rows; bad data fails the run |
| Dec 30-Jan 2 | Kafka in Docker: collector produces, consumer writes date-partitioned Parquet to MinIO | Partitions, offsets, consumer groups, at-least-once delivery | Killing the consumer mid-run loses no events |
| Jan 3-5 | Spark batch job for sessions, compared with dbt; README and design note | Shuffles, partitioning, lazy evaluation | Both produce the same session counts |

Dec 24, 25 and Jan 1 are free. Daily: 30 minutes of SQL practice and one coding problem.

## Design decisions

- Event fields: `event_id`, `event_type`, `schema_version`, `anonymous_id`, `session_id`, `event_time`,
  `received_time`, `source` (app or simulator), `variant`, `properties`.
- Events: search submitted, recommendations served, track opened, feedback submitted, session started.
  Never include the mood text.
- Delivery is at-least-once, so staging models keep one row per `event_id`.
- Raw files are partitioned by arrival date, modeled tables by event date. Each run rebuilds the last
  3 days; later arrivals are counted.
- Variant B is `ranker_b` at weight 0.2 and pool size 500.
- The simulated A/B effect is planted, so finding it tests the pipeline, not the ranker.
- The data does not need Spark. Describe it as a comparison built to learn it.
- New dependencies (`duckdb`, `dbt-duckdb`, `pyarrow`, `confluent-kafka`, Airflow, `pyspark`) stay in
  `pipeline/`, apart from the app's requirements.

## Learning routine

For each tool: concept and tradeoffs first, scaffold, break it on purpose, read the logs, write an
explanation, get quizzed. Nathan writes the dbt SQL and the deduplication logic.

## Cut order and after the break

If behind, cut: Spark job, then MinIO (use local folders), then frontend polish.
Keep SQL modeling, Airflow and data quality.

After the break: Spark Structured Streaming, S3 with Terraform, pipeline health dashboard, design doc.
A tool goes on the resume only once it runs, with measured numbers.
