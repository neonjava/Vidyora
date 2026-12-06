"""Unit 2: Counting and Combinatorics Engine.

Covers:
  - Sum Rule & Product Rule for library resource selection
  - Permutations P(n, r) & Combinations C(n, r)
  - Binomial Theorem expansion (a + b)^n & allocation term analysis
  - Combinations with Repetition C(n + r - 1, r) (Stars and Bars)
  - Mathematical Induction verifier for counting & allocation formulas
  - Well Ordering Principle (WOP) constructive proof on library queues/overdue sets
"""

from __future__ import annotations

import math
from typing import Any, Dict, List


def compute_counting(
    n_books: int = 8,
    r_select: int = 3,
    dept_counts: List[int] | None = None,
    n_bins: int = 4,
    r_copies: int = 6,
    binomial_n: int = 5,
    binomial_a: float = 0.7,
    binomial_b: float = 0.3,
    induction_n: int = 6,
    induction_formula: str = "subset_sum",
    overdue_days_sample: List[int] | None = None,
) -> Dict[str, Any]:
    """Compute Unit 2 combinatorics, binomial, induction, and WOP results."""
    if dept_counts is None:
        dept_counts = [3, 2, 3]
    if overdue_days_sample is None:
        overdue_days_sample = [12, 5, 8, 5, 19]

    # Clamp inputs to safe bounded values
    n_books = max(1, min(n_books, 30))
    r_select = max(0, min(r_select, n_books))
    n_bins = max(1, min(n_bins, 20))
    r_copies = max(0, min(r_copies, 25))
    binomial_n = max(1, min(binomial_n, 12))
    induction_n = max(1, min(induction_n, 15))

    # 1. Sum Rule & Product Rule
    valid_depts = [max(0, c) for c in dept_counts if c > 0] or [1]
    sum_rule_total = sum(valid_depts)
    product_rule_total = 1
    for c in valid_depts:
        product_rule_total *= c

    # 2. Permutations & Combinations
    permutations = math.perm(n_books, r_select)
    combinations = math.comb(n_books, r_select)

    # 3. Combinations with Repetition (Stars and Bars): C(n + r - 1, r)
    comb_with_rep = math.comb(n_bins + r_copies - 1, r_copies)
    # Positive allocation (at least 1 copy per department) if r_copies >= n_bins
    positive_comb_with_rep = (
        math.comb(r_copies - 1, n_bins - 1) if r_copies >= n_bins else 0
    )

    # 4. Binomial Theorem: (a + b)^n = sum_{k=0}^{n} C(n, k) a^{n-k} b^k
    binomial_terms: List[Dict[str, Any]] = []
    binomial_sum = 0.0
    for k in range(binomial_n + 1):
        coeff = math.comb(binomial_n, k)
        term_val = coeff * (binomial_a ** (binomial_n - k)) * (binomial_b ** k)
        binomial_sum += term_val
        binomial_terms.append({
            "k": k,
            "coefficient": coeff,
            "symbolic": f"{coeff} · a^{binomial_n - k} · b^{k}",
            "value": round(term_val, 6),
        })

    # 5. Mathematical Induction Verifier
    induction_steps: List[Dict[str, Any]] = []
    if induction_formula == "triangular":
        # Sum_{i=1}^n i = n(n+1)/2 (cumulative daily reservation slots)
        statement = "P(n): ∑_{i=1}^{n} i = n(n + 1) / 2 (Cumulative priority queue comparisons)"
        base_lhs, base_rhs = 1, 1 * 2 // 2
        running = 0
        for k in range(1, induction_n + 1):
            running += k
            rhs = k * (k + 1) // 2
            induction_steps.append({
                "n": k,
                "lhs": running,
                "rhs": rhs,
                "verified": running == rhs,
            })
        inductive_step_proof = (
            "Assume P(k): ∑_{i=1}^k i = k(k+1)/2. "
            "Then ∑_{i=1}^{k+1} i = k(k+1)/2 + (k+1) = (k+1)(k+2)/2 = P(k+1)."
        )
    elif induction_formula == "sum_of_squares":
        # Sum_{i=1}^n i^2 = n(n+1)(2n+1)/6 (multi-tier shelf rack capacity)
        statement = "P(n): ∑_{i=1}^{n} i² = n(n + 1)(2n + 1) / 6 (Hierarchical shelf rack capacity)"
        base_lhs, base_rhs = 1, 1
        running = 0
        for k in range(1, induction_n + 1):
            running += k * k
            rhs = k * (k + 1) * (2 * k + 1) // 6
            induction_steps.append({
                "n": k,
                "lhs": running,
                "rhs": rhs,
                "verified": running == rhs,
            })
        inductive_step_proof = (
            "Assume P(k): ∑_{i=1}^k i² = k(k+1)(2k+1)/6. "
            "Adding (k+1)² yields (k+1)[k(2k+1) + 6(k+1)]/6 = (k+1)(k+2)(2k+3)/6 = P(k+1)."
        )
    else:
        # Sum_{k=0}^n C(n, k) = 2^n (Total possible subset selections of n books)
        statement = "P(n): ∑_{k=0}^{n} C(n, k) = 2^n (Total distinct book-bundle subsets from n titles)"
        base_lhs, base_rhs = 1, 1  # n=0 -> C(0,0)=1 = 2^0
        for k in range(0, induction_n + 1):
            lhs = sum(math.comb(k, j) for j in range(k + 1))
            rhs = 2 ** k
            induction_steps.append({
                "n": k,
                "lhs": lhs,
                "rhs": rhs,
                "verified": lhs == rhs,
            })
        inductive_step_proof = (
            "Assume P(k): ∑_{j=0}^k C(k, j) = 2^k. By Pascal's Identity C(k+1, j) = C(k, j-1) + C(k, j), "
            "each subset of size k either excludes or includes the (k+1)-th book, doubling the count: 2 · 2^k = 2^{k+1}."
        )

    # 6. Well Ordering Principle (WOP)
    positive_overdue = sorted([d for d in overdue_days_sample if isinstance(d, int) and d > 0])
    wop_non_empty = len(positive_overdue) > 0
    wop_least = positive_overdue[0] if wop_non_empty else None

    return {
        "fundamental_counting": {
            "department_book_counts": valid_depts,
            "sum_rule": {
                "formula": " + ".join(map(str, valid_depts)),
                "result": sum_rule_total,
                "interpretation": "Total ways to pick 1 book from ANY single department (mutually exclusive choices).",
            },
            "product_rule": {
                "formula": " × ".join(map(str, valid_depts)),
                "result": product_rule_total,
                "interpretation": "Total ways to assemble a reading bundle containing 1 book from EACH department.",
            },
        },
        "arrangements_and_selections": {
            "n_books": n_books,
            "r_select": r_select,
            "permutations": {
                "formula": f"P({n_books}, {r_select}) = {n_books}! / ({n_books - r_select})!",
                "result": permutations,
                "interpretation": "Ordered shelf display arrangements of r books chosen from n distinct titles.",
            },
            "combinations": {
                "formula": f"C({n_books}, {r_select}) = {n_books}! / ({r_select}! · {n_books - r_select}!)",
                "result": combinations,
                "interpretation": "Unordered syllabus reading lists of r books chosen from n distinct titles.",
            },
        },
        "combinations_with_repetition": {
            "n_bins": n_bins,
            "r_copies": r_copies,
            "formula": f"C({n_bins} + {r_copies} - 1, {r_copies}) = C({n_bins + r_copies - 1}, {r_copies})",
            "result": comb_with_rep,
            "positive_allocation_result": positive_comb_with_rep,
            "interpretation": (
                f"Ways to distribute {r_copies} identical book copies across {n_bins} library branches/shelves "
                f"(or {positive_comb_with_rep} ways if every branch must receive at least 1 copy)."
            ),
        },
        "binomial_theorem": {
            "n": binomial_n,
            "a": binomial_a,
            "b": binomial_b,
            "direct_power": round((binomial_a + binomial_b) ** binomial_n, 6),
            "expansion_sum": round(binomial_sum, 6),
            "terms": binomial_terms,
            "interpretation": (
                "Models probability/weight distribution across n borrowing events with return probability a and overdue probability b."
            ),
        },
        "mathematical_induction": {
            "formula_key": induction_formula,
            "statement": statement,
            "base_case": {"lhs": base_lhs, "rhs": base_rhs, "verified": base_lhs == base_rhs},
            "inductive_step_proof": inductive_step_proof,
            "verification_table": induction_steps,
            "all_verified": all(row["verified"] for row in induction_steps),
        },
        "well_ordering_principle": {
            "input_set_S": positive_overdue,
            "is_non_empty_subset_of_N": wop_non_empty,
            "least_element": wop_least,
            "proof_argument": (
                f"By the Well Ordering Principle, every non-empty subset S ⊆ ℤ⁺ has a unique least element. "
                f"For overdue durations S = {positive_overdue}, the minimum overdue duration is {wop_least} days, "
                f"guaranteeing deterministic termination when processing the earliest-due penalty / priority queue."
                if wop_non_empty
                else "Set S is empty; add positive integers to demonstrate the Well Ordering Principle."
            ),
        },
    }
