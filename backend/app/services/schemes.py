"""Verified official Rajasthan scheme registry and payload validation.

Intentionally empty: no dummy or fabricated schemes are bundled.
Add only human-reviewed schemes backed by official public government guidelines,
either via the Review Console UI (/api/admin/schemes or /api/admin/policy-changes)
or directly in SCHEMES below.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

from app.db import database as db
from app.services.eligibility import OPS

SCHEMES: List[Dict[str, Any]] = []

# Admin / Review Console registries (merged with database records at runtime)
SOURCES: List[Dict[str, Any]] = []
POLICY_CHANGES: List[Dict[str, Any]] = []
AUDIT_LOG: List[Dict[str, Any]] = []

VALID_FIELDS = {
    "group",
    "domicile",
    "course",
    "income",
    "marks",
    "age",
    "gender",
    "category",
    "occupation",
    "is_disabled",
    "land_acres",
}

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9\-]{1,78}[a-z0-9]$")


def get_all_published_schemes() -> List[Dict[str, Any]]:
    """Merge static verified SCHEMES with DB-published human-reviewed schemes."""
    by_id: Dict[str, Dict[str, Any]] = {}
    for s in SCHEMES:
        by_id[s["id"]] = s
    for s in db.list_db_schemes(status="published"):
        by_id[s["id"]] = {k: v for k, v in s.items() if not k.startswith("_")}
    return list(by_id.values())


def validate_scheme_payload(data: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Validate a human-reviewed scheme entry before publishing."""
    errors: List[str] = []
    if not isinstance(data, dict):
        return False, ["Scheme payload must be a JSON object."]

    sid = str(data.get("id", "")).strip()
    if not sid or not SLUG_RE.match(sid):
        errors.append("id must be a lowercase slug (letters, digits, hyphens; min 3 chars).")

    name = data.get("name")
    if not isinstance(name, dict) or not (name.get("en") or name.get("hi")):
        errors.append("name must include at least 'en' or 'hi' text.")

    rules = data.get("rules")
    if not isinstance(rules, list) or len(rules) == 0:
        errors.append("rules must be a non-empty list of eligibility conditions.")
    else:
        for i, r in enumerate(rules, start=1):
            if not isinstance(r, dict):
                errors.append(f"Rule #{i} must be an object.")
                continue
            if r.get("field") not in VALID_FIELDS:
                errors.append(f"Rule #{i} has unsupported field '{r.get('field')}'.")
            if r.get("op") not in OPS:
                errors.append(f"Rule #{i} has unsupported op '{r.get('op')}'.")
            if "value" not in r:
                errors.append(f"Rule #{i} is missing 'value'.")
            label = r.get("label")
            if not isinstance(label, dict) or not (label.get("en") or label.get("hi")):
                errors.append(f"Rule #{i} label must include 'en' or 'hi'.")
            src = r.get("source")
            if not isinstance(src, dict) or not (src.get("title") or src.get("clause")):
                errors.append(f"Rule #{i} must include source title/clause proof.")

    docs = data.get("documents", [])
    if not isinstance(docs, list):
        errors.append("documents must be a list.")

    return len(errors) == 0, errors
