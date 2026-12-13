"""Tiny presentation helpers for plain-English officer messages."""

from decimal import Decimal
from typing import Optional, Union

Number = Union[Decimal, float, int, None]


def format_inr(value: Number) -> str:
    """125000 -> '₹1,25,000.00' (Indian digit grouping)."""
    if value is None:
        return "an unknown amount"
    dec = Decimal(str(value)).quantize(Decimal("0.01"))
    sign = "-" if dec < 0 else ""
    whole, frac = f"{abs(dec):.2f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join(groups + [tail])
    return f"{sign}₹{whole}.{frac}"


def format_pct(value: Optional[float]) -> str:
    return "unknown" if value is None else f"{value * 100:.0f}%"
