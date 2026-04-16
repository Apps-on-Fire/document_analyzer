---
name: hybrid-retrieval-rules
description: Design or modify legal retrieval using hybrid search, metadata filters, citation-aware lookup, and evidence-bearing ranking. Use for Elasticsearch retrieval, BM25, vector search, and ranking logic.
---

Use this skill whenever you are implementing or changing retrieval.

## Goal

Legal retrieval must optimize for answer-bearing evidence, not just topical similarity.

## Retrieval policy

Always prefer a hybrid strategy unless the task explicitly requires otherwise:

1. Exact citation detection
   - if the query mentions a section like `§ 25.205`, boost or directly target matching sections
2. BM25 lexical retrieval
   - prioritize exact legal terms, section numbers, and authority names
3. Dense retrieval
   - support paraphrased natural-language questions
4. Rank fusion
   - combine lexical and vector results with a deterministic fusion step
5. Parent expansion
   - retrieve child chunks but preserve parent section context for generation
6. Metadata-aware ranking
   - use source, year, title, part, section, jurisdiction, or document type when available

## Avoid

- pure semantic retrieval for legal QA
- giant chunks with weak answer density
- citation text invented by the model
- returning topically related but non-authoritative text as if it were evidence

## Retrieval fallbacks

If evidence is weak:
- return `insufficient_evidence`

If the question is too broad:
- return `ambiguous_question` and suggest a narrower form

If sources conflict:
- return `conflicting_sources` and cite both

## Elasticsearch guidance

Prefer fields such as:
- `text`
- `embedding`
- `document_id`
- `parent_section_id`
- `part`
- `subpart`
- `section`
- `page_start`
- `page_end`
- `citation_label`

## Implementation rules

- keep retrieval orchestration in `apps/api`
- keep index writing in `apps/worker`
- do not let the answer generator build citations from raw text
- citations must come from chunk metadata

## Testing rules

Whenever retrieval changes, add or update tests for:
- citation lookup
- lexical recall
- hybrid recall@k
- weak-evidence failure behavior