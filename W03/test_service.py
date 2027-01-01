import json
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from tempfile import TemporaryDirectory
from threading import Thread
from unittest import TestCase
from W03.e2e import launch,exercise
from H01.model import MODEL
from W01.router import PINS
from R01.pipeline import extractive,Chunk
from R01.ollama_embed import OllamaEmbed


@contextmanager
def simulated_ollama(wrong_pin=False):
    """Protocol fixture, not real neural inference. Actual HTTP path + subprocess."""
    calls=[]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a): pass
        def output(self,obj):
            raw=json.dumps(obj).encode()
            self.send_response(200); self.send_header("Content-Length",str(len(raw))); self.end_headers()
            self.wfile.write(raw)
        def do_GET(self):
            self.output({"models":[{"name":MODEL,"digest":"0"*64 if wrong_pin else PINS[MODEL]}]})
        def do_POST(self):
            req=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            calls.append(req)
            if self.path=="/api/embed":
                return self.output({"embeddings":[[float(len(t)),1.0] for t in req["input"]]})
            if "evidence" in req["format"].get("required",[]):
                data={"label":"MEMORY","evidence":"CUDA out of memory"}
                return self.output({"done_reason":"stop","message":{"content":json.dumps(data)},
                                    "prompt_eval_count":100,"eval_count":20})
            c=json.loads(req["messages"][1]["content"])
            if "catalog" in c:
                if not c["active"]: data=dict(action="select_skill",name="xray-preflight",decision="pending")
                elif not c["observation"]: data=dict(action="call_tool",name="preflight_check",decision="pending")
                else: data=dict(action="finish",name="none",decision=c["observation"]["decision"])
            else: data=extractive(c["question"],[Chunk(**v) for v in c["chunks"]])
            self.output({"done_reason":"stop","message":{"content":json.dumps(data)},
                         "prompt_eval_count":100,"eval_count":20})
    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try: yield f"http://127.0.0.1:{server.server_port}",calls
        finally: server.shutdown();thread.join()


class E2ETests(TestCase):
    def test_real_http_reference(self):
        self.assertEqual(exercise()["result"],"passed")

    def test_ollama_wire_contract(self):
        with TemporaryDirectory() as tmp,simulated_ollama() as (base,calls),launch(tmp,"ollama",base) as api:
            _,r=api("/assist",{"task":"preflight","audit":{"pretrained":False,"patient_overlap":2,"num_outputs":14}})
            self.assertEqual(r["result"]["result"],{"decision":"BLOCK","issues":["SPLIT"]})
            self.assertEqual(r["tokens"],360)
            _,r=api("/assist",{"task":"knowledge","question":"AUTO_320 plateau dừng sau bao nhiêu vòng?"})
            self.assertEqual(r["status"],"done")
            self.assertEqual(r["provider"]["digest"],PINS[MODEL])
            self.assertEqual(len(calls),4)
            self.assertTrue(all(c["model"]==MODEL and c["stream"] is False for c in calls))
            self.assertIn("chunks",json.loads(calls[-1]["messages"][1]["content"]))
            _,r=api("/assist",{"task":"triage","log":"CUDA out of memory"})
            self.assertEqual(r["result"]["route"],"MEMORY")
            self.assertEqual(api("/metrics")[1]["measured_tokens"],600)
            self.assertEqual(OllamaEmbed(MODEL,PINS[MODEL],base)(["test"]),[[4.0,1.0]])

    def test_pin_mismatch(self):
        with TemporaryDirectory() as tmp,simulated_ollama(True) as (base,calls),launch(tmp,"ollama",base) as api:
            _,r=api("/assist",{"task":"knowledge","question":"AUTO_320 plateau dừng sau bao nhiêu vòng?"})
            self.assertEqual(r["status"],"failed")
            self.assertFalse(r["usage_complete"])
            self.assertEqual(calls,[])
