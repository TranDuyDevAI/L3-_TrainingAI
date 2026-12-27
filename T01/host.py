"""Read-only host for a single local NIH metadata tool."""
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_nih import audit

NAME = "get_split_summary"
PARAMETERS = {
    "type": "object",
    "required": ["split"],
    "additionalProperties": False,
    "properties": {
        "split": {"type": "string", "enum": ["train", "validation", "test"],
                  "description": "Use validation for val or dev. Use test for the held-out split."}
    }
}
TOOL = {"type": "function", "function": {
    "name": NAME,
    "description": ("Read aggregate image count for one NIH ChestX-ray14 split and global "
                    "patient overlap across all splits. No patient records or training."),
    "parameters": PARAMETERS,
}}
CALL = {"type": "object", "required": ["name", "arguments"], "additionalProperties": False,
        "properties": {"name": {"const": NAME}, "arguments": PARAMETERS}}
Draft202012Validator.check_schema(CALL)
validator = Draft202012Validator(CALL)


def error(code, reason):
    return {"is_error": True, "error": {"code": code, "reason": reason}}


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate key")
    return dict(pairs)


def dispatch(raw):
    """Accept only the JSON function object, never a command or an executable path."""
    try:
        if type(raw) is not str or len(raw.encode("utf8")) > 2048:
            raise ValueError("invalid input")
        call = json.loads(raw, object_pairs_hook=unique)
    except (ValueError, RecursionError):
        return error("BAD_JSON", "Send one JSON object up to 2048 bytes with unique keys.")
    if not validator.is_valid(call):
        if isinstance(call, dict) and call.get("name") != NAME:
            return error("UNKNOWN_TOOL", "Use only get_split_summary.")
        return error("INVALID_ARGUMENTS", 'Use exactly {"name":"get_split_summary",'
                     '"arguments":{"split":"validation"}}. Allowed split: train, validation, test. '
                     'Use validation instead of val. No extra fields.')
    split = call["arguments"]["split"]
    try:
        stats = audit()
        result = {"split": split, "images": stats[split],
                  "global_patient_overlap": stats["patient_overlap"]}
        if any(type(n) is not int or n < 0 for n in (result["images"], result["global_patient_overlap"])):
            raise ValueError("invalid aggregate")
    except Exception:
        return error("AUDIT_FAILED", "Stop. Ask the host operator to check NIH metadata and split files.")
    return {"is_error": False, "result": result}
