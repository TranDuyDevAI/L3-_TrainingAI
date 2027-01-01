"""Operational drill: actual HTTP/SQLite, temporary homes, no access to actual training data."""
import json
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
from W03.e2e import launch
from W04.audit import audit,load_rows
from W04.operations import summarize

ROOT=Path(__file__).resolve().parents[1]
def require(value, description):
    if not value: raise RuntimeError(description)
    return True

def drill():
    checks={}
    with TemporaryDirectory() as tmp:
        home=Path(tmp)
        old=secrets.token_urlsafe(32)
        new=secrets.token_urlsafe(32)
        with launch(home,token=old) as call:
            checks["health"]=require(call("/health")[0]==200,"health")
            checks["wrong_token_denied"]=require(call("/health",auth=False)[0]==401,"unauthorized")
            _,row=call("/assist",{"task":"triage","log":"CUDA out of memory"})
            checks["triage"]=require(row["result"]["route"]=="MEMORY","routing")
            first=row["trace"]
            (home/"STOP").touch()
            checks["kill_switch"]=require(call("/assist",{"task":"triage","log":"CUDA out of memory"})[1]["status"]=="disabled","STOP")
        with launch(home,token=new) as call:
            checks["old_secret_revoked"]=require(call("/health",auth=old)[0]==401,"old token")
            checks["new_secret_works"]=require(call("/health")[0]==200,"new token")
            checks["stop_persisted"]=require(not call("/health")[1]["accepting"],"persistent STOP")
            checks["trace_persisted"]=require(first in audit(load_rows(home/"service.sqlite"))["trace_ids"],"trace")
            # Manual fallback rehearsal: reference service operates on approved docs
            # with GenAI offline; no inference or access to training files.
            (home/"STOP").rename(home/"STOP.off")
            checks["reopened_after_operator"]=require(call("/health")[1]["accepting"],"restart")
            _,row=call("/assist",{"task":"knowledge","question":"AUTO_320 plateau dừng sau bao nhiêu vòng?"})
            checks["fallback_reference_citations"]=require(bool(row["result"]["claims"]),"reference query")
        rows=load_rows(home/"service.sqlite")
        checks["secrets_not_stored"]=require(old not in json.dumps(rows) and new not in json.dumps(rows),"secret leaked")
        stats=audit(rows)
        checks["reference_not_billed"]=require(stats["measured_tokens"]==0 and stats["cost"] is None,"reference billing")
    historical=json.loads((ROOT/"W03/demo.json").read_text(encoding="utf8"))
    return {"scope":"actual HTTP, SQLite, secret rotation, kill switch and reference fallback; no live Ollama or production deployment",
            "checks":checks,"operational_report":stats,"historical_ollama_report":summarize([historical]),
            "historical_source":"W03/demo.json; historical actual Ollama, not the new rehearsal"}
if __name__=="__main__":
    result=drill()
    (Path(__file__).with_name("rehearsal.json")).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(result,ensure_ascii=False,indent=2))
