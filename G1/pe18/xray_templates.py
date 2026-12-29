"""Strict XML text slots and metadata-only audit logs."""
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from string import Template
from uuid import uuid4
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent
RELEASES = {("router", "2.2.0"), ("router", "3.0.0"), ("router", "3.1.0"), ("preflight", "1.0.0"), ("metrics", "1.0.0"),
            ("router", "1.0.0"), ("router", "1.1.0"), ("router", "2.0.0"), ("router", "2.1.0")}


def render(template_id, version, **values):
    if (template_id, version) not in RELEASES:
        raise ValueError("unregistered template release")
    source = (ROOT / f"{template_id}.{version}.xml").read_bytes()
    event = dict(time=datetime.now(timezone.utc).isoformat(), call_id=uuid4().hex,
                 template_id=template_id, version=version,
                 sha256=hashlib.sha256(source).hexdigest(), status="error")
    try:
        template = Template(source.decode("utf-8"))
        keys = {m["named"] or m["braced"] for m in template.pattern.finditer(template.template) if not m["escaped"]}
        if keys - values.keys():
            raise KeyError(sorted(keys - values.keys()))
        if values.keys() - keys:
            raise ValueError("unexpected variable")
        if not all(isinstance(x, str) for x in values.values()):
            raise TypeError("expected text")
        safe = {k: escape(v, {'"': '&quot;', "'": '&apos;', '\r': '&#13;'})
                for k, v in values.items()}
        xml = template.substitute(safe)
        ET.fromstring(xml)
        event["status"] = "rendered"
        return xml
    finally:
        path = Path(os.environ.get("XRAY_PROMPT_LOG", Path.home()/".xrayai"/"prompts.jsonl"))
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event)+"\n")
