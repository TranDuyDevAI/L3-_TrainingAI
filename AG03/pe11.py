"""Strict client-tool requests with an offline SDK transport audit by default."""
import argparse
import json
from copy import deepcopy
from pathlib import Path

import anthropic
import httpx2
from AG03.host import payload

MODELS = ("claude-opus-5-5", "claude-sonnet-5-5")
BASE = "https://api.anthropic.com"


def build(model, enabled):
    question = "List page 1 of AUTO_320 trials." if enabled else "Reply OK without using tools."
    return deepcopy(payload(model, [{"role": "user", "content": question}], "inspect", enabled))


def send(client, request):
    body = deepcopy(request)
    choice = body.get("tool_choice")
    if choice not in ({"type": "auto"}, {"type": "none"}):
        raise ValueError("Forced or missing tool choice")
    tools = body.get("tools")
    if not tools or any(t.get("strict") is not True for t in tools):
        raise ValueError("Every client tool must be strict")
    if body.keys() - {"model", "messages", "max_tokens", "tools", "tool_choice"}:
        raise ValueError("Request overrides are not allowed")
    return client.messages.create(**body)


def audit():
    wire, blocked = [], []

    def capture(request):
        body = json.loads(request.content)
        if request.method != "POST" or request.url.path != "/v1/messages":
            raise ValueError("Unexpected route")
        wire.append(body)
        return httpx2.Response(200, json=dict(id="msg_fixture", type="message",
            role="assistant", model=body["model"], stop_reason="end_turn", stop_sequence=None,
            content=[dict(type="text", text="OK")], usage=dict(input_tokens=1, output_tokens=1)))

    transport = httpx2.MockTransport(capture)
    with anthropic.Anthropic(api_key="offline-placeholder", base_url=BASE, max_retries=0,
                             http_client=httpx2.Client(transport=transport, trust_env=False)) as client:
        for model in MODELS:
            for enabled in (True, False):
                sent = build(model, enabled)
                send(client, sent)
                if wire[-1] != sent:
                    raise ValueError("SDK changed request")
            for case in ("any", "tool", "strict_false", "strict_missing", "override"):
                req = build(model, True)
                if case == "any":
                    req["tool_choice"] = {"type": "any"}
                elif case == "tool":
                    req["tool_choice"] = {"type": "tool", "name": "list_trials"}
                elif case == "strict_false":
                    req["tools"][0]["strict"] = False
                elif case == "strict_missing":
                    del req["tools"][0]["strict"]
                else:
                    req["extra_body"] = {"tool_choice": {"type": "any"}}
                count = len(wire)
                try:
                    send(client, req)
                except ValueError as exc:
                    if len(wire) != count:
                        raise RuntimeError("Invalid request reached transport") from exc
                    blocked.append(dict(model=model, case=case, reason=str(exc)))
                else:
                    raise RuntimeError("Expected host rejection")
    return dict(mode="offline SDK MockTransport, no upstream API call", sdk=anthropic.__version__,
                endpoint="POST /v1/messages", requests=wire, blocked_before_send=blocked)


def live():
    import os
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise SystemExit("Missing ANTHROPIC_API_KEY")
    with anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"], base_url=BASE,
                             timeout=30, max_retries=0) as client:
        for model in MODELS:
            for enabled in (True, False):
                req = build(model, enabled)
                response = send(client, req)
                calls = [b for b in response.content if b.type == "tool_use"]
                if response.stop_reason not in ("tool_use", "end_turn") or (not enabled and calls):
                    raise RuntimeError("Unexpected API response")
                print(json.dumps(dict(mode="live", model=response.model, choice=req["tool_choice"],
                                      stop=response.stop_reason, calls=len(calls), id=response.id)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Send four billable API requests")
    if parser.parse_args().live:
        live()
    else:
        report = audit()
        Path(__file__).with_name("pe11.json").write_text(json.dumps(report, indent=2)+"\n")
        print(len(report["requests"]), "serialized,", len(report["blocked_before_send"]), "blocked")
