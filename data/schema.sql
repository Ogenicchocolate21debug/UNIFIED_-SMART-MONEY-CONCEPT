-- Prototype D1 schema. Use canonical UTC RFC3339 timestamps at the ingestion boundary.
CREATE TABLE IF NOT EXISTS calendar_revisions (
  event_id TEXT NOT NULL,
  known_at TEXT NOT NULL,
  scheduled_at TEXT NOT NULL,
  event_status TEXT NOT NULL CHECK (event_status IN ('scheduled', 'cancelled')),
  currency TEXT NOT NULL CHECK (length(currency) = 3),
  title TEXT NOT NULL,
  source_url TEXT NOT NULL,
  snapshot_r2_key TEXT NOT NULL,
  PRIMARY KEY (event_id, known_at)
);
CREATE INDEX IF NOT EXISTS calendar_known ON calendar_revisions (known_at);

CREATE TABLE IF NOT EXISTS replay_runs (
  run_id TEXT PRIMARY KEY,
  strategy_version TEXT NOT NULL,
  price_dataset_sha256 TEXT NOT NULL,
  calendar_dataset_sha256 TEXT,
  created_at TEXT NOT NULL,
  report_r2_key TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS replay_events (
  run_id TEXT NOT NULL REFERENCES replay_runs (run_id),
  sequence INTEGER NOT NULL,
  trade_id TEXT NOT NULL,
  observed_at TEXT NOT NULL,
  status TEXT NOT NULL,
  realized_r TEXT,
  news_context TEXT,
  news_event_ids TEXT,
  PRIMARY KEY (run_id, sequence)
);
