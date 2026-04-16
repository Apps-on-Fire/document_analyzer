# Evaluation Strategy

This document explains what the eval harness tests, how metrics are defined, and how to extend it. The eval system is designed to catch regressions early -- before a parser change silently drops sections or a prompt tweak introduces hallucination.

## What Is Evaluated

The eval harness tests four layers, each with distinct failure signatures:

### 1. Parser Correctness

**What it checks:** Does the heading classifier assign the correct `HeadingLevel` and extract the right metadata (section_number, part_number, subpart_label) for known input lines? Does the tree builder produce the correct parent-child relationships?

**Why it matters:** A parser regression can silently drop entire sections from the index. If "Section 25.205" is misclassified as BODY text, it gets merged into its parent node and loses its section_number metadata. Retrieval for that section will fail, but nothing else will error -- the system will just return `insufficient_evidence` for questions it used to answer correctly.

**What a failure looks like:** A heading regex change causes `PART 25 -- UNIVERSAL IDENTIFIER` to stop matching because the dash style changed. All sections under Part 25 lose their part_number metadata.

### 2. Retrieval Quality

**What it checks:** Given a question and a set of expected sections, does the retrieval pipeline return those sections in the top-k results?

**Metrics:**

- **Recall@k**: What fraction of expected sections appear in the top-k retrieved chunks?
- **MRR (Mean Reciprocal Rank)**: How high does the first relevant chunk rank? MRR = 1 means the best chunk is ranked first.

**Why it matters:** Retrieval is the bottleneck. The LLM can only cite what retrieval gives it. If retrieval misses the relevant section, the answer will either be wrong or trigger `insufficient_evidence`.

### 3. Grounding

**What it checks:** Does the generated answer only cite chunks that were actually retrieved? Does every material claim have an `EVIDENCE[n]` reference?

**Metrics:**

- **Citation precision**: What fraction of cited evidence chunks are actually relevant to the claim they support?
- **Citation coverage**: What fraction of material claims in the answer have at least one citation?
- **Hallucination rate**: Does the answer contain factual claims not traceable to any retrieved chunk?

**Why it matters:** The core value proposition is grounded answers. An answer that cites "2 CFR Section 25.205" but actually paraphrases the LLM's training data is a grounding failure even if the answer happens to be correct.

### 4. Failure Modes

**What it checks:** Does the system return the correct failure status when it should?

**Test categories:**

- **Out-of-corpus questions**: "Does the CFR define criminal penalties for noncompliance?" should return `insufficient_evidence` because the indexed CFR titles do not cover criminal penalties.
- **Ambiguous questions**: "What does this regulation require?" and "Tell me about federal regulations" should return `ambiguous_question`.
- **Conflicting sources**: If the corpus contains contradictory regulatory text, the system should return `conflicting_sources` with both positions cited.

**Why it matters:** Failure modes are the system's safety net. If a failure test starts returning `success`, it means the system is now generating answers for questions it should refuse -- likely hallucinating.

## Metrics Defined

| Metric             | Formula                                            | Target |
| ------------------ | -------------------------------------------------- | ------ |
| Recall@k           | (relevant chunks in top-k) / (total relevant)      | > 0.8  |
| MRR                | 1 / (rank of first relevant chunk)                 | > 0.5  |
| Citation coverage  | (cited claims) / (total material claims)           | > 0.9  |
| Hallucination rate | (uncited factual claims) / (total factual claims)  | < 0.05 |
| Failure accuracy   | (correct failure statuses) / (total failure cases) | 1.0    |
| Output conformance | (valid JSON responses) / (total responses)         | 1.0    |

## How to Run Eval

### Full eval suite

```bash
# Against the active prompt version
python -m apps.eval.run

# Against a specific prompt version
python -m apps.eval.run --prompt-version legal_qa_v2

# Via Docker
docker compose run --rm eval
```

### Subset by category

