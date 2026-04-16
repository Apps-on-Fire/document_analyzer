---
name: docker-structure
description: Keep the repository aligned with the intended container split: API, worker, eval, frontend, and infra. Use when creating files, moving modules, or designing runtime responsibilities.
---

Use this skill whenever creating or moving files in the project.

## Required runtime split

Keep the system split by runtime responsibility:

1. API container
   - retrieval
   - prompt charter loading
   - answer generation
   - citation assembly
   - query endpoints

2. Worker container
   - ingestion
   - PDF parsing
   - chunking
   - embeddings
   - indexing into Elasticsearch

3. Infra containers
   - Elasticsearch
   - PostgreSQL
   - Redis
   - MinIO or equivalent object storage emulator

4. Eval container
   - regression tests
   - retrieval eval harness
   - offline scoring

5. Frontend container
   - Next.js UI only

6. Documentation
   - keep in repo, not in its own container

## File placement rules

- `apps/api` for online request-serving code
- `apps/worker` for asynchronous ingestion and indexing
- `apps/eval` for tests and evaluation harnesses
- `apps/web` for frontend
- `infra/` for local environment configuration
- `docs/` for design and prompt notes
- `packages/shared_py` for shared Python utilities and schemas

## Boundary rules

- API must not parse PDFs directly
- Worker must not expose HTTP endpoints
- Frontend must not import backend internals directly
- Eval must not become production code
- Docs must not contain source-of-truth runtime configuration

## Refactoring rule

If a file mixes concerns across containers, split it before adding new behavior.