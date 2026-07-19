# Satya — backend (v2, scalable + rich identity)

A self-correcting catalogue-truth engine for Meesho sellers. Satya diagnoses a
listing's **return risk** and proposes the single highest-impact fix, in the
seller's language — before the item ever ships.

This backend is **Postgres + pgvector**, an **async worker queue**, a **cheap
synchronous seller path**, and a **rich structured product identity** for neighbour
retrieval. It replaces the original SQLite + in-process FAISS + synchronous-analyze +
coarse (category+price) identity.

---

## Multimodal identity (Phase 1): images in the embedding

Product images are part of **identity** ("what product is this?") — two visually-identical
kurtis with differently-worded titles should cluster together. So the identity vector is
now `fuse(text_identity, image)`, and the image enters retrieval.

Flow: `POST /listing/image` (multipart, one or many) stores each image content-addressed
and returns refs → pass them in `image_refs` on `POST /listing/analyze` → the identity
embedding fuses them at save. Images are hash-named under `SATYA_IMAGE_DIR` (default
`data/images`, on the shared docker volume), so identical bytes are stored once and the
ref doubles as the image-embedding cache key.

Backends (`SATYA_EMBED_BACKEND`):

| backend | image in identity? | deps | notes |
|---|---|---|---|
| `hashing` (default) | no (text-only) | none | zero-dep; images stored for later phases |
| `e5` | no (text-only) | sentence-transformers | multilingual text |
| **`fashion_siglip`** | **yes** | torch, open-clip | **Marqo-FashionSigLIP**, real image+text shared space (dim 768) — the production multimodal path |
| `local_multimodal` | yes (stand-in) | none | torch-free deterministic fusion; exercises the full path offline (tests / air-gapped) |

Enable the real model:

```bash
pip install torch open-clip-torch pillow
export SATYA_EMBED_BACKEND=fashion_siglip SATYA_EMBED_DIM=768
python scripts/bootstrap.py --reset     # re-embed everything at 768
```

**Faithfulness is preserved.** The image is identity, and a counterfactual quality fix
still flips only quality features and *reuses* the stored identity vector, so it stays
byte-identical — proven for the multimodal path by `scripts/e2e_image.py` (run it with
`SATYA_EMBED_BACKEND=local_multimodal SATYA_EMBED_DIM=768`), alongside the text-only
`scripts/e2e_smoke.py`. Swapping the photo or correcting an attribute is the separate
"re-embed" action, not a counterfactual fix.

**One honest note on where image-encoding runs.** The identity embedding is currently
computed at save time. For `hashing`/`local_multimodal` that's microseconds; for
`fashion_siglip` it's a CPU torch forward pass (~hundreds of ms), so the seller's submit
is a touch slower. Fine for the demo; at scale, move the image encode into the worker
(the vector is deterministic, so faithfulness is unaffected) — that's the clean next step.

This is Phase 1 of the vision plan. Phase 2 uses the same shared space for zero-shot
attribute verification (grounding the currently-mocked `photo_text_*` consistency
features); Phase 3 adds OCR contradiction checks; Phase 4 adds a gated free vision-LLM
explainer (Groq Llama 4 Scout).

## Image↔text consistency (Phase 2): grounding the mocked features

The photo↔text match features used to be mocked (read straight off self-reported flags).
Phase 2 grounds them: the worker reads what the **image actually shows** and compares it to
the **stated** attributes, using the multimodal model's shared space (zero-shot — embed the
image, embed candidate attribute phrases, softmax, read the most likely value + confidence).

This is a **quality** signal, so it lives outside the identity vector and can't be faked:

- **`photo_text_color_match` is now image-verified** (colour is visually robust). A
  high-confidence contradiction ("photo looks navy, listing says maroon") sets the feature
  to 0, emits a **finding**, and fires a localized **clarification**.
- Because it's machine-verified, it is **no longer a counterfactual accept-fix** — you can't
  one-click "align the colour" when re-analysis just re-reads the unchanged photo. The
  counterfactual now offers only self-attestable **disclosure** gaps (fabric stated, size
  chart, colour specificity), which keeps predicted-drop == measured-drop honest.
