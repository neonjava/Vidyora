# Intelligent Library Management System (UE25CS2301)

Production-grade AI Library Management System built with **FastAPI**, **PostgreSQL / SQLite + Alembic**, **JWT Role-Based Access Control (Admin / Librarian / Student)**, **Hybrid AI Recommendations**, **Semantic & Fuzzy Search**, **Analytics & Demand Forecasting**, **QR/Barcode Check-In/Out**, **Email Reminders**, **Bulk CSV Import**, and an **Accessible Glassmorphism UI** (Deep Aubergine `#3A0F34`, Ice Silver `#DDE3E8`, Marigold `#EAAA00` with Dark & Light modes).

## System Architecture

```mermaid
flowchart LR
  UI["Glassmorphism SPA (Admin / Librarian / Student + Dark/Light Mode)"]
  API["FastAPI + OpenAPI (/docs) + JWT RBAC"]
  CIRC["Circulation & Ops (Renewals, Fines, QR, CSV, Email, Audit Log)"]
  AI["Hybrid AI Recommender & Semantic/Fuzzy Search"]
  AN["Analytics & Demand Forecasting"]
  LAB["Insights Lab (Discrete Math Units 1–6)"]
  DB[("PostgreSQL (Prod) / SQLite (Dev) + Alembic")]

  UI -->|HTTPS / Bearer JWT| API
  API --> CIRC
  API --> AI
  API --> AN
  API --> LAB
  CIRC --> DB
  AI --> DB
  AN --> DB
```

## Key Features
- **Authentication & RBAC:** HS256 JWT tokens (`PyJWT` + `bcrypt`), self-registration, and separate role dashboards for **Admin**, **Librarian**, and **Student**.
- **Full Circulation:** 14-day due dates, online renewals (+7 days, max 2, waitlist-checked), ₹10/day overdue fines, fine settlement, overdue sweeper, reservation queues, and immutable **Audit Log**.
- **Hybrid AI & Search:** Content-based TF-IDF + User-User Collaborative Filtering recommendations (`GET /api/ai/recommendations`) and typo/synonym-tolerant Natural-Language Search (`GET /api/ai/search`).
- **Analytics Dashboard:** Live demand forecasting, popular titles, overdue trends by department, and low-stock / out-of-stock inventory alerts (`GET /api/analytics/overview`).
- **Library Operations:** QR SVG generation (`GET /api/library/books/{id}/qr`), smart QR/Barcode check-in & check-out (`POST /api/library/scan`), SMTP/simulated overdue & due-soon email reminders (`POST /api/notifications/send-reminders`), and bulk CSV book import (`POST /api/library/books/import-csv`).
- **Insights Lab (Units 1–6):** Propositional Logic & Inference, Combinatorics & Induction, Relations/Matrices/Hasse Diagrams, Recurrence Relations, Graph Theory & Huffman Codes, and Gradient/Hessian/Lagrange Optimization explaining live system decisions.
- **UI & Accessibility:** Responsive Glassmorphism design in Deep Aubergine (`#3A0F34`), Ice Silver (`#DDE3E8`), and Marigold (`#EAAA00`) with Dark/Light theme toggle, skip link, ARIA attributes, and keyboard focus rings.

## Demo Accounts
| Role | Username | Password |
| :--- | :--- | :--- |
| **Admin** | `admin` | `admin123` |
| **Librarian** | `librarian` | `lib123` |
| **Student (Eligible)** | `4GM24CS001` | `student123` |
| **Student (Overdue)** | `4GM24AI008` | `student123` |

## Running Locally (SQLite Dev)
```bash
pip install -r requirements.txt
alembic upgrade head
python run.py
```
Open `http://127.0.0.1:8000` in your browser, or view interactive OpenAPI docs at `http://127.0.0.1:8000/docs`.

## Running with Docker Compose (PostgreSQL Production Stack)
```bash
docker compose up --build
```
This launches PostgreSQL 16 (`db`), runs `alembic upgrade head`, and starts FastAPI (`web`) on port `8000`.

## Running Tests & Coverage (>80% Gate)
```bash
pytest --cov=backend --cov-report=term-missing --cov-fail-under=80 -v
```
