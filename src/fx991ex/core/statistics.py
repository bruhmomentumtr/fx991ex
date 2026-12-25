"""Statistics (1-Var, 2-Var Regression) and Probability Distributions (Casio Modes 6 & 7)."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import stats


@dataclass
class OneVarStats:
    n: int
    sum_x: float
    sum_x2: float
    mean: float
    median: float
    mode: float
    pop_var: float
    pop_std: float
    sample_var: float
    sample_std: float
    min_val: float
    q1: float
    q3: float
    iqr: float
    max_val: float
    skewness: float
    kurtosis: float


def compute_one_var_stats(values: list[float], freqs: list[float] | None = None) -> OneVarStats:
    if not values:
        raise ValueError("Data list is empty")
    if freqs is not None and len(freqs) == len(values):
        expanded = []
        for v, f in zip(values, freqs, strict=False):
            c = max(0, int(round(f)))
            expanded.extend([v] * c)
        arr = np.array(expanded, dtype=float)
    else:
        arr = np.array(values, dtype=float)

    n = len(arr)
    if n == 0:
        raise ValueError("No valid data points")

    q1, med, q3 = np.percentile(arr, [25, 50, 75])
    mode_res = stats.mode(arr, keepdims=True)
    pop_var = float(np.var(arr, ddof=0))
    samp_var = float(np.var(arr, ddof=1)) if n > 1 else 0.0

    return OneVarStats(
        n=n,
        sum_x=float(np.sum(arr)),
        sum_x2=float(np.sum(arr**2)),
        mean=float(np.mean(arr)),
        median=float(med),
        mode=float(mode_res.mode[0]),
        pop_var=pop_var,
        pop_std=math.sqrt(pop_var),
        sample_var=samp_var,
        sample_std=math.sqrt(samp_var),
        min_val=float(np.min(arr)),
        q1=float(q1),
        q3=float(q3),
        iqr=float(q3 - q1),
        max_val=float(np.max(arr)),
        skewness=float(stats.skew(arr)) if n > 2 else 0.0,
        kurtosis=float(stats.kurtosis(arr)) if n > 3 else 0.0,
    )


@dataclass
class RegressionResult:
    model_type: str
    equation_str: str
    params: dict[str, float]
    r: float
    r2: float
    rmse: float
    x_data: np.ndarray
    y_data: np.ndarray
    x_curve: np.ndarray
    y_curve: np.ndarray

    def predict(self, x_val: float) -> float:
        p = self.params
        if self.model_type == "linear":
            return p["a"] + p["b"] * x_val
        if self.model_type == "quadratic":
            return p["a"] + p["b"] * x_val + p["c"] * (x_val**2)
        if self.model_type == "logarithmic":
            return p["a"] + p["b"] * math.log(x_val)
        if self.model_type == "exponential":
            return p["a"] * math.exp(p["b"] * x_val)
        if self.model_type == "power":
            return p["a"] * (x_val ** p["b"])
        if self.model_type == "inverse":
            return p["a"] + p["b"] / x_val
        return 0.0


def compute_regression(xs: list[float], ys: list[float], model_type: str = "linear") -> RegressionResult:
    x = np.array(xs, dtype=float)
    y = np.array(ys, dtype=float)
    if len(x) != len(y) or len(x) < 2:
        raise ValueError("Need at least 2 (x, y) data pairs of equal length")

    x_min, x_max = float(np.min(x)), float(np.max(x))
    span = max(1e-3, x_max - x_min)
    xc = np.linspace(x_min - 0.1 * span, x_max + 0.1 * span, 200)

    if model_type == "linear":
        slope, intercept, r_val, _, _ = stats.linregress(x, y)
        params = {"a": float(intercept), "b": float(slope)}
        y_pred = intercept + slope * x
        yc = intercept + slope * xc
        eq = f"y = {intercept:.6g} + {slope:.6g}x"
        r = float(r_val)
    elif model_type == "quadratic":
        if len(x) < 3:
            raise ValueError("Quadratic regression needs at least 3 data points")
        c, b, a = np.polyfit(x, y, 2)
        params = {"a": float(a), "b": float(b), "c": float(c)}
        y_pred = a + b * x + c * x**2
        yc = a + b * xc + c * xc**2
        eq = f"y = {a:.6g} + {b:.6g}x + {c:.6g}x²"
        r = float(np.corrcoef(y, y_pred)[0, 1]) if np.std(y_pred) > 0 else 0.0
    elif model_type == "logarithmic":
        if np.any(x <= 0):
            raise ValueError("Logarithmic regression requires x > 0")
        lx = np.log(x)
        slope, intercept, r_val, _, _ = stats.linregress(lx, y)
        params = {"a": float(intercept), "b": float(slope)}
        y_pred = intercept + slope * lx
        xc = np.linspace(max(1e-4, x_min * 0.8), x_max * 1.1, 200)
        yc = intercept + slope * np.log(xc)
        eq = f"y = {intercept:.6g} + {slope:.6g}·ln(x)"
        r = float(r_val)
    elif model_type == "exponential":
        if np.any(y <= 0):
            raise ValueError("Exponential regression requires y > 0")
        ly = np.log(y)
        b, ln_a, r_val, _, _ = stats.linregress(x, ly)
        a = math.exp(ln_a)
        params = {"a": float(a), "b": float(b)}
        y_pred = a * np.exp(b * x)
        yc = a * np.exp(b * xc)
        eq = f"y = {a:.6g} · e^({b:.6g}x)"
        r = float(r_val)
    elif model_type == "power":
        if np.any(x <= 0) or np.any(y <= 0):
            raise ValueError("Power regression requires x > 0 and y > 0")
        b, ln_a, r_val, _, _ = stats.linregress(np.log(x), np.log(y))
        a = math.exp(ln_a)
        params = {"a": float(a), "b": float(b)}
        y_pred = a * (x**b)
        xc = np.linspace(max(1e-4, x_min * 0.8), x_max * 1.1, 200)
        yc = a * (xc**b)
        eq = f"y = {a:.6g} · x^({b:.6g})"
        r = float(r_val)
    elif model_type == "inverse":
        if np.any(x == 0):
            raise ValueError("Inverse regression requires x != 0")
        inv_x = 1.0 / x
        b, a, r_val, _, _ = stats.linregress(inv_x, y)
        params = {"a": float(a), "b": float(b)}
        y_pred = a + b / x
        xc = np.linspace(x_min, x_max, 200)
        xc = xc[np.abs(xc) > 1e-6]
        yc = a + b / xc
        eq = f"y = {a:.6g} + {b:.6g}/x"
        r = float(r_val)
    else:
        raise ValueError(f"Unknown regression model: {model_type}")

    ss_res = float(np.sum((y - y_pred) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 1.0
    rmse = math.sqrt(ss_res / len(y))

    return RegressionResult(
        model_type=model_type,
        equation_str=eq,
        params=params,
        r=r,
        r2=r2,
        rmse=rmse,
        x_data=x,
        y_data=y,
        x_curve=xc,
        y_curve=yc,
    )


@dataclass
class DistributionResult:
    name: str
    pdf_or_pmf: float
    cdf_lower: float
    cdf_upper: float
    cdf_between: float | None
    inverse_val: float | None
    mean: float
    std: float
    x_plot: np.ndarray
    y_plot: np.ndarray
    discrete: bool = False


def compute_distribution(
    dist_name: str,
    params: dict[str, float],
    x_val: float,
    x_upper: float | None = None,
    inv_p: float | None = None,
) -> DistributionResult:
    """Compute Casio fx-991EX Mode 7 Probability Distributions + plot data."""
    name = dist_name.lower()
    if name == "normal":
        mu = params.get("mu", 0.0)
        sigma = params.get("sigma", 1.0)
        if sigma <= 0:
            raise ValueError("σ must be > 0")
        d = stats.norm(loc=mu, scale=sigma)
        pdf = float(d.pdf(x_val))
        cdf = float(d.cdf(x_val))
        sf = float(d.sf(x_val))
        between = float(d.cdf(x_upper) - d.cdf(x_val)) if x_upper is not None else None
        inv_v = float(d.ppf(inv_p)) if inv_p is not None and 0 < inv_p < 1 else None
        xp = np.linspace(mu - 4 * sigma, mu + 4 * sigma, 300)
        yp = d.pdf(xp)
        return DistributionResult("Normal", pdf, cdf, sf, between, inv_v, mu, sigma, xp, yp, discrete=False)

    if name == "binomial":
        n = int(params.get("n", 10))
        p = params.get("p", 0.5)
        if n < 1 or not (0 <= p <= 1):
            raise ValueError("Require n >= 1 and 0 <= p <= 1")
        d = stats.binom(n=n, p=p)
        k = int(round(x_val))
        pmf = float(d.pmf(k))
        cdf = float(d.cdf(k))
        sf = float(1.0 - d.cdf(k - 1))
        between = float(d.cdf(int(round(x_upper))) - d.cdf(k - 1)) if x_upper is not None else None
        inv_v = float(d.ppf(inv_p)) if inv_p is not None and 0 < inv_p < 1 else None
        xp = np.arange(0, n + 1)
        yp = d.pmf(xp)
        return DistributionResult("Binomial", pmf, cdf, sf, between, inv_v, float(d.mean()), float(d.std()), xp, yp, discrete=True)

    if name == "poisson":
        lam = params.get("lambda", 4.0)
        if lam <= 0:
            raise ValueError("λ must be > 0")
        d = stats.poisson(mu=lam)
        k = int(round(x_val))
        pmf = float(d.pmf(k))
        cdf = float(d.cdf(k))
        sf = float(1.0 - d.cdf(k - 1))
        between = float(d.cdf(int(round(x_upper))) - d.cdf(k - 1)) if x_upper is not None else None
        inv_v = float(d.ppf(inv_p)) if inv_p is not None and 0 < inv_p < 1 else None
        hi = max(15, int(lam + 4 * math.sqrt(lam) + 2))
        xp = np.arange(0, hi + 1)
        yp = d.pmf(xp)
        return DistributionResult("Poisson", pmf, cdf, sf, between, inv_v, lam, math.sqrt(lam), xp, yp, discrete=True)

    if name == "student_t":
        df = params.get("df", 10.0)
        if df <= 0:
            raise ValueError("df must be > 0")
        d = stats.t(df=df)
        pdf = float(d.pdf(x_val))
        cdf = float(d.cdf(x_val))
        sf = float(d.sf(x_val))
        between = float(d.cdf(x_upper) - d.cdf(x_val)) if x_upper is not None else None
        inv_v = float(d.ppf(inv_p)) if inv_p is not None and 0 < inv_p < 1 else None
        xp = np.linspace(-5, 5, 300)
        yp = d.pdf(xp)
        std_val = math.sqrt(df / (df - 2)) if df > 2 else float("inf")
        return DistributionResult("Student-t", pdf, cdf, sf, between, inv_v, 0.0, std_val, xp, yp, discrete=False)

    if name == "chi2":
        df = params.get("df", 5.0)
        if df <= 0:
            raise ValueError("df must be > 0")
        d = stats.chi2(df=df)
        pdf = float(d.pdf(x_val))
        cdf = float(d.cdf(x_val))
        sf = float(d.sf(x_val))
        between = float(d.cdf(x_upper) - d.cdf(x_val)) if x_upper is not None else None
        inv_v = float(d.ppf(inv_p)) if inv_p is not None and 0 < inv_p < 1 else None
        xp = np.linspace(0.01, max(15.0, df + 4 * math.sqrt(2 * df)), 300)
        yp = d.pdf(xp)
        return DistributionResult("Chi-Square", pdf, cdf, sf, between, inv_v, df, math.sqrt(2 * df), xp, yp, discrete=False)

    raise ValueError(f"Unsupported distribution: {dist_name}")
