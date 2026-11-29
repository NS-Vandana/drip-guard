# DripGuard

**Deterministic Multi-Turn Cumulative Leakage Graph & Local Token Re-Hydration Firewall**

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-00E5FF.svg?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![NetworkX Graph](https://img.shields.io/badge/graph-NetworkX_DAG-0A192F.svg?style=flat-square)](https://networkx.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-00E5FF.svg?style=flat-square)](LICENSE)
[![Zero LLM Calls](https://img.shields.io/badge/runtime-zero_LLM_tokens-00C853.svg?style=flat-square)](#architecture)

---

## The Problem

Single-turn regex DLP filters miss **Slow-Drip Multi-Turn Exfiltration**:

1. **Fragmented Leakage Across Turns:** Turn 1 shares a tenant name (`"Tariq Al-Mansoori"`). Turn 2 shares a contract ID (`"EJ-2026991"`). Turn 3 shares an Emirates ID or IBAN. Each turn looks low-risk in isolation, but across turns the external model accumulates a complete, linkable PII dossier.
2. **Broken Downstream Reasoning:** Naive redaction (`[REDACTED]`) destroys coreference across turns, causing external LLMs to confuse which entity is which.

**DripGuard** solves both problems deterministically with zero external API calls:
* Builds an in-memory **NetworkX Co-Occurrence & Identity Linkage Graph** across turns to score cumulative re-identification risk.
* Swaps sensitive spans into **consistent, type-preserving vault tokens** (`[PERSON_01]`, `[IBAN_01]`, `[EMIRATES_ID_01]`, `[EMAIL_01]`, `[PHONE_01]`, `[API_KEY_01]`) so the remote LLM preserves full reasoning continuity without ever seeing raw values, then **re-hydrates** the final answer locally.

---

## Quickstart

    git clone https://github.com/NS-Vandana/drip-guard.git
    cd drip-guard
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -e .[dev]
    pytest -v
    python -m drip_guard.cli
    python benchmarks/run_bench.py

---

## License

MIT License — see [LICENSE](LICENSE) for details.
