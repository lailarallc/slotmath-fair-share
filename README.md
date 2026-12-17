# Slot Math

**Live:** https://slotmath.lailarallc.com

A brand's authorized shelf and its scan sales rarely line up door for door. Slot Math
divides each retailer-region's share of authorized slots by its share of scan dollars,
then prices the gap in scan revenue, in both directions. Over-shelved cells are shown at
full size, because the buyer will find them first.

## Cinderhaven context

Built on the Cinderhaven synthetic dataset — a ~$25M (wholesale) specialty food brand, 50 SKUs across 5 product lines and 6 contracted retailers. Data is synthetic; methodology and deliverables are real.

## What it finds

- **Index** = share of authorized slots ÷ share of scan dollars, per retailer × region
  (30 cells). The 0.7–1.3 band is shelf proportional to sales.
- **Gap** = (share of dollars − share of slots) × total scan revenue. Positive is
  under-shelved (expansion dollars); negative is over-shelved. The gaps sum to zero.
- Three views on one page: Dollarizer (over-shelved cells ranked by scan revenue
  over-covered), Index (verdict, distribution strip, all 30 cells), Heatmap
  (banner × region, filterable by channel).
- Every under-shelved cell is at the club retailer, which is club-normal rather than
  an expansion order; every over-shelved cell is grocery or mass. The CI invariant
  enforces both.
- "Slots" counts authorized items per door, a proxy for facings. True category Fair
  Share needs syndicated category data and is described on the page as client-mode
  work, not computed.

## Stack

- SvelteKit 2 (Svelte 5) with `@sveltejs/adapter-static`, built by Vite; fully static
- Hand-authored SVG and semantic HTML tables; no charting library
- Lailara frame (`static/lailara/lailara-frame.css`, v1.5.1)
- GoatCounter custom event (`cta_click`), cookieless, no query string sent
- Cloudflare Pages (project `slotmath`) via the org reusable deploy workflow
- Precompute (local only): Python with pandas, psycopg2 and python-dotenv

## Data contract

**Canonical baseline:** 50 SKUs · 5 product lines (AS·PS·SC·DG·SB) · 6 retailers
(Walmart·Costco·Whole Foods·Sprouts·Kroger·Regional Group) · 10 channels
(6 retail + UNFI·KeHE·DPI + DTC)

Scoped to the 6 retailers × 5 regions on retail scan revenue, CY2025: $32,323,139.62
across 9,176 authorized store-SKUs. Distributor and DTC channels are out of scope. The
data is a frozen, committed file (`data/slotmath.json`); `scripts/check-invariants.mjs`
pins both totals to canon and recomputes every cell before a deploy can run.

## Run

```
npm ci
npm run dev       # local dev server
npm run check     # data invariant gate (what CI runs first)
npm run build     # static site into build/
```

Tests for the Python precompute (no database needed): `pip install -r requirements.txt`,
then `python -m pytest tests`.
Refreshing `data/slotmath.json` reads the production SSOT through a `flyctl proxy`
tunnel and is deliberately guarded (`analysis/prod_guard.py`); see
`analysis/precompute.py` and DECISIONS.md before running it.

---

Built by [Lailara LLC](https://lailarallc.com) — data hygiene and analytics consulting for specialty food brands scaling into national retail.
