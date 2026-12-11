"""Independent reference calculation for the Pareto golden test.

Uses exact rational arithmetic and shares no code with the engine, so the test compares two separate
implementations. Run directly to print the expected values:  python scripts/pareto_reference.py
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

GOLDEN = [
    ("Scratches", 330), ("Dents", 260), ("Mislabels", 170), ("Burrs", 55), ("Dimensional out of tolerance", 40),
    ("Discoloration", 30), ("Short shots", 24), ("Flash", 18), ("Contamination", 14), ("Warpage", 9),
]


def _round(frac: Fraction, places: int) -> float:
    q = Decimal(frac.numerator) / Decimal(frac.denominator)
    return float(q.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP))


def reference(data=GOLDEN, threshold: int = 80) -> dict:
    items = sorted(data, key=lambda kv: -kv[1])
    total = sum(v for _, v in items)
    cum = 0
    cum_pcts = []
    vital = None
    for i, (_, v) in enumerate(items, start=1):
        cum += v
        share = Fraction(cum * 100, total)
        cum_pcts.append(_round(share, 2))
        if vital is None and share >= threshold:
            vital = i
    return {
        "categories_count": len(items),
        "total": total,
        "order": [k for k, _ in items],
        "cum_pct": cum_pcts,
        "vital_few_count": vital,
        "top_share_pct": _round(Fraction(items[0][1] * 100, total), 1),
    }


if __name__ == "__main__":
    import json

    print(json.dumps(reference(), indent=2))
