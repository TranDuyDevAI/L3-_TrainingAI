"""Audit NIH metadata and official lists without loading images."""
import csv
import json
import random
from pathlib import Path
from zipfile import ZipFile, is_zipfile


def lines(name):
    path = Path("data") / name
    if not path.exists():
        path = path.with_name("nih_" + name)
    if is_zipfile(path):
        with ZipFile(path) as archive:
            return archive.read(name).decode("utf-8-sig").splitlines()
    return path.read_text(encoding="utf-8-sig").splitlines()


def audit():
    ids = {}
    labels = set()
    for row in csv.DictReader(lines("Data_Entry_2017.csv")):
        key = row["Image Index"]
        if not key or key in ids or not row["Finding Labels"]:
            raise ValueError("Invalid metadata or duplicate image")
        ids[key] = int(row["Patient ID"])
        labels.update(row["Finding Labels"].split("|"))
    labels.remove("No Finding")
    pool, test = lines("train_val_list.txt"), lines("test_list.txt")
    if len(pool) + len(test) != len(ids) or set(pool + test) != ids.keys():
        raise ValueError("Split lists must cover every image exactly once")
    patients = sorted({ids[k] for k in pool})
    val = set(random.Random(42).sample(patients, round(len(patients) * .1)))
    train = set(patients) - val
    held = {ids[k] for k in test}
    nval = sum(ids[k] in val for k in pool)
    return dict(images=len(ids), patients=len(set(ids.values())), labels=sorted(labels),
                train=len(pool)-nval, validation=nval, test=len(test),
                patient_overlap=len((train & val) | (train & held) | (val & held)))


if __name__ == "__main__":
    result = audit()
    print(json.dumps(result, indent=2))
    if result["patient_overlap"] or len(result["labels"]) != 14:
        raise SystemExit("BLOCK: check splits or labels")
