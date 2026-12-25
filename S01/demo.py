"""One-step Ollama agent. Only the registered local checker may execute."""
import json
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen

import yaml

root = Path(__file__).resolve().parents[1]
skill = root / ".agents/skills/xray-preflight"
_, front, body = (skill / "SKILL.md").read_text(encoding="utf8").split("---", 2)
meta = yaml.safe_load(front)
if meta["name"] != skill.name:
    raise ValueError("Skill name must match directory")
audit = dict(pretrained=False, patient_overlap=2, num_outputs=14)
task = "Can this training run proceed? Check for patient leakage."
choices = {meta["name"]: meta["description"], "no_match": "No applicable skill"}
payload = dict(model="qwen3:4b", think=False, stream=False,
               options=dict(temperature=0, seed=42),
               prompt="Select one skill or no_match. Match the task to the description. Use no_match only for unrelated tasks. Return JSON with key skill.\n"
                      + json.dumps(choices) + "\n" + task + "\n" + json.dumps(audit),
               format={"type":"object", "properties":{"skill":{"type":"string","enum":list(choices)}}, "required":["skill"]})
req = Request("http://127.0.0.1:11434/api/generate", json.dumps(payload).encode(),
              {"Content-Type":"application/json"})
with urlopen(req, timeout=180) as response:
    answer = json.load(response)
selected = json.loads(answer["response"])["skill"]
print("S01   |   XRayAI local agent   |   Ollama", answer["model"])
print("Run:", answer["created_at"])
print("\nTask:", task)
print("Audit:", json.dumps(audit))
print("\nChoices:", ", ".join(choices))
print("Model selected:", selected)
if selected != skill.name:
    raise SystemExit("No skill executed")
script = skill / "scripts/check.py"
if script.relative_to(root).as_posix() not in body:
    raise ValueError("Missing checker instruction")
print("Loaded:", (skill / "SKILL.md").relative_to(root).as_posix())
print("Calling:", script.relative_to(root).as_posix())
result = subprocess.run([sys.executable, str(script)], input=json.dumps(audit),
                        capture_output=True, text=True, check=True)
print("\nResult:", result.stdout.strip())
if json.loads(result.stdout) != {"decision":"BLOCK","issues":["SPLIT"]}:
    raise ValueError("Unexpected decision")
print("PASS   |   Expected BLOCK / SPLIT   |   No training launched")
