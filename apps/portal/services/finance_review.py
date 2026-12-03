"""Financial review is separate from cost completeness and business formulas."""

import hashlib
import json
from copy import deepcopy
from typing import Any

from apps.access.checks import resolve


def may_review(request: Any) -> bool:
    """Follow portal policy: local full access, enforced roles when enabled."""
    return resolve(request).can("review_finance")


def evidence_key(project: dict[str, Any]) -> str:
    """A changed cost or diagnosis requires a new review."""
    return hashlib.sha256(
        json.dumps(project, sort_keys=True, default=str).encode()
    ).hexdigest()


def presentation(request: Any, value: Any) -> Any:
    """Do not expose internal diagnoses to the Direction capability set."""
    result = deepcopy(value)
    allowed = may_review(request)

    def redact(item: Any) -> None:
        if isinstance(item, dict):
            for key in list(item):
                if not allowed and key in {
                    "issues",
                    "missing_people",
                    "missingReason",
                    "revenue_unlinked_projects",
                }:
                    item[key] = [] if isinstance(item[key], list) else ""
                elif not allowed and key in {"error", "errors"} and item[key]:
                    item[key] = (
                        "Información pendiente de completar."
                        if isinstance(item[key], str)
                        else {}
                    )
                else:
                    redact(item[key])
        elif isinstance(item, list):
            for child in item:
                redact(child)

    redact(result)
    if isinstance(result, dict):
        result["can_review"] = allowed
    return result
