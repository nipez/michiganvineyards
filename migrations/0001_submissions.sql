-- Form submissions for contact, advertise, newsletter, and claim.
CREATE TABLE IF NOT EXISTS submissions (
  id TEXT PRIMARY KEY NOT NULL,
  type TEXT NOT NULL,
  fields TEXT NOT NULL,
  email TEXT,
  page TEXT,
  created_at TEXT NOT NULL,
  ip_hash TEXT
);

CREATE INDEX IF NOT EXISTS idx_submissions_created_at ON submissions(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_submissions_type ON submissions(type);
