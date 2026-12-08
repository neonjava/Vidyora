# Vidyora, an Intelligent Library (UE25CS2301)

Pick a student, pull a book off the shelf, and follow that one request through the library. Each of the six
stations applies one course unit to it, using live data, and stamps a finding on the borrow slip.

**Live page (read-only, sample data):** https://neonjava.github.io/Vidyora/

Press **Show me around** for eight short cards in everyday words, with the working behind **More detail**. The shelf, the floor plan and the loss bowl are 3D
(drag to turn), and the QR code on the borrow slip opens the same walk on a phone. To rebuild the hosted page, run
`python scripts/build_pages.py <folder>` and publish that folder on the `gh-pages` branch.

Every station has a **What is the maths doing?** panel (plain words, live numbers, the line of Python, likely
questions), and the page ends with a one-screen summary.

**QR kit** (`#kit`): print student cards, book tags and room signs. Scan a card, then a book tag, and the phone
shows that request. Scan a room sign and it shows the shortest path from there to the book.

## Test the full app (team)

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/neonjava/Vidyora?ref=vidyora-ui)

1. Click the badge, sign in to your own GitHub account and press **Create codespace**.
2. Wait for the terminal to say Vidyora is starting, then open the **Ports** tab and click the globe next to 8000.
3. Open **Counter** and sign in with a demo account (below).

Each person gets a separate copy with sample data. Keep the port **private**, and delete the codespace when done.

| Station | Unit | What you can do there |
| :--- | :--- | :--- |
| At the gate | 1 Logic | Flip P, Q, R, S and watch the Karnaugh map and proof change |
| At the shelf | 2 Counting | See the actual book bags the student could still take |
| In the card catalogue | 3 Relations | Switch relations; matrix, partitions and Hasse diagrams follow |
| In the almanac | 4 Recurrence | Forecast the copies on the shelf week by week |
| On the floor | 5 Graphs | Close a corridor and see which rooms are cut off |
| At the purchase desk | 6 Optimisation | Compare learning rates on a contour map; spend a budget |

The **Counter** page handles data entry, returns, renewals, fines, search, QR, CSV import, reminders and accounts.
`GET /api/walk/{student_id}/{book_id}` returns the whole walk as JSON (`backend/walk.py`). Weekly return rate,
book prices and budget are not in the data, so they are stated assumptions and shown as such on the page.

Built with **FastAPI**, **PostgreSQL / SQLite + Alembic**, **JWT roles (Admin / Librarian / Student)** and a
plain HTML, CSS and JavaScript front end in a light, low-contrast style.

## System Architecture

```mermaid
flowchart LR
  UI["The walk + Counter (plain JavaScript)"]
  API["FastAPI + OpenAPI (/docs) + JWT RBAC"]
  CIRC["Circulation & Ops (Renewals, Fines, QR, CSV, Email, Audit Log)"]
  AI["Hybrid AI Recommender & Semantic/Fuzzy Search"]
  AN["Analytics & Demand Forecasting"]
  LAB["The walk (Units 1–6 on one request)"]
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
