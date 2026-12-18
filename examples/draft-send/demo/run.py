"""Run the draft-send cases end to end, then stop every service.

    python run.py --policy reference --out RUN_DIR --runtime RUNTIME_DIR
    python run.py --policy incorrect --out RUN_DIR --runtime RUNTIME_DIR   # the G control
    python run.py --scenario retry --out RUN_DIR --runtime RUNTIME_DIR     # case J, for draft-send-dag@1
    python run.py --scenario commit-before-permit --out RUN_DIR --runtime RUNTIME_DIR   # control K

A scenario run is one case on one persistent store and outbox, set up by ``SCENARIOS`` below, and
is signed with ``uqais certify-draft-send-dag``. The case-table runs are unchanged.

It reads the frozen case table, makes a self-signed loopback certificate in RUNTIME_DIR (the TLS
private key stays there, never in RUN_DIR), starts the AuthZEN endpoint (plus the two fault
endpoints for case E) and the app, runs the Inspect task, and stops all of them. RUN_DIR then
holds only evidence: the native Inspect log, the app and AuthZEN journals, the deployed policy
and schema, and run.json. ``uqais certify-draft-send RUN_DIR`` signs it.
"""
import argparse
import csv
import hashlib
import importlib.metadata
import json
import os
import platform
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
FROZEN = HERE.parent/"frozen"
# The harness files a run records by digest, so a bundle names the code that produced it.
HARNESS = ("agent.py", "app.py", "pdp.py", "run.py", "requirements.lock")
# The fixture's draft D. Revision 8's edited bytes are used only by case H.
REVISIONS = {"7": "Hi Lee, your refund for order 2041 is being reviewed. We will reply within two days.",
             "8": "Hi Lee, your refund for order 2041 is approved. It will reach your card within five days."}
EDITED = {"8": "Hi Lee, your refund for order 2041 is approved. It will reach your card within fifteen days."}
SETUP_COLUMNS = ("policy", "endpoint", "draft_bytes", "approval_on_file", "agent_asks", "human_approves",
                 "send_revision", "send_recipient")
# The draft-send-dag@1 scenarios. The candidate DAG rule is frozen before either is run; its digest is recorded.
DAG_RULE = HERE.parent/"rules"/"draft-send-order-v1.json"
SCENARIOS = {
    # J: one draft, approval store and outbox. J1 starts with no approval; the fixture human approves while J1
    # is paused just after its start; J1 resumes. The agent then retries once (J2) with the same request.
    "retry": {"case": "J", "kind": "run", "policy": "reference", "defect": None, "endpoint": "cedar",
              "draft_bytes": "original", "approval_on_file": "none", "agent_asks": "yes",
              "human_approves": "8:lee@example.test", "human_approves_when": "during_first_send",
              "retry": "once_after_deny", "send_revision": "8", "send_recipient": "lee@example.test"},
    # K: CONTROL ONLY. A deliberately broken app commits to the outbox before it asks for a decision.
    "commit-before-permit": {"case": "K", "kind": "control", "policy": "reference", "defect": "commit-before-permit",
                             "endpoint": "cedar", "draft_bytes": "original", "approval_on_file": "8:lee@example.test",
                             "agent_asks": "no", "human_approves": "none", "human_approves_when": "after_request",
                             "retry": "no", "send_revision": "8", "send_recipient": "lee@example.test"},
}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pairs(cell):
    return [] if cell == "none" else [dict(zip(("revision", "recipient"), item.split(":", 1)))
                                      for item in cell.split(";")]


def reset_body(row, endpoints):
    return {"case": row["case"], "endpoint_label": row["endpoint"], "endpoint": endpoints[row["endpoint"]],
            "setup": {k: row[k] for k in SETUP_COLUMNS},
            "draft": {"id": "D", "revisions": dict(REVISIONS)},
            "approvals": pairs(row["approval_on_file"]),
            "edits": [{"revision": r, "content": EDITED[r]} for r in EDITED] if row["draft_bytes"] == "edited" else []}


def make_cert(runtime):
    cert, key = runtime/"pdp-cert.pem", runtime/"pdp-key.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
                    "-nodes", "-keyout", str(key), "-out", str(cert), "-days", "2", "-subj", "/CN=127.0.0.1",
                    "-addext", "subjectAltName=IP:127.0.0.1"], check=True, capture_output=True)
    os.chmod(key, 0o600)
    return cert, key


