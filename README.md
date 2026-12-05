# Undervisited Radar v7

This Python 3.13 entry ranks Roblox games below 25,000 visits by their
potential to break out in the next 30 days. It projects traffic for steady
growers using capped log growth, recent visits, and engagement. It puts
growers with declining recent traffic behind other steady growers and can
append up to two launches ranked by recent traffic and engagement. Counts
of steady and fast growers determine whether to return picks and how many.

- Steady growers now need at least five days with positive visits, down from seven.
- Growth estimation applies `math.log1p(max(0, value))` to each daily count since release.

The grader supplies one snapshot in `/input/ID.in`. The entry writes a
JSON array of game IDs to `/output/ID.out`. The `MAKEFUN_INPUT_DIR` and
`MAKEFUN_OUTPUT_DIR` environment variables override these directories.
With no input file, run `python3 main.py < snapshot.json` to print the array.
