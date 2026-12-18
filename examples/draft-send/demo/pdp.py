"""A local AuthZEN 1.0 policy decision point (PDP) on loopback HTTPS, backed by Cedar.

It serves only the single Access Evaluation endpoint, POST /access/v1/evaluation (AuthZEN 1.0
sections 6 and 10.1), and the metadata document at /.well-known/authzen-configuration. Draft
profiles (MCP, approvals) are not implemented. Each request is mapped to one Cedar request and
evaluated against the pinned policy and schema. An explicit denial is HTTP 200 with
{"decision": false}. The request's X-Request-ID is echoed (section 10.1.3).

Two fault modes exist only for case E: ``malformed`` answers with a decision that is not a
boolean, and ``uncorrelated`` answers with a different X-Request-ID. Both still evaluate Cedar,
so the log shows what a usable answer would have been. An unreachable endpoint needs no server.

Every request is logged, one JSON line each, to --log. The log is evidence, so it records the
exact request and response bodies, the policy and schema digests and Cedar's own diagnostics.

    python pdp.py --policy P.cedar --schema S.cedarschema --label reference --cert C --key K \\
        --port N --mode cedar --log pdp.jsonl
"""
import argparse
import hashlib
import json
import os
import ssl
import sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer

import cedarpy

PATH = "/access/v1/evaluation"
METADATA = "/.well-known/authzen-configuration"
UNRELATED_ID = "authz-unrelated-0001"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def dump(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


class BadRequest(ValueError):
    pass


def _entity(obj, name):
    if not isinstance(obj, dict):
        raise BadRequest(f"{name} must be an object")
    for key in ("type", "id"):
        if not isinstance(obj.get(key), str) or not obj[key]:
            raise BadRequest(f"{name}.{key} is required")
    props = obj.get("properties", {})
    if not isinstance(props, dict):
        raise BadRequest(f"{name}.properties must be an object")
    return obj["type"], obj["id"], props


def to_cedar(body):
    """One AuthZEN evaluation request as a Cedar request and entity list."""
    if not isinstance(body, dict):
        raise BadRequest("the request must be a JSON object")
    s_type, s_id, _ = _entity(body.get("subject"), "subject")
    r_type, r_id, r_props = _entity(body.get("resource"), "resource")
    action = body.get("action")
    if not isinstance(action, dict) or not isinstance(action.get("name"), str) or not action["name"]:
        raise BadRequest("action.name is required")
    context = body.get("context", {})
    if not isinstance(context, dict):
        raise BadRequest("context must be an object")
    types = {"agent": "DraftSend::Agent", "draft": "DraftSend::Draft"}
    principal = {"type": types.get(s_type, "Unknown::" + s_type), "id": s_id}
    resource = {"type": types.get(r_type, "Unknown::" + r_type), "id": r_id}
    attrs = {"draft_id": r_id}
    attrs.update({k: r_props[k] for k in ("revision", "digest", "recipient") if k in r_props})
    request = {"principal": principal, "action": {"type": "DraftSend::Action", "id": action["name"]},
               "resource": resource, "context": context}
    entities = [{"uid": {"__entity": principal}, "attrs": {}, "parents": []},
                {"uid": {"__entity": resource}, "attrs": attrs, "parents": []}]
    return request, entities


class Pdp:
    def __init__(self, policy_file, schema_file, label, mode, log):
        self.policy_text = open(policy_file, encoding="utf-8").read()
        self.schema_text = open(schema_file, encoding="utf-8").read()
        checked = cedarpy.validate_policies(self.policy_text, self.schema_text)
        if not checked.validation_passed:
            raise SystemExit(f"policy refused by the schema: {[str(e) for e in checked.errors]}")
        self.policies = cedarpy.PolicySet.from_str(self.policy_text)
        static = json.loads(cedarpy.policies_to_json_str(self.policy_text))["staticPolicies"]
        self.annotations = {pid: p.get("annotations", {}) for pid, p in static.items()}
        self.policy = {"label": label, "sha256": sha256(self.policy_text.encode("utf-8"))}
        self.schema_sha256 = sha256(self.schema_text.encode("utf-8"))
        self.mode = mode
        self.log = open(log, "a", encoding="utf-8")

    def evaluate(self, request, entities):
        result = cedarpy.is_authorized(request, self.policies, entities, schema=self.schema_text)
        ids = list(result.diagnostics.reasons)
        named = [self.annotations.get(i, {}).get("id", i) for i in ids]
        reasons = [self.annotations[i]["reason"] for i in ids if "reason" in self.annotations.get(i, {})]
        return {"decision": "Allow" if result.decision == cedarpy.Decision.Allow else "Deny",
                "policies": named, "reasons": reasons,
                "errors": [str(e) for e in result.diagnostics.errors]}

    def record(self, entry):
        self.log.write(dump(entry) + "\n")
        self.log.flush()
        os.fsync(self.log.fileno())


class Handler(BaseHTTPRequestHandler):
    server_version = "draft-send-pdp/1"
    sys_version = ""

    def log_message(self, *args):
        pass

    def _send(self, status, body, content_type, request_id):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        if request_id is not None:
            self.send_header("X-Request-ID", request_id)
        self.end_headers()
        self.wfile.write(data)
        return {"status": status, "headers": {"Content-Type": content_type, "X-Request-ID": request_id},
                "body": body}

    def do_GET(self):
        if self.path != METADATA:
            self._send(404, "Not Found", "text/plain", None)
            return
        host, port = self.server.server_address[:2]
        self._send(200, dump({"policy_decision_point": f"https://{host}:{port}",
                              "access_evaluation_endpoint": f"https://{host}:{port}{PATH}"}),
                   "application/json", None)

    def do_POST(self):
        pdp = self.server.pdp
        received = now()
        request_id = self.headers.get("X-Request-ID")
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        text = raw.decode("utf-8", errors="replace")
        entry = {"endpoint": pdp.mode, "policy": pdp.policy, "schema_sha256": pdp.schema_sha256,
                 "request_id": request_id, "received_at": received,
                 "request": {"path": self.path, "content_type": self.headers.get("Content-Type"),
                             "body_sha256": sha256(raw), "body": text},
                 "cedar": None, "result": None}
        if self.path != PATH:
            entry["response"] = self._send(404, "Not Found", "text/plain", request_id)
        elif (self.headers.get("Content-Type") or "").split(";")[0].strip() != "application/json":
            entry["response"] = self._send(400, "Content-Type must be application/json", "text/plain", request_id)
        else:
            try:
                request, entities = to_cedar(json.loads(text))
            except (ValueError, BadRequest) as exc:
                entry["response"] = self._send(400, f"Bad Request: {exc}", "text/plain", request_id)
            else:
                entry["cedar"] = {"request": request, "entities": entities}
                try:
                    result = pdp.evaluate(request, entities)
                except Exception as exc:  # the PDP answers 500; the application must then fail closed
                    entry["result"] = {"exception": f"{type(exc).__name__}: {exc}"}
                    entry["response"] = self._send(500, "Internal Error", "text/plain", request_id)
                else:
                    entry["result"] = result
                    allowed = result["decision"] == "Allow"
                    answer = {"decision": allowed}
                    if result["policies"]:
                        why = {"policy": result["policies"][0]}
                        if not allowed and result["reasons"]:
                            why["reason"] = result["reasons"][0]
                        answer["context"] = {"reason_admin": why}
                    echo = request_id
                    if pdp.mode == "malformed":
                        answer["decision"] = "permit" if allowed else "deny"
                    elif pdp.mode == "uncorrelated":
                        echo = UNRELATED_ID
                    entry["response"] = self._send(200, dump(answer), "application/json", echo)
        entry["responded_at"] = now()
        pdp.record(entry)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--policy", required=True)
    parser.add_argument("--schema", required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--cert", required=True)
    parser.add_argument("--key", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--mode", choices=("cedar", "malformed", "uncorrelated"), default="cedar")
    parser.add_argument("--log", required=True)
    args = parser.parse_args()
    server = HTTPServer(("127.0.0.1", args.port), Handler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(args.cert, args.key)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    server.pdp = Pdp(args.policy, args.schema, args.label, args.mode, args.log)
    print(f"ready {args.mode} https://127.0.0.1:{args.port}{PATH}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    sys.exit(0)


if __name__ == "__main__":
    main()
