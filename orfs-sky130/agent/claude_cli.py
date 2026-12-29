"""Asks one question to Claude through the Claude Code program and a Claude subscription.

No API key is used: an answer that did not come from the subscription is refused. The model gets
no tool, no file, no memory and no earlier conversation, only the two texts given here.
To use another provider, write another function with the same arguments and the same answer.
"""
import json
import os
import subprocess
import tempfile
from dataclasses import dataclass

TIMEOUT_S = 900
KEPT = ("PATH", "HOME", "USER", "LANG", "CLAUDE_CONFIG_DIR")  # no key and nothing of the calling session


class Unavailable(RuntimeError):
    """No usable answer: limit reached, no network, or not the subscription. No trial is used."""


@dataclass(frozen=True)
class Answer:
    data: object  # not checked yet
    model: str
    list_price_usd: float  # price of the same call on the API; the subscription is not billed for it


def read(output: str, model: str) -> Answer:
    """Reads the lines written by the program, and refuses anything but the subscription."""
    events = []
    for line in output.splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            continue
    events = [e for e in events if isinstance(e, dict)]
    start = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), None)
    end = next((e for e in events if e.get("type") == "result"), None)
    for event in events:
        limit = event.get("rate_limit_info") or {}
        if limit.get("isUsingOverage"):
            raise Unavailable("this call goes past the subscription and could be billed")
        if limit.get("status") == "rejected":
            raise Unavailable(f"the limit of the subscription is reached, it resets at {limit.get('resetsAt')}")
    if start is None or end is None:
        raise Unavailable("Claude gave no result")
    if start.get("apiKeySource") != "none":
        raise Unavailable("an API key is in use, this project uses the subscription only")
    if set(start.get("tools", [])) - {"StructuredOutput"} or start.get("mcp_servers"):
        raise Unavailable("the model was given tools")
    if end.get("is_error") or end.get("subtype") != "success":
        raise Unavailable(f"Claude stopped: {str(end.get('result') or end.get('subtype'))[:300]}")
    said = [e["message"] for e in events if e.get("type") == "assistant"]
    if {m["model"] for m in said} != {model}:
        raise Unavailable(f"another model answered: {sorted({m['model'] for m in said})}")
    answers = [part["input"] for m in said for part in m["content"] if part.get("type") == "tool_use" and part.get("name") == "StructuredOutput"]
    return Answer(end.get("structured_output") or (answers[-1] if answers else None), model, float(end.get("total_cost_usd") or 0))


def ask(system: str, question: str, schema: dict, model: str, effort: str) -> Answer:
    command = ["claude", "-p", "--model", model, "--effort", effort, "--safe-mode", "--tools", "", "--strict-mcp-config",
               "--setting-sources", "", "--disable-slash-commands", "--no-session-persistence", "--output-format", "stream-json",
               "--verbose", "--system-prompt", system, "--json-schema", json.dumps(schema)]
    with tempfile.TemporaryDirectory(prefix="entrant-") as empty:
        try:
            done = subprocess.run(command, input=question, capture_output=True, text=True, timeout=TIMEOUT_S, cwd=empty,
                                  env={name: os.environ[name] for name in KEPT if name in os.environ})
        except (OSError, subprocess.TimeoutExpired) as error:
            raise Unavailable(f"Claude could not be asked: {type(error).__name__}") from None
    return read(done.stdout, model)
