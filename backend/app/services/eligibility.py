"""Deterministic, three-valued rule evaluation. No LLM decides eligibility."""

from __future__ import annotations

from typing import Any, Callable, Dict, List

OPS: Dict[str, Callable[[Any, Any], bool]] = {
    "eq": lambda a, b: a == b,
    "neq": lambda a, b: a != b,
    "in": lambda a, b: a in b,
    "not_in": lambda a, b: a not in b,
    "lte": lambda a, b: a <= b,
    "lt": lambda a, b: a < b,
    "gte": lambda a, b: a >= b,
    "gt": lambda a, b: a > b,
    "between": lambda a, b: isinstance(b, (list, tuple)) and len(b) == 2 and b[0] <= a <= b[1],
    "exists": lambda a, b: (a is not None and a != "") == bool(b),
}


def _eval_rule(rule: Dict[str, Any], profile: Dict[str, Any]) -> str:
    value = profile.get(rule["field"])
    if value is None or value == "":
        return "unknown"
    op_name = rule.get("op", "eq")
    op_fn = OPS.get(op_name)
    if not op_fn:
        return "unknown"
    try:
        return "met" if op_fn(value, rule["value"]) else "not_met"
    except TypeError:
        return "unknown"


def evaluate(scheme: Dict[str, Any], profile: Dict[str, Any]) -> Dict[str, Any]:
    outcomes: List[Dict[str, Any]] = []
    for r in scheme.get("rules", []):
        status = _eval_rule(r, profile)
        outcomes.append(
            {
                "field": r["field"],
                "label": r["label"],
                "help": r.get("help", {"hi": "", "en": ""}),
                "status": status,
                "source": r["source"],
            }
        )

    met_count = sum(1 for o in outcomes if o["status"] == "met")
    unknown_count = sum(1 for o in outcomes if o["status"] == "unknown")
    not_met_count = sum(1 for o in outcomes if o["status"] == "not_met")
    total_rules = len(outcomes)

    if not_met_count > 0:
        result = "unlikely"
    elif unknown_count > 0:
        result = "need_info"
    else:
        result = "likely"

    match_score = round((met_count / total_rules) * 100) if total_rules else 0
    missing_fields = list(dict.fromkeys(o["field"] for o in outcomes if o["status"] == "unknown"))
    failed_fields = list(dict.fromkeys(o["field"] for o in outcomes if o["status"] == "not_met"))

    return {
        "id": scheme["id"],
        "groups": scheme.get("groups", ["citizen"]),
        "name": scheme["name"],
        "department": scheme.get("department"),
        "category": scheme.get("category"),
        "summary": scheme.get("summary"),
        "benefit_note": scheme.get("benefit_note"),
        "deadline": scheme.get("deadline"),
        "version": scheme.get("version"),
        "doc_date": scheme.get("doc_date"),
        "last_checked": scheme.get("last_checked"),
        "official_url": scheme.get("official_url"),
        "portal_label": scheme.get("portal_label"),
        "steps": scheme.get("steps", []),
        "result": result,
        "match_score": match_score,
        "met_count": met_count,
        "unknown_count": unknown_count,
        "not_met_count": not_met_count,
        "missing_fields": missing_fields,
        "failed_fields": failed_fields,
        "rules": outcomes,
        "documents": scheme.get("documents", []),
    }