```bash
# Only failure mode tests
python -m apps.eval.run --category failure_mode

# Only exact lookup tests
python -m apps.eval.run --category exact_lookup
```

### Runtime canary queries

The `tests/runtime/test_synthetic_queries.py` file contains parametrized canary queries that run against the live system. These verify retrieval quality, response time, and failure behavior in real time:

```bash
# Run canary queries (requires full stack running)
make test-runtime
```

Canary queries check:

- Expected sections appear in evidence for known questions.
- Expected keywords appear in the answer.
- Failure-mode questions return the correct status.
- Top evidence scores are above a minimum threshold.
- Query response time is under 30 seconds.

### Playwright E2E tests

Frontend behavior is tested with Playwright against Firefox:

```bash
cd apps/web && npx playwright test --project=firefox
```

These tests verify: page loads, upload functionality, query submission, answer display, feedback buttons, Documents modal, and error modals.

### View results

Eval results are stored in the `eval_runs` PostgreSQL table with:

- `run_id`: Unique identifier for the run.
- `prompt_version`: Which charter was used.
- `metrics`: JSONB blob with all computed metrics.
- `created_at`: Timestamp for trend analysis.

## How to Add Test Cases

Test cases live in `apps/eval/data/eval_cases.yaml`. Each case has this structure:

```yaml
- id: "eval_013"
  question: "What is the effective date for 2 CFR Part 25?"
  expected_status: "success"
  expected_sections: ["25.102"]
  expected_keywords_in_answer: ["effective", "date"]
  expected_citation_pattern: "2 CFR § 25\\.102"
  category: "exact_lookup"
```

**Field explanations:**

| Field                         | Purpose                                                                                            |
| ----------------------------- | -------------------------------------------------------------------------------------------------- |
| `id`                          | Unique case identifier. Use sequential numbering.                                                  |
| `question`                    | The user's natural language question.                                                              |
| `expected_status`             | Which status the system should return.                                                             |
| `expected_sections`           | Section numbers that should appear in retrieved chunks.                                            |
| `expected_keywords_in_answer` | Terms that should appear in the answer text.                                                       |
| `expected_citation_pattern`   | Regex that should match at least one citation in the response.                                     |
| `category`                    | Groups cases for selective runs: `exact_lookup`, `definition`, `broad`, `purpose`, `failure_mode`. |

**Guidelines for new cases:**

1. **One behavior per case.** Don't test retrieval and failure handling in the same case.
2. **Use specific section references for exact_lookup cases.** The expected_sections field must list real section numbers present in the indexed corpus.
3. **Failure cases should have empty expected_sections and expected_keywords.** The point is to verify the system refuses, not to check retrieval.
4. **Add a case whenever you find a bug.** If a user question produces a wrong answer, add it as a regression test before fixing the issue.

## Regression Prevention Strategy

The eval harness is the regression gate. The workflow is:

1. **Before any change to parser, retrieval, or prompts**, run the full eval suite and record the baseline metrics.
2. **After the change**, run the eval suite again on the same corpus.
3. **Compare metrics.** Any regression in recall@k, citation coverage, or failure accuracy must be investigated before merging.

**What counts as a regression:**

- Recall@k drops by more than 0.05 on any category.
- A failure mode case that previously returned the correct status now returns `success`.
- A success case that previously passed now returns a failure status.
- Citation coverage drops below 0.9.
- Output conformance drops below 1.0 (the LLM stopped producing valid JSON).

**What to do when a regression is detected:**

1. Check if the regression is in parser, retrieval, or generation by running each layer's tests independently.
2. If parser: check the heading classifier against the specific failing lines. A regex change likely broke a pattern.
3. If retrieval: check whether the relevant chunks exist in the index. If they do, the ranking changed. If they don't, the parser dropped them.
4. If generation: compare the prompt versions. A guardrail change may have made the LLM too cautious (false `insufficient_evidence`) or too permissive (hallucination).
5. Add a targeted test case for the specific regression before applying the fix.
