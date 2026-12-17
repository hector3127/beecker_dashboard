"""Sheet ownership keeps new profitability sources out of legacy revisions."""

PROFITABILITY_SHEETS: tuple[str, ...] = ("Clientes", "Estimacion_operativa")


def profitability_source(name: str) -> bool:
    """Identify only sources explicitly integrated by the new module."""
    return name in PROFITABILITY_SHEETS
