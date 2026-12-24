"""The LLM only picks a query plan. We never run code it writes."""
import json, os
import pandas as pd
from openai import OpenAI

AGGS = {"sum", "mean", "count", "min", "max"}

def ask_json(system, user):
    res = OpenAI().chat.completions.create(
        model=os.environ["OPENAI_MODEL"],
        response_format={"type": "json_object"},
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
    )
    return json.loads(res.choices[0].message.content)

def run_plan(df, p):
    out = df
    for f in p.get("filters") or []:
        col, val = out[f["column"]], f["value"]
        if f["op"] == "==":
            mask = col.astype(str) == str(val)
        elif f["op"] == "contains":
            mask = col.astype(str).str.contains(str(val), case=False, regex=False)
        elif f["op"] == ">":
            mask = col > float(val)
        else:
            mask = col < float(val)
        out = out[mask]
    agg, value, group = p.get("agg"), p.get("value"), p.get("group_by")
    if group == "month" and "month" not in out.columns:
        date = next(c for c in out.columns if "date" in c.lower())
        out = out.assign(month=pd.to_datetime(out[date], errors="coerce").dt.strftime("%Y-%m"))
    if agg in AGGS and value:
        if group:
            out = out.groupby(group)[value].agg(agg).reset_index()
            if p.get("change") and group == "month":
                # difference from the previous month, biggest fall first
                out["change"] = out[value].diff()
                out = out.sort_values("change")
            elif group == "month":
                out = out.sort_values("month")
            else:
                out = out.sort_values(value, ascending=bool(p.get("ascending")))
        else:
            out = out[[value]].agg(agg).to_frame().T
    return out.head(int(p.get("limit") or 20))

def answer(df, question):
    plan = ask_json(
        "Turn the question into JSON with keys: filters (list of {column, op, value}; op is ==, contains, > or <), "
        "group_by, value, agg (sum|mean|count|min|max or null), ascending, limit, change (true only for questions about rises or drops between months). "
        "Use only the given column names, except group_by may be \"month\" for monthly questions.",
        f"Columns: {dict(df.dtypes.astype(str))}\nSample: {df.head(3).to_dict('records')}\nQuestion: {question}",
    )
    result = run_plan(df, plan)
    reply = ask_json(
        'Answer in one friendly, complete sentence using ONLY this result. Do not paste the table. Use commas in big numbers. Reply as JSON: {"text": "..."}',
        f"Question: {question}\nResult: {result.to_csv(index=False)}",
    )
    chart = None
    group, value = plan.get("group_by"), plan.get("value")
    if group in result and value in result and len(result) > 1:
        ordered = result.sort_values(group) if group == "month" else result
        chart = {"type": "scatter" if group == "month" else "bar",
                 "x": ordered[group].astype(str).tolist(), "y": ordered[value].tolist()}
    return {"text": reply["text"], "chart": chart, "plan": plan, "rows": json.loads(result.to_json(orient="records"))}
