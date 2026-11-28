"""Replay one fictional civilian screening question. Data never grants permission."""
import argparse
from datetime import date
from decimal import Decimal
import hashlib
import json
from pathlib import Path

REQUIRED = {
    "planning_decision": "planning",
    "land_agreement": "land",
    "engineering_record": "physical_connectivity",
    "connection_contract": "commercial_agreement",
    "capacity_assessment": "electrical_capacity",
}
STATES = {"satisfied", "contradicted", "unknown"}


def appraisal(rows, annual_real_discount_rate):
    """Present value for a bounded fictional, two-period real-GBP comparison."""
    rate = Decimal(annual_real_discount_rate)
    if not rate.is_finite() or rate < 0:
        raise ValueError("Expected a finite non-negative real discount rate")
    if len(rows) != 2 or [r["year"] for r in rows] != [0, 1]:
        raise ValueError("Expected exactly one cash flow for each of years zero and one")
    if any(r["unit"] != "GBP real base year zero" for r in rows):
        raise ValueError("Inconsistent currency or price basis")
    amounts = {}
    for scenario in ("baseline", "option"):
        values = [r[scenario] for r in rows]
        if None in values:
            amounts[scenario] = None
            continue
        numbers = [Decimal(v) for v in values]
        if any(not n.is_finite() for n in numbers):
            raise ValueError("Cash flows must be finite")
        amounts[scenario] = numbers[0] + numbers[1] / (1 + rate)
    delta = None if None in amounts.values() else amounts["option"] - amounts["baseline"]
    return {key: None if value is None else str(value.quantize(Decimal("0.01")))
            for key, value in {**amounts, "delta": delta}.items()}


def evaluate(case):
    if case["scope"] != "fictional civilian screening":
        raise ValueError("Only fictional civilian screening fixtures are accepted")
    as_of = date.fromisoformat(case["as_of"])
    ledger = {}
    for kind, gate in REQUIRED.items():
        observations = []
        for row in case["evidence"]:
            if row["kind"] != kind:
                continue
            if row["gate"] != gate or row["state"] not in STATES:
                raise ValueError("Mismatched evidence type or state")
            if not row["source"].startswith("fixture:") or not row["source"][8:]:
                raise ValueError("Expected an identified fixture observation")
            if (row["asset_class"], row["territory"], row["project"]) != (
                case["asset_class"], case["territory"], case["project"]
            ):
                continue
            if row["basis"] != "assumed_baseline":
                continue
            start, end = (date.fromisoformat(row[k]) for k in ("from", "through"))
            if start > end:
                raise ValueError("Reversed validity interval")
            if start <= as_of <= end:
                observations.append(row)
        states = {row["state"] for row in observations}
        state = next(iter(states)) if len(states) == 1 else "unknown"
        ledger[gate] = {"state": state, "conflict": len(states) > 1,
                        "sources": sorted({row["source"] for row in observations})}
    blockers = sorted(k for k, v in ledger.items() if v["state"] == "contradicted")
    unknowns = sorted(k for k, v in ledger.items() if v["state"] == "unknown")
    result = "blocked" if blockers else "insufficient_evidence" if unknowns else "screen_passed"
    return {"scope": case["scope"], "result": result, "blockers": blockers,
            "unknowns": unknowns, "ledger": ledger,
            "scenario_pv_gbp": appraisal(case["annual_flows"], case["real_discount_rate"])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    data = parser.parse_args().fixture.read_bytes()
    print(json.dumps({"fixture_sha256": hashlib.sha256(data).hexdigest(),
                      **evaluate(json.loads(data))}, indent=2, sort_keys=True))
