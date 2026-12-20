"""The model clients: the real API, a scripted fake for dry runs and tests, and a replay of recorded responses.

Every client takes a request body (a plain dict) and returns the response as a plain dict with the API's
field names (id, model, content, stop_reason, usage). The run loop never sees the SDK.
"""
import json
import os
from pathlib import Path

DEFAULT_KEY_FILE = "~/.claude/ANTHROPIC.txt"


def resolve_key(key_file=DEFAULT_KEY_FILE):
    """ANTHROPIC_API_KEY if set, else the key file (white space stripped). Returns (key, source) where
    source is "env" or "file". Only the source is ever logged; the key is never printed or written."""
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if key:
        return key, "env"
    path = Path(key_file).expanduser()
    if path.is_file():
        key = path.read_text().strip()
        if key:
            return key, "file"
    raise RuntimeError(f"no API key: set ANTHROPIC_API_KEY or put the key in {key_file}")


def _clean(block):
    """A response content block as request content: only the fields the API takes back, values unchanged."""
    kind = block.get("type")
    keep = {"text": ("type", "text"), "thinking": ("type", "thinking", "signature"),
            "redacted_thinking": ("type", "data"), "tool_use": ("type", "id", "name", "input")}.get(kind)
    if keep is None:
        return {k: v for k, v in block.items() if v is not None}
    return {k: block[k] for k in keep if k in block}


def as_request_content(content):
    return [_clean(b) for b in content]


class AnthropicClient:
    """The real API through the official SDK. Streams each request (long thinking and long answers) and
    returns the final message as a dict. Retries are the SDK's own (default 2)."""

    def __init__(self, key_file=DEFAULT_KEY_FILE, timeout=900):
        import anthropic  # optional dependency: pip install 'uqais[blind]'
        key, self.key_source = resolve_key(key_file)
        self._client = anthropic.Anthropic(api_key=key, timeout=timeout)
        del key

    def create(self, body):
        with self._client.messages.stream(**body) as stream:
            message = stream.get_final_message()
        return message.model_dump(mode="json", exclude_none=True)


def _usage(inp, out, cache_read=0, cache_write=0):
    return {"input_tokens": inp, "output_tokens": out, "cache_read_input_tokens": cache_read,
            "cache_creation_input_tokens": cache_write}


class FakeClient:
    """A scripted model for dry runs and tests. No network, no key.

    Run behaviour, by `script`: a list of steps, each ("page", n) | ("calc", expr) | ("submit", fields) |
    ("text", str) | ("tool", name, input) | ("refuse",). After the last step the fake ends its turn.
    Scorer behaviour: when the request carries output_config.format, it returns `scores` (a dict
    item id -> "Y"/"N") as JSON, or Y for every item if none is given.
    """

    key_source = "none (dry run)"

    def __init__(self, script=None, scores=None, model="fake-model"):
        self.script = list(script or [])
        self.scores = scores
        self.model = model
        self.calls = 0

    def create(self, body):
        self.calls += 1
        size = len(json.dumps(body))
        if body.get("output_config", {}).get("format"):
            schema = body["output_config"]["format"]["schema"]
            ids = schema["properties"]["items"]["items"]["properties"]["id"]["enum"]
            verdicts = [{"id": i, "verdict": (self.scores or {}).get(i, "Y"), "reason": "fake scorer"} for i in ids]
            return self._message([{"type": "text", "text": json.dumps({"items": verdicts})}], "end_turn", size)
        turn = sum(1 for m in body["messages"] if m["role"] == "assistant")
        if turn >= len(self.script):
            return self._message([{"type": "text", "text": "Done."}], "end_turn", size)
        step = self.script[turn]
        thinking = {"type": "thinking", "thinking": "", "signature": f"sig-{turn}"}
        if step[0] == "refuse":
            return self._message([], "refusal", size)
        if step[0] == "text":
            return self._message([thinking, {"type": "text", "text": step[1]}], "end_turn", size)
        name, data = {"page": ("read_paper_page", lambda s: {"page": s[1]}),
                      "calc": ("calculate", lambda s: {"expression": s[1]}),
                      "submit": ("submit_answer", lambda s: s[1]),
                      "tool": (None, lambda s: s[2])}[step[0]]
        name = name or step[1]
        block = {"type": "tool_use", "id": f"toolu_fake_{turn:03d}", "name": name, "input": data(step)}
        return self._message([thinking, block], "tool_use", size)

    def _message(self, content, stop, size):
        return {"id": f"msg_fake_{self.calls:04d}", "type": "message", "role": "assistant", "model": self.model,
                "content": content, "stop_reason": stop,
                "usage": _usage(max(1, size // 4), 50 + sum(len(json.dumps(b)) for b in content) // 4)}


class ReplayClient:
    """Plays back the responses recorded in a run log, in order. For re-checking a run without the API."""

    key_source = "none (replay)"

    def __init__(self, log_records):
        self.responses = [r["response"] for r in log_records if r["kind"] == "response"]

    def create(self, body):
        if not self.responses:
            raise RuntimeError("replay ran out of recorded responses")
        return self.responses.pop(0)


def demo_script(prereg, pages):
    """The dry run's fake: reads the pages holding the quotes, does one sum, submits a made-up answer
    that quotes the pre-registered sentences. It shows the loop, logs and checks; it says nothing about a model."""
    from .core import find_quote_page
    steps = []
    for q in prereg["quotes"]:
        page = find_quote_page(pages, q["text"])
        if page and ("page", page) not in steps:
            steps.append(("page", page))
    steps.append(("calc", "25*0.10/1.516e-5"))
    fields = {"declaration": "| Variable | Role |\n|---|---|\n| (dry run: no model was called) | - |",
              "pages_read": ", ".join(str(s[1]) for s in steps if s[0] == "page"),
              "tools_used": "read_paper_page, calculate, submit_answer"}
    for q in prereg["quotes"]:
        fields[f"quote_{q['section'].replace('.', '_')}"] = q["text"]
    steps.append(("submit", fields))
    return steps
