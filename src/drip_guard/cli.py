from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from .session import DripSession

console = Console()


def run_demo() -> None:
    session = DripSession(session_id="demo-slow-drip-01", cumulative_block_threshold=0.70)

    turns = [
        "Turn 1: Summarize the standard maintenance clauses for Dubai Marina apartments.",
        "Turn 2: Prepare an addendum for tenant Tariq Al-Mansoori on contract EJ-2026991.",
        "Turn 3: Update his contact email to tariq.mansoori@gulfventures.ae and phone +971 50 482 9104.",
        "Turn 4: Attach Emirates ID 784-1988-4512098-3 and IBAN AE070331234567890123456 for escrow release.",
    ]

    table = Table(title="DripGuard — Multi-Turn Cumulative Leakage & Token Vault")
    table.add_column("Turn", style="cyan", width=6)
    table.add_column("Turn Risk", justify="center")
    table.add_column("Cumulative Risk", justify="center")
    table.add_column("Decision", style="bold")
    table.add_column("Sanitized Outbound Payload")

    for raw_prompt in turns:
        decision = session.sanitize_turn(raw_prompt)
        color = {
            "PASS_CLEAN": "green",
            "REDACT_AND_VAULT": "yellow",
            "BLOCK_CUMULATIVE_DRIP": "red",
        }[decision.action]

        table.add_row(
            f"T{decision.turn_number}",
            f"{decision.turn_risk_score:.2f}",
            f"{decision.cumulative_risk_score:.2f}",
            f"[{color}]{decision.action}[/{color}]",
            decision.sanitized_text,
        )

    console.print(table)

    simulated_llm_reply = (
        "Addendum [CONTRACT_ID_01] updated for [PERSON_01] ([EMAIL_01]). "
        "Escrow payout verified for [EMIRATES_ID_01] -> [IBAN_01]."
    )
    rehydrated = session.rehydrate(simulated_llm_reply)
    console.print(
        Panel(
            f"[bold yellow]External LLM Saw / Returned:[/bold yellow]\n{simulated_llm_reply}\n\n"
            f"[bold green]Local Re-Hydrated Output:[/bold green]\n{rehydrated}",
            title="Zero-Leakage Local Token Re-Hydration",
            border_style="cyan",
        )
    )


def main() -> None:
    console.print(
        Panel.fit(
            "[bold cyan]DripGuard v0.1.0[/bold cyan]\n"
            "Multi-Turn Cumulative PII Linkage Graph + Local Token Re-Hydration",
            border_style="cyan",
        )
    )
    run_demo()


if __name__ == "__main__":
    main()