- Answering the mismatch clarification **corrects the stated attribute** — an *identity*
  change, so it legitimately **re-embeds and re-cohorts** (a knowledge fix, the deliberate
  opposite of the counterfactual's byte-identical rule), and re-verification then passes.
- Pattern is verified as a **finding only** (not a trained feature — no retrain). **Fit** is
  not reliably zero-shot-verifiable and stays self-reported (deferred to the Phase 4 vision
  LLM). Observations are cached by image ref, so a photo is read once.

By backend: `fashion_siglip` does real zero-shot; `local_multimodal` reads a planted ground
truth from the test image so the whole mismatch→clarify→correct→re-verify loop runs offline
(see `scripts/e2e_consistency.py`); text-only backends fall back to the self-reported flags
(unchanged, backward-compatible). No retrain is needed — the feature vector is identical;
only the counterfactual's candidate set and the source of `photo_text_color_match` changed.

Phase 3 adds OCR contradiction checks (price/fabric/size text baked on the image); Phase 4
adds a gated free vision-LLM explainer (Groq Llama 4 Scout) for the borderline cases.

## OCR contradictions (Phase 3): text baked onto the image

Indian catalog images routinely print the fabric, price and size right on the picture —
signals neither the embedding nor zero-shot colour/pattern can see. Phase 3 OCRs the image
(multilingual) and compares two things with clear stated counterparts and strong "not as
described" pull:

- **Fabric** — an on-image fabric word that disagrees with the stated fabric. Fabric is
  identity, so this behaves like the colour mismatch: a clarification, and correcting it
  re-embeds.
- **Price** — an on-image price differing from the listed price beyond a tolerance. MRP-vs-
  selling gaps are normal, so Satya doesn't assert who's right — it **asks**.

The engineering that matters here is **normalisation, not OCR**: mapping multilingual
on-image words (canonical fabric synonyms across Hindi/Tamil/Telugu) and parsing prices,
then firing **only on a confident contradiction — never on absence**. No fabric word or no
price on the image => no finding. When several contradictions exist, one clarification is
asked at a time by priority (fabric -> colour -> price); resolving one surfaces the next.

This is findings + clarifications only — **no trained feature, no retrain** (promoting
price-mismatch to a model feature is a clean follow-up). Backends (`SATYA_OCR_BACKEND`):
`off` (default, zero-dep), `easyocr` (real multilingual, needs easyocr+torch, runs
worker-side, cached by image ref), `planted` (offline/test — reads a `SATYA_OCR:` marker so
the whole contradiction->clarify->correct loop runs without the engine; see
`scripts/e2e_ocr.py`). OCR is independent of the embedding backend.

Phase 4 adds a gated free vision-LLM explainer (Groq Llama 4 Scout) for the borderline cases.

## Vision-LLM explainer (Phase 4): the "why" and the drafted fix

The structured sensors say *what* is wrong (colour/fabric/price). The vision LLM says *why*
it will cost returns and drafts the exact fix in the seller's language — and catches the
long tail the specific sensors miss (dark or cluttered photo, wrong item shown, fit/drape
off). It's expensive and rate-limited, so it's **gated**: it runs only when something
already looks wrong — a consistency/OCR finding exists, or `risk >= RISK_STRONG` — never per
image, always worker-side, and cached per (image, findings-signature, high-risk) so it
re-runs only when the situation actually changed. It never changes the risk score or
identity; it's an explanation layer on top of the findings, surfaced as `explanation`
({issue, fix, source, trigger}) on the status payload.

Backends (`SATYA_VISION_LLM_BACKEND`): `off` (default), `groq` (real **Llama 4 Scout** over
the same Groq key as Whisper — free tier, ~14,400 req/day), `template` (offline/test:
deterministic issue+fix from the findings, also the graceful fallback if a Groq call fails;
see `scripts/e2e_vision.py`). With `groq`, the issue+fix come back written in the seller's
language; the `template` fallback is English.

That completes the vision plan: multimodal identity (Phase 1) → image↔text consistency
(Phase 2) → OCR contradictions (Phase 3) → gated vision-LLM explanation (Phase 4). Each tier
is opt-in and independently testable offline, and the default backend stays torch-free.

---

## The idea in one line

> The embedding answers **"what product is this?"** (identity). The risk model answers
> **"how well is this listing represented?"** (quality) and **"what's happening in the
> market?"** (dynamic). Keeping those separate is what makes Satya both accurate and
> faithful.

## Three feature groups (the design turns on this)

| Group | Examples | Where it lives | Editable by a fix? |
|---|---|---|---|
| **Identity** | category, product_type, gender, **fabric**, fit, pattern, sleeve, neck, occasion, brand, **primary_color**, price band, title | the **embedding** (retrieval) | **No** — stable under fixes |
| **Quality / disclosure** | **fabric_stated**, size_chart_complete, **color_specificity**, photo↔text colour/fit match | the **risk model** | **Yes** — the counterfactual flips these |
| **Dynamic marketplace** | seller_rating, recent_returns, shipping_delays, seasonality | the **risk model** (extension point) | n/a |

The subtlety that makes it work: **`fabric` (cotton) is identity; `fabric_stated`
(whether the listing discloses it) is quality.** The fix "add the fabric composition"
flips the disclosure boolean — it never changes the fact that the garment is cotton. So
the product's identity, and its neighbour cohort, don't move. Same split for
`primary_color` (identity) vs `color_specificity` (how specifically the listing names
the colour). This is enforced by `scripts/e2e_smoke.py`, which asserts the identity
vector is **byte-identical** before and after a fix.

## Neighbour retrieval — tiered, comparable cohorts

Category alone is too coarse (a cotton office kurti and a rayon party kurti are not
comparable). So the cohort is filtered **hard** on the defining identity attributes,
then the rich identity vector orders finer similarity *within* the cohort:

```
tier 1:  category + gender + fabric     (fabric is the dominant return driver)
tier 2:  category + gender              (relax if tier 1 has < MIN_COHORT outcomes)
tier 3:  category                       (last resort)
         └─ within the tier: ORDER BY embedding <=> vec, take top-K (K=20),
            with a small same-price-band preference
```

Because every cohort-defining attribute is identity, the cohort is **stable under a
fix** — so `neighbor_return_rate` (the cold-start baseline) doesn't move when a seller
improves disclosure, keeping before/after comparisons on the **same historical cohort**.
Verified: a brand-new kurti's cold-start baseline tracks its fabric (silk lowest,
georgette highest), not just the category mean.

