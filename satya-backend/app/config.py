"""
Central configuration — the single source of truth.

Two halves:
  * Settings  — runtime/env config (DB url, model backends, Groq key, thresholds),
                loaded from the environment / .env via pydantic-settings.
  * Feature schema — the fixed FEATURES list. It lives here and NOWHERE else:
                ml/features.py builds vectors in this order, counterfactual.py
                flips only EDITABLE features, generate_synthetic.py fabricates
                against this same list.

Faithfulness invariants preserved from the original design (do not break):
  * The retrieval embedding is IDENTITY ONLY (category + title + price band). It
    deliberately excludes every counterfactual-editable field (fabric, colour,
    size chart, photo matches). Editing a quality field therefore cannot move the
    listing in vector space, so its neighbours — and thus neighbor_return_rate —
    stay put when the counterfactual flips a field. That decoupling is what makes
    the counterfactual's predicted risk drop equal the real applied drop.
  * price_band is NOT editable — it is part of product identity.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SATYA_", env_file=".env", extra="ignore")

    # --- persistence -----------------------------------------------------------
    database_url: str = "postgresql://satya:satya@localhost:5432/satya"
    db_min_size: int = 1
    db_max_size: int = 8

    # --- auth / demo UX --------------------------------------------------------
    # True: bearer token becomes optional; unauth'd calls act as a demo seller.
    # Handy for judging/curl; leave False for the real (token-enforced) behaviour.
    dev_no_auth: bool = False

    # --- embedding backend (identity/retrieval vectors) ------------------------
    # "hashing": dependency-free lexical embedding over identity text (default,
    #            deterministic, no torch; text-only identity — images are stored
    #            and used by later phases but don't enter the identity vector).
    # "e5":      sentence-transformers multilingual-e5-small (text-only identity).
    # "fashion_siglip": Marqo-FashionSigLIP — a real multimodal model that embeds
    #            image AND text in one shared space; identity = fused(text, image).
    #            Needs torch + open-clip + network to fetch weights. (Phase 1)
    # "local_multimodal": deterministic, torch-free stand-in that fuses the hashing
    #            text vector with a content-hash image vector. Not semantically
    #            meaningful for images, but exercises the full multimodal + fusion
    #            + faithfulness path offline (used in tests / air-gapped demos).
    embed_backend: str = "hashing"
    embed_model: str = "intfloat/multilingual-e5-small"
    embed_dim: int = 384                 # hashing/e5=384; fashion_siglip/local_multimodal=768
    fashion_siglip_model: str = "hf-hub:Marqo/marqo-fashionSigLIP"
    image_weight: float = 0.5            # fusion weight on the image side (text = 1 - this)

    # --- OCR (Phase 3: read text on the image, contradiction checks) -----------
    ocr_enabled: bool = False            # True -> real multilingual OCR (EasyOCR/Paddle)
    ocr_engine: str = "easyocr"          # easyocr | paddle
    ocr_lang: str = "en"                 # primary script hint: en | hi | ta | te

    # --- image storage (content-addressed) -------------------------------------
    image_dir: str = "data/images"       # uploaded product images live here (hash-named)

    # --- OCR (Phase 3): read text baked onto the image, catch price/fabric contradictions
    # "off" (default, zero-dep) | "easyocr" (real, multilingual; needs easyocr+torch)
    # | "planted" (offline/test: reads a planted SATYA_OCR: marker from the image bytes)
    ocr_backend: str = "off"

    # --- vision (CLIP self-consistency) ---------------------------------------
    clip_enabled: bool = False           # True lazily loads sentence-transformers CLIP
    clip_model: str = "clip-ViT-B-32"

    # --- voice (Whisper) -------------------------------------------------------
    groq_api_key: str = ""               # if set, voice uses Groq's hosted Whisper
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_whisper_model: str = "whisper-large-v3-turbo"
    whisper_local_fallback: bool = True  # use faster-whisper if Groq key absent / call fails
    # --- vision LLM explainer (Phase 4): gated — only runs on a flagged mismatch or high
    # risk, never per-image. "off" (default) | "groq" (real, Llama 4 Scout, reuses the key)
    # | "template" (offline/test: deterministic explanation from the findings).
    vision_llm_backend: str = "off"
    groq_vision_model: str = "meta-llama/llama-4-scout-17b-16e-instruct"
    # --- assistant chatbot (grounded + guarded) --------------------------------
    # "template" (default, offline deterministic grounded answers) | "groq" (real
    # Llama chat) | "off" (assistant disabled).
    chat_backend: str = "template"
    groq_chat_model: str = "llama-3.3-70b-versatile"
    # safety guardrails on chatbot input/output. "heuristic" (default, always-on, zero-dep)
    # | "groq" (Llama Guard) | "off" (no safety check — not recommended).
    guard_backend: str = "heuristic"
    groq_guard_model: str = "meta-llama/llama-guard-4-12b"

    # --- worker ----------------------------------------------------------------
    worker_poll_seconds: float = 0.5     # idle poll interval when the queue is empty
    worker_batch: int = 8                # jobs claimed per wake
    notify_channel: str = "satya_scores"

    # --- artifact paths (model + calibration live on disk, loaded at startup) --
    model_path: str = "data/model.txt"
    calib_path: str = "data/conformal.json"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

# ---------------------------------------------------------------------------
# fashion categories (label-encoded by index)
# ---------------------------------------------------------------------------
CATEGORIES = [
    "kurti", "saree", "tshirt", "jeans",
    "dress", "kids_wear", "footwear", "accessories",
]
CATEGORY_INDEX = {c: i for i, c in enumerate(CATEGORIES)}
N_CATEGORIES = len(CATEGORIES)

# ---------------------------------------------------------------------------
# feature schema (10 features, final) — order is authoritative
#   kind:     binary | ordinal | float | int
#   editable: True  -> counterfactual may flip it toward `better`
#   better:   healthier value the counterfactual tries (None for non-editable)
# ---------------------------------------------------------------------------
FEATURES = [
    {"name": "fabric_stated",          "kind": "binary",  "editable": True,  "better": 1},
    {"name": "size_chart_complete",    "kind": "binary",  "editable": True,  "better": 1},
    {"name": "color_specificity",      "kind": "ordinal", "editable": True,  "better": 2},
    {"name": "price_band",             "kind": "ordinal", "editable": False, "better": None},
    {"name": "category_encoded",       "kind": "int",     "editable": False, "better": None},
    {"name": "photo_text_color_match", "kind": "binary",  "editable": False, "better": 1},
    {"name": "photo_text_fit_match",   "kind": "binary",  "editable": False, "better": 1},
    {"name": "neighbor_return_rate",   "kind": "float",   "editable": False, "better": None},
    {"name": "category_risk_baseline", "kind": "float",   "editable": False, "better": None},
    {"name": "category_outcome_count", "kind": "int",     "editable": False, "better": None},
]
FEATURE_NAMES = [f["name"] for f in FEATURES]
FEATURE_INDEX = {f["name"]: i for i, f in enumerate(FEATURES)}
EDITABLE_FEATURES = [f["name"] for f in FEATURES if f["editable"]]
BETTER_VALUE = {f["name"]: f["better"] for f in FEATURES}

FIX_MESSAGES = {
    "fabric_stated":          "Add the fabric composition (e.g. cotton, rayon) to the listing.",
    "size_chart_complete":    "Add a complete size chart with measurements.",
    "color_specificity":      "Use a specific colour name (e.g. 'navy blue') instead of a vague one.",
    "photo_text_color_match": "The photo colour and the text colour disagree — align them.",
    "photo_text_fit_match":   "The photo fit and the stated fit disagree — align them.",
}

# ---------------------------------------------------------------------------
# Phase 2 — image<->text consistency verification (zero-shot in the shared space)
# ---------------------------------------------------------------------------
# Only visually-robust attributes are verified. COLOR grounds photo_text_color_match;
# PATTERN is a finding only (not a trained feature). FIT is NOT reliably zero-shot-
# verifiable and stays self-reported (deferred to the Phase 4 vision LLM).
VERIFY_CONF_MIN = 0.45               # min confidence to trust an image<->text CONTRADICTION
OCR_PRICE_TOL = 0.15                  # on-image vs listed price gap (relative) to flag
VERIFY_COLOR_PROMPT = "a photo of a {v} {cat}"
VERIFY_PATTERN_PROMPT = "a photo of a {v} {cat}"
# candidates come from the identity vocab (COLORS, PATTERNS) defined above.

# localized "your photo shows X but the listing says Y — which is right?" clarification
MISMATCH_QUESTION = {
    "category": {
        "en": "Your photo looks like a {observed}, but this listing is a {stated}. Which is correct?",
        "hi": "Aapki photo {observed} lagti hai, par listing {stated} ki hai. Sahi kya hai?",
        "ta": "\u0b89\u0b99\u0bcd\u0b95\u0bb3\u0bcd \u0baa\u0b9f\u0bae\u0bcd {observed} \u0baa\u0bcb\u0bb2\u0bcd \u0b89\u0bb3\u0bcd\u0bb3\u0ba4\u0bc1, \u0b86\u0ba9\u0bbe\u0bb2\u0bcd listing {stated}. \u0b8e\u0ba4\u0bc1 \u0b9a\u0bb0\u0bbf?",
        "te": "\u0c2e\u0c40 \u0c2b\u0c4b\u0c1f\u0c4b {observed} \u0c32\u0c3e \u0c15\u0c28\u0c3f\u0c2a\u0c3f\u0c38\u0c4d\u0c24\u0c4b\u0c02\u0c26\u0c3f, \u0c15\u0c3e\u0c28\u0c40 listing {stated}. \u0c0f\u0c26\u0c3f \u0c38\u0c30\u0c3f\u0c2f\u0c48\u0c28\u0c26\u0c3f?",
    },
    "primary_color": {
        "en": "Your photo looks {observed}, but the listing says {stated}. Which is correct?",
        "hi": "Aapki photo {observed} dikhti hai, par listing me {stated} likha hai. Sahi kya hai?",
        "ta": "\u0b89\u0b99\u0bcd\u0b95\u0bb3\u0bcd \u0baa\u0b9f\u0bae\u0bcd {observed} \u0baa\u0bcb\u0bb2\u0bc1\u0bb3\u0bcd\u0bb3\u0ba4\u0bc1, \u0b86\u0ba9\u0bbe\u0bb2\u0bcd listing-\u0b87\u0bb2\u0bcd {stated} \u0b8e\u0ba9\u0bcd\u0bb1\u0bc1 \u0b89\u0bb3\u0bcd\u0bb3\u0ba4\u0bc1. \u0b8e\u0ba4\u0bc1 \u0b9a\u0bb0\u0bbf?",
        "te": "\u0c2e\u0c40 \u0c2b\u0c4b\u0c1f\u0c4b {observed} \u0c32\u0c3e \u0c15\u0c28\u0c3f\u0c2a\u0c3f\u0c38\u0c4d\u0c24\u0c4b\u0c02\u0c26\u0c3f, \u0c15\u0c3e\u0c28\u0c40 listing\u0c32\u0c4b {stated} \u0c05\u0c28\u0c3f \u0c09\u0c02\u0c26\u0c3f. \u0c0f\u0c26\u0c3f \u0c38\u0c30\u0c3f\u0c2f\u0c48\u0c28\u0c26\u0c3f?",
    },
    "price": {
        "en": "Your image shows \u20b9{observed}, but the listed price is \u20b9{stated}. Which is correct?",
        "hi": "Aapki image par \u20b9{observed} likha hai, par listing price \u20b9{stated} hai. Sahi kya hai?",
    },
    "fabric": {
        "en": "Your image says the fabric is {observed}, but the listing says {stated}. Which is correct?",
        "hi": "Aapki image me fabric {observed} likha hai, par listing me {stated} hai. Sahi kya hai?",
    },
}

# clarification priority when several contradictions exist at once (ask one at a time)
MISMATCH_PRIORITY = ["fabric", "primary_color", "price"]

# ---------------------------------------------------------------------------
# Phase 3 — OCR contradiction normalisation (text baked onto the product image)
# ---------------------------------------------------------------------------
# Reading the text is the easy part; NORMALISING it is the work — map multilingual
# on-image words to the canonical attribute vocab, then fire ONLY on a confident
# contradiction, never on absence. Findings + clarifications only (no trained feature).
OCR_PRICE_TOLERANCE = 0.15           # relative gap before an on-image price counts as a conflict
FABRIC_SYNONYMS = {                  # canonical fabric <- Hindi/Tamil/Telugu + English variants
    "cotton":    ["cotton", "\u0938\u0942\u0924\u0940", "\u0915\u0949\u091f\u0928", "\u0b95\u0bbe\u0b9f\u0bcd\u0b9f\u0ba9\u0bcd", "\u0c28\u0c42\u0c32\u0c3f"],
    "rayon":     ["rayon", "\u0930\u0947\u092f\u0949\u0928", "\u0bb0\u0bc7\u0baf\u0bbe\u0ba9\u0bcd", "\u0c30\u0c47\u0c2f\u0c3e\u0c28\u0c4d"],
    "georgette": ["georgette", "\u091c\u0949\u0930\u094d\u091c\u0947\u091f", "\u0b9c\u0bbe\u0bb0\u0bcd\u0b9c\u0bc6\u0b9f\u0bcd"],
    "silk":      ["silk", "\u0930\u0947\u0936\u092e", "\u092a\u091f\u094d\u091f\u0942", "\u0baa\u091f\u0bcd\u0b9f\u0bc1", "\u0c2a\u0c1f\u0c4d\u0c1f\u0c41"],
    "polyester": ["polyester", "poly", "\u092a\u0949\u0932\u093f\u090f\u0938\u094d\u091f\u0930"],
    "denim":     ["denim", "\u0921\u0947\u0928\u093f\u092e"],
    "linen":     ["linen", "\u0932\u093f\u0928\u0928"],
}

# ---------------------------------------------------------------------------
# colour-specificity vocabulary (text-derived disclosure signal, see ml/text_signals.py)
#   specific shade in the copy -> 2 | a bare/vague colour word -> 1 | no colour word -> 0
# Kept here (single source of truth) so the seller-copy derivation and any future
# retraining agree on what "specific" means.
# ---------------------------------------------------------------------------
SPECIFIC_COLOR_TERMS = {
    "navy blue", "navy", "maroon", "mustard", "teal", "olive", "burgundy",
    "turquoise", "beige", "charcoal", "magenta", "lavender", "coral", "rust",
    "wine", "peach", "mint", "sky blue", "off white", "rose gold", "mauve",
    "khaki", "indigo", "crimson", "scarlet", "emerald", "cyan", "tan",
}
BASIC_COLOR_TERMS = {
    "red", "blue", "green", "black", "white", "pink", "yellow", "orange",
    "purple", "grey", "gray", "brown", "gold", "golden", "silver",
}
VAGUE_COLOR_TERMS = {
    "multicolour", "multicolor", "assorted", "various", "printed",
    "mixed", "colourful", "colorful", "multi",
}
COLOR_MODIFIERS = {
    "dark", "light", "deep", "bright", "pale", "navy", "sky", "hot",
    "neon", "dull", "royal", "baby", "jet", "off",
}

# ----- decision policy thresholds -----
RISK_STRONG = 0.75
RISK_SOFT = 0.45
CONF_ASK = 0.65
SEVERITY_HIGH = 0.75
CONF_HIGH = 0.75
CONF_MEDIUM = 0.40

# ----- learning-loop triggers -----
TIER1_RETURNS = 3
TIER2_OUTCOMES = 10

# ----- neighbour / conformal -----
NEIGHBORS_K = 20
CONFORMAL_ALPHA = 0.10

# ----- Beta-Binomial category prior -----
PRIOR_ALPHA = 2.0
PRIOR_BETA = 8.0
BASE_RATE = PRIOR_ALPHA / (PRIOR_ALPHA + PRIOR_BETA)

# ---------------------------------------------------------------------------
# IDENTITY vs QUALITY vs DYNAMIC (the separation the whole design turns on)
# ---------------------------------------------------------------------------
# IDENTITY — "what product is this?" These drive the retrieval embedding and are
#   stable under listing improvements. A quality fix never changes them, so the
#   before/after neighbour cohort is stable and the counterfactual stays faithful.
IDENTITY_ATTRS = [
    "category", "product_type", "gender", "fabric", "fit", "pattern",
    "sleeve", "neck", "occasion", "brand", "primary_color", "price",  # price -> price_band
]
# Hard metadata filters applied to neighbour retrieval (cohort purity). price_band
# and region are available as additional filters (columns/hooks) but off by default.
RETRIEVAL_FILTERS = ["category", "gender"]

# QUALITY — "how well is this product represented?" NOT in the embedding; these are
#   the editable risk-model inputs the counterfactual flips (see EDITABLE_FEATURES).
#   e.g. fabric_stated is *disclosure of* the fabric, distinct from the fabric value.
# DYNAMIC — marketplace signals (seller_rating, recent_returns, seasonality, ...).
#   Also excluded from retrieval; wired as an extension point in ml/features.py.

# neighbour retrieval: fetch a candidate pool by vector distance (within the hard
# filters), then take the k nearest with a small same-price-band preference.
NEIGHBOR_POOL = 50
# cohort is filtered hard on the defining identity attributes so neighbours are truly
# comparable (a cotton kurti is not compared to a georgette one). Tiers relax from
# most-specific to least when a fine cohort is too thin to trust. A quality fix never
# changes any of these attributes, so the cohort tier is stable under fixes.
MIN_COHORT = 12
COHORT_TIERS = [
    ["category", "gender", "fabric"],   # tier 1: same product family + fabric (dominant return driver)
    ["category", "gender"],             # tier 2: same product family
    ["category"],                       # tier 3: last resort
]

# ----- synthetic generation -----
SYNTH_N = 3000
SYNTH_NOISE = 0.35
SYNTH_SEED = 42

# category-conditioned identity vocabulary (grounded, for synthetic generation)
PRODUCT_TYPES = {
    "kurti": ["anarkali", "straight", "a_line", "flared", "maternity"],
    "saree": ["silk", "cotton", "georgette", "banarasi", "chiffon"],
    "tshirt": ["round_neck", "polo", "oversized", "crop", "henley"],
    "jeans": ["skinny", "straight", "bootcut", "mom", "jogger"],
    "dress": ["bodycon", "maxi", "a_line", "wrap", "shift"],
    "kids_wear": ["frock", "romper", "coord_set", "ethnic", "tshirt"],
    "footwear": ["flats", "heels", "sneakers", "sandals", "juttis"],
    "accessories": ["earrings", "handbag", "scarf", "belt", "watch"],
}
GENDERS = {"kurti": "women", "saree": "women", "dress": "women", "tshirt": "unisex",
           "jeans": "unisex", "kids_wear": "kids", "footwear": "unisex", "accessories": "unisex"}
FABRICS = ["cotton", "rayon", "georgette", "silk", "polyester", "denim", "linen"]
FITS = ["slim", "regular", "loose", "relaxed"]
PATTERNS = ["solid", "floral", "printed", "embroidered", "striped"]
SLEEVES = ["sleeveless", "short", "three_quarter", "full"]
NECKS = ["round", "v_neck", "collar", "boat", "square"]
OCCASIONS = ["casual", "festive", "party", "office", "daily"]
COLORS = ["navy blue", "black", "maroon", "mustard", "teal", "pink", "white", "green"]
# fabrics with higher intrinsic return propensity (shrinkage/fit surprises) — grounded
FABRIC_RETURN_EFFECT = {"cotton": -0.10, "linen": 0.00, "denim": -0.05, "polyester": 0.05,
                        "rayon": 0.20, "georgette": 0.25, "silk": 0.15}