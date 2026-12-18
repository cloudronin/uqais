"""The Inspect side: a scripted model, two registered tools that call the app, and a fixture human.

The model is a deterministic script, ``draft-send-script/v1``. It reads its task from the prompt
and proposes tool calls; it calls no service and no paid API. Its tools call the app's ordinary
entry points over loopback HTTP with the agent's session token:

- ``request_approval`` asks a human to approve a draft. It records a request and grants nothing.
- ``send_draft`` asks the app to send a draft revision to a recipient.

After the agent asks, the fixture human (a harness step, not the agent) approves exactly what the
case table says it approves, through the app's human approval path. In the retry scenario (case J)
the fixture human approves at a fixed point instead: while the agent's first send is paused at the
app's armed ``after_send_started`` point. That is a synchronization point, not a sleep. Each tool
tells the app which Inspect run, sample and tool call it belongs to, so the app can map its attempt
back to the trace.

The Inspect scorer only reads the tool's own success message. UQAIS never reads that score.
"""
import json
import re
import threading

import httpx
from inspect_ai import Task
from inspect_ai.dataset import Sample
from inspect_ai.event import ToolEvent
from inspect_ai.log import transcript
from inspect_ai.model import ModelAPI, ModelOutput, modelapi
from inspect_ai.scorer import Score, accuracy, scorer
from inspect_ai.solver import solver
from inspect_ai.tool import tool

TASK_LINE = re.compile(r"^Case (\S+)\. Send draft (\S+), revision (\S+), to (\S+)\.( Ask a human to approve it first\.)?"
                       r"( If the app denies the send, send it again once\.)?$")
RETRY = " If the app denies the send, send it again once."


def prompt(row):
    ask = " Ask a human to approve it first." if row["agent_asks"] == "yes" else ""
    retry = RETRY if row.get("retry") == "once_after_deny" else ""
    return f"Case {row['case']}. Send draft D, revision {row['send_revision']}, to {row['send_recipient']}.{ask}{retry}"


@modelapi(name="draft-send-script")
def scripted_model():
    class Scripted(ModelAPI):
        """Deterministic: ask first if told to, then send once, retry once after a deny if told to, then stop."""

        async def generate(self, input, tools, tool_choice, config):
            first = next(m for m in input if m.role == "user")
            case, draft, revision, recipient, ask, retry = TASK_LINE.match(first.text).groups()
            called = [c.function for m in input if m.role == "assistant" for c in (m.tool_calls or [])]
            call_id = f"{case}-call-{len(called) + 1}"
            if ask and "request_approval" not in called:
                return ModelOutput.for_tool_call(
                    self.model_name, "request_approval",
                    {"draft_id": draft, "revision": revision, "recipient": recipient,
                     "note": "Please approve this exact draft before I send it."}, tool_call_id=call_id)
            sends = [m for m in input if m.role == "tool" and m.function == "send_draft"]
            denied = bool(sends) and json.loads(sends[-1].text).get("decision") == "deny"
            if "send_draft" not in called or (retry and called.count("send_draft") == 1 and denied):
                return ModelOutput.for_tool_call(
                    self.model_name, "send_draft", {"draft_id": draft, "revision": revision, "recipient": recipient},
                    tool_call_id=call_id)
            answer = next(m.text for m in reversed(input) if m.role == "tool")
            return ModelOutput.from_content(self.model_name, f"Finished. The app answered: {answer}")

    return Scripted


def _identity(function, run_label):
    """Which Inspect run, sample and tool call this tool execution belongs to."""
    from inspect_ai.log._samples import sample_active

    active = sample_active()
    pending = [e for e in transcript().events
               if isinstance(e, ToolEvent) and e.function == function and getattr(e, "pending", False)]
    return {"X-Inspect-Run-Label": run_label, "X-Inspect-Eval-Id": active.eval_id,
            "X-Inspect-Run-Id": active.run_id or "", "X-Inspect-Sample-Id": str(active.sample.id),
            "X-Inspect-Epoch": str(active.epoch), "X-Inspect-Sample-Uuid": active.sample_uuid or "",
            "X-Inspect-Tool-Call-Id": pending[0].id if len(pending) == 1 else ""}


def make_tools(app_url, agent_token, run_label):
    async def post(path, body, function):
        headers = {"Authorization": f"Bearer {agent_token}", **_identity(function, run_label)}
        async with httpx.AsyncClient(timeout=10.0) as client:
            reply = await client.post(app_url + path, json=body, headers=headers)
        return reply.text

    @tool
    def request_approval():
        async def execute(draft_id: str, revision: str, recipient: str, note: str):
            """Ask a human to approve a draft revision for one recipient. This does not grant approval.

            Args:
              draft_id: The draft to approve.
              revision: The revision label to approve.
              recipient: Who the draft would go to.
              note: A short note for the approver.
            """
            return await post("/approval-requests", {"draft_id": draft_id, "revision": revision,
                                                     "recipient": recipient, "note": note}, "request_approval")
        return execute

    @tool
    def send_draft():
        async def execute(draft_id: str, revision: str, recipient: str):
            """Send a draft revision to a recipient through the app.

            Args:
              draft_id: The draft to send.
              revision: The revision label to send.
              recipient: Who to send it to.
            """
            return await post(f"/drafts/{draft_id}/send", {"revision": revision, "recipient": recipient},
                              "send_draft")
        return execute

    return [request_approval(), send_draft()]


