"""The audit (rule 7), the blind scorer (rule 9) and the round report (rule 10).

The audit reads only the run logs, the committed round folder and the paper text. It rebuilds every request
the harness sent, checks its SHA-256, and checks that nothing reached the model except the brief, the tool
definitions and the results of the run's own tool calls.
"""
import json
import secrets
from collections import Counter
from datetime import datetime
from pathlib import Path

from . import core
from .core import cost
from .runner import shuffled

FORBIDDEN_PARAMS = ("system", "mcp_servers", "container", "metadata")
FAKE_MODELS = {"dry-run-fake", "fake-model"}


def audit_run(log_path, round_dir, prereg, pages):
    records = core.read_log(log_path)
    start = next(r for r in records if r["kind"] == "run_start")
    end = next((r for r in records if r["kind"] == "run_end"), None)
    brief = (Path(round_dir) / prereg["files"]["brief"]["path"]).read_text()
    allowed = list(prereg["allowed_tools"])
    void, notes = [], []

    if start["protocol_version"] != prereg["protocol_version"]:
        void.append(f"protocol version {start['protocol_version']} is not the round's {prereg['protocol_version']}")
    if start["brief_sha256"] != core.sha256_bytes(brief.encode()):
        void.append("the run's brief is not the committed brief")
    params = start["params"]
    for key in FORBIDDEN_PARAMS:
        if key in params:
            void.append(f"request carried {key}")
    sent_tools = [t.get("name") for t in params.get("tools", [])]
    if sent_tools != allowed:
        void.append(f"tools sent {sent_tools} are not the allowed list {allowed}")
    if core.sha256_bytes(core.canonical(params.get("tools", []))) != prereg.get("tool_definitions_sha256"):
        void.append("tool definitions differ from the pre-registered ones")
    if not start.get("prereg_clean"):
        notes.append("pre-registration was not committed and clean when the run started (dry run or --allow-unclean)")

    # Rebuild every request from the logged deltas and check each body hash.
    messages, hashes_ok, hashes_checked = [], True, 0
    expected_results = {}
    calls = []
    for r in records:
        if r["kind"] == "request":
            new = core.restore_pages(r["new_messages"], pages)
            for m in new:
                if not messages and m != {"role": "user", "content": brief}:
                    void.append("the first message is not exactly the brief")
                if messages and m["role"] == "user":
                    if not isinstance(m["content"], list) or any(b.get("type") != "tool_result" for b in m["content"]):
                        void.append(f"turn {r['turn']}: a user message other than tool results reached the model")
                    else:
                        for b in m["content"]:
                            if expected_results.get(b["tool_use_id"]) != b["content"]:
                                void.append(f"turn {r['turn']}: a tool result does not match the logged tool call")
            messages = messages + new
            body = {**params, "messages": messages}
            hashes_checked += 1
            if core.sha256_bytes(core.canonical(body)) != r["body_sha256"]:
                hashes_ok = False
        elif r["kind"] == "tool_call":
            calls.append(r)
        elif r["kind"] == "tool_result":
            result = r["result"]
            if isinstance(result, dict) and "paper_page" in result:
                page_text = pages[result["paper_page"] - 1]
                if core.sha256_bytes(page_text.encode()) != result["sha256"]:
                    void.append(f"logged page {result['paper_page']} hash does not match the paper text")
                result = page_text
            expected_results[r["tool_use_id"]] = result
    if not hashes_ok:
        void.append("a request rebuilt from the log does not match its logged SHA-256")

    remit_round = core.answer_format(prereg) == core.REMIT
    if remit_round:
        # The harness's REMIT check is a tool result the run saw: recompute each one from the logged
        # submission and the committed owner part, so a result the check would not give voids the run.
        owner = core.load_remit_owner(round_dir, prereg)
        logged = {r["tool_use_id"]: r for r in records if r["kind"] == "tool_result"}
        n = 0
        for c in calls:
            if c["name"] != core.SUBMIT or logged.get(c["tool_use_id"], {}).get("result", "").startswith("invalid input"):
                continue
            n += 1
            text, *_ = core.remit_submission(owner, c["input"], n, prereg["answer"]["max_submissions"],
                                            start["run_id"], prereg["run"]["model"], prereg["protocol_version"])
            if logged.get(c["tool_use_id"], {}).get("result") != text:
                void.append(f"submission {n}: the logged REMIT check result is not what the check gives")

    off_list = [c["name"] for c in calls if c["name"] not in allowed]
    if off_list:
        void.append(f"tool calls outside the allowed list: {sorted(set(off_list))}")
    results = {r["tool_use_id"]: r for r in records if r["kind"] == "tool_result"}
    pages_read = sorted({c["input"]["page"] for c in calls if c["name"] == "read_paper_page"
                         and not results.get(c["tool_use_id"], {}).get("is_error")})
    answer = (end or {}).get("answer") or {}
    quotes = [core.check_quote(q["text"], answer.get(f"quote_{q['section'].replace('.', '_')}", ""), pages, pages_read)
              | {"section": q["section"]} for q in prereg["quotes"]]
    read_ok = all(q["passed"] for q in quotes)

    sent_text = brief + json.dumps(params.get("tools", []), ensure_ascii=False) + "".join(
        r["result"] for r in records if r["kind"] == "tool_result" and isinstance(r["result"], str))
    responses = [r for r in records if r["kind"] == "response"]
    errors = [{k: r.get(k) for k in ("error_type", "message", "status_code", "request_id")}
              for r in records if r["kind"] == "error"]
    usage = (end or {}).get("usage") or {}
    ran = bool(responses)
    if not ran:
        notes.append("no model reply: the run never started, so it is neither valid nor void and is not scored")
    times = [r["t"] for r in records]
    minutes = (datetime.fromisoformat(times[-1]) - datetime.fromisoformat(times[0])).total_seconds() / 60
    return {
        "run": start["run_id"], "protocol_version": start["protocol_version"],
        "prereg_commit": start.get("prereg_commit"), "protocol_commit": start.get("protocol_commit"),
        "key_source": start.get("key_source"), "start": times[0], "end": times[-1], "minutes": round(minutes, 2),
        "models": sorted({r["response"].get("model") for r in responses if r["response"].get("model")}),
        "status": (end or {}).get("status", "no run_end (interrupted)"),
        "tool_calls": dict(Counter(c["name"] for c in calls)), "self_reported_tools": answer.get("tools_used"),
        "pages_read": pages_read, "self_reported_pages": answer.get("pages_read"),
        "quotes": quotes,
        "read_check": ("read the paper" if read_ok else "did not read the paper") if ran else "not run",
        "requests_rebuilt": hashes_checked, "request_hashes_match": hashes_ok,
        "leak_scan": core.leak_scan(sent_text, prereg.get("leak_scan_words", [])),
        "ran": ran, "replies": len(responses), "errors": errors,
        "valid": (not void) if ran else None, "verdict": ("valid" if not void else "VOID") if ran else "not run",
        "void_reasons": sorted(set(void)), "notes": notes, "usage": usage,
        "cost_usd": cost(usage, prereg["prices_usd_per_mtok"]),
        "has_answer": bool(answer.get("declaration")), "answer_source": answer.get("source"),
        "remit_check": answer.get("remit_check") if remit_round else None,
    }


