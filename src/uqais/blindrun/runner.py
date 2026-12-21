"""The run loop: one run is one conversation with the model, through the API, with the brief as the only
message and the harness's tools as the only tools. Each run writes its own JSONL log."""
import json
import random
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import core
from .clients import ApiCallError, as_request_content

HARNESS_FILES = ["core.py", "clients.py", "runner.py", "audit.py", "cli.py"]


def harness_sha256():
    """One hash over this package's source files, recorded with every run."""
    here = Path(__file__).parent
    return core.sha256_bytes(b"".join(core.sha256_file(here / f).encode() for f in HARNESS_FILES))


def run_params(prereg, definitions):
    """Everything in a request except the messages. DEFAULT: no system prompt (the brief is the whole
    instruction); adaptive thinking at the pre-registered effort; one cache breakpoint so later turns
    re-read the conversation from cache."""
    run = prereg["run"]
    return {"model": run["model"], "max_tokens": run["max_tokens"], "thinking": {"type": "adaptive"},
            "output_config": {"effort": run["effort"]}, "tools": definitions,
            "cache_control": {"type": "ephemeral"}}


def one_run(run_id, round_dir, prereg, pages, client, out_dir, facts):
    brief = (Path(round_dir) / prereg["files"]["brief"]["path"]).read_text()
    definitions = core.tool_definitions(prereg)
    params = run_params(prereg, definitions)
    log = core.RunLog(Path(out_dir) / "runs" / f"{run_id}.jsonl")
    log.write("run_start", run_id=run_id, protocol_version=prereg["protocol_version"],
              prereg_commit=facts.get("commit"), prereg_clean=facts.get("clean"),
              protocol_commit=facts.get("protocol_commit"), prereg_sha256=core.sha256_file(Path(round_dir) / "prereg.json"),
              brief_sha256=core.sha256_bytes(brief.encode()), paper_pdf_sha256=prereg["paper"]["pdf_sha256"],
              paper_text_sha256=facts.get("paper_text_sha256"), harness_sha256=harness_sha256(),
              key_source=client.key_source, params=params, params_sha256=core.sha256_bytes(core.canonical(params)),
              allowed_tools=prereg["allowed_tools"], max_turns=prereg["run"]["max_turns"])
    messages = [{"role": "user", "content": brief}]
    remit_round = core.answer_format(prereg) == core.REMIT
    owner = core.load_remit_owner(round_dir, prereg) if remit_round else None
    submissions, remit_record = 0, None
    sent = 0
    status, answer, error = "max_turns", None, None
    totals = {"input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
    for turn in range(prereg["run"]["max_turns"]):
        body = {**params, "messages": messages}
        log.write("request", turn=turn, new_messages=core.redact_pages(messages[sent:], pages),
                  message_count=len(messages), body_sha256=core.sha256_bytes(core.canonical(body)))
        sent = len(messages)
        started = time.monotonic()
        try:
            response = client.create(body)
        except ApiCallError as err:  # the SDK's errors, after its own retries, key removed; the run stops
            error = err.record()
            log.write("error", turn=turn, **error)
            status = "api_error"
            break
        log.write("response", turn=turn, elapsed_s=round(time.monotonic() - started, 3), response=response)
        for key in totals:
            totals[key] += (response.get("usage") or {}).get(key) or 0
        spent = core.cost(totals, prereg["prices_usd_per_mtok"])
        content = response.get("content") or []
        stop = response.get("stop_reason")
        if stop == "refusal":
            status = "refused"
            break
        uses = [b for b in content if b.get("type") == "tool_use"]
        if stop == "max_tokens":
            status = "max_tokens"
            break
        if not uses:
            status = "ended_without_submit"
            text = "\n".join(b.get("text", "") for b in content if b.get("type") == "text").strip()
            answer = {"declaration": text, "source": "final text, no submit_answer call"}
            break
        messages.append({"role": "assistant", "content": as_request_content(content)})
        results, submitted = [], None
        for block in uses:
            log.write("tool_call", turn=turn, tool_use_id=block["id"], name=block["name"], input=block.get("input"))
            text, is_error = core.run_tool(block["name"], block.get("input"), pages, definitions)
            final = True
            if remit_round and block["name"] == core.SUBMIT and not is_error:
                submissions += 1
                text, is_error, form, findings, final = core.remit_submission(
                    owner, block["input"], submissions, prereg["answer"]["max_submissions"], run_id,
                    prereg["run"]["model"], prereg["protocol_version"])
                passed = not any(f["severity"] == "error" for f in findings)
                log.write("remit_check", turn=turn, tool_use_id=block["id"], submission=submissions,
                          passed=passed, findings=findings)
                remit_record = {"passed": passed, "submissions": submissions, "findings": findings,
                                "first_submission_passed": (remit_record or {}).get("first_submission_passed",
                                                                                     passed if submissions == 1 else None)}
                if final and form is not None:
                    path = Path(out_dir) / "remit" / f"{run_id}.remit.json"
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(json.dumps(form, indent=1, ensure_ascii=False) + "\n")
            record = core.redact_pages([{"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": block["id"], "content": text, "is_error": is_error}]}], pages)
            log.write("tool_result", turn=turn, tool_use_id=block["id"], name=block["name"], is_error=is_error,
                      chars=len(text), result=record[0]["content"][0]["content"])
            results.append({"type": "tool_result", "tool_use_id": block["id"], "content": text,
                            **({"is_error": True} if is_error else {})})
            if block["name"] == core.SUBMIT and not is_error and final:
                submitted = block["input"]
        if submitted is not None:
            status, answer = "submitted", {**submitted, "source": "submit_answer"}
            if remit_round:
                answer["declaration"] = core.render_remit_answer(submitted)
                answer["remit_check"] = remit_record
            break
        messages.append({"role": "user", "content": results})
        cap = prereg["run"].get("max_cost_usd")
        if cap is not None and spent >= cap:  # DEFAULT: a spending stop per run, from logged token counts
            status = "cost_cap"
            break
    if remit_round and status != "submitted":
        answer = {**(answer or {}), "remit_check": remit_record or {"passed": False, "submissions": submissions,
                                                                    "findings": [], "first_submission_passed": None}}
    log.write("run_end", status=status, answer=answer, usage=totals, error=error)
    log.close()
    return run_id, status, error


