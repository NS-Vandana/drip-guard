from enum import Enum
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