---

## What changed vs v1

| Concern | Before (v1) | Now (v2) |
|---|---|---|
| Store | SQLite file | **Postgres**, one shared store for many API/worker procs |
| Neighbour search | in-process **FAISS**, O(N) rebuild per outcome | **pgvector** tiered cohort kNN; incremental upserts, no rebuild |
| Identity | category + price + title (toy random-projection vector) | **rich structured identity** (fabric, fit, pattern, sleeve, occasion, colour, …) via a real embedding |
| Seller request | ran the whole ML pipeline **synchronously** | **save + enqueue only**; a worker computes off the queue |
| Background work | none | **worker** draining the queue via `FOR UPDATE SKIP LOCKED` (scales horizontally) |
| Result delivery | polling | **poll** *and* **SSE push** via Postgres `LISTEN/NOTIFY` |
| Voice | local whisper only | **Groq Whisper** (`whisper-large-v3-turbo`) + local fallback |
| Vision | CLIP, never invoked | CLIP adapter, **cached by image hash**, lazy, worker-side |

---

## Faithfulness & stability, enforced by tests

`scripts/e2e_smoke.py` asserts two invariants after applying a real fix:
1. **Embedding invariance** — the identity vector is byte-identical (quality out, identity in).
2. **Counterfactual faithfulness** — predicted risk drop == measured drop.

```
OK  embedding invariance holds (identity vector byte-identical after fix)
OK  faithfulness holds (predicted drop == measured drop)
```

---

## pgvector bootstrap (the chicken-and-egg, fixed)

Registering the pgvector type on a pooled connection fails if the `vector` type does
not yet exist — but you can't create the extension *through* the pool, because opening
it eagerly configures (and registers on) every connection. So `app/db/pool.py`:

1. `ensure_extension()` runs `CREATE EXTENSION IF NOT EXISTS vector` over a **raw,
   non-pooled** connection (needs no vector adaptation) **before** the pool opens;
2. the pool's `configure` callback wraps `register_vector` to raise a **descriptive**
   error if the type is still missing (tells you to enable pgvector), instead of a
   cryptic type-lookup failure;
3. `verify()` is a startup probe that reports the extension version (logged by the API
   and worker), and fails clearly if Postgres is unreachable.

