# Event Ticket Booking System

## Project overview

A web app for booking event tickets. Users can browse upcoming events, search and filter them, book tickets, and view or cancel their own bookings. Admins can also create, edit and delete events and add seats.

It was built test-first (red → green → refactor) for the Incubyte TDD kata. Every behaviour started as a failing test, and the commit history shows each `test:` commit followed by its `feat:` commit.

## Tech stack

| Layer | Tools |
|---|---|
| Backend | FastAPI, SQLAlchemy 2, PostgreSQL 16 (Docker), pytest |
| Auth | Argon2 password hashing (argon2-cffi), JWT access tokens (PyJWT, HS256) |
| Frontend | React, Vite, TypeScript, Tailwind CSS |
| Frontend tests | Vitest, React Testing Library |

## Setup and run locally

All commands are for Windows PowerShell. Run them from the repository root unless a step says otherwise.

### Prerequisites

- Docker Desktop
- Python 3.11+
- Node.js

### 1. Start the databases

```powershell
docker compose up -d
```

This starts two Postgres 16 containers: the dev database on port **5434** (`event_booking`) and the test database on port **5433** (`event_booking_test`).

### 2. Configure the environment

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set:

- `JWT_SECRET`: a long random string. You can generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
- `DEMO_ADMIN_EMAIL` and `DEMO_ADMIN_PASSWORD`: the admin account that `seed_demo` creates.

The backend reads `.env` from the repository root.

### 3. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python -m app.seed_demo
uvicorn app.main:app --reload
```

- `seed_demo` creates the demo admin and six upcoming sample events. It skips anything that already exists, so it is safe to run again.
- The tables are created when the app starts.
- The API runs at `http://localhost:8000`, with interactive docs at `http://localhost:8000/docs`.

Optional: create another admin.

```powershell
python -m app.create_admin <email> <password>
```

### 4. Frontend

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The Vite dev server forwards `/api` requests to `http://localhost:8000`.

### 5. Tests

Backend (from `backend/` with the venv active; needs the test database container running):

```powershell
pytest --cov=app
```

Frontend (from `frontend/`):

```powershell
npm test
```

## API endpoints

Every endpoint except `/api/auth/*` and `/health` needs an `Authorization: Bearer <token>` header. Without a valid token, the response is **401**.

| Method | Path | Who | Success | Errors |
|---|---|---|---|---|
| POST | `/api/auth/register` | Anyone | 201 | 409 email taken, 422 invalid input |
| POST | `/api/auth/login` | Anyone | 200 `{access_token, token_type, user}` | 401 wrong email or password, 422 invalid input |
| GET | `/api/events` | Logged in | 200 upcoming events | 401 |
| GET | `/api/events/search` | Logged in | 200 | 401, 422 unknown category, inverted range or bad value |
| GET | `/api/events/{id}` | Logged in | 200 | 401, 404 |
| POST | `/api/events` | **Admin** | 201 | 401, 403, 409 duplicate code, 422 |
| PUT | `/api/events/{id}` | **Admin** | 200 | 401, 403, 404, 409 duplicate code, 422 |
| DELETE | `/api/events/{id}` | **Admin** | 204 | 401, 403, 404, 409 event has bookings |
| POST | `/api/events/{id}/add-seats` `{"seats": n}` | **Admin** | 200 | 401, 403, 404, 422 |
| POST | `/api/events/{id}/book` `{"tickets": n}` | Logged in | 201 booking with event summary | 401, 404, 409 not enough seats or event started, 422 |
| GET | `/api/bookings/me` | Logged in | 200 own bookings, newest first | 401 |
| POST | `/api/bookings/{id}/cancel` | Booking owner | 200 | 401, 403 not owner, 404, 409 already cancelled or event started |
| GET | `/health` | Anyone | 200 | n/a |

Domain errors are mapped to status codes in one place, `backend/app/api/errors.py`. Error responses use FastAPI's `{"detail": ...}` format.

## Business rules

Test files are in `backend/tests/` unless they start with `frontend/`.

| Rule | Covered by |
|---|---|
| An event code must be unique, both when creating and when updating an event | `test_event_service.py`, `test_api_admin_events.py` |
| Ticket count must be a whole number ≥ 1 and no more than the seats available. An invalid request leaves the seats unchanged | `test_booking_service.py`, `test_api_bookings.py` |
| Events that have already started cannot be booked | `test_booking_service.py`, `test_api_bookings.py`, `frontend/src/components/BookForm.test.tsx` |
| A booking records the user, event, tickets, total price (ticket price at booking × tickets), booking time and status. Changing the event's price later does not change existing totals | `test_booking_service.py`, `test_api_bookings.py` |
| Only the booking's owner can cancel it, only before the event starts, and only once. Cancelling returns the tickets to the event | `test_booking_service.py`, `test_api_bookings.py`, `frontend/src/components/BookingRow.test.tsx` |
| Sold-out events cannot be booked in the UI | `frontend/src/components/BookForm.test.tsx` |
| Admin-only actions (create, update, delete, add seats) are refused for regular users | `test_api_admin_events.py` |
| Adding seats requires a whole number ≥ 1 | `test_event_service.py`, `test_api_admin_events.py` |
| An event with bookings cannot be deleted | `test_booking_service.py`, `test_api_admin_events.py` |
| Search: name and venue match partially and case-insensitively, category matches exactly, date and price ranges are inclusive, and only upcoming events are returned | `test_event_service.py`, `test_api_events.py` |

