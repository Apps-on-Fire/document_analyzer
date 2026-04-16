# Design Document

This document explains the key design decisions in the NextLex legal document analysis system. The audience is a technical reviewer evaluating architecture judgment, not someone looking for API docs.

## Parser Design: Structure-First, Not Layout-First

Legal PDFs have visual structure (fonts, indentation) and logical structure (Title > Part > Subpart > Section). We parse logical structure using regex-based heading classification rather than layout analysis.

**How it works:**

1. **Text extraction**: PyMuPDF extracts raw text per page. A fallback to PyPDF2 handles corrupted streams.
2. **Artifact stripping**: Running headers, page numbers, and agency name repeaters are removed from the top and bottom 3 lines of each page using known patterns (`CFR_HEADER_RE`, `RUNNING_SECTION_RE`, `PAGE_NUMBER_RE`).
3. **Text normalization**: Hyphenated line breaks are repaired. Wrapped continuation lines (lowercase start, no terminal punctuation on previous line) are merged. This happens before heading classification so the classifier sees clean lines.
4. **Heading classification**: Each line is tested against an ordered list of regex patterns: Title, Subtitle, Chapter, Subchapter, Part, Subpart, Appendix, Section, Authority/Source metadata, paragraph markers. First match wins. Unmatched lines become `BODY`.
5. **Tree construction**: A state-machine parser walks classified lines and builds a `LegalNode` tree using a heading hierarchy map. When a new heading is detected, the parser walks up from the current node to find the correct parent (the nearest ancestor with a lower hierarchy priority). Body text appends to the current node.
6. **TOC detection**: Blocks where >50% of lines match the TOC pattern (section number + whitespace + title + whitespace + page number) are skipped entirely.

**Why this approach:**

- CFR documents follow a standardized structure. Regex handles the common cases reliably.
- Layout-based parsing (font size, coordinates) requires PDF-specific tuning and breaks across different CFR publishers.
- The tree representation preserves parent-child relationships needed for citation assembly (a section inherits its Part and Title context).

**Known limitations:**

- Non-standard headings (e.g., agency-specific formatting) will be classified as BODY and merged into the parent node.
- Tables and multi-column layouts are not handled; text is linearized per page.

## Chunking Strategy

Chunks must be small enough for precise retrieval and large enough to carry a coherent legal thought. We use parent-child chunking at ~550 tokens with ~80 tokens of overlap.

**Parameters:**

| Parameter   | Value       | Rationale                                                         |
| ----------- | ----------- | ----------------------------------------------------------------- |
| Target size | 550         | Fits 2-3 regulatory paragraphs; within embedding model sweet spot |
| Overlap     | 80          | ~15% overlap prevents splitting clauses at boundaries             |
| Tokenizer   | cl100k_base | Matches OpenAI embedding model tokenization                       |

**How it works:**

1. The chunker walks the `LegalNode` tree and collects all `SECTION`-level nodes. It also collects any non-section structural node (Part, Subpart, root, etc.) that has substantial body text (>50 characters), ensuring prefaces, introductions, and explanatory content are not silently dropped. Metadata nodes (AUTHORITY, SOURCE, RESERVED) are excluded.
2. Each collected node becomes a `LegalSection` that inherits Part, Subpart, and page metadata from its ancestors.
3. Section text is split into paragraphs on blank lines.
4. Paragraphs accumulate into a chunk until adding the next paragraph would exceed 550 tokens. The chunk is emitted, and trailing paragraphs (up to 80 tokens) are carried forward as overlap.
5. Each `Chunk` object carries: text, citation_label (including page number and source filename), parent_section_id, document_id, part/subpart/section numbers, page range, parser version, and embedding model name.

**Why paragraph-aware boundaries:**

Naive token-window splitting can break mid-sentence or mid-paragraph marker (e.g., splitting "(a) The applicant shall..." from its continuation). Paragraph-aware splitting respects the document's own structural breaks.

**Parent-child relationship:**

Each chunk records its `parent_section_id`. During retrieval, if a chunk scores highly, the system can expand to include sibling chunks from the same section for fuller context.

## Retrieval Design

