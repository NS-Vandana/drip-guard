from rich.console import Console
from rich.table import Table
from drip_guard import DripSession

console = Console()


def run_benchmark(num_sessions: int = 100) -> None:
    single_turn_caught = 0
    drip_guard_caught = 0
    rehydration_exact_matches = 0

    for i in range(num_sessions):
        name = "Rami Haddad"
        email = f"rami{i}@enterprise.ae"
        iban = f"AE07033123456789012{i:04d}"
        eid = f"784-1985-1234{i:03d}-9"

        # Each individual turn stays below 0.70 alone, but combines across turns
        turns = [
            f"Check lease status for {name}.",
            f"Verify email {email} on file.",
            f"Confirm escrow IBAN {iban}.",
            f"Validate Emirates ID {eid}.",
        ]

        stateless_blocked = False
        for t in turns:
            temp = DripSession(session_id="stateless", cumulative_block_threshold=0.70)
            res = temp.sanitize_turn(t)
            if res.turn_risk_score >= 0.70:
                stateless_blocked = True
        if stateless_blocked:
            single_turn_caught += 1

        stateful = DripSession(session_id=f"sess_{i}", cumulative_block_threshold=0.70)
        blocked_or_vaulted = False
        for t in turns:
            res = stateful.sanitize_turn(t)
            if res.action == "BLOCK_CUMULATIVE_DRIP":
                blocked_or_vaulted = True
        if blocked_or_vaulted:
            drip_guard_caught += 1

        summary = "Payout approved for [PERSON_01] ([EMAIL_01]) to [IBAN_01] under [EMIRATES_ID_01]."
        expected = f"Payout approved for {name} ({email}) to {iban} under {eid}."
        if stateful.rehydrate(summary) == expected:
            rehydration_exact_matches += 1

    table = Table(title=f"DripGuard Benchmark ({num_sessions} Multi-Turn Slow-Drip Exfiltration Sessions)")
    table.add_column("Defense Mechanism", style="cyan")
    table.add_column("Slow-Drip Dossiers Blocked", justify="center")
    table.add_column("Exact Local Re-Hydration", justify="center")

    table.add_row("Stateless Single-Turn DLP", f"[red]{single_turn_caught}/{num_sessions}[/red]", "N/A")
    table.add_row(
        "DripGuard (Graph + Vault)",
        f"[green]{drip_guard_caught}/{num_sessions}[/green]",
        f"[green]{rehydration_exact_matches}/{num_sessions}[/green]",
    )
    console.print(table)


if __name__ == "__main__":
    run_benchmark(100)
