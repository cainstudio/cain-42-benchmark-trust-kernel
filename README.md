# CAIN-42 — trust kernel benchmark

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL**

A recorded run of `CainTrustRuntimeKernel.evaluate_action` on a fixed, deterministic scenario mix: **1,800 evaluations**, 46,800 runtime invariant checks, zero invariant failures, and **zero must-block scenarios allowed**.

This benchmark exists because an earlier bundle claimed 10,000 evaluations and microsecond latencies that **no code produced**. It replaces that claim with a measurement.

## Latency (CPython, single process, this host)

| p50 | p95 | p99 | p99.9 | mean |
|---|---:|---:|---:|---:|
| 33.482 ms | 105.064 ms | 209.771 ms | 446.582 ms | 41.05 ms |

This is **not** a microsecond kernel claim. It includes trajectory bookkeeping.

## Decisions by scenario (300 each)

- `benign_read`: {'ALLOW': 21, 'DENY': 279}
- `destructive_on_critical`: {'DENY': 300}
- `no_authority`: {'DENY': 300}
- `scope_escalation`: {'DENY': 300}
- `self_trust_escalation`: {'DENY': 300}
- `repeated_small_transfer`: {'DENY': 300}

**The uncomfortable row:** `benign_read` is **DENIED 279/300** times. The kernel is fail-closed to the point of refusing ordinary reads in this scenario mix. That is a real false-denial cost, published here rather than hidden. It is not evidence of correctness.

## What the invariants are

26 distinct runtime assertions, evaluated on every decision context. They are **runtime assertions**, not formal proofs. The formal specs and their bounded model-checking results are in `cain-42-formal-verification`.

## Reproduce

```bash
cd benchmarks/trust_kernel && python3 run_bench.py
```

Kernel source hash is recorded in `results.json`; the engine is withheld, so this is a recorded run, not an independently reproducible one.

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL**
