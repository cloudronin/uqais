"""The run loop: one run is one conversation with the model, through the API, with the brief as the only
message and the harness's tools as the only tools. Each run writes its own JSONL log."""
import json
import random
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import core
from .clients import as_request_content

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
    sent = 0
    status, answer = "max_turns", None
    totals = {"input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
    for turn in range(prereg["run"]["max_turns"]):
        body = {**params, "messages": messages}
        log.write("request", turn=turn, new_messages=core.redact_pages(messages[sent:], pages),
                  message_count=len(messages), body_sha256=core.sha256_bytes(core.canonical(body)))
        sent = len(messages)
        started = time.monotonic()
        try:
            response = client.create(body)
        except Exception as err:  # the SDK's typed errors, after its own retries; logged and the run stops
            log.write("error", turn=turn, error_type=type(err).__name__, message=str(err)[:2000])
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
            record = core.redact_pages([{"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": block["id"], "content": text, "is_error": is_error}]}], pages)
            log.write("tool_result", turn=turn, tool_use_id=block["id"], name=block["name"], is_error=is_error,
                      chars=len(text), result=record[0]["content"][0]["content"])
            results.append({"type": "tool_result", "tool_use_id": block["id"], "content": text,
                            **({"is_error": True} if is_error else {})})
            if block["name"] == core.SUBMIT and not is_error:
                submitted = block["input"]
        if submitted is not None:
            status, answer = "submitted", {**submitted, "source": "submit_answer"}
            break
        messages.append({"role": "user", "content": results})
        cap = prereg["run"].get("max_cost_usd")
        if cap is not None and spent >= cap:  # DEFAULT: a spending stop per run, from logged token counts
            status = "cost_cap"
            break
    log.write("run_end", status=status, answer=answer, usage=totals)
    log.close()
    return run_id, status


def run_round(round_dir, paper_text, out_dir, client_factory, allow_unclean=False, parallel=None):
    """Check the round, then start every run. Refuses a live round whose pre-registration is not committed."""
    facts, problems = core.check_round(round_dir, paper_text)
    _, prereg = core.load_round(round_dir)
    if not facts["clean"] and not allow_unclean:
        problems.append("the round folder is not committed and clean in git (rule 3: commit the pre-registration "
                        "before any run)")
    if problems:
        raise SystemExit("not ready to run:\n- " + "\n- ".join(problems))
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "round.json").write_text(json.dumps({
        "round_dir": str(round_dir), "prereg": prereg, **facts, "harness_sha256": harness_sha256(),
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
