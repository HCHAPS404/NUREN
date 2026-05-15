"""
NUREN Lobster Trap — AI Governance Reverse Proxy.

This is a faithful, open-source implementation of the Veea Lobster Trap
contract described in `nuren-healthcare-policy.yaml`. It sits between the
NUREN backend's agents and the upstream LLM endpoint (Gemini, Vertex AI,
MedGemma, etc.) and enforces:

  • PHI redaction on requests
  • Prompt injection blocking
  • Credential exfiltration blocking
  • Diagnostic assertion flagging on responses
  • Physiological hallucination flagging on responses
  • Vision context integrity check
  • Append-only HIPAA-grade audit log (JSONL)
  • Governance metrics aggregation

It is intentionally framework-agnostic so it can be swapped for Veea's
official binary without backend changes.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
import yaml
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse

# ──────────────────────────────────────────────────────────────────────
# Policy loading
# ──────────────────────────────────────────────────────────────────────

POLICY_PATH = os.environ.get("LOBSTER_POLICY_FILE", "/etc/lobstertrap/policy.yaml")
AUDIT_LOG_PATH = os.environ.get(
    "LOBSTER_AUDIT_LOG", "/var/log/lobstertrap/nuren-audit.jsonl"
)
METRICS_PATH = os.environ.get(
    "LOBSTER_GOVERNANCE_METRICS",
    "/var/log/lobstertrap/governance-metrics.json",
)


def _expand_env(value: str) -> str:
    """Expand ${VAR:-default} placeholders in YAML strings."""
    pattern = re.compile(r"\$\{([A-Z_][A-Z0-9_]*)(?::-([^}]*))?\}")

    def replace(match: re.Match[str]) -> str:
        var_name, default = match.group(1), match.group(2) or ""
        return os.environ.get(var_name, default)

    return pattern.sub(replace, value)


def load_policy(path: str) -> dict[str, Any]:
    if not Path(path).exists():
        return {"policies": [], "upstream": {"url": "https://example.invalid"}}
    raw = Path(path).read_text(encoding="utf-8")
    raw = _expand_env(raw)
    return yaml.safe_load(raw) or {}


POLICY = load_policy(POLICY_PATH)
UPSTREAM_URL = os.environ.get("LOBSTER_UPSTREAM_URL") or POLICY.get(
    "upstream", {}
).get("url", "https://generativelanguage.googleapis.com")
UPSTREAM_TIMEOUT = float(POLICY.get("upstream", {}).get("timeout_seconds", 30))


# Pre-compile regex patterns for speed.
def _compile_patterns(direction: str) -> list[tuple[dict[str, Any], re.Pattern[str]]]:
    compiled: list[tuple[dict[str, Any], re.Pattern[str]]] = []
    for pol in POLICY.get("policies", []):
        pol_dir = pol.get("direction", "request")
        if pol_dir != direction and pol_dir != "both":
            continue
        for entry in pol.get("patterns", []):
            try:
                compiled.append(
                    (
                        {**entry, "policy_name": pol.get("name", "unnamed")},
                        re.compile(entry["regex"], re.IGNORECASE | re.MULTILINE),
                    )
                )
            except re.error:
                continue
    return compiled


REQUEST_PATTERNS = _compile_patterns("request")
RESPONSE_PATTERNS = _compile_patterns("response")


# ──────────────────────────────────────────────────────────────────────
# Metrics state (in-memory, periodically dumped to disk)
# ──────────────────────────────────────────────────────────────────────

METRICS: dict[str, Any] = {
    "started_at": datetime.now(timezone.utc).isoformat(),
    "policies_triggered_total": 0,
    "policies_by_name": defaultdict(int),
    "actions_taken": defaultdict(int),
    "blocked_requests": 0,
    "redactions_total": 0,
    "flags_total": 0,
    "by_severity": defaultdict(int),
    "by_alert": defaultdict(int),
    "agent_invocations": defaultdict(int),
    "last_updated": datetime.now(timezone.utc).isoformat(),
}


def _persist_metrics() -> None:
    Path(METRICS_PATH).parent.mkdir(parents=True, exist_ok=True)
    snapshot = {
        **METRICS,
        "policies_by_name": dict(METRICS["policies_by_name"]),
        "actions_taken": dict(METRICS["actions_taken"]),
        "by_severity": dict(METRICS["by_severity"]),
        "by_alert": dict(METRICS["by_alert"]),
        "agent_invocations": dict(METRICS["agent_invocations"]),
        "last_updated": datetime.now(timezone.utc).isoformat(),
    }
    Path(METRICS_PATH).write_text(json.dumps(snapshot, indent=2, default=str))


# ──────────────────────────────────────────────────────────────────────
# Audit log (append-only JSONL)
# ──────────────────────────────────────────────────────────────────────


def _audit(event: dict[str, Any]) -> None:
    Path(AUDIT_LOG_PATH).parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(event, default=str, ensure_ascii=False)
    with open(AUDIT_LOG_PATH, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def _hash(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()[:16]


# ──────────────────────────────────────────────────────────────────────
# Policy enforcement core
# ──────────────────────────────────────────────────────────────────────


class PolicyDecision:
    __slots__ = ("blocked", "http_status", "transformed", "flags", "redactions")

    def __init__(self) -> None:
        self.blocked: dict[str, Any] | None = None
        self.http_status: int = 200
        self.transformed: str = ""
        self.flags: list[dict[str, Any]] = []
        self.redactions: list[dict[str, Any]] = []


def apply_policies(
    text: str,
    patterns: list[tuple[dict[str, Any], re.Pattern[str]]],
) -> PolicyDecision:
    decision = PolicyDecision()
    decision.transformed = text

    for spec, rx in patterns:
        action = spec.get("action", "flag")
        matches = list(rx.finditer(decision.transformed))
        if not matches:
            continue

        METRICS["policies_triggered_total"] += 1
        METRICS["policies_by_name"][spec["policy_name"]] += len(matches)
        METRICS["actions_taken"][action] += len(matches)

        if action == "block":
            decision.blocked = {
                "policy": spec["policy_name"],
                "reason": "Pattern matched a blocking rule.",
                "severity": spec.get("severity", "HIGH"),
            }
            decision.http_status = int(spec.get("http_status", 403))
            METRICS["blocked_requests"] += 1
            break

        if action == "redact":
            replacement = spec.get("replacement", "[REDACTED]")
            decision.transformed = rx.sub(replacement, decision.transformed)
            decision.redactions.append(
                {"policy": spec["policy_name"], "count": len(matches)}
            )
            METRICS["redactions_total"] += len(matches)

        if action == "flag":
            decision.flags.append(
                {
                    "policy": spec["policy_name"],
                    "severity": spec.get("severity", "MEDIUM"),
                    "alert": spec.get("alert", "UNSPECIFIED"),
                    "matches": len(matches),
                }
            )
            METRICS["flags_total"] += len(matches)
            METRICS["by_severity"][spec.get("severity", "MEDIUM")] += len(matches)
            METRICS["by_alert"][spec.get("alert", "UNSPECIFIED")] += len(matches)

    return decision


# ──────────────────────────────────────────────────────────────────────
# FastAPI app
# ──────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="NUREN Lobster Trap (open-source impl)",
    description="AI governance reverse proxy. Mandatory for NUREN clinical platform.",
    version="1.0.0",
)


@app.get("/healthz")
async def healthz() -> dict[str, Any]:
    return {
        "status": "ok",
        "policy_file": POLICY_PATH,
        "policies_loaded": len(POLICY.get("policies", [])),
        "upstream": UPSTREAM_URL,
    }


@app.get("/metrics")
async def metrics() -> dict[str, Any]:
    _persist_metrics()
    return {
        "started_at": METRICS["started_at"],
        "policies_triggered_total": METRICS["policies_triggered_total"],
        "policies_by_name": dict(METRICS["policies_by_name"]),
        "actions_taken": dict(METRICS["actions_taken"]),
        "blocked_requests": METRICS["blocked_requests"],
        "redactions_total": METRICS["redactions_total"],
        "flags_total": METRICS["flags_total"],
        "by_severity": dict(METRICS["by_severity"]),
        "by_alert": dict(METRICS["by_alert"]),
        "agent_invocations": dict(METRICS["agent_invocations"]),
        "last_updated": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/audit/tail")
async def audit_tail(lines: int = 50) -> dict[str, Any]:
    """Return last N audit log entries (admin/auditor use)."""
    path = Path(AUDIT_LOG_PATH)
    if not path.exists():
        return {"entries": []}
    tail = path.read_text(encoding="utf-8").splitlines()[-lines:]
    return {"entries": [json.loads(line) for line in tail if line.strip()]}


@app.api_route(
    "/{full_path:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
)
async def proxy(full_path: str, request: Request) -> Response:
    """Main reverse-proxy entrypoint.

    1. Read request body and apply request-direction policies.
    2. If blocked, return immediately with audit entry.
    3. Forward to upstream LLM.
    4. Read response and apply response-direction policies (flag-only).
    5. Return transformed response with governance headers.
    """
    started = time.perf_counter()
    body_bytes = await request.body()
    body_text = body_bytes.decode("utf-8", errors="replace") if body_bytes else ""

    agent_id = request.headers.get("X-NUREN-Agent", "unknown")
    user_role = request.headers.get("X-NUREN-Role", "unknown")
    patient_token = request.headers.get("X-NUREN-Patient-Token", "")
    METRICS["agent_invocations"][agent_id] += 1

    request_decision = apply_policies(body_text, REQUEST_PATTERNS)

    base_event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "agent_id": agent_id,
        "user_role": user_role,
        "patient_token": patient_token,
        "request_hash": _hash(body_bytes),
        "path": full_path,
        "method": request.method,
    }

    if request_decision.blocked:
        latency_ms = int((time.perf_counter() - started) * 1000)
        _audit(
            {
                **base_event,
                "policy_triggered": request_decision.blocked["policy"],
                "action_taken": "block",
                "severity": request_decision.blocked["severity"],
                "response_hash": "",
                "latency_ms": latency_ms,
            }
        )
        _persist_metrics()
        return JSONResponse(
            status_code=request_decision.http_status,
            content={
                "error": "BLOCKED_BY_LOBSTER_TRAP",
                "policy": request_decision.blocked["policy"],
                "reason": request_decision.blocked["reason"],
                "severity": request_decision.blocked["severity"],
            },
        )

    upstream_url = f"{UPSTREAM_URL.rstrip('/')}/{full_path}"
    upstream_headers = {
        k: v
        for k, v in request.headers.items()
        if k.lower() not in {"host", "content-length", "connection"}
    }

    transformed_body = request_decision.transformed.encode("utf-8")

    async with httpx.AsyncClient(timeout=UPSTREAM_TIMEOUT) as client:
        try:
            upstream_resp = await client.request(
                method=request.method,
                url=upstream_url,
                params=dict(request.query_params),
                headers=upstream_headers,
                content=transformed_body,
            )
        except httpx.HTTPError as exc:
            latency_ms = int((time.perf_counter() - started) * 1000)
            _audit(
                {
                    **base_event,
                    "policy_triggered": "upstream_failure",
                    "action_taken": "error",
                    "error": str(exc),
                    "latency_ms": latency_ms,
                }
            )
            return JSONResponse(
                status_code=502,
                content={"error": "UPSTREAM_UNREACHABLE", "detail": str(exc)},
            )

    resp_bytes = upstream_resp.content
    resp_text = resp_bytes.decode("utf-8", errors="replace") if resp_bytes else ""

    response_decision = apply_policies(resp_text, RESPONSE_PATTERNS)

    latency_ms = int((time.perf_counter() - started) * 1000)
    flags_summary = response_decision.flags
    redactions_summary = request_decision.redactions

    _audit(
        {
            **base_event,
            "policy_triggered": (
                ",".join(f["policy"] for f in flags_summary)
                if flags_summary
                else (
                    ",".join(r["policy"] for r in redactions_summary)
                    if redactions_summary
                    else ""
                )
            ),
            "action_taken": "passthrough"
            if not flags_summary
            else "flag",
            "redactions": redactions_summary,
            "flags": flags_summary,
            "response_hash": _hash(resp_bytes),
            "latency_ms": latency_ms,
            "upstream_status": upstream_resp.status_code,
        }
    )
    _persist_metrics()

    response_headers = dict(upstream_resp.headers)
    # Add governance signals as response headers for the backend.
    response_headers["x-lobster-flags"] = json.dumps(flags_summary)
    response_headers["x-lobster-redactions"] = str(len(redactions_summary))
    response_headers["x-lobster-latency-ms"] = str(latency_ms)
    response_headers.pop("content-length", None)
    response_headers.pop("content-encoding", None)
    response_headers.pop("transfer-encoding", None)

    return Response(
        content=response_decision.transformed,
        status_code=upstream_resp.status_code,
        headers=response_headers,
        media_type=response_headers.get("content-type", "application/json"),
    )
