---
name: legal-pdf-parser
description: Implement or revise PDF parsing for legal documents with section-aware structure, legal hierarchy preservation, page provenance, and parent-child chunking. Use for CFR-like PDFs, statutes, regulations, or legal corpora.
---

When working on legal PDF parsing, follow this playbook.

## Goal

Build a generalized parser for legal PDFs that preserves legal structure and supports reliable retrieval and citation.

## Required behavior

1. Preserve document boundaries and stable document IDs.
2. Preserve page provenance for every extracted section and chunk.
3. Detect legal hierarchy before chunking.
4. Prefer structure-aware parsing over raw page splitting.
5. Keep legal markers intact:
   - section symbols like `§`
   - paragraph markers like `(a)`, `(1)`, `(i)`
   - headings like `PART`, `Subpart`, `APPENDIX`
6. Remove repeated headers and footers when they are boilerplate.
7. Repair line-wrap artifacts conservatively.
8. Never chunk across legal section boundaries unless there is no section structure at all.

## Expected hierarchy

Support these heading classes when present:

- title
- subtitle
- chapter
- subchapter
- part
- subpart
- appendix
- section
- paragraph
- body

Do not hardcode one fixed hierarchy. Build a configurable legal tree.

## Parsing approach

1. Extract page text plus layout blocks when available.
2. Classify lines into heading types and body.
3. Build a legal hierarchy tree.
4. Normalize text inside each structural node.
5. Emit:
   - source document metadata
   - structural nodes
   - normalized sections
   - child chunks
   - citation anchors

## Chunking rules

Use parent-child chunking.

- Parent = full legal section
- Child = answer-sized chunk within the section

Default targets:
- child chunk size: about 450 to 700 tokens
- preferred target: about 550 tokens
- overlap: 75 to 100 tokens
- overlap only within the same parent section

Hard boundaries:
- do not cut across section headers
- do not cut across appendix boundaries
- do not merge unrelated sections

## Metadata on every chunk

Every chunk should carry:

- document_id
- source_filename
- page_start
- page_end
- parent_section_id
- part
- subpart
- section
- appendix
- citation_label
- parser_version

## Implementation rules

- Keep parser logic in `apps/worker`
- Keep HTTP logic out of parser modules
- Keep chunking separate from extraction and normalization
- Create unit tests for:
  - heading detection
  - structure tree building
  - header/footer removal
  - chunk boundaries
  - page provenance

## Refactoring rule

If the current parser mixes extraction, normalization, hierarchy detection, and chunking in one file, split it by responsibility before adding new behavior.