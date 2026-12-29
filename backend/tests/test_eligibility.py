"""Unit tests for the deterministic eligibility engine and scheme validator."""

from __future__ import annotations

from app.services.eligibility import evaluate
from app.services.schemes import validate_scheme_payload


def test_boundary(sample_scheme):
    assert evaluate(sample_scheme, {"domicile": "rajasthan", "income": 250000})["result"] == "likely"
    assert evaluate(sample_scheme, {"domicile": "rajasthan", "income": 250001})["result"] == "unlikely"


def test_missing(sample_scheme):
    res = evaluate(sample_scheme, {"domicile": "rajasthan"})
    assert res["result"] == "need_info"
    assert res["match_score"] == 50
    assert res["missing_fields"] == ["income"]


def test_extended_operators():
    scheme = {
        "id": "ext-ops",
        "name": {"hi": "Ext", "en": "Ext"},
        "rules": [
            {
                "field": "age",
                "op": "between",
                "value": [18, 35],
                "label": {"hi": "Age", "en": "Age"},
                "source": {"title": "Doc"},
            },
            {
                "field": "category",
                "op": "in",
                "value": ["sc", "st", "obc"],
                "label": {"hi": "Cat", "en": "Cat"},
                "source": {"title": "Doc"},
            },
            {
                "field": "domicile",
                "op": "neq",
                "value": "other",
                "label": {"hi": "Dom", "en": "Dom"},
                "source": {"title": "Doc"},
            },
        ],
    }
    assert evaluate(scheme, {"age": 22, "category": "obc", "domicile": "rajasthan"})["result"] == "likely"
    assert evaluate(scheme, {"age": 40, "category": "obc", "domicile": "rajasthan"})["result"] == "unlikely"


def test_scheme_validation(sample_scheme):
    ok, errs = validate_scheme_payload(sample_scheme)
    assert ok and errs == []
    bad_ok, bad_errs = validate_scheme_payload({"id": "X", "name": {}, "rules": []})
    assert not bad_ok and len(bad_errs) >= 2
