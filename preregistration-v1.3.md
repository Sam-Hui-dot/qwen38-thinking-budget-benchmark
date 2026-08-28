# Preregistration v1.3 — construct-validity amendment

Freeze date: 2026-08-28  
Status at freeze: zero real API requests; no Qwen3.8-27B live output has been observed.  
Predecessors: v1.0–v1.2 documents and SHA-256 records remain preserved.

## Reason and scope

External pre-live review identified answer leakage in R1–R3 and insufficient task depth in S1. v1.2 prompts exposed much of the expected action order, migration phase values, hypothesis ranking, evidence codes, and checks. That measured transcription/constraint following more than reasoning. v1.3 repairs this `pre-live answer leakage / construct validity` defect before any live model output exists.

The research question, Qwen model, A/B/C thinking conditions, system prompt, temperature, `max_tokens=4096`, smoke selection C1+C6, one-request-per-observation rule, raw schema, and all C1–C6/S2/S3 scoring remain unchanged.

## Revised tasks

R1 now supplies an incident timeline, operational constraints, allowed action categories, evidence identifiers, and output schema. It does not supply the correct total order or rationales. The deterministic validator checks coverage, deadlines, partial-order constraints, reversibility, and whether evidence references match the action and chronology.

R2 supplies scale, uptime, write-SLO, rollback, verification requirements, and a generic phase schema. It does not disclose the correct number/name/value of phases or a gold sequence. The deterministic validator detects required capabilities from generated snake_case operations, enforces causal partial ordering, checks counts/checksums/lag before cutover, checks SLO/no-pause properties, and validates rollback/cutover gates.

R3 supplies only four timestamped evidence facts, three hypotheses to rank, constraints, and a generic evidence/check/action schema. It does not disclose ranking, evidence relations, correct check names, or the immediate action. The deterministic validator derives the chronology-consistent rank/evidence mapping and uses frozen lexical pattern families to require two hypothesis-specific discriminating checks plus a reversible action targeting the leading hypothesis.

S1 now contains six records across two normalized-email groups with independent full_name/title/phone recency conflicts, empty fields, whitespace, email case differences, and deterministic sort requirements. The validator checks the exact independently merged result.

## Scoring and adversarial policy

All revised validators remain local, deterministic, and machine-scored in `src/scoring.py`; no LLM judge is permitted. The correct constraints and accepted lexical families are hidden from the tested prompt but frozen in source and SHA-256 records. `tests/test_validators.py` contains positive cases and adversarial negatives for schema-only plans, chronology reversals, wrong ranks/evidence, generic nondiscriminating checks, incomplete migration verification, rollback/SLO violations, and incorrect S1 whole-record or timestamp merging.

Success remains binary: a response passes only its frozen validator. No post-output rubric edits, subjective rescue, or exclusion are allowed. Any later correction requires a v1.4 amendment preserving all earlier hashes.

## Live safety

This revision authorizes no API request. Offline pytest and mock smoke are the only permitted executions. Phase 1 live smoke remains capped at six serial HTTP requests with no retry and is still subject to environment/documentation and duplicate-run gates.
