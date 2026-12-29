"""Read the YAML header without prefetching the body."""
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".agents/skills/xray-preflight"
DOC = SKILL / "SKILL.md"


def discover(path=DOC):
    with path.open("rb", buffering=0) as stream:
        if stream.readline().rstrip(b"\r\n") != b"---":
            raise ValueError("Missing header")
        header = []
        for line in stream:
            if line.rstrip(b"\r\n") == b"---":
                break
            header.append(line)
        else:
            raise ValueError("Unclosed header")
        offset = stream.tell()
    meta = yaml.safe_load(b"".join(header))
    if meta["name"] != path.parent.name or not 0 < len(meta["description"]) <= 1024:
        raise ValueError("Invalid metadata")
    return meta, offset


def instructions(offset, path=DOC):
    with path.open("rb") as stream:
        stream.seek(offset)
        return stream.read().decode("utf8")
