"""Equivalencia financiera de Aramark confirmada por Héctor."""

import re


def cost_identity(pid: str) -> str:
    """ROC.AMK.004 consulta la identidad histórica ROC.AMK.001."""
    return re.sub(
        r"^roc\.amk\.004(?=\.|$)", "roc.amk.001", pid.strip().casefold()
    )
