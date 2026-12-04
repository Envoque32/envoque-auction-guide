# The Auction Guide, interactive (Stage 1: print replica)

The Ènvoque Auction Guide (buying at auction in NSW) as an interactive digital edition that follows the printed book spread for spread.

Live: https://envoque32.github.io/envoque-auction-guide/

* 32 PDF pages in the flipbook: cover, 15 spreads, back cover. Phones read one A4 page per card.
* Real HTML text positioned from measured PDF geometry (selectable, searchable, screen reader friendly).
* Fonts: Panchang, IvyPresto Headline, Proxima Nova Wide (web licences held by Ènvoque, WOFF2 only).
* The printed Contents lines are working links. Keyboard: arrow keys, Home, End, C for contents.

## This is a print replica

The pages are reproduced as printed. The only differences are the web-only corrections listed in `docs/corrections-log.md` (54 line edits: dashes, spaced hyphens, "of" to "or" on p18, and printed typos). Print is unchanged. Claims, statistics and promises are carried exactly as printed.

Contrast: because the replica is kept as printed, some printed text on photos and tints is below WCAG contrast. Measured with `tools/rcontrast.py` (text runs fully on screen, worst 10 percent of background pixels under each run): 661 runs measured across all 17 spreads and 32 phone cards, 74 failing at 1600 wide, 82 at 1280 and at 390 (mostly folios, PRO TIP labels, small text on photos). The journey microsite (Stage 2, separate repo) fixes these.

## Checks (tools/)

* `wordcheck2.py` every printed word carried, apart from the logged fixes.
* `layoutaudit.py` 1920 to 320: no horizontal scroll, nothing clipped, no colliding lines.
* `navtest.py` Contents links, rapid arrow keys, Home and End, desktop and phone.
* `rcontrast.py` contrast with a measured count and a sabotage mode.
* `fidelity.py` line width against the print book.