Retrieval combines three strategies and merges them with Reciprocal Rank Fusion (RRF).

**Three retrieval paths:**

1. **Exact citation lookup**: If the user's question contains a section reference pattern (e.g., "Section 25.205" or "2 CFR 25.205"), the system performs a keyword filter on `citation_label` and `section` fields. This is the highest-precision path.
2. **BM25 lexical search**: Elasticsearch's English analyzer matches exact terms. Critical for legal queries that use specific defined terms or section numbers that might not appear in the question's embedding.
3. **Vector similarity search**: Cosine similarity on 1536-dim `text-embedding-3-small` vectors. Handles paraphrased questions and intent-based queries.

**Fusion with RRF:**

Results from all active paths are merged using RRF with k=60 (per the original paper). Each chunk's score is `sum(1 / (60 + rank))` across all rankings where it appears. This avoids the need to normalize scores across different retrieval methods.

**Why not a learned re-ranker:**

A cross-encoder re-ranker (e.g., ms-marco) would improve precision but adds 200-500ms latency per query and requires maintaining another model. For an MVP, RRF provides a strong baseline without that complexity.

**Elasticsearch index design:**

The index template (`infra/elasticsearch/index-template.json`) stores both the `text` field (BM25 with English analyzer) and the `embedding` field (dense_vector, cosine, 1536 dims) on the same document. Metadata fields (`part`, `section`, `citation_label`, `title_number`) are keyword-typed for exact filtering.

## Prompt Charter

The prompt is defined as a versioned YAML contract at `prompts/legal_qa_v1.yaml`, not an inline string.

**Charter structure:**

- `version`: Identifier for eval tracking and A/B comparison.
- `task`: Semantic label (`grounded_legal_qa`).
- `inputs`: Typed schema of what the prompt expects (question, evidence chunks, optional jurisdiction hint).
- `output_contract`: JSON schema the LLM must follow -- status, answer_markdown, citations, limitations, reasoning_summary.
- `guardrails`: Explicit rules the LLM must follow (cite every claim, never use external knowledge, never give legal advice).
- `system_prompt_template`: The actual prompt text with an `{evidence_block}` placeholder.
- `failure_behavior`: Pre-written responses for each failure status, so failure outputs are deterministic and not LLM-generated.

**Why a charter, not a string:**

- Guardrails are auditable separately from the prompt text.
- The output contract is machine-checkable -- the eval harness validates response shape.
- Version tracking lets you compare eval metrics across prompt iterations.
- Failure behaviors are deterministic, not probabilistic.

See `docs/prompt-charter.md` for details on the guardrail rationale and how to add new versions.

## Citation Assembly

Citations are metadata-driven, not extracted from LLM output.

**How it works:**

1. During chunking, each chunk gets a `citation_label` built from its metadata: `"{title_number} CFR Section {section_number}, p. {page}, {filename}"` (e.g., "2 CFR Section 25.205, p. 11, sample2.pdf"). For page ranges: `"pp. 5-6"`.
2. During retrieval, the citation_label travels with the `EvidenceChunk`.
3. The prompt formats each evidence chunk as `EVIDENCE[n]` with its citation_label and chunk_id.
4. The LLM references evidence using `EVIDENCE[n]` notation.
5. The response assembler maps `EVIDENCE[n]` references back to the chunk's canonical citation_label.
6. The citation validation step (`assemble_citations.py`) removes any LLM-generated citations that do not match a real retrieved chunk_id, preventing hallucinated references.

**Why metadata-driven:**

The LLM could generate citation strings, but it might hallucinate section numbers or misformat them. By deriving citations from indexed metadata, the citation is guaranteed to match a real document section. Including page numbers and filenames in the citation makes it straightforward for a reviewer to locate the source material in the original PDF.

## Evaluation Strategy

The eval harness (`apps/eval/`) tests four layers. See `docs/evaluation.md` for full details.

