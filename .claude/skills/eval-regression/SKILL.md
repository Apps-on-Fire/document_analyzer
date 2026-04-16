---
name: eval-regression
description: Add or update lightweight regression checks for parser quality, retrieval quality, grounded citations, and failure behavior. Use when modifying parser, retrieval, prompts, or answer generation.
---

Use this skill whenever implementation changes could affect quality.

## Goal

Protect the MVP from silent regressions.

## Always test these layers

1. Parser correctness
   - heading detection
   - structure tree integrity
   - page provenance
   - no incorrect section merges

2. Chunking correctness
   - parent-child relationship
   - chunk boundaries stay inside sections
   - overlap policy is consistent

3. Retrieval quality
   - known gold section appears in top-k
   - citation lookup works
   - hybrid retrieval beats pure semantic retrieval for exact legal queries

4. Grounding quality
   - answers cite retrieved evidence
   - unsupported claims fail
   - weak-evidence questions trigger controlled failure

## Minimum eval set

Maintain a small set of representative legal questions with:
- query
- expected section or sections
- expected status
- optional gold citations

## Required failure tests

Include at least:
- one ambiguous question
- one insufficient-evidence question
- one exact citation lookup question

## Design rules

- keep eval code in `apps/eval`
- prefer deterministic checks over vague human-style assertions
- keep the harness lightweight and fast enough for frequent use