-- Satya schema (Postgres + pgvector). {{EMBED_DIM}} is substituted at init time.
-- Replaces SQLite + in-process FAISS: the identity vector lives on the listing row,
-- neighbour transfer is a filtered pgvector kNN, and the recompute queue is a real
-- job table consumed by a worker via SELECT ... FOR UPDATE SKIP LOCKED.

CREATE TABLE IF NOT EXISTS listings (
    sku_id      TEXT PRIMARY KEY,
    seller_id   TEXT NOT NULL,
    state       TEXT NOT NULL DEFAULT 'draft',
    category    TEXT NOT NULL,                 -- identity, immutable-under-fix (hard cohort filter)
    gender      TEXT NOT NULL DEFAULT 'unisex',-- identity, immutable-under-fix (hard cohort filter)
    product_type TEXT,                          -- identity subcategory (in the embedding; filter hook)
    price_band  INTEGER NOT NULL DEFAULT 1,    -- identity, immutable-under-fix (soft cohort preference)
    attributes  JSONB NOT NULL,               -- full identity + quality/disclosure fields + title
    image_refs  JSONB NOT NULL DEFAULT '[]',  -- content-addressed product image refs (identity)
    embedding   vector({{EMBED_DIM}}),        -- identity-only retrieval vector (text (+image) fused)
    outcome     REAL,                          -- realised return outcome 0/1 (NULL until known)
    created_at  TIMESTAMPTZ DEFAULT now(),
    updated_at  TIMESTAMPTZ DEFAULT now()
);

-- Idempotent, in-place upgrade for DBs created before these columns existed.
-- CREATE TABLE IF NOT EXISTS skips an existing table entirely, so new columns must be
-- added explicitly or an old volume errors with e.g. "column gender does not exist".
ALTER TABLE listings ADD COLUMN IF NOT EXISTS gender       TEXT NOT NULL DEFAULT 'unisex';
ALTER TABLE listings ADD COLUMN IF NOT EXISTS product_type TEXT;
ALTER TABLE listings ADD COLUMN IF NOT EXISTS image_refs   JSONB NOT NULL DEFAULT '[]';

-- Self-healing backfill: a freshly-added denormalized column would otherwise hold the
-- default for pre-existing rows, losing the true value that lives in attributes. The
-- IS DISTINCT FROM guard makes this a no-op once healed (no writes on later startups).
UPDATE listings SET gender = attributes->>'gender'
 WHERE (attributes->>'gender') IS NOT NULL
   AND gender IS DISTINCT FROM (attributes->>'gender');
UPDATE listings SET product_type = attributes->>'product_type'
 WHERE (attributes->>'product_type') IS NOT NULL
   AND product_type IS DISTINCT FROM (attributes->>'product_type');

