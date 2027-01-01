"""Optional dense retrieval over local Ollama, explicit model/digest only."""
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
from H01.model import endpoint, strict_json

ROOT=Path(__file__).resolve().parents[1]


def vectors(base,model,digest,texts,timeout):
    base=endpoint(base)
    if not re.fullmatch(r"[0-9a-f]{64}",digest) or not model or len(model)>100:
        raise ValueError("embedding_pin")
    if not 1<=len(texts)<=64 or any(type(s) is not str or len(s)>1500 for s in texts):
        raise ValueError("embedding_input")
    opener=build_opener(ProxyHandler({}))
    def call(path,payload=None):
        req=Request(base+"/api/"+path,None if payload is None else json.dumps(payload).encode(),
                    {"Content-Type":"application/json"})
        with opener.open(req,timeout=timeout) as r:
            raw=r.read(4_000_001)
            if len(raw)>4_000_000: raise ValueError("response_limit")
            return strict_json(raw)
    if not any(m.get("name")==model and m.get("digest")==digest for m in call("tags")["models"]):
        raise ValueError("embedding_pin_mismatch")
    result=call("embed",{"model":model,"input":texts,"truncate":False})["embeddings"]
    if len(result)!=len(texts) or not result or not 1<=len(result[0])<=4096:
        raise ValueError("embedding_shape")
    if any(len(v)!=len(result[0]) or any(type(n) not in (float,int) or not math.isfinite(n) for n in v) for v in result):
        raise ValueError("invalid_embedding")
    return result


class OllamaEmbed:
    def __init__(self,model,digest,base="http://127.0.0.1:11434",timeout=30):
        self.model=model; self.digest=digest; self.base=endpoint(base); self.timeout=timeout
    def __call__(self,texts):
        p=subprocess.run([sys.executable,"-B","-m","R01.ollama_embed"],text=True,encoding="utf8",
            input=json.dumps([self.base,self.model,self.digest,texts,self.timeout]),capture_output=True,
            cwd=ROOT,timeout=self.timeout,check=True)
        return strict_json(p.stdout)


if __name__=="__main__":
    print(json.dumps(vectors(*json.load(sys.stdin))))
