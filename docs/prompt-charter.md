# Prompt Charter

This document explains why the prompt is a versioned YAML contract rather than an inline string, how the charter is structured, and how to evolve it safely.

## Why Versioned Prompts

Prompts are the most volatile part of an LLM system. A single word change can shift answer quality, introduce hallucination, or break the output format. Without versioning:

- You cannot compare eval metrics between prompt iterations.
- You cannot roll back when a change degrades quality.
- You cannot audit what guardrails were active when a particular answer was generated.

Each charter file lives at `prompts/legal_qa_v{n}.yaml`. The active version is tracked in the `prompt_versions` table in PostgreSQL, and every eval run records which version it tested against.

## Charter Structure

The charter at `prompts/legal_qa_v1.yaml` has these sections:

### `version` and `task`

```yaml
version: legal_qa_v1
task: grounded_legal_qa
```

The version is a unique identifier. The task is a semantic label that groups related prompt versions (you might have `grounded_legal_qa` and `document_summary` as separate tasks, each with their own version lineage).

### `inputs`

```yaml
inputs:
  - name: user_question
    type: string
    required: true
  - name: retrieved_evidence
    type: list[EvidenceChunk]
    required: true
  - name: jurisdiction_hint
    type: string
    required: false
```

This is the prompt's type signature. It documents what the prompt expects so that the calling code and the prompt stay in sync. If a prompt version adds a new required input, the API service must be updated before the prompt is activated.

### `output_contract`

```yaml
output_contract:
  format: json
  fields:
    - name: status
      type: string
      enum:
        [
          success,
          insufficient_evidence,
          ambiguous_question,
          conflicting_sources,
        ]
    - name: answer_markdown
      type: string
    - name: citations
      type: list
    - name: limitations
      type: list[string]
    - name: reasoning_summary
      type: string
```

This defines what the LLM must return. The eval harness validates every response against this contract. A response missing the `status` field or using an unlisted status value is a test failure regardless of answer quality.

### `guardrails`

```yaml
guardrails:
  - "Answer ONLY from the retrieved evidence provided. Do not use external knowledge."
  - "Do not state unsupported legal conclusions."
  - "Cite every material claim using the citation_label from the evidence."
  - "Use EVIDENCE[n] notation to reference specific evidence chunks."
  - "If evidence is insufficient to answer, set status to insufficient_evidence."
  - "If the question is ambiguous or too broad, set status to ambiguous_question."
  - "If sources conflict, set status to conflicting_sources and present both sides."
  - "Never provide legal advice; present regulatory text and its interpretation."
```

Guardrails are separated from the system prompt template so they can be reviewed, diffed, and tested independently. Each guardrail maps to a testable behavior:

| Guardrail                            | What it prevents        | How it is tested                                        |
| ------------------------------------ | ----------------------- | ------------------------------------------------------- |
| Answer ONLY from evidence            | Hallucinated facts      | Grounding eval checks all claims have EVIDENCE[n] refs  |
| Do not state unsupported conclusions | Legal liability         | Failure mode tests with out-of-corpus questions         |
| Cite every material claim            | Uncited assertions      | Citation coverage metric in eval                        |
| Insufficient evidence status         | Confident wrong answers | Eval cases with expected `insufficient_evidence` status |
| Never provide legal advice           | Liability exposure      | Manual review flag; not yet automated                   |

### `system_prompt_template`

The actual prompt text with `{evidence_block}` as the interpolation point. The `load_prompt_charter` service reads the YAML, and `build_system_prompt` injects the formatted evidence into this template.

### `failure_behavior`

```yaml
failure_behavior:
  insufficient_evidence:
    status: insufficient_evidence
    answer_markdown: "The available regulatory text does not contain sufficient information..."
  ambiguous_question:
    status: ambiguous_question
    answer_markdown: "This question is too broad to answer precisely..."
```

Failure responses are pre-written, not LLM-generated. When the system detects a failure condition, it returns the deterministic text from the charter rather than asking the LLM to improvise an explanation. This ensures failure messages are consistent, professional, and cannot hallucinate.

## Guardrails Rationale

The guardrail set reflects a specific design philosophy: **a legal tool that refuses to answer is safer than one that guesses.**

Most LLM applications optimize for helpfulness. In legal contexts, a confidently wrong answer is actively harmful -- it could lead to regulatory noncompliance or missed obligations. The guardrails deliberately bias the system toward caution:

- The `insufficient_evidence` status exists so the system can say "I don't know" without hedging inside a fabricated answer.
- The `conflicting_sources` status forces the system to present both sides rather than pick one.
- The citation requirement makes unsupported claims structurally impossible in a well-behaved response.

## Failure Behavior Design

Failure modes are first-class, not afterthoughts. The charter pre-defines three failure statuses:

1. **`insufficient_evidence`**: The retrieved chunks are topically related but do not directly address the question. Triggered when the corpus lacks the relevant section or the retrieval missed it.

2. **`ambiguous_question`**: The question is too broad or vague to map to specific regulatory text. Examples: "What does this regulation require?" or "Tell me about federal regulations."

3. **`conflicting_sources`**: Multiple retrieved chunks provide contradictory guidance. The system presents both positions with citations rather than choosing one.

The key design choice is that failure responses come from the charter YAML, not from the LLM. This means:

- Failure messages do not vary between runs.
- They cannot hallucinate explanations for why evidence is insufficient.
- They can be reviewed and approved by legal stakeholders once.

## How to Add a New Prompt Version

1. **Copy the current charter:**

   ```bash
   cp prompts/legal_qa_v1.yaml prompts/legal_qa_v2.yaml
   ```

2. **Update the version field:**

   ```yaml
   version: legal_qa_v2
   ```

3. **Make your changes.** Modify guardrails, template, output contract, or failure behavior as needed.

4. **Run the eval harness against both versions:**

   ```bash
   # Run eval with v1
   python -m apps.eval.run --prompt-version legal_qa_v1

   # Run eval with v2
   python -m apps.eval.run --prompt-version legal_qa_v2
   ```

5. **Compare metrics.** The eval run stores results in the `eval_runs` table with the prompt version. Compare retrieval recall, grounding score, and failure mode accuracy.

6. **Activate the new version.** Update the `prompt_versions` table to set `is_active = TRUE` for v2 and `is_active = FALSE` for v1. The API loads the active version at startup.

7. **Keep the old file.** Never delete old charter files. They are the audit trail for how the system's behavior evolved.

### What deserves a new version

- Any change to the system prompt template text.
- Adding, removing, or modifying a guardrail.
- Changing the output contract (new fields, changed enums).
- Changing failure behavior text.

### What does NOT need a new version

- Bug fixes in the Python code that loads/formats the charter.
- Changes to retrieval parameters (top_k, RRF k-value).
- Infrastructure changes (different Elasticsearch version, new embedding model). These are tracked separately via `embedding_model` and `parser_version` metadata on chunks.
