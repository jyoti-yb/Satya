# Satya — Seller Studio (frontend)

The seller-facing portal for **Satya**, the self-correcting catalogue-truth engine for
Meesho sellers. A seller lists a product; Satya diagnoses its **return risk** before it
ships and proposes the single highest-impact fix — in the seller's language. This app is
the thin, honest UI over the Satya backend's endpoints.

Built on the provided component kit (Next.js 16 · React 19 · Tailwind v4 · lucide-react).
Wired to the live backend; **no mock data** on the seller path. The customer/shopping
portal from the kit has been removed as requested.

## What's wired (seller path, all against real endpoints)

| Screen | Route | Backend it calls |
|---|---|---|
| Login (+ one-tap demo sellers) | `/login` | `POST /auth/login` |
| Dashboard (catalogue health, highest-risk listings) | `/seller` | `GET /catalog/health` |
| Catalogue (searchable, sortable) | `/seller/products` | `GET /catalog/health` |
| Analyze new listing (rich identity + quality form, **photo upload**, voice note) | `/seller/products/new` | `POST /listing/image`, `POST /listing/analyze`, `POST /voice/transcribe` |
| Listing intelligence (live risk band, fix, findings, vision explanation, clarification) | `/seller/products/[id]` | `GET /risk/sku/{sku}`, SSE `GET /listing/{sku}/stream`, `POST /recommendation/accept`, `POST /clarification/answer` |

### The intelligence the detail page now surfaces

- **Meesho-style risk band** — the forecast is shown as a Green / Yellow / Red band (the
  same language sellers know from the Supplier Hub Quality page), predicted at listing time.
- **Photo vs listing checks (findings)** — verified contradictions between the image and the
  stated text: colour (zero-shot vision), and fabric / price (OCR of text baked on the
  image), each tagged with its source and confidence.
- **Satya's read of your photo (vision explanation)** — a gated vision-LLM note (issue + a
  concrete fix), shown only when something's actually off.
- **Mismatch clarification** — when the photo and the text disagree, the seller is offered a
  choice ("Use photo: navy blue" vs "Keep listing: maroon"); the answer corrects the listing
  and re-analysis clears it.
- **Highest-impact fix** — the counterfactual accept-fix for self-attestable disclosure gaps
  (fabric stated, size chart, colour specificity), with the exact predicted risk drop.

These appear whenever the backend runs a vision-capable configuration (a multimodal
embedding backend for colour, `SATYA_OCR_BACKEND` for fabric/price, `SATYA_VISION_LLM_BACKEND`
for the explanation — real or the offline stand-ins). With the default text-only backend the
page still works and shows the risk band + disclosure fixes.

## Run it

The backend must be running first (see the backend README): API on `:8000` with a
trained model and some catalogue data.

```bash
npm install
# point at your backend (defaults to http://localhost:8000)
echo 'NEXT_PUBLIC_SATYA_API=http://localhost:8000' > .env.local
npm run dev          # http://localhost:3000
# or: npm run build && npm run start
```

Demo sellers (password `demo123`): `seller_fatima` (Hindi), `seller_priya` (Tamil),
`seller_latha` (Telugu). The login screen has one-tap buttons for each.

## Layout / where things live

```
src/
  lib/
    api.ts            typed client for every backend endpoint (+ SSE-over-fetch with Bearer)
    auth.tsx          AuthProvider; token in localStorage; seller name/language map
    satya.ts          identity vocabulary (mirrors app/config.py) + presentation helpers
    use-live-status.ts  getRisk + SSE + poll-while-updating hook (the live gauge)
  app/(auth)/login    login + demo sellers
  app/(seller)/…      dashboard, catalogue, new-listing, listing detail (auth-guarded)
  components/          ui/ intelligence/ shared/ layout/ (from the kit)
```

## Notes

- **Fonts:** the kit's `next/font` Geist fetch was swapped for a system font stack so the
  app builds offline; re-add Geist in an internet-connected build if you want it.
- **Live status:** uses SSE over `fetch` (not `EventSource`) so it can send the Bearer
  token; falls back to polling whenever a listing is `updating`.
- **Admin portal:** the kit's `(admin)` routes are still present and build, but are
  unwired (mock data) and out of scope for the seller deliverable — safe to delete.
- **API base:** `NEXT_PUBLIC_SATYA_API` is read at build time; set it before `npm run build`.
