"""Run real validator, permission paths and existing A01/A04 runtime offline."""
import json
from pathlib import Path
from H01.runtime import run
from H01.model import ReferenceModel


class Scripted:
    name="scripted_fixture"
    def __init__(self,proposal):
        self.p=proposal
    def propose(self,context,timeout,cap=64):
        return {"proposal":self.p,"usage":[0,0],"model":"scripted_fixture"}


def demo():
    valid={"pretrained":False,"patient_overlap":0,"num_outputs":14}
    overlap=dict(valid,patient_overlap=2)
    return {"source":"synthetic aggregate audit; real fixed validator; no Ollama inference",
            "ready":run(valid,ReferenceModel()),"block":run(overlap,ReferenceModel()),
            "ask":run(valid,Scripted({"action":"call_tool","name":"start_training","decision":"pending"})),
            "deny":run(valid,Scripted({"action":"call_tool","name":"delete_checkpoint","decision":"pending"})),
            "wrong_skill":run(valid,Scripted({"action":"select_skill","name":"xray-planner","decision":"pending"}))}


if __name__=="__main__":
    output=demo()
    Path(__file__).with_name("trace.json").write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print({k:(v["status"],v["reason"]) for k,v in output.items() if isinstance(v,dict)})