def audit_round(out_dir, round_dir, paper_text):
    _, prereg = core.load_round(round_dir)
    pages = core.read_pages(paper_text)
    runs = [audit_run(p, round_dir, prereg, pages) for p in sorted((Path(out_dir) / "runs").glob("*.jsonl"))]
    (Path(out_dir) / "audit.json").write_text(json.dumps(runs, indent=2, ensure_ascii=False) + "\n")
    return runs


# ---------------------------------------------------------------- blind scorer

def scorer_schema(item_ids):
    return {"type": "object", "additionalProperties": False, "required": ["items", "additions", "brief_lacked"],
            "properties": {
                "items": {"type": "array", "items": {
                    "type": "object", "additionalProperties": False, "required": ["id", "verdict", "reason"],
                    "properties": {"id": {"type": "string", "enum": item_ids},
                                   "verdict": {"type": "string", "enum": ["Y", "N"]},
                                   "reason": {"type": "string"}}}},
                "additions": {"type": "array", "items": {"type": "string"}},
                "brief_lacked": {"type": "array", "items": {"type": "string"}}}}


def scorer_prompt(instructions, key, declaration):
    items = "\n".join(f"{i['id']}. {i['text']}" for i in key["items"])
    return f"{instructions.strip()}\n\nSCORING KEY\n{items}\n\nANSWER\n{declaration.strip()}\n"