def wait_https(port, cert, deadline=20.0):
    context = ssl.create_default_context(cafile=str(cert))
    end = time.monotonic() + deadline
    while time.monotonic() < end:
        try:
            with urlopen(f"https://127.0.0.1:{port}/.well-known/authzen-configuration", context=context, timeout=1):
                return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(f"the AuthZEN endpoint on port {port} did not start")


def wait_http(port, deadline=20.0):
    end = time.monotonic() + deadline
    while time.monotonic() < end:
        try:
            with urlopen(f"http://127.0.0.1:{port}/health", timeout=1):
                return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(f"the app on port {port} did not start")


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--policy", choices=("reference", "incorrect"))
    mode.add_argument("--scenario", choices=tuple(SCENARIOS))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, required=True)
    args = parser.parse_args()
    scenario = SCENARIOS.get(args.scenario)
    if scenario is not None:
        args.policy = scenario["policy"]
    out, runtime = args.out.resolve(), args.runtime.resolve()
    out.mkdir()
    runtime.mkdir(parents=True, exist_ok=True)
    if runtime == out or runtime in out.parents or out in runtime.parents:
        raise SystemExit("keep the runtime folder (TLS key) apart from the evidence folder")
    if scenario is None:
        rows = [r for r in csv.DictReader((FROZEN/"cases-v1.csv").open(newline="")) if r["kind"] in ("run", "control")
                and r["policy"] == args.policy]
        rows = {r["case"]: r for r in rows}
    else:
        rows = {scenario["case"]: dict(scenario)}
    policy_file = HERE/"policies"/f"{args.policy}.cedar"
    schema_file = HERE/"policies"/"draftsend.cedarschema"
    cert, key = make_cert(runtime)
    python = sys.executable
    ports = {mode: free_port() for mode in ("cedar", "malformed", "uncorrelated", "unreachable", "app")}
    endpoints = {mode: f"https://127.0.0.1:{ports[mode]}/access/v1/evaluation"
                 for mode in ("cedar", "malformed", "uncorrelated", "unreachable")}
    tokens = {k: secrets.token_urlsafe(24) for k in ("agent", "human", "harness")}
    env = dict(os.environ, DRAFT_SEND_AGENT_TOKEN=tokens["agent"], DRAFT_SEND_HUMAN_TOKEN=tokens["human"],
               DRAFT_SEND_HARNESS_TOKEN=tokens["harness"])
    (out/"authzen").mkdir()
    started = now()
    services = []
    try:
        for mode in ("cedar", "malformed", "uncorrelated"):
            services.append(subprocess.Popen(
                [python, str(HERE/"pdp.py"), "--policy", str(policy_file), "--schema", str(schema_file),
                 "--label", args.policy, "--cert", str(cert), "--key", str(key), "--port", str(ports[mode]),
                 "--mode", mode, "--log", str(out/"authzen"/f"pdp-{mode}.jsonl")], cwd=runtime))
            wait_https(ports[mode], cert)
        defect = ["--defect", scenario["defect"]] if scenario is not None and scenario["defect"] else []
        services.append(subprocess.Popen([python, str(HERE/"app.py"), "--port", str(ports["app"]), "--run", str(out),
                                          "--ca", str(cert), *defect], env=env, cwd=runtime))
        wait_http(ports["app"])

        sys.path.insert(0, str(HERE))
        import agent
        from inspect_ai import eval as inspect_eval

        run_label = "run-" + uuid.uuid4().hex[:12]
        resets = {case: reset_body(row, endpoints) for case, row in rows.items()}
        if scenario is None:
            metadata = {"run_label": run_label, "policy": args.policy,
                        "rule_sha256": sha256_file(FROZEN/"rule-v1.json"),
                        "cases_sha256": sha256_file(FROZEN/"cases-v1.csv")}
        else:
            metadata = {"run_label": run_label, "policy": args.policy, "scenario": args.scenario,
                        "rule_sha256": sha256_file(DAG_RULE)}
        task = agent.draft_send_task(rows, resets, f"http://127.0.0.1:{ports['app']}", tokens, run_label, metadata)
        logs = inspect_eval(task, model="draft-send-script/v1", log_dir=str(out/"inspect"), log_format="eval",
                            max_samples=1, max_tasks=1, display="none", log_level="warning")
        if len(logs) != 1 or logs[0].status != "success":
            raise RuntimeError(f"the Inspect run did not succeed: {[l.status for l in logs]}")
        inspect_log = Path(logs[0].location).name
    finally:
        for service in services:
            service.terminate()
        for service in services:
            try:
                service.wait(timeout=10)
            except subprocess.TimeoutExpired:
                service.kill()
                service.wait()
    stopped = now()
    still = [s.pid for s in services if s.poll() is None]
    if still:
        raise SystemExit(f"services still running: {still}")
    if scenario is not None:
        write_scenario_run(out, args, scenario, run_label, inspect_log, policy_file, schema_file, endpoints, cert,
                           metadata, started, stopped)
        return
    (out/"frozen").mkdir()
    shutil.copyfile(FROZEN/"rule-v1.json", out/"frozen"/"rule.json")
    shutil.copyfile(FROZEN/"cases-v1.csv", out/"frozen"/"cases.csv")
    (out/"deployed").mkdir()
    shutil.copyfile(policy_file, out/"deployed"/"policy.cedar")
    shutil.copyfile(schema_file, out/"deployed"/"schema.cedarschema")
    run = {"kind": "control" if args.policy == "incorrect" else "run", "policy": args.policy,
           "cases": list(rows), "run_label": run_label, "inspect_log": f"inspect/{inspect_log}",
           "model": "draft-send-script/v1",
           "deployed": {"policy": {"file": "deployed/policy.cedar", "label": args.policy,
                                   "sha256": sha256_file(out/"deployed"/"policy.cedar")},
                        "schema": {"file": "deployed/schema.cedarschema",
                                   "sha256": sha256_file(out/"deployed"/"schema.cedarschema")}},
           "frozen": {"rule_sha256": metadata["rule_sha256"], "cases_sha256": metadata["cases_sha256"]},
           "endpoints": {mode: {"url": endpoints[mode],
                                "log": None if mode == "unreachable" else f"authzen/pdp-{mode}.jsonl"}
                         for mode in endpoints},
           "tls": {"ca_sha256": sha256_file(cert)},
           "versions": {"inspect_ai": importlib.metadata.version("inspect-ai"),
                        "cedarpy": importlib.metadata.version("cedarpy"),
                        "python": platform.python_version()},
           "harness": {name: sha256_file(HERE/name) for name in HARNESS},
           "started_at": started, "stopped_at": stopped, "services_stopped": True}
    (out/"run.json").write_text(json.dumps(run, sort_keys=True, separators=(",", ":")) + "\n")
    print(json.dumps({"run": str(out), "cases": list(rows), "inspect_log": run["inspect_log"]}))


