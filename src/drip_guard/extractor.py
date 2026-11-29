import re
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
    (EntityType.EMIRATES_ID, re.compile(r"\b784-\d{4}-\d{7}-\d\b")),
    (EntityType.IBAN, re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,26}\b")),
    (EntityType.API_KEY, re.compile(r"\b(?:sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b")),
    (EntityType.EMAIL, re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    (EntityType.PHONE, re.compile(r"(?:\+971|00971|\+91|05\d)[\s-]?\d{2,3}[\s-]?\d{3}[\s-]?\d{3,4}\b")),
    (EntityType.CONTRACT_ID, re.compile(r"\b(?:EJ|RERA|INV)-\d{4,10}\b")),
    (EntityType.PERSON, re.compile(r"\b[A-Z][a-z]{2,15}(?:\s+(?:Al-|Bin\s+)?[A-Z][a-z]{2,15}){1,2}\b")),
]

LEADING_VERBS = {"Contact", "Verify", "Check", "Match", "Validate", "Confirm", "Update", "Prepare", "Send", "Draft", "His", "Her", "Attach"}

IGNORED_TITLE_PHRASES = {
    "Dubai Marina",
    "Business Bay",
    "Downtown Dubai",
    "Abu Dhabi",
    "United Arab",
    "Marina Gate",
    "Turn One",
    "Turn Two",
    "His Emirates",
    "Her Emirates",
    "Attach Emirates",
    "Emirates ID",
    "Validate Emirates",
}


def extract_entities(text: str) -> List[EntityMatch]:
    raw_matches: List[EntityMatch] = []
    for entity_type, pattern in PATTERNS:
        for m in pattern.finditer(text):
            val = m.group(0)
            start, end = m.start(), m.end()
            if entity_type == EntityType.PERSON:
                first_word = val.split()[0]
                if first_word in LEADING_VERBS:
                    val = val[len(first_word) + 1 :]
                    start += len(first_word) + 1
                if " " not in val or val in IGNORED_TITLE_PHRASES:
                    continue
            raw_matches.append(
                EntityMatch(
                    entity_type=entity_type,
                    raw_value=val,
                    start=start,
                    end=end,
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
