---
name: feature-prep
description: Prepare to implement a user story (US-XXX) without writing its code. Reads the story's GitHub issue, checks what already exists in the repo, and produces a short, targeted reading list (specific sections of official docs), the design decisions to make, common pitfalls and an acceptance-criteria checklist. Use when the user says "feature-prep US-012", "prepare US-012", "what do I need to read for US-012" or starts a new user story.
argument-hint: US-XXX
---

# Feature prep

Goal: the developer is about to implement a user story **by hand**. Give them exactly what they need to read and think about before coding, so they don't read whole documentation sites. Do **not** implement the story.

The argument is a user story id, e.g. `US-012`. If none is given, read the kanban board with `gh project item-list 2 --owner JCelayaRdz --format json`: if a story is `In Progress`, propose that one; otherwise propose the first `Todo` story (lowest US number) that has no branch yet (`git branch -a`).

## Steps

1. **Read the story.** User stories are GitHub issues titled `US-XXX <Title>`. Find it with `gh issue list --state all --search "US-012 in:title"` and read it with `gh issue view <number> --comments`. Its `Epic` and `Feature` on the board give context about neighbouring stories. Note its acceptance criteria and the other stories it references or depends on (e.g. US-058 depends on US-012). If no issue exists for that id, say so and stop.

2. **Check what exists.** Look at the repository (all branches, not only the current one: `git branch -a`, `git log --oneline --all`) for code the story builds on: config, db access, existing routers/schemas/repositories, the current database schema (the Alembic revisions and `diagrams/schema.dbml`). The schema grows incrementally, so if the story needs tables or columns that don't exist yet, list the revision it needs and include only what this story requires. The prep must fit the code as it is, not a generic tutorial.

3. **List the concepts** the story needs, both technical (e.g. "FastAPI UploadFile", "background tasks", "pgvector HNSW index", "JWT refresh token rotation") and domain-level (e.g. "chunk overlap", "recall@k"). Skip concepts the existing code already shows the developer knows.

4. **Find the exact reading for each concept.** Prefer official documentation, then the library's own guides, then one high-quality article if nothing official exists. Link to the **specific section** (anchor or subpage), not the docs home. Verify every link with a web search or fetch before including it: never invent or guess a URL. If you cannot verify a link, name the section and say where to find it instead.

5. **Write the prep** using the format below, in English.

## Output format

### US-XXX · <title>
One or two sentences on what the story is about, with a link to its issue, and its dependencies on other stories.

### What already exists in the repo
Bullet list of the existing pieces to build on, with file paths. Mention anything missing that the story needs first (e.g. a table that isn't in the schema).

### Reading list (in order)
A numbered list of **at most 8** readings, ordered so each builds on the previous one. For each: link, what to look for in it in one line, and an approximate reading time. Mark the ones that are optional.

### Decisions to make
Open design questions the developer must answer before or while coding (e.g. "sync vs async processing of the upload?", "where is the refresh token stored?"). Ask them as questions; give the trade-off in one line if useful, but do **not** answer them.

### Common pitfalls
3–6 concrete mistakes people usually make with this kind of feature (security, async, edge cases), specific to this stack.

### Acceptance checklist
The story's acceptance criteria turned into a checklist, plus the tests that would prove each one.

## Rules

- No implementation: no endpoint, repository, schema or test code for the story. A one-line snippet that shows an API signature from the docs is acceptable when it clarifies a reading.
- Keep it short: the whole prep should be readable in under five minutes.
- If the story's issue is closed, say so and ask whether to prepare it anyway.
