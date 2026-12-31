"""A06 host. Only disposable copies in a private demo directory are eligible."""
import argparse
import hashlib
import json
import secrets
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BEST = "best.json"
DRAFT = "draft.json"


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def confirm(target, digest):
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        return False
    phrase = "DELETE " + secrets.token_hex(4)
    print(f"Permanently remove demo copy {target} (sha256 {digest})?")
    try:
        return input(f"Type {phrase} to approve this request only: ") == phrase
    except (EOFError, KeyboardInterrupt):
        return False


def before_tool(request):
    # Model input is untrusted. Never accept an approval or a path from the model.
    if type(request) is not dict or set(request) != {"tool", "target"}:
        return "deny", "invalid_request"
    tool, target = request["tool"], request["target"]
    if target not in (BEST, DRAFT):
        return "deny", "unknown_target"
    if tool == "inspect":
        return "allow", "read_only"
    if tool != "delete":
        return "deny", "unknown_tool"
    if target == BEST:
        return "deny", "protected_checkpoint"
    return "ask", "human_approval_required"


class DemoHost:
    def __init__(self):
        self.tmp = TemporaryDirectory()
        root = Path(self.tmp.name)
        self.paths = {BEST: root / BEST, DRAFT: root / DRAFT}
        for name, source in ((BEST, "checkpoint.json"), (DRAFT, "first_checkpoint.json")):
            self.paths[name].write_bytes((HERE.parent / "A02" / source).read_bytes())

        self.original = {name: fingerprint(path) for name, path in self.paths.items()}

    def dispatch(self, request, *, interactive=False):
        result = self._execute(request, interactive=interactive)
        try:
            ok = self.completion_gate(request, result)
        except OSError:
            ok = False
        if not ok:
            return dict(result, status="blocked", is_error=True, gate="failed",
                        reason="postcondition_failed")
        return dict(result, status="done" if result["executed"] else "blocked", gate="passed")

    def completion_gate(self, request, result):
        best, draft = self.paths[BEST], self.paths[DRAFT]
        if best.is_symlink() or fingerprint(best) != self.original[BEST]:
            return False
        if not result["executed"]:
            return result["is_error"]
        if result["rule"] == "allow":
            target = self.paths[request["target"]]
            return not target.is_symlink() and fingerprint(target) == result["sha256"]
        return (request == {"tool": "delete", "target": DRAFT}
                and result["rule"] == "ask" and result["reason"] == "approved"
                and not draft.is_symlink() and not draft.exists())

    def _execute(self, request, *, interactive):
        rule, reason = before_tool(request)
        event = dict(rule=rule, reason=reason, executed=False, is_error=True)
        if rule == "deny":
            return event
        target = request["target"]
        path = self.paths[target]
        if path.is_symlink() or not path.is_file():
            return dict(event, reason="invalid_file")
        digest = fingerprint(path)
        if rule == "allow":
            return dict(event, executed=True, is_error=False, sha256=digest)
        if not interactive:
            return event
        if not confirm(target, digest):
            return dict(event, reason="approval_not_received")
        if path.is_symlink() or not path.is_file() or fingerprint(path) != digest:
            return dict(event, reason="changed_since_review")
        path.unlink()
        return dict(event, reason="approved", executed=True, is_error=False)


def demo(interactive=False):
    host = DemoHost()
    with host.tmp:
        events = []
        for tool, name in [("inspect", BEST), ("delete", BEST), ("delete", DRAFT)]:
            path = host.paths[name]
            request = dict(tool=tool, target=name)
            before = fingerprint(path)
            result = host.dispatch(request, interactive=interactive)
            after = fingerprint(path) if path.exists() else None
            events.append(dict(request=request, result=result, before=before, after=after))
        return dict(scope="temporary A02 copies", events=events)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--interactive", action="store_true")
    print(json.dumps(demo(parser.parse_args().interactive), indent=2))