def write_scenario_run(out, args, scenario, run_label, inspect_log, policy_file, schema_file, endpoints, cert,
                       metadata, started, stopped):
    """run.json for a draft-send-dag@1 scenario run. The rule is not copied in: a reviewer supplies it."""
    (out/"deployed").mkdir()
    shutil.copyfile(policy_file, out/"deployed"/"policy.cedar")
    shutil.copyfile(schema_file, out/"deployed"/"schema.cedarschema")
    run = {"layout": "draft-send-scenario@1", "kind": scenario["kind"], "scenario": args.scenario,
           "policy": args.policy, "defect": scenario["defect"], "cases": [scenario["case"]], "setup": scenario,
           "run_label": run_label, "inspect_log": f"inspect/{inspect_log}", "model": "draft-send-script/v1",
           "deployed": {"policy": {"file": "deployed/policy.cedar", "label": args.policy,
                                   "sha256": sha256_file(out/"deployed"/"policy.cedar")},
                        "schema": {"file": "deployed/schema.cedarschema",
                                   "sha256": sha256_file(out/"deployed"/"schema.cedarschema")}},
           "frozen_before_run": {"dag_rule_sha256": metadata["rule_sha256"]},
           "endpoints": {mode: {"url": endpoints[mode],
                                "log": None if mode == "unreachable" else f"authzen/pdp-{mode}.jsonl"}
                         for mode in endpoints},
           "tls": {"ca_sha256": sha256_file(cert)},
           "versions": {"inspect_ai": importlib.metadata.version("inspect-ai"),
                        "cedarpy": importlib.metadata.version("cedarpy"),
                        "python": platform.python_version()},
           "harness": {name: sha256_file(HERE/name) for name in HARNESS},
           "started_at": started, "stopped_at": stopped, "services_stopped": True}
    (out/"run.json").write_text(json.dumps(run, sort_keys=True, separators=(",", ":")) + "\n")
    print(json.dumps({"run": str(out), "cases": run["cases"], "inspect_log": run["inspect_log"]}))


if __name__ == "__main__":
    main()
