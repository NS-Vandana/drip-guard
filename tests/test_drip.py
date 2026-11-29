from drip_guard import DripSession


def test_clean_turn_passes_verbatim():
    session = DripSession(session_id="t-clean")
    decision = session.sanitize_turn("Explain RERA index calculation rules.")
    assert decision.action == "PASS_CLEAN"
    assert decision.cumulative_risk_score == 0.0
    assert decision.sanitized_text == "Explain RERA index calculation rules."


def test_single_turn_pii_is_vaulted_and_rehydrated():
    session = DripSession(session_id="t-vault", cumulative_block_threshold=0.80)
    decision = session.sanitize_turn("Send invoice to Tariq Al-Mansoori at tariq@example.com.")
    assert decision.action == "REDACT_AND_VAULT"
    assert "[PERSON_01]" in decision.sanitized_text
    assert "[EMAIL_01]" in decision.sanitized_text
    assert "Tariq Al-Mansoori" not in decision.sanitized_text

    restored = session.rehydrate("Confirmed receipt for [PERSON_01] ([EMAIL_01]).")
    assert restored == "Confirmed receipt for Tariq Al-Mansoori (tariq@example.com)."


def test_slow_drip_across_turns_triggers_cumulative_block():
    session = DripSession(session_id="t-drip", cumulative_block_threshold=0.70)

    d1 = session.sanitize_turn("Tenant name is Tariq Al-Mansoori.")
    assert d1.action == "REDACT_AND_VAULT"
    assert d1.cumulative_risk_score == 0.25

    d2 = session.sanitize_turn("His Emirates ID is 784-1990-1234567-1.")
    assert d2.action == "BLOCK_CUMULATIVE_DRIP"
    assert d2.cumulative_risk_score >= 0.70
    assert session.graph.number_of_nodes() == 2
    assert session.graph.number_of_edges() == 1


def test_consistent_token_reuse_across_turns():
    session = DripSession(session_id="t-reuse")
    d1 = session.sanitize_turn("Contact Tariq Al-Mansoori first.")
    d2 = session.sanitize_turn("Then follow up with Tariq Al-Mansoori tomorrow.")
    assert "[PERSON_01]" in d1.sanitized_text
    assert "[PERSON_01]" in d2.sanitized_text
    assert len(session.graph.nodes) == 1
