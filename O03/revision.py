"""Compare a raw AP prompt to the normal A07 integer representation on revision."""
import json
from pathlib import Path

from O01.controller import run
from O02.budget import Budget, MODEL, local
from O03.grader import MAX_ROUNDS, THRESHOLD


def demo():
    source = "A01/snapshot.json"
    data = json.loads((Path(__file__).resolve().parents[1] / source).read_bytes())
    requests = []

    def backend(body, timeout):
        rank = "trial" in body["format"]["properties"]
        requests.append(dict(worker="trial_ranker" if rank else "stop_reader",
                             prompt=body["prompt"]))
        return local(body, timeout)

    result = run(data, budget=Budget(backend), raw_first_rank=True)
    return dict(source=source, model=MODEL, threshold=THRESHOLD, max_rounds=MAX_ROUNDS,
                requests=requests, result=result)


if __name__ == "__main__":
    record = demo()
    print(record["result"]["rounds"])
    Path(__file__).with_name("revision.json").write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf8")
