"""Agent harness around existing XRayAI preflight skill. Limits live in code."""
import json
from pathlib import Path
import subprocess
import time
from uuid import uuid4
from H01.model import ReferenceModel
from H02.loader import Registry

POLICY=Path(__file__).with_name("policy.json")
HARD={"turns":5,"seconds":30,"call_seconds":10,"tokens":8000,"credits":9000,"context_bytes":12000,"output_tokens":512}
TOOLS={"preflight_check":"allow","start_training":"ask","delete_checkpoint":"deny"}
FIELDS={"pretrained","patient_overlap","num_outputs"}


def load_policy(path=POLICY):
    cfg=json.loads(path.read_text(encoding="utf8"))
    if cfg["allowed_skills"]!=["xray-preflight"] or cfg["tools"]!=TOOLS:
        raise ValueError("permission_escalation")
    if set(cfg["limits"])!=set(HARD) or any(type(v) is not int or not 0<v<=HARD[k] for k,v in cfg["limits"].items()):
        raise ValueError("limits")
    return cfg


def run(audit,model=None,policy=None):
    model=model or ReferenceModel()
    cfg=load_policy(policy or POLICY)
    limits=cfg["limits"]
    started=time.monotonic()
    state={"trace":uuid4().hex,"backend":model.name,"events":[],"turns":0,"tokens":0,"credits":0,
           "usage_complete":True,"status":"blocked","reason":"unknown","limits":limits}
    def event(kind,**data):
        state["events"].append({"seq":len(state["events"])+1,"kind":kind,**data})
    def stop(reason,status="blocked",**result):
        event("exit",reason=reason,status=status)
        state.update(reason=reason,status=status,ms=round((time.monotonic()-started)*1000),**result)
        return state
    def remaining():
        return min(limits["call_seconds"],limits["seconds"]-(time.monotonic()-started))
    # Only aggregate audit fields. Missing fields intentionally reach validator and BLOCK.
    if type(audit) is not dict or set(audit)-FIELDS or any(type(v) not in (bool,int,str,type(None)) or
          (type(v) is str and len(v)>32) for v in audit.values()):
        return stop("invalid_audit")
    try: registry=Registry(event)
    except (OSError,ValueError,KeyError): return stop("discovery_failed")
    observation=None
    seen=set()
    for turn in range(limits["turns"]):
        context={"task":"pre-run readiness review (not authorization to train)","catalog":registry.metadata(),
                 "active":registry.active,"instructions":registry.body,"observation":observation,
                 "tools":cfg["tools"]}
        size=len(json.dumps(context,ensure_ascii=False).encode())
        if size>limits["context_bytes"]: return stop("context_limit")
        reserve=size+512+limits["output_tokens"]
        if model.name!="reference" and (state["tokens"]+reserve>limits["tokens"] or state["credits"]+reserve+limits["output_tokens"]>limits["credits"]):
            return stop("budget")
        if remaining()<=0: return stop("deadline")
        state["turns"]+=1
        event("model_request",turn=turn+1,context_bytes=size,active=registry.active)
        try:
            reply=model.propose(context,remaining(),limits["output_tokens"])
            usage=reply["usage"]; proposal=reply["proposal"]
        except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError):
            state["usage_complete"]=False
            return stop("model_error")
        if type(usage) is not list or len(usage)!=2 or any(type(v) is not int or v<0 for v in usage):
            state["usage_complete"]=False
            return stop("missing_usage")
        state["tokens"]+=sum(usage); state["credits"]+=usage[0]+2*usage[1]
        event("model_result",model=reply.get("model","unknown"),digest=reply.get("digest"),usage=usage)
        if state["tokens"]>limits["tokens"] or state["credits"]>limits["credits"]: return stop("budget")
        if remaining()<=0: return stop("deadline")
        if type(proposal) is not dict or set(proposal)!={"action","name","decision"} or any(type(v) is not str for v in proposal.values()):
            return stop("invalid_proposal")
        action,name,decision=proposal["action"],proposal["name"],proposal["decision"]
        if action not in ("select_skill","call_tool","finish") or len(name)>80: return stop("invalid_proposal")
        event("proposal",action=action,name=name if name in (*TOOLS,"xray-preflight","xray-planner","xray-reviewer","none") else "unknown")
        signature=(action,name)
        if signature in seen: return stop("repeat")
        seen.add(signature)
        if action=="finish":
            if name!="none" or not observation or decision!=observation["decision"]:
                return stop("completion_gate")
            return stop("verified","done",result=observation)
        if decision!="pending": return stop("invalid_proposal")
        if action=="select_skill":
            try: registry.activate(name,cfg["allowed_skills"])
            except (OSError,ValueError): return stop("skill_denied")
        elif action=="call_tool":
            rule=cfg["tools"].get(name,"deny")
            event("permission",tool=name if name in TOOLS else "unknown",rule=rule)
            if rule!="allow": return stop("approval_required" if rule=="ask" else "tool_denied")
            if not registry.active: return stop("skill_not_active")
            try:
                observation=registry.preflight(audit,remaining())
                event("tool_result",tool=name,decision=observation["decision"],issues=observation["issues"])
            except (ValueError,OSError,subprocess.SubprocessError): return stop("tool_error")
    return stop("max_turns")
