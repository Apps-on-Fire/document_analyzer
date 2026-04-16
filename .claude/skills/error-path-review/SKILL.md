---
name: error-path-review
description: Review the current diff for swallowed exceptions, unsafe fallbacks, weak retries, and missing unhappy-path tests.
---

Review the current diff with a focus on error handling quality.

## Find and report

1. Masked bug patterns:
   - bare `except`
   - `except Exception` without precise translation
   - `pass`, `continue`, or default-value return from broad handlers
   - catching too low in the stack

2. Unsafe recovery:
   - retries on non-transient failures
   - infinite or effectively unbounded retries
   - fallback values that hide corruption or stale state
   - success responses emitted after partial failure

3. Boundary problems:
   - missing exception translation at API or worker boundaries
   - duplicate logging across many layers
   - internal exception details leaked into user-facing output

4. Test gaps:
   - no unhappy-path test for new error behavior
   - no test for retry exhaustion
   - no test for dependency timeout / malformed input / invariant failure where relevant

## Output format

Return:

- Critical issues
- Important issues
- Suggested fixes
- Missing tests

Be concrete. Cite file paths and line ranges when possible. Do not edit files unless explicitly asked.
