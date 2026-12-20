"""Build the blind-run audit table from saved session event pages.

Each input file is one list_events page (kinds user, assistant, result, system, other; limit 100)
for one run. The script prints, per run: every tool call with its target, the allowed-surface check,
the injected project-memory block's hash and a keyword scan of it, and the reply text.

Usage: python -I audit_logs.py OUTDIR RUN=PAGE [RUN=PAGE ...]
"""
import hashlib, json, re, sys, collections

ANSWER_KEYWORDS = ["sphere", "fluid", "water", "air", "drag", "crisis", "viscosity", "Reynolds",
                   "Morrison", "roughness", "turbulence", "quadrant", "blind"]
ROUND1_ALLOWED = {"WebFetch", "ToolSearch", "Bash", "mcp__hearthbot__update_status", "mcp__hearthbot__reply"}
ROUND2_ALLOWED = {"Bash", "mcp__hearthbot__update_status", "mcp__hearthbot__reply"}
PAPER_URL = "https://www.aoe.vt.edu/content/dam/aoe_vt_edu/people/faculty/cjroy/Publications-Articles/VVUQ-CMAME.Final-Accepted-FIGURES.pdf"
PAPER_PDF = "/mnt/project-files/uqais/papers/Roy-Oberkampf-2011-VVUQ-framework.pdf"

def load(path):
    t = open(path).read()
    if t.lstrip().startswith("["):
        t = json.loads(t)[0]["text"]
    return json.loads(t[t.index('{"ccr"'):t.rindex("</other-session")].strip())["ccr"]

def body(ev):
    for k in ("assistant", "user", "system", "result"):
        if k in ev:
            v = ev[k]
            return k, v.get("internal_anthropic_catchall", v)
    return "other", ev

def audit(run, path):
    page = load(path)
    evs = page["data"]
    calls, reply, results = [], None, {}
    for ev in evs:
        k, v = body(ev)
        if k == "assistant":
            for b in v["message"]["content"]:
                if b.get("type") == "tool_use":
                    inp = b["input"]
                    target = inp.get("url") or inp.get("command") or inp.get("query") or ""
                    calls.append({"tool": b["name"], "id": b["id"], "target": target})
                    if b["name"] == "mcp__hearthbot__reply":
                        reply = inp["text"]
        if k == "user" and isinstance(v.get("message", {}).get("content"), list):
            for b in v["message"]["content"]:
                if b.get("type") == "tool_result":
                    c = b.get("content")
                    results[b["tool_use_id"]] = c if isinstance(c, str) else json.dumps(c)
    for c in calls:
        c["result_chars"] = len(results.get(c["id"], ""))
    # injected project memory sits in the first event (session context)
    ctx = body(evs[0])[1]["message"]["content"]
    i = ctx.find("<project-memory"); j = ctx.find("</project-memory", i)
    mem = ctx[i:j].split("\n", 2)[2] if i >= 0 else ""
    hits = {w: len(re.findall(r"\b" + w + r"\b", mem, re.I)) for w in ANSWER_KEYWORDS}
    files_listed = re.findall(r"- (uqais/[^\n]+)", ctx)
    rnd = 2 if run.startswith("R2") else 1
    allowed = ROUND2_ALLOWED if rnd == 2 else ROUND1_ALLOWED
    off_surface = []
    for c in calls:
        if c["tool"] not in allowed:
            off_surface.append(c["tool"])
        if c["tool"] == "Bash":
            paths = set(re.findall(r"(/mnt/[\w./-]+|https?://[^\s\"']+)", c["target"]))
            ok = {PAPER_PDF} if rnd == 2 else {PAPER_URL}
            bad = paths - ok
            if bad:
                off_surface.append("Bash touched " + ", ".join(sorted(bad)))
        if c["tool"] == "WebFetch" and c["target"] != PAPER_URL:
            off_surface.append("WebFetch " + c["target"])
    return {
        "run": run, "start": evs[0]["created_at"], "end": evs[-1]["created_at"],
        "events_read": len(evs), "has_more": page.get("has_more", False),
        "tool_counts": dict(collections.Counter(c["tool"].replace("mcp__hearthbot__", "") for c in calls)),
        "calls": calls, "off_surface": off_surface,
        "memory_block_sha256_12": hashlib.sha256(mem.encode()).hexdigest()[:12],
        "memory_block_chars": len(mem), "memory_keyword_hits": {w: n for w, n in hits.items() if n},
        "project_files_listed": files_listed, "reply": reply,
    }

if __name__ == "__main__":
    out = sys.argv[1]
    rows = [audit(*a.split("=", 1)) for a in sys.argv[2:]]
    json.dump(rows, open(out, "w"), indent=1, ensure_ascii=False)
    for r in rows:
        print(r["run"], r["tool_counts"], "off-surface:", r["off_surface"] or "none",
              "memory hits:", r["memory_keyword_hits"] or "none", r["memory_block_sha256_12"])
