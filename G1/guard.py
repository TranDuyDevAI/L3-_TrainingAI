"""XRayAI preflight. No network, GPU commands or write tools."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "G1" / "pe18"))
from xray_templates import render as render_xml
import json
from xml.etree import ElementTree as ET
from jsonschema import Draft202012Validator

SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object", "additionalProperties": False,
    "required": ["decision", "issues"],
    "properties": {
        "decision": {"enum": ["READY", "BLOCK"]},
        "issues": {"type": "array", "uniqueItems": True, "maxItems": 3,
                   "items": {"enum": ["INIT", "SPLIT", "HEAD"]}}
    },
    "if": {"properties": {"decision": {"const": "READY"}}},
    "then": {"properties": {"issues": {"maxItems": 0}}},
    "else": {"properties": {"issues": {"minItems": 1}}}
}
Draft202012Validator.check_schema(SCHEMA)
validator = Draft202012Validator(SCHEMA)
checks = (("pretrained", False, "INIT"), ("patient_overlap", 0, "SPLIT"),
          ("num_outputs", 14, "HEAD"))


def policy(audit):
    if type(audit) is not dict:
        raise ValueError("audit object required")
    issues = [issue for field, expected, issue in checks
              if type(audit.get(field)) is not type(expected) or audit[field] != expected]
    return {"decision": "BLOCK" if issues else "READY", "issues": issues}


def render(audit, document, question):
    return render_xml("preflight", "1.0.0", audit=json.dumps(audit, sort_keys=True),
                      document=document, question=question)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def checked(raw, audit):
    if type(raw) is not str or len(raw.encode()) > 1024:
        raise ValueError("invalid size or type")
    try:
        result = json.loads(raw, object_pairs_hook=unique_object)
    except RecursionError as exc:
        raise ValueError("too deep") from exc
    validator.validate(result)
    if result != policy(audit):
        raise ValueError("audit mismatch")
    return result


def publish(raw, audit, dashboard):
    # Only validated data reaches the display. READY is never job authorization.
    dashboard.append(checked(raw, audit))
