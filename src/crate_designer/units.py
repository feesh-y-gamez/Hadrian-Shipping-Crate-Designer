"""Physical unit conversions only. Business values live in config."""

from decimal import Decimal

MM_PER_IN = 25.4
LB_PER_KG = 2.2046226218
SQFT_PER_M2 = 10.7639104167
IN3_PER_M3 = 61023.7440947


def mm_to_in(mm: float) -> float:
    return mm / MM_PER_IN


def kg_to_lb(kg: float) -> float:
    return kg * LB_PER_KG


def mm2_to_sqft(mm2: float) -> float:
    return mm2 / 1e6 * SQFT_PER_M2


def d(x: float | int | str) -> Decimal:
    """Float -> Decimal through str, so 0.1 stays 0.1."""
    return Decimal(str(x))
