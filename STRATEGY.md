# News Image 20261204 v3 — Strategy

## Judge brief (from GET /api/competitions/news-image-20261204)

- Judge: z-ai/glm-5.3-flash, pairwise, 3 Swiss rounds + playoff top 52.
- The judge has no news feed; it judges each image as a careful picture
  editor can, by what the image itself shows. It picks the image that
  better sums up Friday 4 December 2026's world news.
- Program writes one image to /output/entry.png, ≤1 MiB, ≤1024×1024, no
  network, runs twice, both runs must write identical bytes.
- 50 paid places share $100 (1st $20, 2nd $12, 3rd $6, 4th–10th $2,
  11th–50th $1.20).

## What wins (from the v2 shadow reasons, read in full)

The top-3 entries (dev ~989k) win on craft: polished newspaper layout,
13 distinct well-researched stories with clean vector-style illustrations,
mini locator maps with numbered pins, status tags (Confirmed/Claim/
Official/Today), a dedicated ticker, clear top metrics, an embedded world
map, robust source citations, precise chronological formatting. They lose
calls only on date fidelity — two of them list the 3 Dec Kyiv mall strike
as today's news, which our date discipline beats.

## Our edge

1. **Date discipline as the differentiator.** Every storied event is
   genuinely 4 Dec 2026. Exclusions are topics + dates in a footer strip
   that cannot be read as stories. The shadow judge already praised this
   in v2's opponent-first calls; v3 keeps the discipline and removes the
   box that got misread.
2. **Craft parity, then a twist.** Real scene illustrations (not icons),
   numbered map pins, ticker, status tags, clean hierarchy — the same
   checklist the top entries carry — plus one specific detail no other
   entry has: Musk's 2 SpaceX shares for every US child (~$18B), drawn
   as a child holding the certificate under a launching rocket.
3. **Determinism as a gate, not an afterthought.** The v2 Verifikasi
   failure was a one-line bug; v3's main.py honors MAKEFUN_OUTPUT_DIR
   and the determinism check is a test, run before every submit.

## What we deliberately do NOT do

- No "One detail" section (the judge's unique-detail tokens are stale;
  including it would FAIL Verifikasi; omitting it makes the gate SKIP).
- No 3 Dec or earlier event storied, even with a corrective note.
- No copying the top entries' layout recipe — the masthead, ticker,
  stat-chip-on-illustration and dark LEFT OUT strip are our own.
