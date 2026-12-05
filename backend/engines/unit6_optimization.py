"""Unit 6: Mathematics for AI and Optimization Engine.

Covers:
  - Multivariable Loss / Allocation Function:
      L(x, y) = a*(x - x0)^2 + b*(y - y0)^2 + c*(x - x0)*(y - y0) + k
    where x = STEM/AI book budget ($k) or copies, y = Core/Theory book budget ($k) or copies
  - Analytical Partial Derivatives, Gradient Vector ∇L(x, y), and Hessian Matrix H
  - Eigenvalues & Definiteness (Positive Definite => Strictly Convex & Global Minimum)
  - Constrained Optimization via Lagrange Multipliers:
      Maximize Cobb-Douglas Utility U(x, y) = x^alpha * y^beta  s.t. p_x*x + p_y*y = B
      (and Quadratic Cost Minimization subject to linear allocation constraint)
  - Gradient Descent Algorithm across multiple learning rates for convergence comparison
"""

from __future__ import annotations

import math
from typing import Any, Dict, List


def run_optimization_suite(
    a: float = 2.0,
    b: float = 1.5,
    c: float = 0.8,
    x0: float = 6.0,
    y0: float = 4.0,
    eval_x: float = 2.0,
    eval_y: float = 1.0,
    learning_rates: List[float] | None = None,
    iterations: int = 35,
    budget: float = 100.0,
    price_x: float = 5.0,
    price_y: float = 4.0,
    alpha: float = 0.6,
    beta: float = 0.4,
) -> Dict[str, Any]:
    """Compute multivariable calculus, Hessian convexity, Lagrange multipliers, and GD trajectories."""
    if learning_rates is None:
        learning_rates = [0.04, 0.15, 0.35, 0.52]

    iterations = max(5, min(iterations, 80))
    budget = max(10.0, budget)
    price_x = max(0.5, price_x)
    price_y = max(0.5, price_y)
    alpha = max(0.1, min(alpha, 5.0))
    beta = max(0.1, min(beta, 5.0))

    def loss(x: float, y: float) -> float:
        dx = x - x0
        dy = y - y0
        return a * (dx ** 2) + b * (dy ** 2) + c * dx * dy + 10.0

    def grad(x: float, y: float) -> List[float]:
        dx = x - x0
        dy = y - y0
        gx = 2.0 * a * dx + c * dy
        gy = 2.0 * b * dy + c * dx
        return [gx, gy]

    # Constant Hessian of the quadratic loss function:
    # H = [[2a, c], [c, 2b]]
    h11 = 2.0 * a
    h12 = c
    h21 = c
    h22 = 2.0 * b
    det_h = h11 * h22 - h12 * h21
    trace_h = h11 + h22
    disc = max(0.0, trace_h ** 2 - 4.0 * det_h)
    eig1 = (trace_h + math.sqrt(disc)) / 2.0
    eig2 = (trace_h - math.sqrt(disc)) / 2.0

    if eig1 > 0 and eig2 > 0:
        classification = "Positive Definite (Strictly Convex — Unique Global Minimum)"
        is_convex = True
    elif eig1 >= 0 and eig2 >= 0:
        classification = "Positive Semidefinite (Convex)"
        is_convex = True
    elif eig1 < 0 and eig2 < 0:
        classification = "Negative Definite (Strictly Concave — Global Maximum)"
        is_convex = False
    else:
        classification = "Indefinite (Saddle Point — Non-Convex)"
        is_convex = False

    grad_at_eval = grad(eval_x, eval_y)
    grad_norm = math.sqrt(grad_at_eval[0] ** 2 + grad_at_eval[1] ** 2)

    # Optimal theoretical step size for quadratic: 2 / (lambda_max + lambda_min), max stable < 2 / lambda_max
    max_stable_lr = (2.0 / eig1) if eig1 > 0 else 0.1

    # Run Gradient Descent for each requested learning rate
    gd_experiments: List[Dict[str, Any]] = []
    for lr in learning_rates[:5]:
        x, y = eval_x, eval_y
        trajectory = [{"iter": 0, "x": round(x, 4), "y": round(y, 4), "loss": round(loss(x, y), 4)}]
        status = "CONVERGED"
        for it in range(1, iterations + 1):
            gx, gy = grad(x, y)
            x_next = x - lr * gx
            y_next = y - lr * gy
            if abs(x_next) > 1e6 or abs(y_next) > 1e6 or math.isnan(x_next) or math.isnan(y_next):
                status = "DIVERGED"
                break
            x, y = x_next, y_next
            l_val = loss(x, y)
            trajectory.append({"iter": it, "x": round(x, 4), "y": round(y, 4), "loss": round(l_val, 4)})

        if status != "DIVERGED":
            final_dist = math.sqrt((x - x0) ** 2 + (y - y0) ** 2)
            if final_dist < 0.05:
                status = "CONVERGED"
            elif trajectory[-1]["loss"] > trajectory[0]["loss"]:
                status = "DIVERGING"
            else:
                status = "SLOW_CONVERGENCE"

        gd_experiments.append({
            "learning_rate": lr,
            "status": status,
            "final_x": trajectory[-1]["x"],
            "final_y": trajectory[-1]["y"],
            "final_loss": trajectory[-1]["loss"],
            "iterations_recorded": len(trajectory) - 1,
            "trajectory": trajectory,
        })

    # Lagrange Multipliers: Maximize U(x, y) = x^alpha * y^beta subject to g(x, y) = price_x*x + price_y*y - budget = 0
    # Solution: x* = (alpha / (alpha + beta)) * (budget / price_x)
    #           y* = (beta / (alpha + beta)) * (budget / price_y)
    #           lambda* = (alpha * x*^(alpha-1) * y*^beta) / price_x
    x_star = (alpha / (alpha + beta)) * (budget / price_x)
    y_star = (beta / (alpha + beta)) * (budget / price_y)
    u_star = (x_star ** alpha) * (y_star ** beta)
    lam_star = (alpha * (x_star ** (alpha - 1.0)) * (y_star ** beta)) / price_x

    # Also build convex feasible boundary samples along price_x*x + price_y*y = budget
    feasible_curve = []
    max_x = budget / price_x
    for i in range(1, 10):
        xi = max_x * (i / 10.0)
        yi = (budget - price_x * xi) / price_y
        ui = (xi ** alpha) * (yi ** beta)
        feasible_curve.append({"x": round(xi, 3), "y": round(yi, 3), "utility": round(ui, 4)})

    return {
        "loss_function": {
            "formula": f"L(x, y) = {a}(x - {x0})² + {b}(y - {y0})² + {c}(x - {x0})(y - {y0}) + 10",
            "partial_dx": f"∂L/∂x = {2*a}(x - {x0}) + {c}(y - {y0})",
            "partial_dy": f"∂L/∂y = {2*b}(y - {y0}) + {c}(x - {x0})",
            "eval_point": {"x": eval_x, "y": eval_y},
            "loss_at_eval": round(loss(eval_x, eval_y), 4),
            "gradient_at_eval": [round(grad_at_eval[0], 4), round(grad_at_eval[1], 4)],
            "gradient_norm": round(grad_norm, 4),
            "global_optimum": {"x": x0, "y": y0, "min_loss": 10.0},
        },
        "hessian_and_convexity": {
            "matrix": [[round(h11, 4), round(h12, 4)], [round(h21, 4), round(h22, 4)]],
            "determinant": round(det_h, 4),
            "trace": round(trace_h, 4),
            "eigenvalues": [round(eig1, 4), round(eig2, 4)],
            "is_convex": is_convex,
            "classification": classification,
            "max_stable_learning_rate": round(max_stable_lr, 4),
            "convex_set_note": (
                f"Feasible budget simplex {{(x, y) ≥ 0 : {price_x}x + {price_y}y ≤ {budget}}} is a convex polyhedral set "
                f"(intersection of closed half-spaces)."
            ),
        },
        "lagrange_multipliers": {
            "objective": f"Maximize U(x, y) = x^{alpha} · y^{beta} (Library Demand Satisfaction Utility)",
            "constraint": f"g(x, y) = {price_x}x + {price_y}y - {budget} = 0 (Budget / Shelf Constraint)",
            "lagrangian": f"ℒ(x, y, λ) = x^{alpha} y^{beta} - λ({price_x}x + {price_y}y - {budget})",
            "optimal_x": round(x_star, 4),
            "optimal_y": round(y_star, 4),
            "optimal_utility": round(u_star, 4),
            "lambda_shadow_price": round(lam_star, 4),
            "feasible_frontier": feasible_curve,
        },
        "gradient_descent_experiments": gd_experiments,
    }
