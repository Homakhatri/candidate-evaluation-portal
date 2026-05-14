# TechKraft Candidate Review Dashboard

A full-stack internal recruitment review tool built for the TechKraft take-home assignment. It includes a FastAPI backend, SQLite persistence, JWT authentication, role-based access control, a React/Vite dashboard, mock AI summary generation with a visible loading state, Docker Compose, tests, and documentation.

## What is included

- Backend API: FastAPI on `http://localhost:8000`
- Frontend: React + Vite on `http://localhost:5173`
- Database: SQLite with indexed candidate and score fields
- Auth: JWT with reviewer/admin roles
- Registration security: `/auth/register` always creates a `reviewer`; role from client input is ignored
- Reviewer restrictions: reviewers only see their own scores and never see `internal_notes`
- Admin permissions: admins can see all scores and edit internal notes
- Mock AI summary: `POST /candidates/{id}/summary` waits 2 seconds and updates the UI loading state
- Soft delete behavior: candidate archive is implemented through status `archived` and `deleted_at`, not hard delete
- Tests: API creation/listing, role enforcement, and role-spoofing prevention

## Quick start with Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

Open:

- Frontend: `http://localhost:5173`
- Backend docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

Demo users are seeded automatically:

| Role | Email | Password |
|---|---|---|
| Admin | `admin@techkraft.com` | `Password123!` |
| Reviewer | `reviewer@techkraft.com` | `Password123!` |

## Run backend locally without Docker

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Run frontend locally without Docker

```bash
cd frontend
npm install
npm run dev
```

## Run tests

```bash
cd backend
pytest
```

## Example API calls

Login:

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@techkraft.com","password":"Password123!"}'
```

List candidates:

```bash
curl "http://localhost:8000/candidates?status=new&skill=React&limit=5&offset=0" \
  -H "Authorization: Bearer <TOKEN>"
```

Create a candidate as admin:

```bash
curl -X POST http://localhost:8000/candidates \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"name":"Sam Candidate","email":"sam@example.com","role_applied":"Full Stack Engineer","skills":["React","FastAPI","Docker"],"internal_notes":"Good internal tooling experience."}'
```

Submit a score:

```bash
curl -X POST http://localhost:8000/candidates/1/scores \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"category":"Technical","score":4,"note":"Solid API design and practical trade-offs."}'
```

Generate mock AI summary:

```bash
curl -X POST http://localhost:8000/candidates/1/summary \
  -H "Authorization: Bearer <TOKEN>"
```

## Debugging signal: what is wrong with the sample query?

The sample code loads every candidate with `SELECT * FROM candidates`, then filters and paginates in Python. This is fine for tiny data, but it becomes a serious scale problem because the app must move the full table from the database to memory for every search. Indexes on fields such as `status`, `role_applied`, and keyword-related columns are not used properly, memory usage grows with the full table, and pagination becomes misleading because the database is not limiting the result set.

The correct approach is to push filtering, sorting, and pagination into SQL:

```sql
SELECT *
FROM candidates
WHERE status = :status
  AND (LOWER(name) LIKE :keyword OR LOWER(email) LIKE :keyword)
ORDER BY created_at DESC
LIMIT :page_size OFFSET :offset;
```

For large systems, I would also add a separate `COUNT(*)` query for total results, proper indexes for common filters, and full-text search or a search service when keyword matching becomes more advanced.

## Architecture Decision Records

### ADR 1: FastAPI for the backend

**Context:** The assignment requires a Python API with auth, async mock LLM behavior, and clean OpenAPI documentation.

**Decision:** I used FastAPI because it gives typed request/response validation, dependency injection for authentication/database sessions, async endpoint support, and automatic API docs.

**Trade-off:** FastAPI is very productive for this scope, but strict production deployment would require extra hardening such as centralized logging, migrations, rate limiting, and secret management.

### ADR 2: SQLite with SQLAlchemy models

**Context:** The assignment allows SQLite or DynamoDB-style storage and asks for indexes and realistic data access patterns.

**Decision:** I used SQLite with SQLAlchemy because it is simple to run locally and easy to inspect while still allowing relational indexes on `candidates.status`, `candidates.role_applied`, `scores.candidate_id`, and `scores.reviewer_id`.

**Trade-off:** SQLite is excellent for a take-home and small internal prototype, but PostgreSQL would be my choice for a production multi-user recruitment system with stronger concurrency and migration workflows.

### ADR 3: JWT role-based access control

**Context:** Reviewers and admins must see different data. Registration must not allow role spoofing.

**Decision:** JWT tokens include the user identity, while the server loads the current user from the database before enforcing permissions. Registration hardcodes new users to `reviewer` and never accepts role from the client.

**Trade-off:** This keeps the flow simple and stateless, but real production use should add refresh tokens, password reset, audit events, account lockout, and stronger password policy controls.

## Learning reflection

I treated the mock AI endpoint like a real external LLM call by making the backend wait asynchronously and by showing an explicit frontend loading and error state. Given more time, I would add Alembic migrations, a richer score analytics view, and a proper full-text candidate search instead of basic `LIKE` matching.

## Known limitations

- The SSE endpoint is implemented as a simple heartbeat-style stretch endpoint rather than a full pub/sub score update bus.
- The frontend uses localStorage for demo JWT storage; a production browser app should consider stronger token handling and CSRF-aware session design.
- SQLite is used for portability; production would likely use PostgreSQL.
