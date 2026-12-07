# Research Assistant

A research assistant that combines paper discovery (like Consensus) with a personal knowledge base (like NotebookLM):

1. The user asks a research question.
2. The system searches external academic sources (Semantic Scholar, ArXiv) and answers with a synthesis of the abstracts, citing each paper and its stance.
3. The user adds papers to a project; the full text is downloaded and indexed (RAG).
4. The user chats with the full text of their saved papers, with citations to the exact chunk.

User stories are GitHub issues in this repository, titled `US-XXX <Title>`, with the description and acceptance criteria in the issue body. Work is tracked on the GitHub Projects kanban board "Research Assistant Project" (https://github.com/users/JCelayaRdz/projects/2): `Status` column (Todo / In Progress / Done) plus `Epic` and `Feature` fields, and one milestone per week ("Week 1", ...). Epics and stories are numbered in the order they are built, so the issue number matches the US number (issue #4 is US-004). Read them with the `gh` CLI:

- `gh issue list --search "US-012 in:title"` to find a story
- `gh issue view <number>` to read it
- `gh project item-list 2 --owner JCelayaRdz --format json` to see the board (status, epic, feature)

## How we work: AI-assisted, not AI-solved

The developer writes the code by hand. Claude's role is to review, explain and point to documentation.

- **Do not write feature code** (endpoints, repositories, agents, business logic, tests) unless explicitly asked. Do not "fix it for them": describe the problem, where it is and why, and let them fix it.
- **Exception: frontend styling.** For the React frontend, Claude can write CSS / Tailwind classes / layout directly when asked. Frontend logic (state, data fetching, SSE streaming, auth) is still the developer's.
- Tooling and config (CLAUDE.md, skills, CI config) can be written by Claude when asked.
- Prefer explaining the concept and linking the specific docs section over pasting a full solution. Short snippets to illustrate an API are fine.
- When something is a matter of taste, say so; don't present it as a bug.
- To prepare a new user story, use the `/feature-prep US-XXX` skill.

## Reviewing code

When asked to review, look at the diff of the current branch against `main` and report, ordered by severity:

1. **Bugs and correctness**: wrong behaviour, unhandled errors, async misuse (blocking calls in async code, connections/cursors not closed), transactions not committed.
2. **Security**: SQL injection (queries must use parameters, never f-strings), secrets in code or logs, PII in logs (emails, passwords), auth/ownership checks (a user can only touch their own resources), error messages that leak information (e.g. whether an email exists).
3. **Acceptance criteria**: does the change meet the acceptance criteria in the story's GitHub issue? Point out what is missing.
4. **Database changes**: every schema change comes with a new Alembic revision (never by editing an existing one) with a working `downgrade()`; the change only adds what the story needs; `diagrams/schema.dbml` is updated.
5. **Design**: layering (router → repository), naming, type hints, response models, HTTP status codes.
6. **Tests**: what should be tested and isn't.

For each finding give file:line, what is wrong, why it matters, and a hint towards the fix (not the fix itself).

## Stack

- **Backend**: Python 3.12, FastAPI, psycopg 3 (async, `psycopg_pool`, raw SQL, no ORM), pydantic-settings, PyJWT, pwdlib (argon2). Dependencies managed with `uv`.
- **Database**: PostgreSQL 16 + pgvector. Schema changes go through versioned migrations with **Alembic**. There is no ORM: SQLAlchemy is only installed because Alembic needs it, and migrations are written by hand (raw SQL via `op.execute(...)` or Alembic operations); autogenerate is not used. The schema is built **incrementally**: there is no upfront design or baseline; each user story adds only the tables/columns it needs, in its own revision(s). `diagrams/schema.dbml` documents the schema as it exists after the latest revision (not a future design) and must be kept in sync.
- **Agent (planned)**: LangGraph, a single hosted LLM for now (no model switching until US-061), one embedding model fixed for all environments. MCP server for tools (paper search).
- **Observability (planned)**: Langfuse Cloud (free tier).
- **Frontend (planned)**: Vite + React + TypeScript, Tailwind + shadcn/ui, TanStack Query.
- **Infra (planned)**: Docker Compose locally; AWS with Terraform (ECS Fargate, RDS, S3, ECR, S3 + CloudFront for the frontend); GitHub Actions. Kubernetes is "Later".

## Repository layout

The project was restarted from scratch: `main` only has the skeleton. Items marked "(planned)" describe the target structure, not code that exists yet.

- `services/main-api/`: public API (auth, projects, documents, conversations). Planned organisation: domain folders (`auth/`, `user/`, ...) with `router.py`, `schemas.py`, `repository.py`.
- `services/main-api/alembic/` (planned): Alembic migrations, the only source of truth for the schema. The Main API owns the application schema; LangGraph creates its own checkpointer/store tables.
- `diagrams/`: architecture (mermaid) and current database schema (dbml).
- `compose.yml` (planned): local environment (API + Postgres). Secrets live in `docker_secrets/` (git-ignored).

## Commands

Run from `services/main-api/`:

- Install dependencies: `uv sync`
- Run the API locally (once FastAPI is set up): `uv run fastapi dev`
- Apply migrations (once Alembic is set up): `uv run alembic upgrade head`
- New migration: `uv run alembic revision -m "<description>"`

From the repository root:

- Full local environment (once `compose.yml` exists): `docker compose up --build`

## Conventions

- Branches: `feature/US-XXX-short-description`, one branch per user story.
- Commits: small, lowercase, imperative ("add user repository", "fix typo in logger").
- API routes are versioned under `/api/v1/...`.
- Never commit secrets: `.env` and `docker_secrets/` are git-ignored.
