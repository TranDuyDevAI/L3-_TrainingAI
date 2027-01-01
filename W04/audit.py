"""Read-only operational audit for XRayAI local-v2. No raw inputs or credentials."""
import argparse
import json
import math
from pathlib import Path
import sqlite3

ROOT=Path(__file__).resolve().parents[1]
DEFAULT_DB=ROOT/"data/workflow_v2/service.sqlite"

def load_rows(path):
    path=Path(path).resolve()
    if not path.is_file():
        raise FileNotFoundError("Run W03.service first; no trace database")
    with sqlite3.connect(path.as_uri()+"?mode=ro",uri=True) as c:
        return [json.loads(row[0]) for row in c.execute("SELECT report FROM runs ORDER BY created")]

def audit(rows, power_watts=None, rate_per_kwh=None, currency="VND"):
    """Never infer electricity consumption from tokens. Per-request wall-time estimate optional."""
    if (power_watts is None)!=(rate_per_kwh is None):
        raise ValueError("Both measured/assumed average power and tariff required")
    if power_watts is not None and (not math.isfinite(power_watts) or not math.isfinite(rate_per_kwh)
            or power_watts<=0 or rate_per_kwh<0):
        raise ValueError("Invalid power or tariff")
    admitted=[r for r in rows if r.get("status") not in ("blocked","disabled")]
    live=[r for r in admitted if r.get("backend")=="ollama"]
    measured=[r for r in live if r.get("usage_complete") is True and r.get("tokens",0)>0]
    unknown=[r for r in rows if r.get("backend")=="ollama" and r.get("usage_complete") is not True]
    skipped=[r for r in rows if r.get("backend")=="ollama" and r.get("usage_complete") is True and r.get("tokens",0)==0]
    reference=[r for r in rows if r.get("backend")=="reference"]
    times=sorted(r["ms"] for r in admitted if type(r.get("ms")) in (int,float) and r["ms"]>=0)
    total=sum(r["tokens"] for r in measured)
    cost=None
    if power_watts is not None:
        live_ms=sum(r["ms"] for r in live if type(r.get("ms")) in (int,float) and r["ms"]>=0)
        kwh=power_watts*live_ms/3_600_000_000
        cost={"status":"estimate_not_metered","currency":currency,"amount":round(kwh*rate_per_kwh,6),
              "kwh":round(kwh,9),"power_watts":power_watts,"rate_per_kwh":rate_per_kwh,
              "scope":"admitted Ollama request wall time only; excludes idle/background energy"}
    p95=times[math.ceil(.95*len(times))-1] if times else None
    valid=sum(r.get("status") in ("done","review") for r in admitted)/len(admitted) if admitted else None
    avg=total/len(measured) if measured else None
    alerts=[]
    if p95 is not None and p95>10000: alerts.append("latency_slo")
    if avg is not None and avg>600: alerts.append("token_budget")
    if valid is not None and valid<.99: alerts.append("valid_response_slo")
    if unknown: alerts.append("unknown_usage")
    return {"runs":len(rows),"admitted":len(admitted),"rejected_or_disabled":len(rows)-len(admitted),
            "reference_runs":len(reference),"ollama_measured_runs":len(measured),
            "ollama_unknown_usage_runs":len(unknown),"ollama_zero_model_tokens":len(skipped),
            "measured_tokens":total,"avg_measured_tokens":avg,"p95_admitted_ms":p95,
            "valid_admitted_rate":valid,"cost":cost,
            "cost_note":"No per-token provider bill for local Ollama; electricity unknown unless operator supplies wattage and tariff; fixture not real usage.",
            "alerts":alerts,"trace_ids":[r["trace"] for r in rows if "trace" in r]}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--db",type=Path,default=DEFAULT_DB)
    p.add_argument("--power-watts",type=float)
    p.add_argument("--rate-per-kwh",type=float)
    p.add_argument("--currency",default="VND")
    args=p.parse_args()
    print(json.dumps(audit(load_rows(args.db),args.power_watts,args.rate_per_kwh,args.currency),indent=2))
