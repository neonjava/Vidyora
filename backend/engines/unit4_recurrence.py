"""Unit 4: Recurrence Relations Engine (1st-order, 2nd-order Characteristic Equation & Search Complexity)."""

from __future__ import annotations

import cmath
import math
from typing import Any, Dict, List


def solve_first_order(a0: float, c: float, d: float, periods: int) -> Dict[str, Any]:
    """Solve a_n = c * a_{n-1} + d by iteration and closed-form formula."""
    periods = max(1, min(periods, 24))
    iterative_seq: List[float] = [float(a0)]
    for _ in range(1, periods + 1):
        iterative_seq.append(c * iterative_seq[-1] + d)

    # Closed form:
    # If c == 1: a_n = a0 + n * d
    # Else: a_n = c^n * a0 + d * (c^n - 1) / (c - 1)
    closed_seq: List[float] = []
    for n in range(periods + 1):
        if abs(c - 1.0) < 1e-12:
            val = a0 + n * d
        else:
            val = (c ** n) * a0 + d * ((c ** n) - 1.0) / (c - 1.0)
        closed_seq.append(val)

    if abs(c - 1.0) < 1e-12:
        closed_formula = f"a_n = {a0:.2f} + {d:.2f}n"
    else:
        steady = d / (1.0 - c)
        coeff = a0 - steady
        closed_formula = f"a_n = ({coeff:.4f})·({c:.3f})^n + {steady:.4f}"

    rows = []
    max_err = 0.0
    for n in range(periods + 1):
        err = abs(iterative_seq[n] - closed_seq[n])
        max_err = max(max_err, err)
        rows.append({
            "period": n,
            "iterative": round(iterative_seq[n], 4),
            "closed_form": round(closed_seq[n], 4),
            "difference": round(err, 8),
        })

    return {
        "recurrence": f"a_n = ({c})·a_{{n-1}} + ({d}),  a_0 = {a0}",
        "iteration_expansion": (
            f"a_n = c^n a_0 + d(c^{{n-1}} + ... + c + 1) = c^n a_0 + d·(c^n - 1)/(c - 1)"
            if abs(c - 1.0) >= 1e-12
            else "a_n = a_0 + n·d"
        ),
        "closed_form_solution": closed_formula,
        "max_numerical_error": round(max_err, 10),
        "table": rows,
    }


