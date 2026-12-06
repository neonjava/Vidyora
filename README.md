# Intelligent Library Management System (UE25CS2301 PBL)

**PBL Title:** Mathematical Modelling and AI-Based Optimization of an Intelligent Library Management System  
**Course:** UE25CS2301 — Discrete Structures for Computing (Semester III, GM University)

## Features Implemented
- **Glassmorphism UI Theme:** Frosted glass interface (`backdrop-filter`) built around **Deep Aubergine (`#3A0F34`)**, **Ice Silver (`#DDE3E8`)**, and **Marigold (`#EAAA00`)**.
- **Integrated Library Prototype:** Interactive Issue / Return / Reserve circulation desk, student/book registration, live catalog search, and student eligibility toggling backed by **SQLite + SQLAlchemy**, enforcing Unit 1 logical eligibility rules atomically.
- **Unit 1 (Logic & Inference):** Propositions $P, Q, R, S$, algebraic simplification (De Morgan's & Double Negation), Modus Ponens / Modus Tollens / Disjunctive & Hypothetical Syllogism inference matrix, one-click scenarios, and full 16-row Truth Table.
- **Unit 2 (Counting & Induction):** Sum/Product rules, Permutations $P(n,r)$ & Combinations $C(n,r)$, Stars & Bars $C(n+r-1,r)$, Binomial Theorem expansion, Mathematical Induction verifier (`2^n`, triangular, sum of squares), and Well Ordering Principle proof.
- **Unit 3 (Relations, Functions & Hasse Diagrams):** Cartesian products ($S \times B$, $B \times C$, $B \times A$, $A \times C$), Injective/Surjective/Bijective classification, Composition & Inverse tables, Pigeon-hole Principle, Zero-One Matrices ($M_R$, $M_R^2$) & Relation Digraph SVG, Equivalence Partitions, and SVG Hasse Diagrams for Category Access Tiers & Book Priority Levels.
- **Unit 4 (Recurrence Relations):** 1st-order inventory & reservation recurrences, 2nd-order characteristic equation solver (distinct, repeated, and complex roots) with SVG plots & tables, Fibonacci counting benchmark, and Catalog Binary Search $T(n)$.
- **Unit 5 (Graph Theory & Prefix Codes):** Interactive SVG Library Network, BFS shortest path & distance matrix, Degree sequence & Handshaking Lemma, Tarjan's Blocks, Cut-Points, Bridges, Block Graph SVG, Cut-Point Graph SVG, Directed Recommendation Graph SVG, Live Bipartite Borrowing Graph, Self-Complementary $P_4$ check, and Huffman Prefix Codes with Binary Tree SVG.
- **Unit 6 (Mathematics for AI & Optimization):** Partial derivatives, Gradient vectors, Hessian eigenvalues & convexity classification (Convex Min, Saddle, Concave Max), Lagrange Multipliers constrained optimization & Utility Frontier SVG, multi-learning-rate Gradient Descent SVG curves, and live AI Book Recommendation Ranking.
- **Backend Inspector:** Real-time API execution trace badge, 6-Layer Request Lifecycle, SQLite Schema & Row-Count Inspector, and live execution logs (`/api/backend/architecture`, `/api/backend/logs`).

## Running Locally
```bash
python run.py
```
Then open `http://127.0.0.1:8000` in your browser.

## Running Tests
```bash
pytest -v
```
