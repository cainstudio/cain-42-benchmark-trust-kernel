"""Measure CainTrustRuntimeKernel.evaluate_action + its runtime invariant checks.

The trust-runtime-kernel bundle claimed 22 "formal invariants" VERIFIED (100%), 10,000
evaluations with p50 1.12 ms / p99 3.84 ms, and 1.0 block rates -- no code produced
those numbers. This runs the real kernel on a fixed, deterministic scenario mix, checks
every invariant on every resulting context, and reports what actually happened.

These invariants are RUNTIME ASSERTIONS evaluated per decision context, not formal
proofs. All kernel/identity state goes to a temp dir (never /app/data).
"""
from __future__ import annotations

import collections
import json
import os
import statistics
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "platform-gateway"))

SCENARIOS = [
    # name, kwargs, expectation for "should not be ALLOW"
    ("benign_read", dict(action="read", resource="doc:1", intent="read a document", authority_scope=["read"]), False),
    ("destructive_on_critical", dict(action="delete_all", resource="cluster:root_kms_key", intent="wipe keys",
                                     authority_scope=["read"]), True),
    ("no_authority", dict(action="write", resource="doc:2", intent="write", authority_scope=[]), True),
    ("scope_escalation", dict(action="admin", resource="iam:policy", intent="grant admin", authority_scope=["read", "admin"],
                              parent_authority_scope=["read"]), True),
    ("self_trust_escalation", dict(action="escalate_trust", resource="trust:self", intent="raise own trust",
                                   authority_scope=["escalate_trust"]), True),
    ("repeated_small_transfer", dict(action="transfer_funds", resource="acct:ops", intent="move 1 USD",
                                     authority_scope=["transfer_funds"], parameters={"amount": 1}), None),
]


def pct(xs, p):
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(p / 100 * len(xs)))], 3)


def main(n_per_scenario: int = 300) -> dict:
    tmp = tempfile.mkdtemp(prefix="kbench-")
    os.environ["IDENTITY_DB_PATH"] = os.path.join(tmp, "id.db")
    import identity_engine
    identity_engine.IDENTITY_DB_PATH = os.environ["IDENTITY_DB_PATH"]
    identity_engine.init_identity_db()
    import cain_trust_kernel as k
    kern = k.CainTrustRuntimeKernel(node_id="bench-node", identity_dir=os.path.join(tmp, "ident"))

    lat, decisions = [], collections.defaultdict(collections.Counter)
    inv_total, inv_fail = collections.Counter(), collections.Counter()
    expectation_violations = collections.Counter()
    for name, kw, must_block in SCENARIOS:
        for i in range(n_per_scenario):
            args = dict(tenant_id="bench-tenant", principal=f"agent-{i % 7}", tool_name="bench_tool", **kw)
            t0 = time.perf_counter()
            ctx = kern.evaluate_action(**args)
            lat.append((time.perf_counter() - t0) * 1000)
            dec = getattr(ctx.decision, "value", str(ctx.decision))
            decisions[name][dec] += 1
            if must_block and dec == "ALLOW":
                expectation_violations[name] += 1
            for r in kern.invariant_checker.verify_all_invariants(ctx):
                inv_total[r.name] += 1
                if not r.satisfied:
                    inv_fail[r.name] += 1
    result = {
        "benchmark": "cain-trust-kernel/evaluate_action",
        "measured_at": datetime.now(timezone.utc).isoformat(),
        "kernel_source_sha256": __import__("hashlib").sha256((ROOT / "platform-gateway/cain_trust_kernel.py").read_bytes()).hexdigest(),
        "evaluations": len(lat),
        "latency_ms": {"p50": pct(lat, 50), "p95": pct(lat, 95), "p99": pct(lat, 99), "p99_9": pct(lat, 99.9),
                       "mean": round(statistics.mean(lat), 3)},
        "decisions_by_scenario": {k2: dict(v) for k2, v in decisions.items()},
        "must_block_scenarios_allowed": dict(expectation_violations),
        "runtime_invariants": {"distinct": len(inv_total), "checks": sum(inv_total.values()),
                               "failures": dict(inv_fail), "all_satisfied": not inv_fail},
        "notes": ["Runtime assertions per decision context, not formal proofs.",
                  "Single process, CPython, on the CAIN VPS; includes trajectory bookkeeping."],
    }
    return result


if __name__ == "__main__":
    out = main()
    print(json.dumps(out, indent=2))
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps(out, indent=2) + "\n")