CREATE TABLE IF NOT EXISTS return_events (
    id          BIGSERIAL PRIMARY KEY,
    sku_id      TEXT NOT NULL,
    reason      TEXT,
    cluster_id  TEXT,
    created_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS listing_diagnoses (
    id              BIGSERIAL PRIMARY KEY,
    sku_id          TEXT NOT NULL,
    finding         TEXT,
    severity        TEXT,                      -- LOW | MEDIUM | HIGH
    confidence      REAL,
    attribute_flags JSONB,                     -- per-feature SHAP attribution (precomputed in the worker)
    created_at      TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS sku_risk_scores (
    sku_id          TEXT PRIMARY KEY,
    score           REAL NOT NULL,             -- risk probability 0..1
    confidence      REAL,
    confidence_tier TEXT,                       -- HIGH | MEDIUM | LOW
    action          TEXT,                       -- APPROVE | SUGGEST_FIX | STRONG_FIX | ASK_CLARIFICATION
    recommended_fix JSONB,                      -- counterfactual best fix (or null)
    clarification   JSONB,                      -- one localized question (or null)
    stale_flag      INTEGER DEFAULT 0,          -- 1 once a knowledge update outdates it
    version         INTEGER DEFAULT 1,
    computed_at     TIMESTAMPTZ DEFAULT now()
);
ALTER TABLE sku_risk_scores ADD COLUMN IF NOT EXISTS findings JSONB NOT NULL DEFAULT '[]';
ALTER TABLE sku_risk_scores ADD COLUMN IF NOT EXISTS explanation JSONB;
-- top-N ranked counterfactual fixes (recommended_fix stays the single best, == [0])
ALTER TABLE sku_risk_scores ADD COLUMN IF NOT EXISTS recommended_fixes JSONB NOT NULL DEFAULT '[]';

CREATE TABLE IF NOT EXISTS category_priors (
    category      TEXT PRIMARY KEY,
    version       INTEGER NOT NULL DEFAULT 1,
    alpha         REAL NOT NULL,               -- Beta posterior: pseudo-returns
    beta          REAL NOT NULL,               -- Beta posterior: pseudo-keeps
    outcome_count INTEGER NOT NULL DEFAULT 0,
    baseline      REAL NOT NULL,               -- alpha / (alpha + beta)
    updated_at    TIMESTAMPTZ DEFAULT now()
);

-- durable job queue (replaces the in-process FAISS rebuild + synchronous analyze)
CREATE TABLE IF NOT EXISTS recompute_queue (
    id          BIGSERIAL PRIMARY KEY,
    sku_id      TEXT NOT NULL,
    job_type    TEXT NOT NULL DEFAULT 'analyze',   -- analyze | reindex
    lang        TEXT NOT NULL DEFAULT 'en',
    status      TEXT NOT NULL DEFAULT 'queued',    -- queued | running | done | error
    attempts    INTEGER NOT NULL DEFAULT 0,
    last_error  TEXT,
    queued_at   TIMESTAMPTZ DEFAULT now(),
    started_at  TIMESTAMPTZ,
    finished_at TIMESTAMPTZ
);

-- neighbour transfer: filtered kNN over listings-with-outcomes (category + gender cohort)
CREATE INDEX IF NOT EXISTS idx_listings_outcome  ON listings (category, gender) WHERE outcome IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_listings_seller   ON listings (seller_id);
CREATE INDEX IF NOT EXISTS idx_returns_sku       ON return_events (sku_id);
CREATE INDEX IF NOT EXISTS idx_queue_claim       ON recompute_queue (status, id);

-- HNSW index for cosine kNN on the identity vector (built once; upserts are incremental).
CREATE INDEX IF NOT EXISTS idx_listings_embedding
    ON listings USING hnsw (embedding vector_cosine_ops);

-- NOTIFY on score write so the SSE endpoint can push the result to the seller.
CREATE OR REPLACE FUNCTION notify_score() RETURNS trigger AS $$
BEGIN
    PERFORM pg_notify('satya_scores', NEW.sku_id);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_notify_score ON sku_risk_scores;
CREATE TRIGGER trg_notify_score
    AFTER INSERT OR UPDATE ON sku_risk_scores
    FOR EACH ROW EXECUTE FUNCTION notify_score();

-- ===== support tickets (seller-raised complaints/bugs; chatbot can escalate here) =====
CREATE TABLE IF NOT EXISTS support_tickets (
    id          BIGSERIAL PRIMARY KEY,
    seller_id   TEXT NOT NULL,
    category    TEXT NOT NULL DEFAULT 'other',   -- bug|listing_help|payment|policy|other (auto-triaged)
    severity    TEXT NOT NULL DEFAULT 'medium',  -- low|medium|high (auto-triaged)
    title       TEXT NOT NULL,
    body        TEXT NOT NULL,
    sku_id      TEXT,                             -- optional linked listing
    status      TEXT NOT NULL DEFAULT 'open',     -- open|in_progress|resolved
    source      TEXT NOT NULL DEFAULT 'seller',   -- seller|chatbot
    created_at  TIMESTAMPTZ DEFAULT now(),
    updated_at  TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_tickets_seller ON support_tickets (seller_id, status);