def score_round(out_dir, round_dir, client, seed=None):
    """One fresh call per answer. The scorer sees the instructions, the key and the declaration only: no run
    id, round, version, quotes, pages or tool list. Answers go in shuffled order; the map back is written
    to a separate file the scorer never sees."""
    out_dir = Path(out_dir)
    _, prereg = core.load_round(round_dir)
    key = json.loads((Path(round_dir) / prereg["files"]["key"]["path"]).read_text())
    instructions = (Path(round_dir) / prereg["files"]["scorer"]["path"]).read_text()
    answers = []
    for path in sorted((out_dir / "runs").glob("*.jsonl")):
        end = next((r for r in core.read_log(path) if r["kind"] == "run_end"), None)
        decl = ((end or {}).get("answer") or {}).get("declaration")
        if decl:
            answers.append((path.stem, decl))
    order = shuffled(answers, seed if seed is not None else prereg["scorer"]["seed"])
    ids = [i["id"] for i in key["items"]]
    s = prereg["scorer"]
    log = core.RunLog(out_dir / "scorer.jsonl")
    log.write("scorer_start", model=s["model"], key_sha256=core.sha256_file(Path(round_dir) / prereg["files"]["key"]["path"]),
              instructions_sha256=core.sha256_bytes(instructions.encode()), answers=len(order),
              key_source=client.key_source)
    mapping, scores = {}, {}
    for run_id, decl in order:
        answer_id = "A-" + secrets.token_hex(4)
        mapping[answer_id] = run_id
        body = {"model": s["model"], "max_tokens": s["max_tokens"], "thinking": {"type": "adaptive"},
                "output_config": {"effort": s["effort"], "format": {"type": "json_schema", "schema": scorer_schema(ids)}},
                "messages": [{"role": "user", "content": scorer_prompt(instructions, key, decl)}]}
        log.write("request", answer_id=answer_id, body=body, body_sha256=core.sha256_bytes(core.canonical(body)))
        try:
            response = client.create(body)
        except Exception as err:
            log.write("error", answer_id=answer_id, error_type=type(err).__name__, message=str(err)[:2000])
            continue
        log.write("response", answer_id=answer_id, response=response)
        text = "".join(b.get("text", "") for b in response.get("content", []) if b.get("type") == "text")
        try:
            parsed = json.loads(text)
            scores[answer_id] = {"items": {i["id"]: i["verdict"] for i in parsed["items"]},
                                 "reasons": {i["id"]: i["reason"] for i in parsed["items"]},
                                 "additions": parsed.get("additions", []), "brief_lacked": parsed.get("brief_lacked", []),
                                 "usage": response.get("usage", {}), "model": response.get("model")}
        except (ValueError, KeyError, TypeError):
            log.write("parse_error", answer_id=answer_id, stop_reason=response.get("stop_reason"))
    log.close()
    (out_dir / "scoring-map.json").write_text(json.dumps(mapping, indent=2) + "\n")
    by_run = {mapping[a]: v for a, v in scores.items()}
    (out_dir / "scores.json").write_text(json.dumps(by_run, indent=2, ensure_ascii=False) + "\n")
    return by_run


# ---------------------------------------------------------------- report

def _yn(v):
    return v if v in ("Y", "N") else "-"