1. **Parser correctness**: Does the heading classifier produce the right HeadingLevel and metadata for known inputs? Does the tree builder produce the correct parent-child structure?
2. **Retrieval quality**: Given a question and known relevant sections, does retrieval return those sections in the top-k? Measured by recall@k and MRR.
3. **Grounding**: Does the generated answer cite only chunks that were actually retrieved? Are all material claims backed by an EVIDENCE[n] reference?
4. **Failure modes**: Does the system correctly return `insufficient_evidence` when asked about content outside the corpus? Does it return `ambiguous_question` for vague queries?

Eval cases are defined in `apps/eval/data/eval_cases.yaml` with expected statuses, sections, keywords, and citation patterns.

## SOLID Principles Applied

**Single Responsibility**: Each application service does one thing. `extract_pdf_blocks` extracts. `build_legal_structure` parses. `chunk_legal_sections` chunks. `generate_embeddings` embeds. `index_chunks` indexes. The ingestion job (`ingest_pdf.py`) is a thin orchestrator that calls them in sequence.

**Open/Closed**: The heading classifier uses an ordered rule list (`_STRUCTURAL_RULES`). Adding a new heading type means adding a regex and a `HeadingLevel` enum value without modifying existing classification logic.

**Liskov Substitution**: Infrastructure is accessed through domain ports (`Retriever`, `Embedder`, `ChunkIndex`, `DocumentRegistry`, `ObjectStore`, `PromptStore`). The worker doesn't know whether embeddings come from OpenAI or a local model.

**Interface Segregation**: The `Embedder` port has only `embed()` and `model_name()`. The `ChunkIndex` port has only `index()`. Ports are narrow and focused.

**Dependency Inversion**: The ingestion pipeline depends on `Embedder` and `ChunkIndex` abstractions, not on `OpenAIEmbedder` or `ElasticsearchChunkIndex` directly. Wiring happens at the entry point (`worker.py`).

## Container Responsibilities

| Container  | Owns                                                                                          | Does NOT own                      |
| ---------- | --------------------------------------------------------------------------------------------- | --------------------------------- |
| **worker** | PDF extraction, parsing, chunking, embedding, indexing                                        | Query handling, prompt assembly   |
| **api**    | Retrieval orchestration, prompt assembly, LLM calls, citation formatting, feedback collection | PDF parsing, embedding generation |
| **web**    | User interface, query input, answer rendering                                                 | Business logic, data access       |
| **eval**   | Test case execution, metric computation, regression detection                                 | Production traffic                |

This separation means the worker can scale independently of the API (ingestion is bursty; queries are steady-state), and the eval container never touches production data.

## Known Limitations

- **No PDF table extraction.** Tables are linearized as text and lose their row/column structure.
- **No multi-column layout support.** Multi-column pages are read left-to-right, which can intermix columns.
- **No incremental re-indexing.** Ingestion replaces all chunks for a document. No delta updates for amended regulations.
- **No streaming answers.** The LLM generates the full response before returning it.
- **No authentication or multi-tenancy.** All documents and queries are shared and publicly accessible.
- **Feedback is store-only.** User feedback is stored but not yet wired into retrieval tuning or prompt optimization.
- **Single embedding model.** Re-embedding requires full re-ingestion of all documents.

## Scaling to 100M Documents

The MVP handles a small corpus. At 100 million documents, every layer needs changes:

- **Elasticsearch**: multi-node cluster with horizontal sharding (by corpus/year/jurisdiction), replicas for fault tolerance, dedicated ML nodes for vector search, tuned HNSW parameters, and potentially quantized (int8) vectors.
- **Ingestion**: Celery or equivalent task framework for retries, dead-letter queues, and concurrency control. Horizontally scaled worker fleet with rate-limited API calls and batched bulk indexing.
- **Database**: PgBouncer connection pooling, partitioned tables by date or tenant, read replicas for query traffic.
- **Retrieval**: learned cross-encoder re-ranking (e.g., ms-marco-MiniLM) on top of RRF fusion, ANN tuning for 100M vectors, broader metadata pre-filtering (jurisdiction, date range, agency).
- **Observability**: structured JSON logs with correlation IDs, Prometheus/Grafana metrics, synthetic canary queries on cron with alerting, distributed tracing.
- **Security**: OAuth2 or API key authentication, per-tenant document isolation (ES index aliases or tenant_id field), rate limiting, audit logging.
