"""Pandas does all the maths. Each case = finding + chart + proof."""
import json
import pandas as pd

def records(df):
    return json.loads(df.head(20).to_json(orient="records", date_format="iso"))

def case(title, rows, code, x=None, y=None, kind="bar"):
    chart = None
    if x is not None:
        chart = {"type": kind, "x": [str(v) for v in x], "y": [float(v) for v in y]}
    return {"title": title, "rows": records(rows), "code": code, "chart": chart}

def find_columns(df):
    nums = list(df.select_dtypes("number").columns)
    value = next((c for c in nums if any(k in c.lower() for k in ("revenue", "sales", "amount"))),
                 nums[-1] if nums else None)
    date = next((c for c in df.columns if "date" in c.lower() or "month" in c.lower()), None)
    cat = next((c for c in df.columns if c not in nums and c != date), None)
    return value, date, cat

def investigate(df):
    cases = []
    value, date, cat = find_columns(df)

    dup = df[df.duplicated(keep=False)]
    if len(dup):
        cases.append(case(f"{df.duplicated().sum()} row(s) look like duplicates", dup,
                          "df[df.duplicated(keep=False)]"))

    missing = df[df.isna().any(axis=1)]
    if len(missing):
        cases.append(case(f"{len(missing)} row(s) have empty values", missing,
                          "df[df.isna().any(axis=1)]"))

    if value and cat:
        top = df.groupby(cat)[value].sum().sort_values(ascending=False).head(8)
        cases.append(case(f"{top.index[0]} leads in {value}", top.reset_index(),
                          f"df.groupby('{cat}')['{value}'].sum().sort_values(ascending=False)",
                          top.index, top.values))

    if value and date:
        d = pd.to_datetime(df[date], errors="coerce")
        monthly = df.groupby(d.dt.to_period("M"))[value].sum()
        drops = monthly.diff()
        if len(drops) > 1 and drops.min() < 0:
            worst = drops.idxmin()
            cases.append(case(f"Biggest {value} drop was in {worst}",
                              df[d.dt.to_period("M") == worst],
                              f"df.groupby(pd.to_datetime(df['{date}']).dt.to_period('M'))['{value}'].sum().diff()",
                              monthly.index, monthly.values, "scatter"))

    if value:
        q1, q3 = df[value].quantile([0.25, 0.75])
        limit = q3 + 1.5 * (q3 - q1)
        odd = df[df[value] > limit]
        if len(odd):
            cases.append(case(f"{len(odd)} unusually high {value} value(s)", odd,
                              f"df[df['{value}'] > {limit:.2f}]"))
    return cases