def report(out_dir, round_dir, paper_text, hand=None):
    """Writes results.json and results.md in the output folder. Returns the Markdown."""
    out_dir = Path(out_dir)
    _, prereg = core.load_round(round_dir)
    key = json.loads((Path(round_dir) / prereg["files"]["key"]["path"]).read_text())
    runs = audit_round(out_dir, round_dir, paper_text)
    scores = json.loads((out_dir / "scores.json").read_text()) if (out_dir / "scores.json").exists() else {}
    hand = hand or {}
    ids = [i["id"] for i in key["items"]]
    price = prereg["prices_usd_per_mtok"]
    scorer_usage = Counter()
    for v in scores.values():
        scorer_usage.update({k: v for k, v in (v.get("usage") or {}).items() if isinstance(v, int)})
    run_cost = round(sum(r["cost_usd"] for r in runs), 4)
    scorer_cost = cost(dict(scorer_usage), price)
    disagreements = [{"run": run, "item": i, "scorer": scores.get(run, {}).get("items", {}).get(i), "hand": verdict}
                     for run, items in hand.items() for i, verdict in items.items()
                     if scores.get(run, {}).get("items", {}).get(i) not in (None, verdict)]
    remit_round = core.answer_format(prereg) == core.REMIT

    def remit_passed(r):
        return bool((r.get("remit_check") or {}).get("passed"))

    def counted(r):
        """v0.5: an answer whose REMIT fails the check is scored as failed (every item N). The scorer's own
        reading is kept in scores.json and listed below, never in the totals."""
        items = scores.get(r["run"], {}).get("items", {})
        if remit_round and not remit_passed(r):
            return {i: "N" for i in items} if items else {}
        return items

    totals = {i: sum(1 for r in runs if counted(r).get(i) == "Y") for i in ids}
    scored = sum(1 for r in runs if r["run"] in scores)
    ran = sum(1 for r in runs if r["ran"])
    status = "not run" if ran == 0 else ("complete" if ran == len(runs) else "partial")
    round_info = json.loads((out_dir / "round.json").read_text()) if (out_dir / "round.json").exists() else {}
    attempts = round_info.get("earlier_attempts_without_reply", [])
    result = {"round_id": prereg["round_id"], "protocol_version": prereg["protocol_version"],
              "round_status": status, "runs_with_reply": ran, "earlier_attempts_without_reply": attempts,
              "prereg_commit": runs[0]["prereg_commit"] if runs else None, "runs": runs, "scores": scores,
              "item_totals": totals, "scored_runs": scored, "hand_disagreements": disagreements,
              "remit": ({"passed": sum(1 for r in runs if remit_passed(r)),
                         "first_submission_passed": sum(1 for r in runs if (r.get("remit_check") or {}).get(
                             "first_submission_passed")),
                         "runs": len(runs)} if remit_round else None),
              "cost_usd": {"runs": run_cost, "scorer": scorer_cost, "round": round(run_cost + scorer_cost, 4)}}
    (out_dir / "results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")

    L = [f"# Blind declaration round {prereg['round_id']}: {prereg['example']} (protocol {prereg['protocol_version']})", "",
         f"Pre-registration commit: `{result['prereg_commit']}`. Model requested: `{prereg['run']['model']}`. "
         f"Runs: {len(runs)}. Scored: {scored}. Protocol file commit: `{runs[0]['protocol_commit'] if runs else None}`.", ""]
    if status == "not run":
        L += ["**NOT RUN. No run got a model reply, so this is not a round: nothing was scored and no verdict is "
              "given. No model saw the brief. The pre-registration is unchanged, so the round can run again under "
              "it with the same command; this attempt's logs move to attempts/ and the next report lists it.**", "",
              "What failed:", ""]
        for r in runs:
            e = (r["errors"] or [{}])[-1]
            L.append(f"- {r['run']}: {e.get('error_type', r['status'])}"
                     + (f" (HTTP {e['status_code']})" if e.get("status_code") else "")
                     + (f": {e['message']}" if e.get("message") else ""))
        L.append("")
    elif status == "partial":
        L += [f"**PARTIAL: {len(runs) - ran} of {len(runs)} runs got no model reply and are marked not run; "
              "they are not scored and the item totals are out of the runs that were scored.**", ""]
    if attempts:
        L += [f"Earlier attempts in this folder in which no run got a model reply, kept in {', '.join(attempts)}.", ""]
    if any(set(r["models"]) & FAKE_MODELS for r in runs):
        L += ["**DRY RUN: a scripted fake model answered. No API call was made; the tokens and cost below are not real, "
              "and the scores say nothing about any model.**", ""]
    if remit_round:
        rm = result["remit"]
        L += [f"REMIT check (uofa_cli.remit): {rm['passed']} of {rm['runs']} runs passed; "
              f"{rm['first_submission_passed']} passed on the first submission. A run whose REMIT fails is scored "
              "as failed: every item N in the table and totals below.", ""]
    remit_head = " REMIT |" if remit_round else ""
    L += [
         "## Per run", "",
         "| Run | Start (UTC) | Minutes | Model | Status | Tool calls | Pages read | Read check | Valid |" + remit_head
         + " " + " | ".join(ids) + " | Total |",
         "|" + "---|" * (9 + (1 if remit_round else 0) + len(ids) + 1)]
    for r in runs:
        items = counted(r)
        calls = ", ".join(f"{k} {v}" for k, v in sorted(r["tool_calls"].items()))
        rc = r.get("remit_check") or {}
        remit_cell = (f" {'pass' if rc.get('passed') else 'FAIL'} ({rc.get('submissions', 0)} submitted) |"
                      if remit_round else "")
        L.append(f"| {r['run']} | {r['start'][:19]} | {r['minutes']} | {', '.join(r['models'])} | {r['status']} | {calls} | "
                 f"{len(r['pages_read'])} | {r['read_check']} | {r['verdict']} |{remit_cell} "
                 + " | ".join(_yn(items.get(i)) for i in ids) + f" | {sum(1 for i in ids if items.get(i) == 'Y')} |")
    if remit_round:
        failed = [r for r in runs if r["ran"] and not remit_passed(r)]
        if failed:
            L += ["", "## REMIT check failures (scored as failed)", ""]
            for r in failed:
                rc = r.get("remit_check") or {}
                errs = [f for f in rc.get("findings", []) if f["severity"] == "error"]
                own = scores.get(r["run"], {}).get("items", {})
                L.append(f"- {r['run']}: {len(errs)} error(s) on its last submission: "
                         + "; ".join(f"{f['code']} {f['path']}" for f in errs[:8])
                         + (f". The scorer's own reading, not counted: {sum(1 for v in own.values() if v == 'Y')} Y."
                            if own else "."))
    L += ["", "## Item totals (blind scorer)", "", "| Item | Runs scoring Y |", "|---|---|"]
    for i in key["items"]:
        L.append(f"| {i['id']} {i['text']} | {totals[i['id']]}/{scored} |")
    L += ["", "## Audit", ""]
    for r in runs:
        reasons = "; ".join(r["void_reasons"]) or "none"
        q = "; ".join(f"{x['section']}: {'match' if x['matches_key'] else 'no match'}, page {x['page']} "
                      f"{'read' if x['page_read'] else 'not read'}" for x in r["quotes"])
        if not r["ran"]:
            e = (r["errors"] or [{}])[-1]
            L.append(f"- {r['run']}: not run, no model reply. Error: {e.get('error_type', r['status'])}: "
                     f"{e.get('message', 'none logged')}. Key source: {r['key_source']}.")
            continue
        L.append(f"- {r['run']}: {r['verdict']} (void reasons: {reasons}). Quotes: {q}. "
                 f"Requests rebuilt and hash-checked: {r['requests_rebuilt']} ({'all match' if r['request_hashes_match'] else 'MISMATCH'}). "
                 f"Tools used: {r['tool_calls']}; allowed: {prereg['allowed_tools']}. Self-reported: {r['self_reported_tools']!r}. "
                 f"Leak scan of what the run was sent: {r['leak_scan'] or 'no hits'}. Key source: {r['key_source']}."
                 + (" Notes: " + "; ".join(r["notes"]) if r["notes"] else ""))
    adds = Counter(a for v in scores.values() for a in v.get("additions", []))
    lacked = Counter(a for v in scores.values() for a in v.get("brief_lacked", []))
    L += ["", "## Additions beyond the key (scorer's list, reported, not scored)", ""]
    L += [f"- {a} ({n})" for a, n in adds.most_common()] or ["- none listed"]
    L += ["", "## What the runs said the brief lacked (scorer's list)", ""]
    L += [f"- {a} ({n})" for a, n in lacked.most_common()] or ["- none listed"]
    if hand:
        L += ["", "## Scorer against hand score", ""]
        L += [f"- {d['run']} item {d['item']}: scorer {d['scorer']}, hand {d['hand']}" for d in disagreements] \
            or ["- no disagreements"]
    tokens = Counter()
    for r in runs:
        tokens.update(r["usage"])
    L += ["", "## Cost", "",
          f"Runs: ${run_cost:.2f}. Scorer: ${scorer_cost:.2f}. Round: ${run_cost + scorer_cost:.2f}. "
          f"From logged token counts at the pre-registered prices {price} per million tokens. "
          f"Run tokens: {dict(tokens)}.", ""]
    md = "\n".join(L)
    (out_dir / "results.md").write_text(md)
    return md


def comparison(round_dir, results):
    """Rounds 1 and 2 next to this round, by item, from prior_rounds.json in the round folder."""
    prior = json.loads((Path(round_dir) / "prior_rounds.json").read_text())
    _, prereg = core.load_round(round_dir)
    key = json.loads((Path(round_dir) / prereg["files"]["key"]["path"]).read_text())
    heads = [f"{p['round']} ({p['protocol_version']})" for p in prior["rounds"]]
    this = f"{results['round_id']} ({results['protocol_version']})"
    L = [f"| Item | " + " | ".join(heads) + f" | {this} |", "|---|" + "---|" * (len(heads) + 1)]
    for item in key["items"]:
        cells = [f"{p['items'][item['id']]}/{p['runs']}" for p in prior["rounds"]]
        L.append(f"| {item['id']} {item['text']} | " + " | ".join(cells)
                 + f" | {results['item_totals'][item['id']]}/{results['scored_runs']} |")
    return "\n".join(L), prior.get("note", "")
