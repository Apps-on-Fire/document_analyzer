---
name: failure-triage
description: Diagnose a failing API call, background job, parser run, or indexing step without hiding the original fault.
---

Triage the failure described in $ARGUMENTS.

## Triage rules

1. Reproduce first when possible.
2. Preserve the first failing signal:
   - original exception type
   - original message
   - traceback location
   - triggering input
3. Distinguish:
   - caller/input error
   - dependency/transient error
   - parsing/data-shape error
   - invariant/programming bug
4. Do not "fix" by suppressing the exception.
5. Prefer the smallest real fix:
   - input validation
   - exception translation
   - boundary logging
   - bounded retry
   - test update
6. End with:
   - root cause
   - exact fix
   - why the prior behavior masked or mishandled the bug
   - tests added or required
