# Undervisited Radar

This Python 3.13 program ranks Roblox games with fewer than 25,000 visits by their potential to reach 100,000 total visits within 30 days.

- **Steady growers** need at least five nonzero days, a fitted slope above 0.07 visits per day, and an R² above 0.6. The 30-day projection caps the active-day log slope at 0.12 and scales it by R². The projected gain is reduced when the last three days account for less than one eighth of lifetime visits, then adjusted for favorites and session length. The model adds that gain to lifetime visits, qualifies forecasts of at least 150,000, and lowers the rank when the fitted slope over the last four days is negative.
- **New launches** need at most four active days, at least 6% favorites, and sessions averaging at least 12 minutes. Recent visits, favorites, session length, and early growth determine the score. Up to two launches scoring at least 200,000 follow the steady growers.
- **Snapshot gate** returns an empty shortlist for snapshots of 100 or more games unless at least three eligible steady growers and three eligible fast growers are present. Fast growers are steady growers with a log slope above 0.09 per day.
- **List limits** allow up to four picks with fewer than 18 steady growers, seven with 18 to 29, and ten with 30 or more.

Run with a snapshot from a terminal.

```sh
python3.13 main.py < snapshot.in > snapshot.out
```

The input can be a game array or an object with a `games` array. The output is a JSON array of game IDs, with the strongest pick first and an empty array when the model abstains. The grader supplies directories through `MAKEFUN_INPUT_DIR` and `MAKEFUN_OUTPUT_DIR`, which default to `/input` and `/output`. Each `<case>.in` produces a matching `<case>.out`.

Licensed under the MIT License. See [LICENSE](LICENSE).
