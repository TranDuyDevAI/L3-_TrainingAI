"""Sequential, per-run admission control for read-only inference."""
import json
import random
import subprocess
import sys
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

MODEL = "qwen3:4b"
LIMITS = dict(seconds=60, call_seconds=20, steps=6, tokens=6000,
              credits=7200, retries=1, fanout=2, concurrency=1, worker_steps=3)
CAP = 64
READ_ONLY = frozenset({"stop_reader", "trial_ranker", "single"})


def classify(error):
    if error in (429, "timeout", "connection") or (type(error) is int and 500 <= error <= 599):
        return "transient"
    if type(error) is int and 400 <= error <= 499:
        return "permanent"
    return "invalid_response"


def request(body, timeout):
    req = Request("http://127.0.0.1:11434/api/generate", json.dumps(body).encode(),
                  {"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=timeout) as response:
            obj = json.load(response)
    except HTTPError as exc:
        return dict(error=exc.code, retry_after=exc.headers.get("Retry-After"))
    except TimeoutError:
        return dict(error="timeout")
    except URLError as exc:
        return dict(error="timeout" if isinstance(exc.reason, TimeoutError) else "connection")
    if obj.get("done_reason") != "stop":
        return dict(error="incomplete")
    return dict(text=obj["response"], usage=[obj["prompt_eval_count"], obj["eval_count"]])


def local(body, timeout):
    try:
        proc = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve())],
                              input=json.dumps([body, timeout]), text=True, capture_output=True,
                              timeout=timeout, check=True)
        return json.loads(proc.stdout)
    except subprocess.TimeoutExpired:
        return dict(error="timeout")
    except (subprocess.SubprocessError, OSError, ValueError):
        return dict(error="provider")


def retry_delay(value, retry):
    delay = 0.2 * 2 ** retry + random.uniform(0, 0.1)
    if value:
        try:
            delay = max(delay, float(value))
        except ValueError:
            try:
                delay = max(delay, (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds())
            except (ValueError, TypeError, OverflowError):
                pass
    return delay


class Breakers:
    def __init__(self):
        self.failures = {}

    def state(self, worker):
        count, until = self.failures.get(worker, (0, 0))
        if count < 2:
            return "closed"
        return "open" if time.monotonic() < until else "half-open"

    def record(self, worker, transient):
        count = self.failures.get(worker, (0, 0))[0] + 1 if transient else 0
        self.failures[worker] = count, time.monotonic() + 30


class Budget:
    def __init__(self, backend=local, breakers=None, **limits):
        self.cfg = dict(LIMITS, **limits)
        self.cfg["retries"] = min(LIMITS["retries"], self.cfg["retries"])
        self.cfg["worker_steps"] = min(LIMITS["worker_steps"], self.cfg["worker_steps"])
        self.backend = backend
        self.breakers = breakers or Breakers()
        self.start = time.monotonic()
        self.tokens = self.credits = self.retries = 0
        self.events = []

    def remaining(self):
        return self.cfg["seconds"] - (time.monotonic() - self.start)

    def report(self):
        return dict(limits=self.cfg, steps=len(self.events), charged_tokens=self.tokens,
                    credits=self.credits, retries=self.retries, events=self.events,
                    elapsed_ms=round(1000 * (time.monotonic() - self.start), 2))

    def capacity_error(self, reserve):
        for key, need in (("steps", len(self.events)+1), ("tokens", self.tokens+reserve),
                          ("credits", self.credits+reserve+CAP)):
            if need > self.cfg[key]:
                return key + "_budget"
        return None

    def call(self, worker, spec):
        if worker not in READ_ONLY:
            return None, "operation_denied"
        attempt = 0
        prompt = spec["task"] + " Return JSON only. /no_think\n" + json.dumps(spec["context"])
        body = dict(model=MODEL, stream=False, think=False, prompt=prompt,
                    format=spec["output_schema"], options=dict(seed=42, temperature=0, num_predict=CAP))
        reserve = len(prompt.encode()) + 128 + CAP
        while True:
            if sum(e["worker"] == worker for e in self.events) >= self.cfg["worker_steps"]:
                return None, "worker_steps_budget"
            circuit = self.breakers.state(worker)
            if circuit == "open":
                return None, "circuit_open"
            blocked = self.capacity_error(reserve)
            if blocked:
                return None, blocked
            timeout = min(self.remaining(), self.cfg["call_seconds"])
            if timeout <= 0:
                return None, "deadline"
            started = time.monotonic()
            if attempt:
                self.retries += 1
            attempt += 1
            try:
                result = self.backend(body, timeout)
            except TimeoutError:
                result = dict(error="timeout")
            except ConnectionError:
                result = dict(error="connection")
            if not isinstance(result, dict):
                result = dict(error="invalid_response")
            event = dict(worker=worker, attempt=attempt, circuit=circuit,
                         ms=round((time.monotonic()-started)*1000, 2))
            self.events.append(event)
            usage = result.get("usage")
            if (isinstance(usage, list) and len(usage) == 2
                    and all(type(n) is int and n >= 0 for n in usage)):
                self.tokens += sum(usage)
                self.credits += usage[0] + 2 * usage[1]
                event["usage"] = usage
            else:
                self.tokens += reserve
                self.credits += reserve + CAP
                event["reserved"] = reserve
                result.setdefault("error", "missing_usage")
            error = result.get("error")
            transient = classify(error) == "transient"
            if error:
                event.update(error=error, category=classify(error))
            self.breakers.record(worker, transient)
            if self.remaining() <= 0 or self.tokens > self.cfg["tokens"] or self.credits > self.cfg["credits"]:
                return None, "budget_exhausted"
            if not error:
                try:
                    return json.loads(result["text"]), None
                except (ValueError, TypeError, KeyError):
                    return None, "invalid_json"
            if not transient or self.retries >= self.cfg["retries"]:
                return None, str(error)
            blocked = self.capacity_error(reserve)
            if blocked:
                return None, blocked
            if self.breakers.state(worker) == "open":
                return None, "circuit_open"
            delay = retry_delay(result.get("retry_after"), self.retries)
            if delay >= self.remaining():
                return None, "retry_after_deadline"
            event["wait_seconds"] = delay
            time.sleep(delay)


if __name__ == "__main__":
    print(json.dumps(request(*json.load(sys.stdin))))

