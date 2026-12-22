# Each run
1. This repository is public: never commit the board link, sizes or budget. They come from the owner. Pull first. For each board, run `python3 finder.py pins BOARD_URL`. It falls back to the public board page if the feed is blank, and downloads no photos: open each new pin's `image` to judge the look. If both fail, say so and use the saved profiles.
2. Update `profiles.json` (name, style, queries) when new pins shift the look.
3. For each query, web-search each shop's domain. Do not crawl or fetch the shops' own pages.
4. (Pinterest pin links change on every fetch; pins are tracked by image.) Save candidates as JSON (url, title, price, size, sold, profile, why). Give prices in US dollars, converting if needed. Only include a piece if its price is shown and there is current evidence it is still for sale (`available: true`). The tool drops the rest. Search results are often stale: an empty list is better than a sold one. Only include individual listings that match the style. Leave out clothes listed in a clearly different size; keep unlisted sizes and say so in `why`. Inseam is a preference for pants and jeans, not a hard filter. For vintage, trust measurements over the label.
5. Run `python3 finder.py digest candidates.json --max-price N` (N from the owner) and share `digest.html`.
6. Run `python3 test_finder.py` if code changed. Commit `seen.json` and `profiles.json` so the next run remembers what was shown, and push to `main`.

Schedule: none. Run only when the owner asks; board, sizes and budget come from them.

Style rules from feedback: few, specific pieces from designer or true vintage labels; no mall or fast-fashion brands; tie each pick to a detail on the board. Listing photos are not visible, so say so.

`digest.html` is not committed: its links can contain the budget.
