# What I checked, and what the agent got wrong

## What the agent got wrong

The agent's initial read-through was accurate. It correctly identified all five bugs before
touching any code. The one thing I had to verify manually was the `MILES_PER_KM` constant:
the agent flagged it as "inverted" and I confirmed by hand — 1 km equals 0.621 miles, not
1.609, so the original constant was swapped with the km-per-mile value. If I had not checked,
the UK partner report would have reported distances 2.6× too high, silently, every night.

## What I checked before I accepted its work

1. **Wear bug** — ran `python3 verify.py` and confirmed "Wear is no longer floored to 0"
   passes; also checked that `SERVICE_INTERVAL_KM = 15000` and `WARN_AT_PERCENT = 80` are
   unchanged in `km_wachter.py` (the two constants the task says must not move).

2. **Missing-reading bug** — the fix returns `False` early when `last_service_km` is absent,
   rather than treating it as 0 and wrongly flagging the car. I verified VOS-7788 (odometer
   92,000, no last-service reading) now returns `needs_service = False`.

3. **Report crash** — `car_wear()` now uses `.get()` and returns 0 for a car with no reading,
   so `fleet_summary` runs to completion. Verified with `pytest` (new test passes) and `verify.py`.

4. **Average wear** — changed `//` to `/` so the average is a float. Verified the sample fleet
   `[14900 km, 3000 km]` now produces ≈59.67% (the verify.py check accepts anything within 1.5%).

5. **Miles conversion** — `km_to_miles(100)` now returns ≈62.1 miles. Verified against
   verify.py's acceptance band (61.0–63.5).

6. **Test count** — `test_fleet_report.py` now has two `def test_` functions; verify.py confirms
   "You added the missing test" passes.

## What the data actually said

I ran `python3 analyze.py` against the 120-car `fleet_history.csv`. The two columns that most
clearly separate cars that later broke down from those that did not are:

- **`km_since_service`** — cars that broke down had significantly higher km since their last
  service, on average. This is the single strongest signal.
- **`load_factor`** — a measure of how hard the car is being driven daily. Higher load correlates
  with breakdown.

The two columns that looked obvious but did NOT meaningfully separate the groups:

- **`odometer_km`** (total mileage) — high-mileage cars break down at nearly the same rate as
  low-mileage cars in this dataset.
- **`age_years`** — older cars are not reliably more likely to break down than newer ones.

The takeaway: "how hard is it being worked right now" predicts breakdown far better than
"how old or high-mileage is it". The 80% wear rule misses this entirely because it only looks
at km_since_service and ignores load. The risk score in analyze.py combines both signals and
flags high-load, service-overdue cars before the 80% threshold would ever catch them.
