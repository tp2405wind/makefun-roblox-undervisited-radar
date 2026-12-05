# Undervisited Radar

This Python 3.13 entry ranks games under 25,000 visits. It fits a linear trend to each game's daily visits, forecasts 30 days of geometric growth, and adjusts the forecast for favorites and session duration. It demotes games with declining traffic over the latest four days and puts up to two new launches after the steady growers. The steady-grower count sets the shortlist length and suppresses picks in sparse snapshots.

The entry uses the Python standard library. It reads the snapshot from `/input/<id>.in` and writes a JSON array to `/output/<id>.out`. For manual runs, use `python3 main.py < snapshot.json` to get the array on stdout.

A steady grower has at least seven nonzero days, a visits-per-day slope above 0.07, and R² above 0.6. The forecast starts at the midpoint of the latest day's count and the three-day mean. It compounds the post-release log-count slope for 30 days, capped at 12% per day, and weights future visits by `(1 + favorites_rate) * (session_minutes / 10)**0.2`. The predicted total must reach 150,000.

A launch has at most four nonzero days, a favorites rate of at least 6%, and sessions of at least 12 minutes. Its score is the three-day total times `(1 + 8 * favorites_rate)`, session minutes, the ratio of the latest day to the three-day mean, and a tier multiplier. The multiplier starts at 1 and increases by 0.1 at each of 8% and 10% favorites. At most two launches scoring at least 200,000 make the list.

The shortlist is capped at 4 picks below 18 steady growers, 7 picks from 18 to 29, and 10 picks from 30 onward. Snapshots with at least 100 games need at least three steady growers and at least three with post-release log slopes above 0.09. For the local process driver, `MAKEFUN_INPUT_DIR` and `MAKEFUN_OUTPUT_DIR` can override the mount paths.
