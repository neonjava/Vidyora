"""Unit 1: Logic-Based Eligibility and Decision-Making Engine.

Propositions:
  P: Student is eligible (active enrollment & under borrow limit)
  Q: Book copy is currently available (available_copies > 0)
  R: Student has overdue books / unpaid penalty
  S: Book has active reservation priority by another student (or waitlist lock)
"""

from __future__ import annotations

from itertools import product
from typing import Any, Dict, List


PROPOSITIONS: Dict[str, str] = {
    "P": "Student is eligible (active ID & borrow count < limit)",
    "Q": "Book is available in inventory (available_copies > 0)",
    "R": "Student has an overdue book / penalty flag",
    "S": "Book is blocked by another student's active reservation",
}


def evaluate_rules(p: bool, q: bool, r: bool, s: bool, action: str = "ISSUE") -> Dict[str, Any]:
    """Evaluate automated library decisions using propositional logic & rules of inference."""
    # Core logical formulas
    # Direct Issue Condition: (P -> (~R ^ Q ^ ~S)) evaluated as P ^ Q ^ ~R ^ ~S
    can_issue = p and q and (not r) and (not s)
    # Reservation Condition: Eligible, no overdue, and either unavailable OR reserved by others
    can_reserve = p and (not r) and ((not q) or s)
    # Return Condition: Always valid if an active borrowing exists, clears R if overdue=True
    can_return = True

    # Unsimplified raw policy expression: ~(~P v R) ^ ~(~Q v S)
    raw_issue = (not ((not p) or r)) and (not ((not q) or s))
    # Simplified via De Morgan + Double Negation: (P ^ ~R) ^ (Q ^ ~S)
    simplified_issue = (p and (not r)) and (q and (not s))

    # Build Rules of Inference trace
    inference_steps: List[Dict[str, str]] = []
    if action.upper() == "ISSUE":
        inference_steps.append({
            "step": "Premise 1 (Policy Axiom)",
            "formula": "(P ∧ ¬R) ∧ (Q ∧ ¬S) → AllowIssue",
            "value": "True (System Axiom)",
            "rule": "Universal Policy Rule",
        })
        inference_steps.append({
            "step": "Premise 2 (Observed State)",
            "formula": f"P={p}, Q={q}, R={r}, S={s}",
            "value": f"P∧¬R={p and (not r)}, Q∧¬S={q and (not s)}",
            "rule": "State Valuation",
        })
        if can_issue:
            inference_steps.append({
                "step": "Step 3 (Conjunction + Modus Ponens)",
                "formula": "Since (P ∧ ¬R) ∧ (Q ∧ ¬S) is True and ((P ∧ ¬R) ∧ (Q ∧ ¬S) → AllowIssue), therefore AllowIssue = True",
                "value": "ISSUE APPROVED",
                "rule": "Modus Ponens (MP)",
            })
        else:
            reasons = []
            if not p:
                reasons.append("¬P (Student ineligible or at borrow limit)")
            if r:
                reasons.append("R (Overdue penalty active)")
            if not q:
                reasons.append("¬Q (Zero copies available)")
            if s:
                reasons.append("S (Reserved by higher-priority waitlist student)")
            inference_steps.append({
                "step": "Step 3 (Modus Tollens / Contrapositive)",
                "formula": "¬AllowIssue ← ¬P ∨ R ∨ ¬Q ∨ S (De Morgan's Law on negated antecedent)",
                "value": f"ISSUE DENIED: {', '.join(reasons)}",
                "rule": "Modus Tollens + De Morgan",
            })
            if can_reserve:
                inference_steps.append({
                    "step": "Step 4 (Disjunctive Syllogism Fallback)",
                    "formula": "(P ∧ ¬R) ∧ (¬Q ∨ S) → AllowReserve",
                    "value": "RESERVATION RECOMMENDED",
                    "rule": "Disjunctive Syllogism + Modus Ponens",
                })
    elif action.upper() == "RESERVE":
        inference_steps.append({
            "step": "Premise 1 (Reservation Policy)",
            "formula": "(P ∧ ¬R) ∧ (¬Q ∨ S) → AllowReserve",
            "value": "True (System Axiom)",
            "rule": "Policy Implication",
        })
        if can_reserve:
            inference_steps.append({
                "step": "Step 2 (Modus Ponens)",
                "formula": f"P={p}, ¬R={not r}, (¬Q ∨ S)={(not q) or s} ⇒ AllowReserve = True",
                "value": "RESERVATION APPROVED",
                "rule": "Modus Ponens (MP)",
            })
        else:
            inference_steps.append({
                "step": "Step 2 (Denial via Contrapositive)",
                "formula": "¬P ∨ R ∨ (Q ∧ ¬S) → ¬AllowReserve",
                "value": "RESERVATION DENIED (either ineligible/overdue or book is directly issuable!)",
                "rule": "Modus Tollens",
            })
    else:  # RETURN
        inference_steps.append({
            "step": "Premise 1 (Return Obligation)",
            "formula": "ActiveLoan → (AllowReturn ∧ (Q' := True))",
            "value": "RETURN ACCEPTED",
            "rule": "Hypothetical Syllogism",
        })
        if r:
            inference_steps.append({
                "step": "Premise 2 (Overdue Clearance)",
                "formula": "AllowReturn ∧ R → ClearPenalty (R' := False if no other overdue loans)",
                "value": "OVERDUE FLAG CLEARED ON RETURN",
                "rule": "Modus Ponens (MP)",
            })
        if s:
            inference_steps.append({
                "step": "Premise 3 (Waitlist Dispatch)",
                "formula": "AllowReturn ∧ S → NotifyWaitlistRank1",
                "value": "NEXT WAITLIST STUDENT ELIGIBLE FOR ISSUE",
                "rule": "Modus Ponens (MP)",
            })

    # Formal Rules of Inference summary demonstrating all core rules on current state
    rules_of_inference_matrix = [
        {
            "rule": "Modus Ponens (MP)",
            "schema": "((P ∧ Q ∧ ¬R ∧ ¬S) → AllowIssue), (P ∧ Q ∧ ¬R ∧ ¬S) ⊢ AllowIssue",
            "applies": can_issue,
            "outcome": "AllowIssue = True" if can_issue else "Antecedent not satisfied",
        },
        {
            "rule": "Modus Tollens (MT)",
            "schema": "((P ∧ Q ∧ ¬R ∧ ¬S) → AllowIssue), ¬AllowIssue ⊢ ¬P ∨ ¬Q ∨ R ∨ S",
            "applies": not can_issue,
            "outcome": "Issue blocked; at least one disqualifier holds" if not can_issue else "Not triggered (issue valid)",
        },
        {
            "rule": "Disjunctive Syllogism (DS)",
            "schema": "(¬Q ∨ S), Q ⊢ S  (or (¬Q ∨ S), ¬S ⊢ ¬Q)",
            "applies": (not q) or s,
            "outcome": "Waitlist reservation path active" if ((not q) or s) else "Copy free & unreserved",
        },
        {
            "rule": "Hypothetical Syllogism (HS)",
            "schema": "(ActiveLoan → ReturnAllowed), (ReturnAllowed → InventoryRestored) ⊢ ActiveLoan → InventoryRestored",
            "applies": True,
            "outcome": "Return always restores available_copies by +1",
        },
    ]

    # Simplification demonstration using Laws of Logic
    simplification_chain = [
        {
            "step": 1,
            "expression": "¬(¬P ∨ R) ∧ ¬(¬Q ∨ S)",
            "law": "Original Raw Rule Expression",
            "result": raw_issue,
        },
        {
            "step": 2,
            "expression": "(¬¬P ∧ ¬R) ∧ (¬¬Q ∧ ¬S)",
            "law": "De Morgan's Law: ¬(A ∨ B) ≡ ¬A ∧ ¬B",
            "result": raw_issue,
        },
        {
            "step": 3,
            "expression": "(P ∧ ¬R) ∧ (Q ∧ ¬S)",
            "law": "Double Negation Law: ¬¬A ≡ A",
            "result": simplified_issue,
        },
        {
            "step": 4,
            "expression": "P ∧ Q ∧ ¬R ∧ ¬S",
            "law": "Associative & Commutative Laws of Conjunction",
            "result": simplified_issue,
        },
    ]

    # Full 16-row truth table for P, Q, R, S
    truth_table: List[Dict[str, Any]] = []
    tautology_verified = True
    for pv, qv, rv, sv in product([True, False], repeat=4):
        raw_val = (not ((not pv) or rv)) and (not ((not qv) or sv))
        simp_val = pv and qv and (not rv) and (not sv)
        equiv_biconditional = (raw_val == simp_val)
        if not equiv_biconditional:
            tautology_verified = False
        res_val = pv and (not rv) and ((not qv) or sv)
        if simp_val:
            decision = "ISSUE"
        elif res_val:
            decision = "RESERVE"
        else:
            decision = "DENY"
        truth_table.append({
            "P": pv,
            "Q": qv,
            "R": rv,
            "S": sv,
            "raw_expr": raw_val,
            "simplified_expr": simp_val,
            "equivalent": equiv_biconditional,
            "reserve_expr": res_val,
            "decision": decision,
            "is_current": (pv == p and qv == q and rv == r and sv == s),
        })

    if action.upper() == "ISSUE":
        final_decision = "APPROVED: ISSUE BOOK" if can_issue else ("DENIED FOR ISSUE (CAN RESERVE)" if can_reserve else "DENIED")
    elif action.upper() == "RESERVE":
        final_decision = "APPROVED: ADD TO WAITLIST" if can_reserve else ("BOOK IS DIRECTLY ISSUABLE" if can_issue else "DENIED")
    else:
        final_decision = "APPROVED: RETURN PROCESSED"

    return {
        "propositions": PROPOSITIONS,
        "inputs": {"P": p, "Q": q, "R": r, "S": s, "action": action.upper()},
        "decisions": {
            "can_issue": can_issue,
            "can_reserve": can_reserve,
            "can_return": can_return,
            "final_decision": final_decision,
        },
        "simplification_chain": simplification_chain,
        "equivalence_tautology_verified": tautology_verified,
        "inference_steps": inference_steps,
        "rules_of_inference_summary": rules_of_inference_matrix,
        "truth_table": truth_table,
    }