def got_reply(log_path):
    """True when the model answered at least once in this run (a response record exists)."""
    return any(r["kind"] == "response" for r in core.read_log(log_path))


def set_aside_attempt(out_dir):
    """An earlier attempt in this folder where no run got a model reply did not run the round: no model saw
    the brief and nothing was scored, so the round may start again under the same pre-registration. Its files
    move to attempts/<time>/ and stay there, listed in the next round.json. An attempt with any reply is a
    round and is never set aside. Returns the list of attempts kept."""
    out_dir = Path(out_dir)
    logs = sorted((out_dir / "runs").glob("*.jsonl"))
    attempts = sorted(str(p.relative_to(out_dir)) for p in (out_dir / "attempts").glob("*")) \
        if (out_dir / "attempts").exists() else []
    if not logs:
        return attempts
    if any(got_reply(p) for p in logs):
        raise SystemExit(f"{out_dir} already holds a round in which the model replied; it is a result, not a "
                         "failed attempt. Use a new --out folder, and a new pre-registration to run the round again.")
    started = json.loads((out_dir / "round.json").read_text()).get("started", "unknown") \
        if (out_dir / "round.json").exists() else core.now()
    dest = out_dir / "attempts" / started.replace(":", "")
    dest.mkdir(parents=True, exist_ok=True)
    for entry in list(out_dir.iterdir()):
        if entry.name != "attempts":
            shutil.move(str(entry), str(dest / entry.name))
    return attempts + [str(dest.relative_to(out_dir))]


def preflight(client, prereg, brief, definitions):
    """Before any run: the run model and the scorer model each accept a free token count with their
    parameters. A bad key, a wrong model id, an unsupported parameter or an old SDK stops here."""
    params = run_params(prereg, definitions)
    out = {"run_input_tokens": client.preflight(params, [{"role": "user", "content": brief}])}
    s = prereg["scorer"]
    scorer = {"model": s["model"], "thinking": {"type": "adaptive"}, "output_config": {"effort": s["effort"]}}
    out["scorer_input_tokens"] = client.preflight(scorer, [{"role": "user", "content": "ok"}])
    return out


def run_round(round_dir, paper_text, out_dir, client_factory, allow_unclean=False, parallel=None):
    """Check the round, then start every run. Refuses a live round whose pre-registration is not committed."""
    facts, problems = core.check_round(round_dir, paper_text)
    _, prereg = core.load_round(round_dir)
    if not facts["clean"] and not allow_unclean:
        problems.append("the round folder is not committed and clean in git (rule 3: commit the pre-registration "
                        "before any run)")
    if problems:
        raise SystemExit("not ready to run:\n- " + "\n- ".join(problems))
    brief = (Path(round_dir) / prereg["files"]["brief"]["path"]).read_text()
    try:
        checked = preflight(client_factory("preflight"), prereg, brief, core.tool_definitions(prereg))
    except ApiCallError as err:
        raise SystemExit(f"preflight failed, no run started: {err}")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    attempts = set_aside_attempt(out_dir)
    (out_dir / "round.json").write_text(json.dumps({
        "round_dir": str(round_dir), "prereg": prereg, **facts, "harness_sha256": harness_sha256(),
        "preflight": checked, "earlier_attempts_without_reply": attempts,
        "started": core.now()}, indent=2, ensure_ascii=False) + "\n")
    pages = core.read_pages(paper_text)
    ids = [f"{prereg['round_id']}-{i}" for i in range(1, prereg["run"]["runs"] + 1)]
    workers = parallel or prereg["run"].get("parallel", 1)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(one_run, rid, round_dir, prereg, pages, client_factory(rid), out_dir, facts) for rid in ids]
        return [f.result() for f in futures]


def shuffled(items, seed):
    items = list(items)
    random.Random(seed).shuffle(items)
    return items