---

## Quickstart (for judges cloning the repo)

**Option A — Docker (recommended, nothing to install but Docker):**

```bash
docker compose up --build
```

That's the whole thing. Compose brings up Postgres+pgvector, runs a one-shot **init**
service that creates the schema, seeds ~3k synthetic listings and trains the model, then
starts the API and two workers. When it settles:

- API + interactive docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

Stop with Ctrl-C; `docker compose down` (keeps data) or `docker compose down -v` (wipes it).

**Option B — Local (you have Postgres+pgvector running):**

```bash
make install                 # pip install -r requirements.txt
export SATYA_DATABASE_URL=postgresql://user:pass@localhost:5432/satya
make setup                   # schema + seed data + train  (idempotent; safe to re-run)
make dev                     # API + one worker together (Ctrl-C stops both)
```

No `make`? The same thing: `pip install -r requirements.txt` → `python scripts/bootstrap.py`
→ `./quickstart.sh`. `make help` lists every target (`api`, `worker`, `smoke`, `test`,
`reset`, `docker-*`).

### Logging in / authorizing

Auth uses a standard **bearer** scheme, so Swagger has an **Authorize** button (top-right
of `/docs`). The token is just a seed username — paste one of:
`seller_fatima` (Hindi) · `seller_priya` (Tamil) · `seller_latha` (Telugu) ·
`admin_demo`. Or `POST /auth/login` with any of those and password `demo123`:

```json
{ "access_token": "seller_fatima", "token_type": "bearer", "token": "seller_fatima" }
```

Prefer to skip auth entirely while grading? Set `SATYA_DEV_NO_AUTH=true` (env or in
`docker compose up`) — tokenless calls then act as a demo seller. Off by default.

### Verify it's really working

```bash
make smoke      # asserts the two invariants: embedding-invariance + counterfactual faithfulness
make test       # pytest suite
```

---

## Seller assistant + support (chatbot & tickets)

Two seller-facing features, deliberately separate: a **read-only assistant** and a durable
**support/ticket** system, with a clean handoff between them.

**Assistant (`POST /chat`)** — grounded and guarded. It answers ONLY from (a) the seller's
own catalogue data and (b) a small curated Satya knowledge base (`capabilities/kb.py`) —
never free-form model knowledge, which is most of the guardrail. It is **read-only +
escalate-only**: it explains and recommends, and can raise a ticket, but never edits
listings (that one boundary removes most of the risk). Pipeline: input safety -> scope ->
ground -> answer -> output safety -> escalation suggestion. Audio is reused, not rebuilt:
voice-in via the existing `POST /voice/transcribe` (Whisper), voice-out via the browser's
`speechSynthesis` on the client.

Guardrails (`capabilities/guard.py`), two concerns handled separately:
- **Safety (blocking)** on both input and output — Llama Guard when `SATYA_GUARD_BACKEND=groq`,
  else an always-on keyword heuristic. A block returns a canned refusal.
- **Scope (steering)** — off-topic requests (essays, medical, competitors) are redirected
  politely with an offer to raise a ticket, not hard-blocked.

**Support (`/support/ticket*`)** — a durable `support_tickets` table with a simple lifecycle
(open -> in_progress -> resolved) and tenant isolation. On create, one light **auto-triage**
(`capabilities/triage.py`) assigns {category, severity} — Groq classify when enabled, else a
transparent keyword heuristic. The assistant's escalation creates a real, tracked ticket
(`source=chatbot`). Endpoints: `POST /support/ticket`, `GET /support/tickets`,
`GET /support/ticket/{id}`, `POST /support/ticket/{id}/status`.

Backends (all default to offline, zero-dep so the feature is live out of the box):
`SATYA_CHAT_BACKEND` = `template` (default, deterministic grounded answers from real data) |
`groq` (Llama chat) | `off`; `SATYA_GUARD_BACKEND` = `heuristic` (default) | `groq`
(Llama Guard) | `off`. Verified end-to-end by `scripts/e2e_support.py`.

## Run it (details)

### Docker

```bash
cp .env.example .env          # optionally set SATYA_GROQ_API_KEY / SATYA_DEV_NO_AUTH
docker compose up --build     # db + init (seed+train) + api + 2 workers
```

