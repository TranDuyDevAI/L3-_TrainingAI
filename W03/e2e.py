"""Real HTTP+SQLite+subprocess end-to-end smoke; reference backend, no neural inference."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import queue
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, build_opener, ProxyHandler

ROOT=Path(__file__).resolve().parents[1]


@contextmanager
def launch(home,backend="reference",ollama_base=None,token=None):
    token=token or secrets.token_urlsafe(32)
    cmd=[sys.executable,"-B","-m","W03.service","--port","0","--home",str(home),"--backend",backend]
    if ollama_base: cmd+=["--ollama-base",ollama_base]
    proc=subprocess.Popen(cmd,cwd=ROOT,env=dict(os.environ,XRAY_WORKFLOW_TOKEN=token),
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding="utf8")
    q=queue.Queue()
    Thread(target=lambda:q.put(proc.stdout.readline()),daemon=True).start()
    try:
        info=json.loads(q.get(timeout=10))
        base=f"http://127.0.0.1:{info['port']}"
        opener=build_opener(ProxyHandler({}))
        def call(path,payload=None,auth=True):
            headers={"Content-Type":"application/json"}
            if auth: headers["Authorization"]="Bearer "+(auth if isinstance(auth,str) else token)
            req=Request(base+path,None if payload is None else json.dumps(payload).encode(),headers)
            try:
                with opener.open(req,timeout=65) as r:
                    return r.status,json.load(r)
            except HTTPError as e:
                return e.code,json.load(e)
        yield call
    finally:
        proc.terminate()
        try: proc.wait(timeout=5)
        except subprocess.TimeoutExpired: proc.kill();proc.wait()
        proc.stdout.close();proc.stderr.close()


def exercise():
    with TemporaryDirectory() as tmp:
        home=Path(tmp)
        with launch(home) as api:
            rows={}
            rows["unauthorized"]=api("/health",auth=False)
            assert rows["unauthorized"][0]==401
            rows["health"]=api("/health")
            assert rows["health"][1]["accepting"]
            audit={"pretrained":False,"patient_overlap":0,"num_outputs":14}
            rows["ready"]=api("/assist",{"task":"preflight","audit":audit})
            assert rows["ready"][1]["result"]["result"]["decision"]=="READY"
            rows["block"]=api("/assist",{"task":"preflight","audit":dict(audit,patient_overlap=2)})
            assert rows["block"][1]["result"]["result"]=={"decision":"BLOCK","issues":["SPLIT"]}
            rows["rag"]=api("/assist",{"task":"knowledge","question":"AUTO_320 plateau dừng sau bao nhiêu vòng?"})
            assert rows["rag"][1]["result"]["claims"] and "3 vòng" in rows["rag"][1]["result"]["answer"]
            rows["abstain"]=api("/assist",{"task":"knowledge","question":"What is final test AUROC score?"})
            assert rows["abstain"][1]["result"]["abstained"]
            rows["triage"]=api("/assist",{"task":"triage","log":"CUDA out of memory"})
            assert rows["triage"][1]["result"]["route"]=="MEMORY"
            rows["escalate"]=api("/assist",{"task":"triage","log":"CUDA patient overlap"})
            assert rows["escalate"][1]["result"]["route"]=="ESCALATE"
            rows["invalid"]=api("/assist",{"task":"start_training"})
            assert rows["invalid"][1]["status"]=="blocked"
            rows["feedback"]=api("/feedback",{"trace":rows["rag"][1]["trace"],"rating":"correct"})
            assert rows["feedback"]==(200,{"saved":True})
            rows["feedback_bad"]=api("/feedback",{"trace":"0"*32,"rating":"correct"})
            assert rows["feedback_bad"][0]==400
            (home/"STOP").touch()
            rows["stop"]=api("/assist",{"task":"knowledge","question":"AUTO_320 plateau"})
            assert rows["stop"][1]["status"]=="disabled"
            rows["metrics"]=api("/metrics")
            assert rows["metrics"][1]["feedback"]["correct"]==1
            assert rows["metrics"][1]["runs"]==8
        with launch(home) as api:
            rows["after_restart"]=api("/metrics")
            assert rows["after_restart"][1]["runs"]==8
            assert api("/health")[1]["accepting"] is False
            (home/"STOP").rename(home/"STOP.off")
            assert api("/health")[1]["accepting"] is True
        # Input log/question are absent from persistent report except quoted approved source.
        with __import__("sqlite3").connect(home/"service.sqlite") as conn:
            reports="\n".join(x[0] for x in conn.execute("SELECT report FROM runs"))
        assert "CUDA out of memory" not in reports and "What is final test AUROC score?" not in reports
        return {"scope":"actual loopback HTTP, SQLite, existing validator and BM25/extractive pipeline; reference backend",
                "result":"passed","checks":rows,"restart_persistence":True,"raw_input_absent":True}


if __name__=="__main__":
    result=exercise()
    out=Path(__file__).with_name("e2e.json")
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(result["result"], result["checks"]["metrics"][1])
