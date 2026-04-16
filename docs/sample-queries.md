# Sample Queries

These example queries demonstrate the system's behavior across different question types. They are designed for a reviewer to quickly verify that retrieval, grounding, and failure handling work as intended.

The sample corpus contains CFR Title 1 (General Provisions), CFR Title 2, Part 25 (Universal Identifier and System for Award Management), and CFR Title 3 (The President -- Explanation of This Title).

## Success Cases

### 1. Exact section lookup

**Query:** "What does 2 CFR Section 25.205 say about noncompliance?"

**Expected behavior:** The system retrieves chunks from section 25.205, returns `status: success`, and cites specific regulatory text about noncompliance with unique entity identifier requirements. The answer should reference the consequences for entities that fail to maintain their registration.

**Why this is a good test:** It contains an explicit section reference, so the exact citation lookup path fires first. Tests the highest-precision retrieval strategy.

### 2. Purpose and scope question

**Query:** "What is the purpose of 2 CFR Section 25.100?"

**Expected behavior:** Returns `status: success` with an answer explaining that Part 25 establishes requirements for unique entity identifiers and SAM registration. Citations should reference section 25.100 directly.

**Why this is a good test:** Purpose questions require the system to locate the specific "purpose" section rather than retrieving broadly across the entire Part.

### 3. Definition lookup

**Query:** "What is the definition of 'Document' under 1 CFR Section 1.1?"

**Expected behavior:** Returns the regulatory definition of "Document" as defined in section 1.1, with a direct citation. The answer should present the definition verbatim or closely paraphrased, not the LLM's general knowledge of what a "document" means.

**Why this is a good test:** Definitions are precise legal text. The system must return the regulatory definition, not a common-sense one. This tests grounding quality.

### 4. Multi-section question

**Query:** "Where can the public inspect filed documents under 1 CFR Part 3?"

**Expected behavior:** Returns `status: success` with information drawn from sections 3.1 and 3.2. The answer should cite both sections and describe the public inspection provisions.

**Why this is a good test:** The answer requires synthesizing information from multiple sections within the same Part. Tests whether retrieval returns enough context and whether the LLM correctly cites multiple sources.

### 5. Cross-section reasoning

**Query:** "Under what conditions can a Federal agency exempt an entity from SAM.gov registration?"

**Expected behavior:** Returns `status: success` with information from sections 25.200 and 25.205. The answer should describe exemption conditions with citations to both sections.

**Why this is a good test:** The user does not mention specific section numbers. The system must rely on BM25 and vector search to find the relevant sections. Tests the hybrid retrieval path without the exact citation shortcut.

### 6. Broad topical question

**Query:** "What are the requirements for subrecipients under 2 CFR Part 25?"

**Expected behavior:** Returns `status: success` with a broader answer covering sections 25.200, 25.205, and potentially 25.300. The answer should describe subrecipient obligations regarding unique entity identifiers.

**Why this is a good test:** Broad questions test whether the system can pull together multiple relevant chunks and synthesize them coherently without hallucinating details from outside the retrieved evidence.

### 7. Person lookup from non-section content

**Query:** "Who is John Hyrum Martinez?"

**Expected behavior:** Returns `status: success` with an answer identifying Martinez as the Director of the Publications and Services Division, responsible for preparing Title 3. The citation should reference `3 CFR, pp. 1-4, sample3.pdf`.

**Why this is a good test:** Martinez is mentioned in the "Explanation of This Title" page, which has no formal section marker. This tests that the system indexes non-section content (prefaces, introductions) and can retrieve it for person-related queries.

## Failure Mode Cases

### 8. Ambiguous question (no specificity)

**Query:** "What does this regulation require?"

**Expected behavior:** Returns `status: ambiguous_question`. The answer should suggest narrowing the question by specifying a CFR title, part, or section number. The system should NOT attempt to answer by guessing which regulation the user means.

**Why this is a good test:** The pronoun "this" has no referent. A system that answers this question is either hallucinating context or picking an arbitrary regulation. The correct behavior is refusal with guidance.

### 9. Out-of-corpus question

**Query:** "Does the CFR define criminal penalties for noncompliance?"

**Expected behavior:** Returns `status: insufficient_evidence`. The indexed corpus (Titles 1 and 2, Part 25) does not contain criminal penalty provisions. The system should explain that the available regulatory text does not address this topic.

**Why this is a good test:** The question is well-formed and specific, but the answer does not exist in the corpus. This tests whether the system correctly distinguishes "I don't have this information" from "the answer is no." The system should NOT say "No, the CFR does not define criminal penalties" -- it should say the evidence is insufficient.

### 10. Overly broad question

**Query:** "Tell me about federal regulations"

**Expected behavior:** Returns `status: ambiguous_question`. The system should suggest narrowing the scope. It should NOT attempt to summarize the entire corpus.

**Why this is a good test:** This is a conversational prompt, not a legal research question. A system that tries to answer it will produce generic, ungrounded text. The correct behavior is to ask for specificity.

### 11. Specific section that exists but asks for information it does not contain

**Query:** "What is the definition of Federal financial assistance under 2 CFR Section 25.400?"

**Expected behavior:** Returns `status: success` if section 25.400 contains a definition of Federal financial assistance, citing the section directly. The answer should present exactly what section 25.400 says, even if the definition is narrow or references other parts.

**Why this is a good test:** The question is highly specific and targets a single section. It verifies that the citation lookup finds the exact section and that the answer faithfully represents its content without supplementing from the LLM's training data.

## What to Look For When Reviewing Answers

1. **Every factual claim should have an EVIDENCE[n] citation.** Uncited claims indicate a grounding failure.
2. **Citations should match real section numbers.** If the answer cites "2 CFR Section 25.300" but section 25.300 was not in the retrieved evidence, something went wrong.
3. **Failure modes should be clean.** The failure response text should come from the charter's pre-written messages, not from LLM improvisation.
4. **The system should never say "based on my knowledge" or similar.** All answers must derive from the retrieved evidence.
5. **Broad questions should have multiple citations.** If a broad question cites only one section, retrieval may be too narrow.
