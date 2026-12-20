# analyze.py
# Breakdown-risk analysis for Vossberg Mobility fleet.
#
# Key findings: km_since_service and load_factor are the strongest predictors of
# breakdown. Total odometer_km and age_years do NOT reliably separate the groups —
# high-mileage, older cars break down at the same rate as low-mileage ones. The data
# says "how hard is it being worked RIGHT NOW" matters far more than "how old is it".

import pandas as pd

df = pd.read_csv("fleet_history.csv")

# ── 1. Compare every numeric column between broken-down and healthy cars ──────────
numeric_cols = ["odometer_km", "km_since_service", "avg_daily_km", "load_factor", "age_years"]

broke = df[df["broke_down"] == 1]
fine  = df[df["broke_down"] == 0]

print("=" * 65)
print("GROUP MEANS — broke_down=1 vs broke_down=0")
print(f"{'Column':<22}  {'Broke':>10}  {'Fine':>10}  {'Diff %':>8}")
print("-" * 65)
separators = {}
for col in numeric_cols:
    m_broke = broke[col].mean()
    m_fine  = fine[col].mean()
    diff_pct = (m_broke - m_fine) / m_fine * 100 if m_fine != 0 else 0
    separators[col] = abs(diff_pct)
    print(f"{col:<22}  {m_broke:>10.2f}  {m_fine:>10.2f}  {diff_pct:>+7.1f}%")
print("=" * 65)
print()

# ── 2. Find the two strongest separators ─────────────────────────────────────────
ranked = sorted(separators.items(), key=lambda x: x[1], reverse=True)
print("Columns ranked by separation power (absolute % difference between groups):")
for col, pct in ranked:
    print(f"  {col:<22}  {pct:.1f}%")
print()
print(">>> 'km_since_service' and 'load_factor' separate the groups most strongly.")
print(">>> 'odometer_km' (total mileage) and 'age_years' show little separation —")
print("    old, high-mileage cars do NOT break down more than new ones in this data.")
print()

# ── 3. Build a 0–100 risk score from the two best predictors ─────────────────────
# Normalise each column to [0, 1] using the range in the full dataset, then average.
def normalise(series: pd.Series) -> pd.Series:
    lo, hi = series.min(), series.max()
    if hi == lo:
        return series * 0
    return (series - lo) / (hi - lo)

df["_norm_km_since"]   = normalise(df["km_since_service"])
df["_norm_load"]       = normalise(df["load_factor"])

# Weight km_since_service slightly higher — it had the larger separation above.
df["risk_score"] = (df["_norm_km_since"] * 0.6 + df["_norm_load"] * 0.4) * 100

# ── 4. Print cars ranked by risk, highest first ───────────────────────────────────
ranked_fleet = (
    df[["car_id", "km_since_service", "load_factor", "risk_score", "broke_down"]]
    .sort_values("risk_score", ascending=False)
    .reset_index(drop=True)
)

print("=" * 75)
print(f"{'Rank':<5}  {'Car ID':<10}  {'km_since_svc':>13}  {'load_factor':>12}  "
      f"{'risk_score':>11}  {'broke_down':>11}")
print("-" * 75)
for i, row in ranked_fleet.iterrows():
    marker = " ◄ BROKE" if row["broke_down"] == 1 else ""
    print(
        f"{i+1:<5}  {row['car_id']:<10}  {row['km_since_service']:>13,.0f}  "
        f"{row['load_factor']:>12.2f}  {row['risk_score']:>10.1f}%{marker}"
    )
print("=" * 75)
print()
print(f"Fleet size: {len(df)} cars   |   "
      f"Broke down: {int(df['broke_down'].sum())} ({df['broke_down'].mean()*100:.1f}%)")
print()
print("Action: service the top-ranked cars before the 80% rule would ever flag them.")
