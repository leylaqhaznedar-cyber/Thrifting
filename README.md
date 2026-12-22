# Thrifting

Turns a public Pinterest board into a weekly digest of secondhand finds on Depop, Poshmark, ThredUp and The RealReal.

- `finder.py pins BOARD_URL` lists pins it has not seen before.
- `finder.py digest candidates.json` writes `digest.html`, skipping repeats and sold items.
- `profiles.json` holds the styles and searches. `RUNBOOK.md` describes a full run.

The tool never crawls the shops, because their terms restrict it. Candidates come from web search, so listings may have sold. Python 3.10+, no dependencies.

Test with `python3 test_finder.py`.