def solve_second_order(c1: float, c2: float, a0: float, a1: float, periods: int) -> Dict[str, Any]:
    """Solve a_n = c1 * a_{n-1} + c2 * a_{n-2} via characteristic equation r^2 - c1*r - c2 = 0."""
    periods = max(2, min(periods, 24))

    # Iterative generation
    iterative_seq: List[float] = [float(a0), float(a1)]
    for _ in range(2, periods + 1):
        iterative_seq.append(c1 * iterative_seq[-1] + c2 * iterative_seq[-2])

    # Characteristic equation: r^2 - c1*r - c2 = 0
    disc = (c1 ** 2) + 4.0 * c2
    eps = 1e-9

    closed_seq: List[float] = []
    if disc > eps:
        root_type = "DISTINCT_REAL_ROOTS"
        sqrt_d = math.sqrt(disc)
        r1 = (c1 + sqrt_d) / 2.0
        r2 = (c1 - sqrt_d) / 2.0
        # A + B = a0; A*r1 + B*r2 = a1
        B = (a1 - a0 * r1) / (r2 - r1)
        A = a0 - B
        closed_formula = f"a_n = ({A:.4f})·({r1:.4f})^n + ({B:.4f})·({r2:.4f})^n"
        roots_info = {"r1": round(r1, 5), "r2": round(r2, 5), "A": round(A, 5), "B": round(B, 5)}
        for n in range(periods + 1):
            closed_seq.append(A * (r1 ** n) + B * (r2 ** n))
    elif abs(disc) <= eps:
        root_type = "REPEATED_REAL_ROOT"
        r = c1 / 2.0
        # A = a0; (A + B)*r = a1 => B = a1/r - a0 (if r != 0)
        A = a0
        B = (a1 / r - A) if abs(r) > eps else 0.0
        closed_formula = f"a_n = ({A:.4f} + {B:.4f}·n)·({r:.4f})^n"
        roots_info = {"r": round(r, 5), "multiplicity": 2, "A": round(A, 5), "B": round(B, 5)}
        for n in range(periods + 1):
            closed_seq.append((A + B * n) * (r ** n))
    else:
        root_type = "COMPLEX_CONJUGATE_ROOTS"
        sqrt_d = cmath.sqrt(disc)
        r1 = (c1 + sqrt_d) / 2.0
        r2 = (c1 - sqrt_d) / 2.0
        B = (a1 - a0 * r1) / (r2 - r1)
        A = a0 - B
        mag = abs(r1)
        theta = cmath.phase(r1)
        closed_formula = f"a_n = {mag:.4f}^n · [({(A+B).real:.4f})cos({theta:.4f}n) + ({(1j*(A-B)).real:.4f})sin({theta:.4f}n)]"
        roots_info = {"r1": f"{r1.real:.4f} + {r1.imag:.4f}i", "r2": f"{r2.real:.4f} - {abs(r2.imag):.4f}i"}
        for n in range(periods + 1):
            val = A * (r1 ** n) + B * (r2 ** n)
            closed_seq.append(val.real)

    rows = []
    max_err = 0.0
    for n in range(periods + 1):
        err = abs(iterative_seq[n] - closed_seq[n])
        max_err = max(max_err, err)
        rows.append({
            "period": n,
            "iterative": round(iterative_seq[n], 4),
            "closed_form": round(closed_seq[n], 4),
            "difference": round(err, 8),
        })

    return {
        "recurrence": f"a_n = ({c1})·a_{{n-1}} + ({c2})·a_{{n-2}},  a_0={a0}, a_1={a1}",
        "characteristic_equation": f"r² - ({c1})r - ({c2}) = 0",
        "discriminant": round(disc, 6),
        "root_type": root_type,
        "roots_and_constants": roots_info,
        "closed_form_solution": closed_formula,
        "max_numerical_error": round(max_err, 10),
        "table": rows,
    }


def analyze_search_recurrence(catalog_size: int = 1024) -> Dict[str, Any]:
    """Model repeated catalog binary search T(n) = T(n/2) + 1."""
    catalog_size = max(2, min(catalog_size, 1048576))
    steps = []
    n = catalog_size
    depth = 0
    while n >= 1:
        steps.append({"step": depth, "remaining_catalog": n, "comparisons_so_far": depth + 1})
        if n == 1:
            break
        n //= 2
        depth += 1

    return {
        "recurrence": "T(n) = T(⌊n/2⌋) + 1,  T(1) = 1",
        "closed_form": "T(n) = ⌊log₂(n)⌋ + 1 ∈ Θ(log n)",
        "catalog_size": catalog_size,
        "exact_comparisons": len(steps),
        "trace": steps,
    }


def compute_recurrence_suite(
    first_a0: float = 120.0,
    first_c: float = 0.85,
    first_d: float = 18.0,
    second_c1: float = 1.0,
    second_c2: float = 0.5,
    second_a0: float = 10.0,
    second_a1: float = 16.0,
    periods: int = 10,
    catalog_size: int = 1024,
) -> Dict[str, Any]:
    """Run full Unit 4 recurrence modeling suite."""
    return {
        "first_order_inventory": solve_first_order(first_a0, first_c, first_d, periods),
        "first_order_reservations": solve_first_order(max(2.0, round(second_a0, 1)), 0.75, 4.0, periods),
        "second_order_demand": solve_second_order(second_c1, second_c2, second_a0, second_a1, periods),
        "repeated_root_benchmark": solve_second_order(4.0, -4.0, 2.0, 6.0, min(periods, 8)),
        "counting_recurrence_fibonacci": solve_second_order(1.0, 1.0, 1.0, 2.0, min(periods, 10)),
        "catalog_search_recurrence": analyze_search_recurrence(catalog_size),
    }
