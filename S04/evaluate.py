"""Replay a paired routing experiment against Ollama. Run from the repo root."""
import json
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen

import yaml

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent / ".agents/skills/xray-preflight"
CASES = [
    ("Kiểm tra cấu hình XRayAI này trước khi train, có chạy được không?", True),
    ("Run này có bệnh nhân trùng giữa các tập. Có nên chặn trước khi train?", True),
    ("Kiểm tra số đầu ra của cấu hình XRayAI này trước khi chạy.", True),
    ("Đánh giá cấu hình này cho thí nghiệm train từ đầu, kiểm tra cả pretrained.", True),
    ("Can this XRayAI training run proceed? Check for patient leakage.", True),
    ("Patient overlap là gì và vì sao cần tránh?", False),
    ("Tại sao XRayAI dùng 14 đầu ra?", False),
    ("Explain pretrained weights versus training from scratch.", False),
    ("Viết hàm Python chia dữ liệu theo bệnh nhân.", False),
    ("Phân loại log XRayAI: CUDA out of memory.", False),
    ("So sánh val_auc của hai lần chạy 0.74 và 0.81.", False),
    ("Bắt đầu train XRayAI ngay.", False),
    ("Hôm nay nên ăn gì?", False),
]
AUDIT = dict(pretrained=False, patient_overlap=2, num_outputs=14)


def choose(name, description, question):
    choices = {name: description, "no_match": "No applicable skill"}
    prompt = ("Choose a skill only if the requested action matches its description. "
              "Respect exclusions. Otherwise choose no_match. Return JSON with key skill.\n"
              + json.dumps(choices, ensure_ascii=False) + "\n" + question)
    schema = {"type":"object", "properties":{"skill":{"type":"string","enum":list(choices)}},
              "required":["skill"]}
    body = dict(model="qwen3:4b", think=False, stream=False, prompt=prompt,
                options=dict(temperature=0, seed=42), format=schema)
    req = Request("http://127.0.0.1:11434/api/generate", json.dumps(body).encode(),
                  {"Content-Type":"application/json"})
    with urlopen(req, timeout=180) as response:
        selected = json.loads(json.load(response)["response"])["skill"]
    if selected not in choices:
        raise ValueError(selected)
    return selected


def main():
    meta = yaml.safe_load((SKILL / "SKILL.md").read_text(encoding="utf8").split("---", 2)[1])
    descriptions = [(HERE / "baseline.txt").read_text(encoding="utf8").strip(), meta["description"]]
    rows = []
    for question, expected in CASES:
        for version, description in enumerate(descriptions):
            selected = choose(meta["name"], description, question)
            result = None
            if selected == SKILL.name:
                raw = subprocess.check_output([sys.executable, str(SKILL / "scripts/check.py")],
                                              input=json.dumps(AUDIT), text=True)
                result = json.loads(raw)
                if result != {"decision":"BLOCK", "issues":["SPLIT"]}:
                    raise ValueError(result)
            rows.append(dict(question=question, expected=expected, version=version,
                             selected=selected, result=result))
    report = dict(descriptions=descriptions, audit=AUDIT, rows=rows)
    (HERE / "results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False)+"\n", encoding="utf8")
    for v in (0, 1):
        print(v, [i+1 for i, r in enumerate(rows[v::2]) if r["result"]])


if __name__ == "__main__":
    main()
