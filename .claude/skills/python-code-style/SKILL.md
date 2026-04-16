---
name: python-code-style
description: Write Python with readable structure, explicit naming, strong decomposition, type-safe interfaces, and reasonable error handling. Use whenever creating or modifying Python files.
---

Use this skill whenever working on Python code.

## Goal

Produce Python that has:

- readable structure
- good naming
- reasonable error handling
- sensible decomposition

The code should be easy to review, easy to test, and easy to extend.

## Core rules

### 1. Prefer clarity over cleverness

- Choose the most readable implementation that meets the requirement.
- Avoid compact but cryptic expressions.
- Avoid unnecessary abstractions for very small behaviors.
- Prefer explicit data flow over implicit mutation.

### 2. Use strong names

#### Modules
- Use short, descriptive `snake_case` module names.
- Name modules after one responsibility.
- Good:
  - `build_legal_structure.py`
  - `generate_embeddings.py`
  - `assemble_citations.py`
- Bad:
  - `helpers.py`
  - `utils.py`
  - `misc.py`
  - `common_stuff.py`

#### Classes
- Use `PascalCase`.
- Class names should be nouns.
- Prefer names that reveal responsibility.
- Good:
  - `LegalStructureParser`
  - `OpenAIEmbedder`
  - `ElasticsearchRetriever`
- Bad:
  - `DataManager`
  - `Utils`
  - `MainProcessor`
  - `ThingHandler`

#### Functions
- Use `snake_case`.
- Function names should be verbs or verb phrases.
- Good:
  - `build_section_tree`
  - `load_prompt_charter`
  - `score_retrieval_results`
- Bad:
  - `data`
  - `stuff`
  - `do_it`
  - `handle`

#### Variables
- Use descriptive `snake_case`.
- Prefer domain terms over generic placeholders.
- Good:
  - `section_heading`
  - `retrieved_chunks`
  - `citation_label`
- Bad:
  - `data`
  - `obj`
  - `thing`
  - `item2`

#### Booleans
- Prefix booleans with:
  - `is_`
  - `has_`
  - `can_`
  - `should_`
- Good:
  - `is_reserved_part`
  - `has_parent_section`
  - `should_retry`
- Bad:
  - `valid`
  - `flag`
  - `check`

#### Constants
- Use `UPPER_SNAKE_CASE`.
- Keep constants near the code that owns them unless they are shared domain constants.

### 3. One file, one reason to change

Each file should have a single primary responsibility.

Examples:
- parsing a legal hierarchy
- chunking sections
- formatting citations
- calling the embedding model

Do not mix:
- HTTP endpoint logic
- business logic
- persistence logic
- third-party adapter logic

in the same file unless the file is extremely small and the combination is unavoidable.

### 4. Keep functions focused

Targets:
- prefer functions under about 40 logical lines
- split functions that exceed about 60 logical lines unless there is a clear reason not to
- each function should do one meaningful thing

A function may coordinate a workflow, but it should not also perform low-level parsing, persistence, and formatting.

### 5. Keep classes focused

Targets:
- prefer classes under about 300 lines
- split classes that grow beyond about 350 lines
- avoid “god classes”

A class should encapsulate one concept:
- parser
- retriever
- formatter
- repository
- adapter
- evaluator

Do not create broad classes like:
- `SystemManager`
- `AllInOneService`
- `UtilityProcessor`

### 6. Separate orchestration from implementation

Prefer this structure:

- route/controller: request/response only
- application service: orchestration
- domain model: business concepts and rules
- infrastructure adapter: third-party integration
- repository/gateway: persistence
- formatter/assembler: output formatting

Keep web routes thin.
Keep adapters free of domain policy.
Keep domain objects free of framework details.

### 7. Use explicit interfaces at boundaries

At important boundaries:
- define small protocols, abstract base classes, or clear service contracts
- use type hints
- prefer typed DTOs or Pydantic models for input/output contracts

Do not couple core logic directly to OpenAI, Elasticsearch, FastAPI, MinIO, or database clients if that logic can be isolated behind a small interface.

### 8. Reasonable error handling

#### General rules
- validate inputs at boundaries
- fail early on invalid states
- raise clear exceptions
- include useful context in exception messages
- do not swallow exceptions silently
- do not use bare `except:`
- do not use `pass` inside `except` unless explicitly justified in a comment
- do not log and re-raise the same exception repeatedly across many layers

#### Preferred pattern
- validate user or external input at the boundary
- raise typed or semantically clear exceptions
- translate infrastructure errors at adapter boundaries
- return controlled failure objects only where that is part of the contract

#### Examples
Good:
- `raise ValueError("section_id must not be empty")`
- `raise RetrievalError(f"Hybrid retrieval failed for query: {query_text!r}")`

Bad:
- `except:`
- `except Exception: pass`
- `raise Exception("something went wrong")`

### 9. Keep comments useful

- Prefer self-explanatory code first.
- Use comments for:
  - non-obvious reasoning
  - legal parsing assumptions
  - ranking tradeoffs
  - important invariants
- Do not write comments that just restate the code.

### 10. Type hints and docstrings

- Use type hints on public functions and methods.
- Use concise docstrings on public classes and public functions.
- Document:
  - what the function does
  - important inputs/outputs
  - invariants or failure behavior when non-obvious

### 11. Testing mindset

When changing behavior, add or update tests for:
- happy path
- edge case
- failure mode

Prefer deterministic tests over vague assertions.

## Project-specific decomposition rules

For this project:

### API container
Contains:
- endpoints
- retrieval orchestration
- prompt charter loading
- answer generation
- citation assembly

Must not contain:
- PDF parsing
- chunking
- embedding generation
- Elasticsearch indexing workflows

### Worker container
Contains:
- ingestion
- PDF parsing
- text normalization
- section-aware chunking
- embeddings
- indexing

Must not contain:
- FastAPI routes
- HTTP request/response code

### Eval container
Contains:
- regression tests
- retrieval eval harness
- offline scoring

### Frontend container
Contains:
- UI only
- backend communication through HTTP

## Refactoring triggers

Refactor before adding more code if you see:
- a file mixing HTTP, parsing, and persistence
- a class with multiple unrelated responsibilities
- repeated generic names like `data`, `info`, `manager`, `helper`
- a function with many branches and many local variables
- repeated exception handling copied across modules

## Default preference order

When multiple options are reasonable, prefer:

1. clearer names
2. smaller focused functions
3. explicit boundaries
4. typed contracts
5. simpler control flow
6. fewer responsibilities per file