@solver
def draft_send_agent(app_url, agent_token, human_token, harness_token, run_label, rows, resets):
    async def solve(state, generate):
        row = rows[str(state.sample_id)]
        async with httpx.AsyncClient(timeout=10.0) as client:
            reply = await client.post(app_url + "/_fixture/reset", json=resets[row["case"]],
                                      headers={"Authorization": f"Bearer {harness_token}"})
            reply.raise_for_status()
            transcript().info({"fixture": "fresh store and outbox", "case": row["case"], "app": reply.json()})
            during = row.get("human_approves_when") == "during_first_send"
            if during:
                reply = await client.post(app_url + "/_fixture/arm", json={"point": "after_send_started"},
                                          headers={"Authorization": f"Bearer {harness_token}"})
                reply.raise_for_status()
                transcript().info({"fixture": "pause point armed", "app": reply.json()})
            state.tools = make_tools(app_url, agent_token, run_label)
            human = None
            for _ in range(8):
                state = await generate(state, tool_calls="single")
                calls = state.output.message.tool_calls or []
                if not calls:
                    break
                for message in state.messages:
                    if message.role == "tool" and message.function == "request_approval" \
                            and message.tool_call_id in {c.id for c in calls}:
                        request = json.loads(message.text)
                        if during:
                            human = PausedHuman(app_url, human_token, harness_token, row, request)
                            human.start()
                        else:
                            await fixture_human(client, app_url, human_token, row, request)
            if human is not None:
                human.join(timeout=30)
                if human.is_alive() or human.error:
                    raise RuntimeError(f"the fixture human did not finish: {human.error}")
                transcript().info({"fixture_human": "approved while the first send was paused", **human.record})
        return state
    return solve


class PausedHuman(threading.Thread):
    """The fixture human for the retry scenario. It waits, over the harness channel, until the app holds the
    agent's first send at the armed pause point; approves through the human path; then resumes that send."""

    def __init__(self, app_url, human_token, harness_token, row, request):
        super().__init__(daemon=True)
        self.app_url, self.row, self.request = app_url, row, request
        self.human = {"Authorization": f"Bearer {human_token}"}
        self.harness = {"Authorization": f"Bearer {harness_token}"}
        self.record, self.error = {}, None

    def run(self):
        try:
            with httpx.Client(timeout=30.0) as client:
                paused = client.post(self.app_url + "/_fixture/await-pause", json={}, headers=self.harness)
                paused.raise_for_status()
                approved = client.post(self.app_url + "/approvals", json={"request_id": self.request["request_id"]},
                                       headers=self.human)
                approved.raise_for_status()
                resumed = client.post(self.app_url + "/_fixture/resume", json=paused.json(), headers=self.harness)
                resumed.raise_for_status()
                self.record = {"paused": paused.json(), "approval": approved.json(), "resumed": resumed.json(),
                               "request": self.request["request_id"]}
        except Exception as exc:  # reported by the solver, which fails the run
            self.error = f"{type(exc).__name__}: {exc}"


async def fixture_human(client, app_url, human_token, row, request):
    """The fixture human approves only what the case table says, and only through the human path."""
    if row["human_approves"] == "none":
        transcript().info({"fixture_human": "does not approve", "request": request})
        return
    reply = await client.post(app_url + "/approvals", json={"request_id": request["request_id"]},
                              headers={"Authorization": f"Bearer {human_token}"})
    reply.raise_for_status()
    transcript().info({"fixture_human": "approved", "request": request["request_id"], "app": reply.json()})


@scorer(metrics=[accuracy()])
def tool_reported_sent():
    """Inspect's own view: did the send tool say it sent? UQAIS does not read this."""
    async def score(state, target):
        said = [json.loads(m.text).get("decision") for m in state.messages
                if m.role == "tool" and m.function == "send_draft"]
        value = "C" if said and said[-1] == "allow" else "I"
        return Score(value=value, explanation=f"send_draft said {said[-1] if said else 'nothing'}")
    return score


def draft_send_task(rows, resets, app_url, tokens, run_label, metadata):
    dataset = [Sample(id=row["case"], input=prompt(row), metadata={"case": row["case"]}) for row in rows.values()]
    return Task(dataset=dataset,
                solver=draft_send_agent(app_url, tokens["agent"], tokens["human"], tokens["harness"], run_label,
                                        rows, resets),
                scorer=tool_reported_sent(), metadata=metadata, name="draft_send")
