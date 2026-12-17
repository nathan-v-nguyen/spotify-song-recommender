--One row per event_id, keeping the copy received first--

WITH dups AS (SELECT *, ROW_NUMBER() OVER (PARTITION BY event_id ORDER BY received_time) as row_number
FROM raw_events)

SELECT *
FROM dups
WHERE row_number = 1