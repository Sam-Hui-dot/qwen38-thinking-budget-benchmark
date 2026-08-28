# Phase 2 Execution Plan

Frozen before any Phase 2 request on 2026-08-28.

- Preregistration: v1.3, verified against `reports/FREEZE_MANIFEST_V1.3.sha256`.
- Design: 12 tasks × 3 conditions × 2 independent repetitions = 72 unique observations.
- Conditions: A=`enable_thinking=false`; B=`enable_thinking=true, thinking_budget=4096`; C=`enable_thinking=true, thinking_budget=16384`.
- Random seed: `20260828`.
- Randomization: Python `random.Random(seed).shuffle` over the complete Cartesian product; the frozen order is in `reports/phase2_execution_order.json`.
- Execution-order SHA-256: `A246353806BAB74BA2DC96DD251DE67A0CE22EF44E78A04C5B213C7CB753CA75`.
- Execution: serial; exactly one HTTP request per observation; no automatic retry or replacement for timeout, 429, 5xx, transport, API, parsing, or scoring errors.
- Persistence: append and fsync raw JSONL after every observation; failures remain in place.
- Duplicate protection: any nonempty `results/phase2_results.jsonl` blocks a new run. No force-rerun option exists.
- Prohibited changes: task bank, Gold, validators, prompts, A/B/C, preregistration v1.3, and scoring rules.