## Assumptions and decisions

- **Search dates** are UTC calendar days. `date_to` includes the whole day.
- **Categories** are fixed: `concert`, `conference`, `sports`, `theatre`. They are stored as strings and validated by a Python enum.
- **`seats_available`** is a stored counter. It cannot be changed via `PUT`; only booking, cancelling and add-seats change it.
- **Deleting an event** is refused if it has any booking, cancelled ones included, so that booking history is kept.
- **Admins** are created only with `seed_demo` or `create_admin`, never through `register`.
- **Emails** are case-insensitive: they are trimmed and lowercased before being stored and compared.
- **Tickets and seats** must be strict whole numbers ≥ 1. `true`, `"2"` and `2.0` are rejected with 422.
- **`starts_at`** must include a timezone. A timestamp without one is rejected with 422.
- **Event reads** require login, as the spec requires.
- **Tables** are created with SQLAlchemy `create_all` at startup. Alembic migrations were not used.
- **Concurrency:** booking and cancelling use conditional `UPDATE`s (`WHERE seats_available >= n` and `WHERE status = 'confirmed'`), so concurrent requests cannot oversell seats or cancel twice. No test exercises actual concurrency.
- **Deployment:** none; the project runs locally only.

## Test report

Full report: [`docs/test-report.txt`](docs/test-report.txt)

- **Backend:** 175 tests pass, with 98% coverage of `app/`.
- **Frontend:** Vitest + React Testing Library tests for when the Book and Cancel buttons are disabled.

The backend tests run against a separate Postgres test database. Each test runs inside a transaction that is rolled back afterwards, so tests never see each other's data.

## Screenshots

**Admin dashboard:** the events list with admin controls (add seats, edit, delete).

![Admin dashboard](docs/dashboard-admin.png)

**User dashboard:** a regular user browsing upcoming events and booking tickets.

![User dashboard](docs/dashboard-user.png)

**Duplicate event code:** creating an event with an existing code shows the API's 409 message.

![Duplicate code error](docs/duplicate-code-error.png)

**Deleting an event with bookings:** the API refuses with 409 and the message is shown on the card.

![Delete refused because the event has bookings](docs/delete-has-bookings.png)

**My bookings:** the user's bookings with Cancel, which is disabled for cancelled bookings.

![My bookings](docs/my-bookings.png)

**Sold out:** the Book button is disabled once no seats are left.

![Sold-out event](docs/sold-out.png)

## My AI Usage

### Tools used
- **Claude Code**: one session for the whole project, backend (FastAPI, tests, API) and frontend (React SPA).

### How I used them
Claude Code wrote the tests and the implementation in strict red → green → refactor steps. I made it show me each failing test before any code, and each step is a separate commit with the AI co-author trailer.
- I gave Claude Code the spec's business rules and endpoint list as text, and I made the design decisions where the spec was silent or the AI guessed. Examples:
  - **`seats_available` as a stored counter**, not a "total seats minus booked" calculation, because the spec describes seats that booking decreases and cancel/add-seats increase.
  - **Seats are not editable through `PUT /api/events/:id`**, so the count can only change through book, cancel and add-seats.
  - **Event reads require a login**, because the spec lists them under "Events (Protected)". The AI first suggested making them public.
  - **Deleting an event is refused if it has any booking**, including cancelled ones, so booking history the spec requires is never lost.
- I reviewed diffs and test names before approving commits, ran the full test suite myself, and tested every feature by hand in the browser (admin and normal user).

### Reflection
- **Speed:** AI let me build a tested backend (175 tests, 98% coverage) and a working frontend in about a day and a half. Writing this by hand would have taken me much longer.
- **Where it was wrong:** without the spec, the AI filled gaps with reasonable but wrong guesses (a `total_seats` field, public event endpoints, an API list missing `GET /api/bookings/me`). It also wanted to combine a green step and a refactor into one commit. Checking every suggestion against the spec was the most important part of my job.
- **What I learned:** per-test transaction rollback with savepoints for test isolation; why a database unique constraint beats "check first, then insert"; using conditional `UPDATE ... WHERE` statements so two simultaneous requests can't oversell seats or cancel twice; and checking that a test can actually fail (sabotage) when it passes immediately.
- **What I'd do differently:** give the AI the full spec at the very start; answer the review questions as I go instead of saving them for later; and add a real concurrency test for double-booking.