The `init` service and the API/workers share a `modeldata` volume so the trained model
artifact written during init is visible to every process. Re-running `docker compose up`
is cheap: bootstrap sees existing data + model and skips regeneration/training.

### Local (Postgres with the vector extension available)

```bash
pip install -r requirements.txt
export SATYA_DATABASE_URL=postgresql://satya:satya@localhost:5432/satya
python scripts/bootstrap.py            # ensures extension + schema + seed + model (idempotent)
python -m app.worker &                 # one or more workers
python run.py                          # API on :8000  (or: make dev)
python scripts/e2e_smoke.py            # proves both invariants
```

Schema creation is **idempotent and self-upgrading**: `init_db` runs on every startup,
adds any columns introduced since your DB was created (`ADD COLUMN IF NOT EXISTS`) and
backfills them from the stored attributes — so pulling a new commit onto an existing
volume won't throw "column ... does not exist". Use `python scripts/bootstrap.py --reset`
(or `make reset`) to wipe and rebuild.

---

## Key endpoints

Auth: `POST /auth/login` → `{token}`; header `Authorization: Bearer <token>`. Seed
users (password `demo123`): `seller_fatima` (hi), `seller_priya` (ta), `seller_latha`
(te), `admin_demo`.

Seller: `POST /listing/analyze` (save+enqueue, instant) · `GET /listing/{sku}/status`
· `GET /risk/sku/{sku}` · `GET /listing/{sku}/stream` (SSE) ·
`POST /recommendation/accept` · `POST /clarification/answer` · `GET /catalog/health` ·
`POST /voice/transcribe`.

Admin: `GET /admin/ops` · `GET /admin/listings` · `GET /admin/events` ·
`GET /admin/priors` · `POST /admin/return` (learning loop: fold prior + re-enqueue
category) · `POST /admin/reload-model`.

---

## Configuration (env, prefix `SATYA_`)

| Var | Default | Notes |
|---|---|---|
| `SATYA_DATABASE_URL` | `postgresql://satya:satya@localhost:5432/satya` | Postgres + pgvector |
| `SATYA_EMBED_BACKEND` | `hashing` | `hashing` (no deps) or `e5` (`pip install sentence-transformers`) |
| `SATYA_EMBED_DIM` | `384` | vector column dim (both backends emit this) |
| `SATYA_CLIP_ENABLED` | `false` | `true` lazily loads CLIP (needs torch) — adds visual identity + self-consistency |
| `SATYA_GROQ_API_KEY` | — | set → voice uses Groq Whisper; unset → local fallback |

### Upgrading the vectors (text → text+image)

- **Better text semantics:** `SATYA_EMBED_BACKEND=e5` (multilingual-e5-small). Dim stays
  384, so schema/index are unchanged; re-init + regenerate + retrain. Within-cohort
  ranking improves markedly over the hashing default.
- **Image fusion (text + image + structured):** the critique's ideal. `app/adapters/
  embeddings.py` documents the hook — encode the product photo with CLIP/SigLIP, project
  and concatenate with the identity-text vector. The product image is *visual identity*
  (stable), kept separate from image *quality* (blur/resolution), which stays a risk
  feature. Off by default (needs torch).

---

## Extension points (called out, not yet wired into the trained model)

- **Dynamic marketplace features** (seller_rating, recent_returns, seasonality): append
  to `config.FEATURES` and `ml/features.py`, then retrain. They must stay **out** of the
  embedding (they already are) so retrieval keeps answering "what product is this?".
- **Region / price-band hard filters:** columns/hooks exist; enable in the cohort tiers
  in `config.COHORT_TIERS`.

## Scale notes

pgvector single-node HNSW with SQL metadata filtering is comfortable into the low tens
of millions of vectors — the right default here. If neighbour search outgrows one node,
only `app/db/vectors.py` (kNN) and `app/db/listings.py` (upsert) touch the vector store;
swapping those two to Qdrant is the whole migration.

## Note on the synthetic AUC

The bundled generator is grounded but synthetic; cal-AUC ≈ 0.63. It is intentionally
harder than a toy: returns are driven by identity-cohort effects (fabric, occasion) the
flat model only sees via neighbour transfer, plus fixable quality gaps. The headline is
the architecture and the two invariants — real Meesho data is where the number earns out.
