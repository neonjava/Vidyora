# Intelligent Library Management System (UE25CS2301 PBL)

**PBL Title:** Mathematical Modelling and AI-Based Optimization of an Intelligent Library Management System  
**Course:** UE25CS2301 — Discrete Structures for Computing (Semester III, GM University)

## Features Implemented
- **Integrated Library Prototype:** Interactive Issue / Return / Reserve circulation desk backed by **SQLite + SQLAlchemy**, enforcing Unit 1 logical eligibility rules atomically.
- **Unit 1 (Logic & Inference):** Propositions $P, Q, R, S$, algebraic simplification (De Morgan's & Double Negation), Modus Ponens / Modus Tollens inference derivation, and full 16-row Truth Table.
- **Unit 2 (Counting & Induction):** Sum/Product rules, Permutations $P(n,r)$ & Combinations $C(n,r)$, Stars & Bars $C(n+r-1,r)$, Binomial Theorem expansion, Mathematical Induction verifier, and Well Ordering Principle proof.
- **Unit 3 (Relations, Functions & Hasse Diagrams):** Cartesian products, Bijections/Composition/Inverse, Pigeon-hole Principle, Zero-One Matrices ($M_R$, $M_R^2$), Equivalence Partitions, and SVG Hasse Diagram for Category Partial Order.
- **Unit 4 (Recurrence Relations):** 1st-order inventory recurrence, 2nd-order characteristic equation solver (distinct, repeated, and complex roots) with SVG plots, and Catalog Binary Search $T(n)$.
- **Unit 5 (Graph Theory & Prefix Codes):** Interactive SVG Library Network, BFS shortest path, Degree sequence & Handshaking Lemma, Tarjan's Blocks, Cut-Points, Bridges, Block Graph, Cut-Point Graph, Directed Recommendation Graph, Self-Complementary $P_4$ check, and Huffman Prefix Codes.
- **Unit 6 (Mathematics for AI & Optimization):** Gradient vectors, Hessian eigenvalues & convexity classification, Lagrange Multipliers constrained optimization, and multi-learning-rate Gradient Descent SVG convergence curves.
- **How Backend Works (Live Inspector):** Real-time Backend Trace Drawer, 6-Layer Architecture Diagram, Request Waterfall, SQLite Schema & Row-Count Inspector, and Interactive API Playground.

## Running Locally
```bash
python run.py
```
Then open `http://127.0.0.1:8000` in your browser.

## Running Tests
```bash
pytest -v
```
