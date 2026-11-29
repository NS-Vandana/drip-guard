import pathlib

root = pathlib.Path(r"C:\Users\rouna\drip-guard")
for sub in ["src/drip_guard", "tests", "benchmarks"]:
    (root / sub).mkdir(parents=True, exist_ok=True)

files = {}

files["pyproject.toml"] = '''[build-system]
requires = ["setuptools>=68.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "drip-guard"
version = "0.1.0"
description = "Deterministic multi-turn cumulative PII leakage graph & local token re-hydration firewall for AI agents."
readme = "README.md"
requires-python = ">=3.10"
dependencies = ["pydantic>=2.0", "networkx>=3.2", "rich>=13.0"]

[project.optional-dependencies]
dev = ["pytest>=8.0"]

[project.scripts]
drip-guard = "drip_guard.cli:main"

[tool.setuptools.packages.find]
where = ["src"]
'''

files[".gitignore"] = '''.venv/
__pycache__/
*.egg-info/
.pytest_cache/
'''

files["LICENSE"] = '''MIT License

Copyright (c) 2026 Vandana N.S

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
'''

files["SKILL.md"] = '''---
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
'''

files["README.md"] = '''# DripGuard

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
    .\\.venv\\Scripts\\Activate.ps1
    pip install -e .[dev]
    pytest -v
    python -m drip_guard.cli
    python benchmarks/run_bench.py

---

## License

MIT License — see [LICENSE](LICENSE) for details.
'''

files["src/drip_guard/__init__.py"] = '''from .extractor import EntityMatch, extract_entities
from .models import DripDecision, EntityType, VaultRecord
from .session import DripSession

__all__ = [
    "DripDecision",
    "EntityMatch",
    "EntityType",
    "DripSession",
    "VaultRecord",
    "extract_entities",
]
'''

files["src/drip_guard/models.py"] = '''from enum import Enum
from typing import Dict, List
from pydantic import BaseModel, Field


class EntityType(str, Enum):
    PERSON = "PERSON"
    EMIRATES_ID = "EMIRATES_ID"
    IBAN = "IBAN"
    EMAIL = "EMAIL"
    PHONE = "PHONE"
    API_KEY = "API_KEY"
    CONTRACT_ID = "CONTRACT_ID"


ENTITY_RISK_WEIGHTS: Dict[EntityType, float] = {
    EntityType.PERSON: 0.25,
    EntityType.EMAIL: 0.25,
    EntityType.PHONE: 0.25,
    EntityType.CONTRACT_ID: 0.30,
    EntityType.IBAN: 0.55,
    EntityType.EMIRATES_ID: 0.65,
    EntityType.API_KEY: 0.85,
}


class VaultRecord(BaseModel):
    token: str
    entity_type: EntityType
    raw_value: str
    first_seen_turn: int


class DripDecision(BaseModel):
    session_id: str
    turn_number: int
    action: str
    turn_risk_score: float
    cumulative_risk_score: float
    sanitized_text: str
    detected_types: List[EntityType] = Field(default_factory=list)
    active_vault_tokens: List[str] = Field(default_factory=list)
    reason: str
'''

files["src/drip_guard/extractor.py"] = '''import re
from dataclasses import dataclass
from typing import List, Tuple
from .models import EntityType


@dataclass(frozen=True)
class EntityMatch:
    entity_type: EntityType
    raw_value: str
    start: int
    end: int


PATTERNS: List[Tuple[EntityType, re.Pattern[str]]] = [
    (EntityType.EMIRATES_ID, re.compile(r"\\b784-\\d{4}-\\d{7}-\\d\\b")),
    (EntityType.IBAN, re.compile(r"\\b[A-Z]{2}\\d{2}[A-Z0-9]{11,26}\\b")),
    (EntityType.API_KEY, re.compile(r"\\b(?:sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\\b")),
    (EntityType.EMAIL, re.compile(r"\\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}\\b")),
    (EntityType.PHONE, re.compile(r"(?:\\+971|00971|\\+91|05\\d)[\\s-]?\\d{2,3}[\\s-]?\\d{3}[\\s-]?\\d{3,4}\\b")),
    (EntityType.CONTRACT_ID, re.compile(r"\\b(?:EJ|RERA|INV)-\\d{4,10}\\b")),
    (EntityType.PERSON, re.compile(r"\\b(?:[A-Z][a-z]{2,15}(?:\\s+(?:Al-|Bin\\s+)?[A-Z][a-z]{2,15}){1,2})\\b")),
]

IGNORED_TITLE_PHRASES = {
    "Dubai Marina",
    "Business Bay",
    "Downtown Dubai",
    "Abu Dhabi",
    "United Arab",
    "Marina Gate",
    "Turn One",
    "Turn Two",
}


def extract_entities(text: str) -> List[EntityMatch]:
    raw_matches: List[EntityMatch] = []
    for entity_type, pattern in PATTERNS:
        for m in pattern.finditer(text):
            val = m.group(0)
            if entity_type == EntityType.PERSON and val in IGNORED_TITLE_PHRASES:
                continue
            raw_matches.append(
                EntityMatch(
                    entity_type=entity_type,
                    raw_value=val,
                    start=m.start(),
                    end=m.end(),
                )
            )

    raw_matches.sort(key=lambda item: (item.start, -(item.end - item.start)))
    filtered: List[EntityMatch] = []
    last_end = -1
    for match in raw_matches:
        if match.start >= last_end:
            filtered.append(match)
            last_end = match.end
    return filtered
'''

for rel_path, content in files.items():
    (root / rel_path).write_text(content, encoding="utf-8")

print("PART_1_OK")