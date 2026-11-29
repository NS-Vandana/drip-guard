from typing import Dict, List
import networkx as nx
from .extractor import extract_entities
from .models import DripDecision, ENTITY_RISK_WEIGHTS, EntityType, VaultRecord


class DripSession:
    def __init__(self, session_id: str, cumulative_block_threshold: float = 0.70) -> None:
        self.session_id = session_id
        self.cumulative_block_threshold = cumulative_block_threshold
        self.turn_counter = 0
        self.graph = nx.Graph()
        self._raw_to_token: Dict[str, str] = {}
        self._token_to_record: Dict[str, VaultRecord] = {}
        self._type_counts: Dict[EntityType, int] = {t: 0 for t in EntityType}

    def _get_or_create_token(self, raw_value: str, entity_type: EntityType) -> str:
        if raw_value in self._raw_to_token:
            return self._raw_to_token[raw_value]

        self._type_counts[entity_type] += 1
        token = f"[{entity_type.value}_{self._type_counts[entity_type]:02d}]"
        record = VaultRecord(
            token=token,
            entity_type=entity_type,
            raw_value=raw_value,
            first_seen_turn=self.turn_counter,
        )
        self._raw_to_token[raw_value] = token
        self._token_to_record[token] = record
        self.graph.add_node(token, entity_type=entity_type.value, turn=self.turn_counter)
        return token

    def _compute_cumulative_risk(self) -> float:
        if not self._token_to_record:
            return 0.0

        unique_types = {rec.entity_type for rec in self._token_to_record.values()}
        base_sum = sum(ENTITY_RISK_WEIGHTS[t] for t in unique_types)

        has_identity = bool(unique_types & {EntityType.PERSON, EntityType.EMAIL, EntityType.PHONE})
        has_high_value = bool(unique_types & {EntityType.IBAN, EntityType.EMIRATES_ID, EntityType.API_KEY})
        linkage_bonus = 0.25 if (has_identity and has_high_value) else 0.0

        return round(min(1.0, base_sum + linkage_bonus), 3)

    def sanitize_turn(self, text: str) -> DripDecision:
        self.turn_counter += 1
        matches = extract_entities(text)

        turn_tokens: List[str] = []
        detected_types: List[EntityType] = []

        sanitized = text
        for match in reversed(matches):
            token = self._get_or_create_token(match.raw_value, match.entity_type)
            sanitized = sanitized[: match.start] + token + sanitized[match.end :]
            turn_tokens.append(token)
            detected_types.append(match.entity_type)

        turn_tokens.reverse()
        detected_types.reverse()

        existing_tokens = list(self._token_to_record.keys())
        for tok in turn_tokens:
            for other in existing_tokens:
                if tok != other:
                    self.graph.add_edge(tok, other, linked_at_turn=self.turn_counter)

        turn_risk = round(
            min(1.0, sum(ENTITY_RISK_WEIGHTS[t] for t in set(detected_types))),
            3,
        )
        cumulative_risk = self._compute_cumulative_risk()

        if not matches and cumulative_risk < self.cumulative_block_threshold:
            action = "PASS_CLEAN"
            reason = "No sensitive entities detected; safe to forward verbatim."
        elif cumulative_risk >= self.cumulative_block_threshold:
            action = "BLOCK_CUMULATIVE_DRIP"
            reason = (
                f"Cumulative multi-turn linkage risk ({cumulative_risk} >= "
                f"{self.cumulative_block_threshold}) across {len(self._token_to_record)} vaulted entities."
            )
        else:
            action = "REDACT_AND_VAULT"
            reason = f"Tokenized {len(matches)} entity span(s) locally before external transmission."

        return DripDecision(
            session_id=self.session_id,
            turn_number=self.turn_counter,
            action=action,
            turn_risk_score=turn_risk,
            cumulative_risk_score=cumulative_risk,
            sanitized_text=sanitized,
            detected_types=detected_types,
            active_vault_tokens=list(self._token_to_record.keys()),
            reason=reason,
        )

    def rehydrate(self, response_text: str) -> str:
        restored = response_text
        for token, record in self._token_to_record.items():
            restored = restored.replace(token, record.raw_value)
        return restored
