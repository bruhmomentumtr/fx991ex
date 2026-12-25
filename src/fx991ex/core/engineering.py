"""Electronics & Financial engineering quick solvers."""

from __future__ import annotations

import math


def ohms_law(v: float | None = None, i: float | None = None, r: float | None = None, p: float | None = None) -> dict[str, float]:
    """Given any 2 of (V, I, R, P), solve for all 4."""
    known = sum(x is not None for x in (v, i, r, p))
    if known < 2:
        raise ValueError("Provide at least 2 known values among V, I, R, P")
    if v is not None and i is not None:
        r = v / i if i != 0 else float("inf")
        p = v * i
    elif v is not None and r is not None:
        i = v / r if r != 0 else float("inf")
        p = v * i
    elif i is not None and r is not None:
        v = i * r
        p = i * i * r
    elif p is not None and v is not None:
        i = p / v if v != 0 else float("inf")
        r = v / i if i != 0 else float("inf")
    elif p is not None and i is not None:
        v = p / i if i != 0 else float("inf")
        r = v / i if i != 0 else float("inf")
    elif p is not None and r is not None:
        v = math.sqrt(max(0.0, p * r))
        i = math.sqrt(max(0.0, p / r)) if r > 0 else float("inf")
    assert v is not None and i is not None and r is not None and p is not None
    return {"V (V)": v, "I (A)": i, "R (Ω)": r, "P (W)": p}


def parallel_resistors(values: list[float]) -> float:
    clean = [v for v in values if v > 0]
    if not clean:
        raise ValueError("Provide positive resistor values")
    return 1.0 / sum(1.0 / v for v in clean)


def rlc_resonance(l_henry: float, c_farad: float, r_ohm: float = 0.0) -> dict[str, float]:
    if l_henry <= 0 or c_farad <= 0:
        raise ValueError("L and C must be positive")
    f0 = 1.0 / (2.0 * math.pi * math.sqrt(l_henry * c_farad))
    omega0 = 2.0 * math.pi * f0
    xl = omega0 * l_henry
    q_factor = (xl / r_ohm) if r_ohm > 0 else float("inf")
    bw = (f0 / q_factor) if (r_ohm > 0 and q_factor > 0) else 0.0
    return {
        "f₀ (Hz)": f0,
        "ω₀ (rad/s)": omega0,
        "X_L = X_C (Ω)": xl,
        "Q Factor": q_factor,
        "Bandwidth (Hz)": bw,
    }


def compound_interest(principal: float, annual_rate_pct: float, years: float, compounds_per_year: int = 12) -> dict[str, float]:
    r = annual_rate_pct / 100.0
    n = max(1, compounds_per_year)
    amount = principal * ((1.0 + r / n) ** (n * years))
    interest = amount - principal
    eff_rate = ((1.0 + r / n) ** n - 1.0) * 100.0
    return {
        "Final Amount": amount,
        "Total Interest": interest,
        "Effective Annual Rate (%)": eff_rate,
    }


def loan_payment(principal: float, annual_rate_pct: float, months: int) -> dict[str, float]:
    if months <= 0:
        raise ValueError("Months must be positive")
    rm = (annual_rate_pct / 100.0) / 12.0
    if rm == 0:
        pmt = principal / months
    else:
        pmt = principal * (rm * (1 + rm) ** months) / ((1 + rm) ** months - 1)
    total = pmt * months
    return {
        "Monthly Payment": pmt,
        "Total Paid": total,
        "Total Interest": total - principal,
    }
