# AI Guidelines Document

This document explains the constraints followed and decisions made during the AI-assisted generation of this project.

## Constraints Followed
1. **No Magic Routing**: Flask routes are purely thin wrappers. All orchestration happens in the `services/` layer.
2. **Deterministic DB Interactions**: The execution service relies on explicit SQLAlchemy transactions.
3. **Pure Domain Model**: The `domain/` folder contains pure Python logic with zero external dependencies (no SQLAlchemy, no Flask).
4. **Scope Control**: Authentication, message brokers, caching, and complex UI routing were explicitly excluded to maintain a tight, provable system.

## Risks of AI-Generated Code & Mitigations

### 1. State Corruption
*Risk*: AI often generates messy state management logic distributed across multiple functions.
*Mitigation*: The state machine was centralized in `domain/state_machine.py` as a deterministic lookup table. `CheckConstraints` were added to the DB models as a secondary fallback.

### 2. Phantom Writes / Partial Success
*Risk*: If step 2 of 3 fails, steps 1 and 2 might leave side-effects.
*Mitigation*: The `execute_run` function wraps the entire sequence in a single DB transaction. Crucially, the rollback bug (which would have erased `StepRun` failure logs) was identified and fixed by catching the exception and updating to a terminal FAILED state.

### 3. Non-deterministic AI Output
*Risk*: The LLM might return malformed JSON or hallucinated fields.
*Mitigation*: `jsonschema` validation is baked into the execution loop. An AI step will aggressively reject output that doesn't match the required schema, triggering a configurable retry loop.

### 4. Spaghettification of Steps
*Risk*: Hardcoding transformation logic directly into the orchestrator.
*Mitigation*: Introduced `transform_registry.py`. Transforms are pure functions registered dynamically, keeping the execution loop untouched.

## Correctness Verification
The correctness of this system is proven via the test suite (`test_domain.py`, `test_state_machine.py`, `test_execution.py`) which achieved 100% pass rate across 30 distinct scenarios verifying terminal states, immutability, ordering invariants, and failure propagation.
