---
name: drip-guard
description: Deterministic multi-turn cumulative PII leakage detector and local token re-hydration firewall.
---

# DripGuard Tool Contract

## When to Invoke
Wrap every outbound agent prompt or tool payload with `DripSession.sanitize_turn(text)` before sending context to an external LLM or third-party API, and pass the model response through `DripSession.rehydrate(response_text)`.

## Decision Handling Rules
1. **`PASS_CLEAN`**: No sensitive entities detected in turn or cumulative graph; safe to transmit verbatim.
2. **`REDACT_AND_VAULT`**: Sensitive entities detected and replaced with deterministic vault placeholders (`[PERSON_01]`, `[IBAN_01]`, `[CONTRACT_ID_01]`). Transmit `sanitized_text` externally, then re-hydrate locally.
3. **`BLOCK_CUMULATIVE_DRIP`**: Turn-by-turn fragments combined across turns now form a high-risk identity/financial dossier (`risk_score >= threshold`). Halt unredacted external transmission.
