"""Progressive discovery, activation and a fixed resource tool for XRayAI."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from S02.loader import discover, instructions

ROOT=Path(__file__).resolve().parents[1]
SKILLS=ROOT/".agents/skills"
ALLOWED=frozenset({"xray-preflight","xray-planner","xray-reviewer"})
CHECK=SKILLS/"xray-preflight/scripts/check.py"


class Registry:
    def __init__(self, emit):
        self.emit=emit
        self.catalog={}
        self.active=None
        self.body=None
        for name in sorted(ALLOWED):
            path=SKILLS/name/"SKILL.md"
            if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(SKILLS.resolve()):
                emit("skill_missing",skill=name)
                continue
            meta,offset=discover(path)
            self.catalog[name]=(meta,offset,path)
            emit("skill_discovered",skill=name,level=1,description=meta["description"])

    def metadata(self):
        return [dict(name=m["name"],description=m["description"]) for m,_,_ in self.catalog.values()]

    def activate(self,name,allowed):
        self.emit("skill_selected",skill=name)
        if name not in allowed or name not in self.catalog:
            self.emit("skill_denied",skill=name,reason="not_in_scope_or_missing")
            raise ValueError("skill_not_allowed")
        _,offset,path=self.catalog[name]
        body=instructions(offset,path)
        if len(body.encode())>6000:
            raise ValueError("skill_body_limit")
        self.active=name; self.body=body
        self.emit("skill_loaded",skill=name,level=2,sha256=hashlib.sha256(body.encode()).hexdigest())
        return body

    def preflight(self,audit,timeout):
        if self.active!="xray-preflight": raise ValueError("skill_not_active")
        # Tool registry binds one path; no model-provided command, args or file path.
        if CHECK.is_symlink() or not CHECK.is_file() or not CHECK.resolve().is_relative_to(SKILLS.resolve()):
            raise ValueError("resource_invalid")
        raw=json.dumps(audit,ensure_ascii=False,allow_nan=False)
        if len(raw.encode())>4096: raise ValueError("audit_limit")
        self.emit("resource_loaded",skill=self.active,level=3,resource="scripts/check.py",
                  sha256=hashlib.sha256(CHECK.read_bytes()).hexdigest())
        proc=subprocess.run([sys.executable,"-B",str(CHECK)],input=raw,text=True,
                            encoding="utf8",capture_output=True,cwd=ROOT,check=True,timeout=timeout)
        result=json.loads(proc.stdout)
        if (type(result) is not dict or set(result)!={"decision","issues"}
            or result["decision"] not in ("READY","BLOCK") or not isinstance(result["issues"],list)
            or any(x not in ("INIT","SPLIT","HEAD") for x in result["issues"])):
            raise ValueError("validator_output")
        return result
