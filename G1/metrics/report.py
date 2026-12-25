"""Read-only validation metric assistant. Python 3.12 + jsonschema."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "G1" / "pe18"))
from xray_templates import render as render_xml
import json
import re
from decimal import Decimal, InvalidOperation
from xml.etree import ElementTree as ET
from jsonschema import Draft202012Validator

SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["status", "evidence", "value"],
    "properties": {
        "status": {"enum": ["ok", "cannot_extract"]},
        "evidence": {"type": "array", "maxItems": 2, "uniqueItems": True,
                     "items": {"type": "string", "maxLength": 64}},
        "value": {"anyOf": [{"type": "number", "minimum": -1, "maximum": 1},
                            {"const": "unknown"}]}
    }
}
Draft202012Validator.check_schema(SCHEMA)
validator = Draft202012Validator(SCHEMA)
EMPTY = {"status": "cannot_extract", "evidence": [], "value": "unknown"}
ROUTES = {"lookup": "a", "compare": "ab"}


def render(route, lines):
    return render_xml("metrics", "1.0.0", route=route,
                      lines=json.dumps(lines, ensure_ascii=False))


def derive(route, lines, budget):
    required = ROUTES[route]
    quotes, scores = [], []
    for run in required:
        if len(quotes) >= budget:
            return EMPTY.copy()
        rows = [line for line in lines if line.startswith(run+" val_auc=")]
        if len(rows) != 1 or not re.fullmatch(r"[ab] val_auc=(?:0(?:\.[0-9]{1,6})?|1(?:\.0{1,6})?)", rows[0]):
            return EMPTY.copy()
        quotes.append(rows[0])
        scores.append(Decimal(rows[0].split("=")[1]))
    value = scores[0] if route == "lookup" else scores[1]-scores[0]
    return dict(status="ok", evidence=quotes, value=float(value))


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate key")
    return dict(pairs)


def check(raw, route, lines):
    if len(raw.encode()) > 1024:
        raise ValueError("oversize")
    try:
        data = json.loads(raw, object_pairs_hook=unique, parse_float=Decimal)
    except InvalidOperation as exc:
        raise ValueError("invalid decimal") from exc
    validator.validate(data)
    if data["status"] == "cannot_extract":
        if data != EMPTY:
            raise ValueError("invalid abstention")
    else:
        v = data["value"]
        if type(v) not in (int, Decimal) or not (-1 <= v <= 1) or (route == "lookup" and v < 0):
            raise ValueError("range")
        expected = derive(route, lines, 2)
        if (expected["status"] != "ok" or data["evidence"] != expected["evidence"]
                or v != Decimal(str(expected["value"]))):
            raise ValueError("source or calculation mismatch")
        data["value"] = expected["value"]
    return data


def respond(route, lines, budget):
    result = check(json.dumps(derive(route, lines, budget)), route, lines)
    if route == "lookup":
        return result, None
    audit = ET.Element("audit")
    ET.SubElement(audit, "checks", rule="b-minus-a", budget=str(budget)).text = json.dumps(result["evidence"])
    ET.SubElement(audit, "answer").text = json.dumps(result)
    return result, ET.tostring(audit, encoding="unicode")
