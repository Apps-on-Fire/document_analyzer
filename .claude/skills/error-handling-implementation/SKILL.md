---
name: error-handling-implementation
description: Implement or refactor Python services to use explicit exception taxonomy, fail-fast boundaries, structured logging, bounded retries, and unhappy-path tests.
---

When implementing or refactoring code, apply this error-handling contract:

## Core rules

1. Catch exceptions only at meaningful boundaries:
   - HTTP/API boundary
   - worker/job boundary
   - external I/O boundary
   - process entrypoint
     Do not catch errors deep inside business logic unless translating them to a more specific domain error.

2. Use typed exceptions, not generic ones.
   Preferred families:
   - ValidationError
   - NotFoundError
   - ConflictError
   - AuthenticationError
   - AuthorizationError
   - ExternalServiceError
   - ExternalServiceTransientError
   - ExternalServicePermanentError
   - ParsingError
   - InvariantViolation
   - RetryExhaustedError

3. Preserve root cause:
   - Always re-raise with `raise NewError(...) from exc`.
   - Never replace an exception with a vague message that loses the original cause chain.

4. Do not mask bugs:
   - never use bare `except:`
   - never use `except Exception: pass`
   - never log and return a fake success/default value in production code
   - never retry programming errors, invariant violations, schema bugs, or parsing bugs that indicate a bad assumption

5. Retries:
   - only for transient external failures
   - bounded attempts
   - timeout per attempt
   - backoff with jitter
   - final failure must raise a typed exception

6. Logging:
   - log once at the boundary that owns the failure
   - use structured logs with correlation/request/job IDs
   - include operation name, dependency name, and failure class
   - avoid duplicate stack-trace spam across layers

7. API behavior:
   - 4xx for caller problems
   - 5xx for server/dependency failures
   - stable error response schema
   - never leak internal traces to clients

8. Tests:
   - add at least one unhappy-path test for every new error boundary or exception translation
   - test retry exhaustion, invalid input, external timeout, and invariant failure when relevant

## Implementation workflow

1. Identify the boundary and the failure modes.
2. Create or reuse typed exceptions.
3. Translate external/library exceptions to domain or infrastructure exceptions.
4. Preserve cause chains with `from exc`.
5. Add structured logging at the owning boundary.
6. Add unhappy-path tests.
7. Run focused validation:
   - Ruff
   - MyPy if used
   - relevant tests

If existing code conflicts with these rules, refactor toward them instead of layering more generic try/except blocks on top.
