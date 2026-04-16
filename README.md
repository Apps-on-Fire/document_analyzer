# NextLex -- Legal Document Analysis MVP

NextLex answers natural-language questions about the U.S. Code of Federal Regulations (CFR) with grounded, cited responses. It ingests PDF volumes, parses their legal structure, indexes chunks for hybrid search, and generates answers that cite exact regulatory sections, page numbers, and source files. Every claim traces back to evidence; when the evidence is insufficient, the system says so.

This matters because legal professionals spend hours cross-referencing dense regulatory text. A grounded Q&A system that refuses to hallucinate is more useful than one that sounds confident but invents citations.

## Architecture

```
                          +------------------+
                          |   Next.js Web    |
                          |   (port 3000)    |
                          +--------+---------+
                                   |
                                   v
                          +------------------+
                          |   FastAPI API    |
                          |   (port 8000)    |
                          +--+-----+-----+--+
                             |     |     |
              +--------------+     |     +--------------+
              v                    v                    v
    +------------------+  +------------------+  +------------------+
    |  Elasticsearch   |  |   PostgreSQL     |  |     OpenAI       |
    |  hybrid search   |  |   source of      |  |  gpt-4o-mini     |
    |  BM25 + vector   |  |   truth          |  |  embeddings      |
    +------------------+  +------------------+  +------------------+
              ^                    ^
              |                    |
         +----+--------------------+----+
         |        Python Worker         |
         |  PDF parse -> chunk -> embed |
         +------+-------------+--------+
                |             |
                v             v
          +-----------+  +-----------+
          |   MinIO   |  |   Redis   |
          |  objects  |  |  queues   |
          +-----------+  +-----------+
```

**Container responsibilities:**

| Container  | Owns                                                           | Does NOT own                      |
| ---------- | -------------------------------------------------------------- | --------------------------------- |
| **API**    | Retrieval, prompt assembly, LLM calls, citations, feedback     | PDF parsing, embedding generation |
| **Worker** | PDF extraction, parsing, chunking, embedding, indexing         | Query handling, prompt assembly   |
| **Web**    | User interface, query input, answer rendering, document upload | Business logic, data access       |
| **Eval**   | Test case execution, metric computation, regression detection  | Production traffic                |

This separation means the worker can scale independently of the API (ingestion is bursty; queries are steady-state), and the eval container never touches production data.

## Tech Stack

| Layer        | Technology                      | Role                                        |
| ------------ | ------------------------------- | ------------------------------------------- |
| Frontend     | Next.js 14 + Tailwind CSS       | Question input, answer display, PDF upload  |
| API          | FastAPI                         | Retrieval orchestration, answer generation  |
| Worker       | Python CLI / Redis consumer     | PDF ingestion pipeline                      |
| Search       | Elasticsearch 8.15              | BM25 + dense vector (cosine), hybrid        |
| Database     | PostgreSQL 16                   | Document registry, ingestion jobs, feedback |
| Object Store | MinIO                           | Raw PDF storage                             |
| Queue        | Redis 7                         | Job queue for async ingestion               |
| Embeddings   | OpenAI `text-embedding-3-small` | 1536-dim vectors                            |
| Chat         | OpenAI `gpt-4o-mini`            | Answer generation with grounded prompts     |
| Node repr.   | LlamaIndex (narrow use)         | TextNode interop in worker pipeline         |
| Tests        | pytest + Playwright (Firefox)   | Unit, integration, E2E frontend tests       |

## Setup and Running

### Prerequisites

- **Python 3.12+** (the `str | None` syntax and other features require 3.10 minimum; 3.12 is tested)
- **Node.js 18+** and npm
- **Docker** and Docker Compose
- An **OpenAI API key** (for embeddings and chat)

### Starting from a zip (fresh machine)

If you received this project as a `.zip` file, follow these steps to get everything running from scratch.

#### Linux

```bash
# 1. Unzip and enter the project
unzip analyse_contract.zip
cd analyse_contract

# 2. Set up environment variables
cp env.example .env
# Edit .env and set your OPENAI_API_KEY

# 3. Fix Docker credentials (if you see "docker-credential-desktop" error)
# This happens when Docker Desktop was previously installed. Fix:
sed -i 's/"credsStore": "desktop"/"credsStore": ""/' ~/.docker/config.json

# 4. Option A: Run everything with Docker (simplest)
make build && make up
# Wait ~60 seconds. Services: web :3000, api :8000, ES :9200, MinIO :9001
# Open http://localhost:3000

# 4. Option B: Run locally for development
# Create Python virtual environment (REQUIRED — system Python may be 3.9)
python3.12 -m venv .venv
source .venv/bin/activate

# Install Python dependencies
pip install -e packages/shared_py
pip install -e "apps/worker[dev]"
pip install -e "apps/api[dev]"

# Start infrastructure only (Elasticsearch, PostgreSQL, Redis, MinIO)
make infra
# Wait ~30 seconds for services to become healthy

# Ingest sample documents
cd apps/worker
python -m src.worker ingest ../../Samples/sample1.pdf --title-year 2025 --title-number 1
python -m src.worker ingest ../../Samples/sample2.pdf --title-year 2025 --title-number 2
cd ../..

# Start the API server
cd apps/api
uvicorn src.main:app --host 0.0.0.0 --port 8000 &
cd ../..

# Start the frontend
cd apps/web
npm install
npm run dev &
cd ../..

# Open http://localhost:3000
```

#### Windows (PowerShell)

```powershell
# 1. Unzip and enter the project
Expand-Archive analyse_contract.zip -DestinationPath .
cd analyse_contract

# 2. Set up environment variables
copy env.example .env
# Edit .env with Notepad and set your OPENAI_API_KEY

# 3. Option A: Run everything with Docker (requires Docker Desktop with WSL2)
docker compose build
docker compose up -d
# Wait ~60 seconds. Open http://localhost:3000

# 3. Option B: Run locally for development
# Create Python virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install Python dependencies
pip install -e packages/shared_py
pip install -e "apps/worker[dev]"
pip install -e "apps/api[dev]"

# Start infrastructure (requires Docker Desktop running)
docker compose up -d elasticsearch postgres redis minio
# Wait ~30 seconds

# Ingest sample documents
cd apps\worker
python -m src.worker ingest ..\..\Samples\sample1.pdf --title-year 2025 --title-number 1
python -m src.worker ingest ..\..\Samples\sample2.pdf --title-year 2025 --title-number 2
cd ..\..

# Start the API (new terminal, activate venv first)
cd apps\api
uvicorn src.main:app --host 0.0.0.0 --port 8000

# Start the frontend (another new terminal)
cd apps\web
npm install
npm run dev

# Open http://localhost:3000
```

**Windows notes:**

- Docker Desktop must be installed and running with WSL2 backend.
- If port 5434 conflicts with an existing PostgreSQL, edit `docker-compose.yml` to change the host port.
- Use `python` instead of `python3.12` if Python 3.12 is your default installation.
- The `make` command requires GNU Make for Windows (via Chocolatey: `choco install make`) or run the `docker compose` commands directly.

### Running Tests

All tests require the Python virtual environment to be activated first:

```bash
source .venv/bin/activate  # Linux/Mac
# .\.venv\Scripts\Activate.ps1  # Windows
```

```bash
# Unit tests (no infrastructure needed, just the venv)
make test

# Health checks (infrastructure must be running)
make test-health

# Runtime verification with synthetic queries (full stack must be running)
make test-runtime

# All live tests together
make test-live

# Playwright frontend tests (frontend + API must be running)
cd apps/web && npx playwright install firefox && npx playwright test --project=firefox
```

### Docker Build (full stack)

```bash
# Build all container images and start all services
make build && make up
# Services: web :3000, api :8000, ES :9200, MinIO console :9001

# Or without make:
docker compose build
docker compose up -d
```

If the build fails with `"docker-credential-desktop" not found`, fix your Docker config:

```bash
# Linux
sed -i 's/"credsStore": "desktop"/"credsStore": ""/' ~/.docker/config.json
```

### Cleaning Up

```bash
# Stop containers and delete all data volumes (ES, PG, Redis, MinIO)
make clean

# Remove Python virtual environment (~440MB)
rm -rf .venv

# Remove Node.js dependencies and build cache (~325MB)
rm -rf apps/web/node_modules apps/web/.next

# Remove Python caches
rm -rf .pytest_cache
find . -type d -name __pycache__ -exec rm -rf {} +
find . -type d -name .pytest_cache -exec rm -rf {} +

# Remove Playwright test screenshots
rm -rf apps/web/test-results
```

### Creating a zip for distribution

```bash
cd ..
zip -r analyse_contract.zip analyse_contract/ \
  -x "analyse_contract/.venv/*" \
  -x "analyse_contract/.git/*" \
  -x "analyse_contract/apps/web/node_modules/*" \
  -x "analyse_contract/apps/web/.next/*" \
  -x "analyse_contract/**/__pycache__/*" \
  -x "analyse_contract/.pytest_cache/*" \
  -x "analyse_contract/apps/web/test-results/*" \
  -x "analyse_contract/.ruff_cache/*" \
  -x "analyse_contract/.coverage" \
  -x "analyse_contract/.env"
```

This excludes: virtual environment, node_modules, build caches, test artifacts, and your `.env` file (which contains your OpenAI API key). The `env.example` file is included so recipients know which variables to set.

## Assumptions

1. **CFR structure is standardized.** The parser relies on regex patterns for headings (PART, Subpart, Section with the section symbol). Documents following a different legal formatting convention would need new heading rules.
2. **English language only.** The BM25 analyzer, embedding model, and prompt are tuned for English regulatory text.
3. **OpenAI API availability.** Both embedding generation and answer generation depend on OpenAI. Network outages or rate limits will cause ingestion and query failures.
4. **Single-node Elasticsearch.** The MVP runs ES as a single Docker node. This is adequate for the sample corpus but not for production volumes.
5. **No authentication.** The MVP has no user authentication or authorization. All documents and queries are accessible to anyone who can reach the API.
6. **Title number uniqueness.** Each uploaded document must be assigned a unique title number. The system enforces this at upload time.

## Design Decisions and Tradeoffs

**Structure-first parsing over layout heuristics.** The parser classifies lines by regex heading patterns (Title, Part, Section, etc.) rather than relying on font size or coordinates. This is fragile to unusual formatting but works reliably for the standardized CFR structure and avoids a dependency on layout-aware ML models.

**Parent-child chunking at ~550 tokens.** Chunks are small enough for precise retrieval but large enough to carry a coherent legal paragraph. The 80-token overlap prevents splitting a clause across chunk boundaries. Paragraph-aware splitting ensures a chunk never starts mid-sentence.

**Non-section content is also indexed.** Introductions, prefaces, and explanatory text that live outside formal CFR sections (no section symbol marker) are also chunked and indexed when they contain substantial body text (>50 characters). This ensures content like "Explanation of This Title" pages is searchable.

**Hybrid retrieval with RRF, not learned re-ranking.** BM25 handles exact term matches (section numbers, defined terms); vector search handles paraphrase and intent. RRF fusion (k=60) merges both without training a cross-encoder. A learned re-ranker would improve quality but adds latency and training complexity.

**Versioned prompt charter in YAML.** The prompt is a contract, not a string. Version-controlling it in a structured format makes prompt changes auditable and lets the eval harness compare runs across versions.

**Explicit failure modes over confident guesses.** The system returns `insufficient_evidence`, `ambiguous_question`, or `conflicting_sources` rather than fabricating an answer. A legal tool that hallucinates is worse than one that says "I don't know."

**LlamaIndex used narrowly.** LlamaIndex provides `TextNode` as an interop representation in the worker pipeline. The rest of the system (parsing, chunking, retrieval, prompt assembly, citation validation) is custom code with explicit domain models and ports. This avoids framework lock-in while keeping the option to plug into LlamaIndex's ecosystem later.

**Langchain.** As the use of LLM in the code is short in this MVP Langchain was not used, but in future versions it will have to be included.

**Subprocess-based ingestion from API uploads.** When a user uploads a PDF through the frontend, the API spawns a subprocess to run the worker ingestion. This avoids a Python module namespace conflict (both API and worker have a `src` package) and gives each ingestion its own clean process.

**Citation format includes page and filename.** Citations follow the format `"2 CFR Section 25.205, p. 11, sample2.pdf"` so a reviewer can locate the source material in the original document without ambiguity.

## Known Limitations

1. **No PDF table extraction.** The parser handles prose sections well but linearizes tabular data. Tables in CFR documents lose their row/column structure.
2. **No multi-column layout support.** Multi-column pages are read linearly left-to-right, which can intermix columns.
3. **No incremental re-indexing.** Ingestion replaces all chunks for a document. There is no delta update for amended regulations.
4. **No streaming answers.** The LLM generates the full answer before returning it. For long answers, users see a loading spinner for several seconds.
5. **No authentication or multi-tenancy.** All documents and queries are shared. Production use requires API keys and per-tenant document isolation.
6. **Feedback loop is store-only.** User feedback (thumbs up/down) is stored in PostgreSQL but not yet wired into retrieval tuning or prompt optimization.
7. **Single embedding model.** Re-embedding with a different model requires full re-ingestion of all documents.

## What Is Missing to Support 100M+ Documents

The MVP is designed for a small corpus (3 PDFs, ~20 chunks). Scaling to 100 million legal documents requires changes across every layer. The sections below describe not only what needs to change but how specific technologies and techniques would improve quality and scalability.

### Knowledge Graph with Neo4j

The MVP stores chunks as flat documents in Elasticsearch. Legal corpora have rich relationships that flat search cannot exploit: a section may amend another section, a definition in Title 1 may apply across all titles, and a regulation may cross-reference a statute. Adding **Neo4j** as a knowledge graph layer would enable:

- **Cross-reference resolution.** When 2 CFR Section 25.205 references "the requirements of this part," a graph edge from Section 25.205 to every section in Part 25 lets the retriever pull in the full context without relying on keyword overlap. The MVP currently misses cross-references because each chunk is self-contained.
- **Regulatory lineage tracking.** A graph of `AMENDS`, `SUPERSEDES`, and `IMPLEMENTS` relationships between regulatory versions would let the system answer temporal questions ("What did Section 25.205 say before the 2024 amendment?") that flat search cannot support.
- **Entity-centric queries.** Questions like "Which agencies are mentioned in Part 25?" or "What regulations affect loan guarantees?" map naturally to graph traversals. The MVP requires the LLM to synthesize this from scattered chunks, which is slow and unreliable at scale.
- **Hierarchical navigation.** The parser already builds a `LegalNode` tree, but it is discarded after chunking. Persisting it in Neo4j (Title -> Part -> Subpart -> Section) would let the frontend offer structured browsing alongside free-text search.

In practice, Neo4j would sit alongside Elasticsearch: the graph handles relationship queries and context expansion, while Elasticsearch handles full-text and vector search. The retriever would first use the graph to identify relevant sections and then use Elasticsearch to rank chunks within those sections.

### OCR and Structured Data Extraction

The MVP uses PyMuPDF to extract text from digitally-authored PDFs. This fails for:

- **Scanned documents.** Many older legal documents are scanned images with no text layer. Adding an **OCR pipeline** (Tesseract, Amazon Textract, or Google Document AI) would let the system ingest scanned PDFs by extracting text from page images before the parsing stage.
- **Tables and forms.** CFR documents frequently contain fee schedules, threshold tables, and compliance checklists in tabular format. The MVP linearizes tables into prose, losing their structure. A **structured data extraction** step using layout-aware models (LayoutLM, Donut, or a commercial API like Amazon Textract Tables) would preserve rows, columns, and cell relationships. Extracted tables could be stored as structured JSON alongside the text chunks, enabling precise answers to questions like "What is the threshold amount for foreign organizations under Section 25.110?"
- **Multi-column layouts.** Some legal documents use two-column formatting. Layout-aware extraction correctly reads column boundaries instead of interleaving left and right columns.

The extraction pipeline would become: PDF -> OCR (if needed) -> layout analysis -> text extraction + table extraction -> heading classification -> chunking. The existing parser would remain unchanged; OCR and structured extraction would be pre-processing steps that produce cleaner input.

### Scaling AI Systems: Growing Data Volumes and Query Loads

The MVP runs as a single API process and a single worker process. Handling growing data volumes (millions of new documents per year) and query loads (thousands of concurrent users) requires a systematic scaling approach:

- **Read/write separation.** Ingestion (write-heavy, bursty) and query serving (read-heavy, steady-state) should scale independently. The MVP's container split (API vs. worker) already supports this architecturally, but both currently run as single instances. At scale, the API needs horizontal replicas behind a load balancer, and the worker needs a fleet of parallel consumers.
- **Tiered storage.** Hot data (recent regulatory updates, frequently queried titles) stays in Elasticsearch with fast SSDs. Cold data (historical versions, rarely queried titles) moves to cheaper storage with on-demand re-indexing. Elasticsearch ILM (Index Lifecycle Management) policies automate this transition.
- **Embedding model upgrades without downtime.** When a better embedding model becomes available, you need to re-embed 100M+ chunks without interrupting query serving. This requires a dual-index strategy: the new index is built in the background while the old one continues serving queries, then traffic is switched atomically using ES aliases.
- **Query load shedding.** Under heavy load, the system should degrade gracefully: skip the vector search path (more expensive) and fall back to BM25-only retrieval, or return cached answers for recently seen questions. The MVP has no caching or load shedding.
- **Cost management for LLM APIs.** At scale, every query costs money (embedding generation + chat completion). Caching frequent queries in Redis, batching similar questions, and using smaller models for simple lookups (with fallback to GPT-4o for complex reasoning) would reduce costs significantly.

### Kubernetes Orchestration

The MVP uses Docker Compose for local development. Moving to **Kubernetes** would enable:

- **Horizontal pod autoscaling (HPA).** The API service scales up when query latency exceeds a threshold. Worker pods scale up when the Redis queue depth grows. Scale-down happens automatically during quiet periods. Docker Compose has no autoscaling capability.
- **Rolling deployments with zero downtime.** Kubernetes rolling updates replace pods one at a time, ensuring the API is never fully down during a deployment. The MVP requires stopping and restarting services manually.
- **Resource isolation and limits.** Each container gets CPU and memory limits, preventing a runaway ingestion job from starving the API. The MVP has no resource constraints.
- **Health check integration.** The existing `/health` endpoint would become a Kubernetes liveness/readiness probe. Unhealthy pods are automatically restarted or removed from the load balancer. The health check infrastructure already exists in the codebase (`apps/api/src/api/routes/health.py`); Kubernetes would consume it natively.
- **Secrets management.** The OpenAI API key, database credentials, and MinIO keys currently live in a `.env` file. Kubernetes Secrets (or a Vault integration) provide encrypted, auditable secret storage with automatic rotation.
- **Multi-environment parity.** The same Kubernetes manifests (with different ConfigMaps) would serve dev, staging, and production, eliminating "works on my machine" deployment issues.

A production Kubernetes deployment would include: API Deployment + HPA, Worker Deployment + HPA (scaled by queue depth), Elasticsearch StatefulSet (or a managed service like Elastic Cloud), PostgreSQL (managed RDS or a StatefulSet with persistent volumes), Redis Deployment, and an Ingress controller for TLS termination.

### ML Pipelines for Continuous Model Improvement

The MVP uses fixed models (text-embedding-3-small for embeddings, gpt-4o-mini for chat) with no mechanism to improve them over time. Adding **ML pipelines** would enable:

- **Automated evaluation on new data.** When new documents are ingested, a pipeline automatically runs the eval harness (`apps/eval/`) against the updated corpus and flags regressions. The eval cases in `apps/eval/data/eval_cases.yaml` already define the test suite; a pipeline would schedule and track these runs automatically.
- **Embedding model fine-tuning.** The user feedback stored in the `feedback` table (thumbs up/down, grounding assessment) is a supervision signal. An ML pipeline could use this data to fine-tune a domain-specific embedding model that better captures legal terminology and regulatory structure, improving retrieval recall over the generic OpenAI model.
- **Prompt optimization.** The versioned prompt charter (`prompts/legal_qa_v1.yaml`) supports A/B testing. An ML pipeline could systematically test prompt variations (different guardrail phrasing, different evidence formatting) against the eval suite and promote the best-performing version automatically.
- **Re-ranking model training.** The MVP uses RRF for rank fusion. With enough query-answer-feedback data, a pipeline could train a cross-encoder re-ranker on the system's own distribution of legal questions, outperforming generic re-rankers like ms-marco.
- **Pipeline orchestration.** Tools like Kubeflow, MLflow, or Airflow would manage the DAG of: ingest new data -> re-embed if model changed -> run eval -> compare metrics -> promote or rollback. Each step is auditable and reproducible.

### Compliance-Sensitive AI Deployment and SOC 2

Legal AI systems handle sensitive regulatory data and their outputs influence compliance decisions. A production deployment must meet SOC 2 Type II requirements:

- **Data residency and encryption.** All data at rest (Elasticsearch indices, PostgreSQL tables, MinIO objects) must be encrypted with AES-256. Data in transit must use TLS 1.2+. The MVP uses unencrypted connections between services. SOC 2 requires documented encryption policies and regular key rotation.
- **Access control and audit trails.** Every API call must be authenticated and logged with the caller's identity, timestamp, and action. The MVP has no authentication. SOC 2 requires role-based access control (RBAC), principle of least privilege, and tamper-evident audit logs. The `feedback` table is a starting point, but query logs and admin actions must also be captured.
- **Data retention and deletion policies.** Legal clients may require that their documents be deleted after a retention period, or that specific documents be purged on request (right to erasure). The MVP has no deletion capability. SOC 2 requires documented retention policies, automated purging, and proof of deletion.
- **Change management.** SOC 2 requires that all changes to production systems go through a documented approval process. The versioned prompt charter and the eval harness support this for prompt changes, but infrastructure changes (ES config, model upgrades) need the same rigor. Git-based GitOps with Kubernetes (ArgoCD or Flux) would provide auditable, reviewable deployments.
- **Vulnerability management.** Container images must be scanned for CVEs (Trivy, Snyk). Dependencies must be pinned and regularly updated. The MVP uses `>=` version specifiers in `pyproject.toml`; production should use exact pins with automated update PRs (Dependabot, Renovate).
- **Incident response.** SOC 2 requires a documented incident response plan. The synthetic canary queries (`tests/runtime/test_synthetic_queries.py`) and health checks (`tests/integration/test_health_checks.py`) are the detection layer; the missing pieces are automated alerting (PagerDuty), runbook documentation, and post-incident review processes.
- **Third-party risk management.** The system depends on OpenAI for embeddings and chat. SOC 2 requires a vendor risk assessment for OpenAI, including their own SOC 2 report, data processing agreement, and contingency plan if the API becomes unavailable. An alternative is to self-host models (Llama, Mistral) to eliminate the third-party dependency entirely, at the cost of higher infrastructure complexity.

### Multi-Tenancy: Why and How to Support Thousands of Tenants

#### Why multi-tenancy matters for legal AI

Legal document analysis is not a single-user tool. The natural market for this system is a **SaaS platform** serving thousands of organizations simultaneously — law firms, compliance departments, government agencies, and legal tech companies — each with their own private corpus of regulations, contracts, and filings. Multi-tenancy turns a single-user MVP into a scalable business:

- **Law firms** manage cases across hundreds of clients. Each client's documents must be isolated: Firm A's contract analysis must never leak into Firm B's query results. A multi-tenant architecture lets one deployment serve every client with strict data boundaries.
- **Compliance departments** in regulated industries (banking, healthcare, energy) each maintain their own regulatory libraries. A pharmaceutical company's FDA regulations must be searchable only by that company's users, while a bank's OCC guidance stays separate. Multi-tenancy lets every organization upload and query its own corpus without deploying a separate instance.
- **Government agencies** at federal, state, and municipal levels each have jurisdiction-specific regulatory text. A single platform serving all jurisdictions avoids the cost of deploying and maintaining thousands of isolated instances.
- **Legal tech platforms** that embed document analysis as a feature (contract review tools, due diligence platforms, regulatory change trackers) need to serve their own customers as tenants. Multi-tenancy is the foundation of a B2B2C model.
- **Cost efficiency at scale.** Without multi-tenancy, each customer gets a dedicated Elasticsearch cluster, a dedicated PostgreSQL database, and dedicated workers. At 1,000 tenants, that is 1,000 clusters. With multi-tenancy, all tenants share the same infrastructure with logical isolation, reducing cost per tenant by 10-50x while maintaining security boundaries.

#### How to add multi-tenancy to the current architecture

The existing architecture was designed with multi-tenancy as a future concern, and the layered structure makes it possible to add tenant isolation without rewriting the core logic. Here is the concrete path:

**1. Tenant identification and routing**

Every API request must carry a tenant identifier. The FastAPI dependency injection system (`apps/api/src/api/dependencies.py`) already provides infrastructure services through factory functions. Adding a tenant extraction dependency is a natural extension:

- Extract `tenant_id` from an HTTP header (`X-Tenant-ID`), a JWT claim, or the API key itself.
- Inject `tenant_id` into every service call so retrieval, ingestion, and feedback are tenant-scoped.
- The existing `QueryRequest` and `UploadResponse` Pydantic models would gain an internal `tenant_id` field (not user-facing; derived from authentication).

**2. Elasticsearch: shared index with tenant filtering**

The simplest approach that works up to ~10,000 tenants is a **shared index with a `tenant_id` keyword field** on every chunk:

- Add a `tenant_id` keyword field to the index template (`infra/elasticsearch/index-template.json`).
- Every query adds a mandatory `term` filter on `tenant_id`. The existing `_build_metadata_filters()` function in `elasticsearch_retriever.py` already builds filter clauses from query parameters — adding a tenant filter is a one-line change.
- Every indexed chunk carries its `tenant_id` so data from different tenants physically coexists but is logically invisible across boundaries.
- For tenants with very large corpora (millions of chunks), Elasticsearch **index aliases** can route a tenant to a dedicated index while the API code stays the same. The alias strategy is transparent to the retrieval layer.

**3. PostgreSQL: shared schema with row-level filtering**

The `documents`, `feedback`, and `ingestion_jobs` tables already exist in PostgreSQL (`infra/postgres/init.sql`). Adding multi-tenancy requires:

- Add a `tenant_id` column to every table.
- Add a composite index on `(tenant_id, document_id)` for the `documents` table and `(tenant_id, created_at)` for `feedback`.
- Every query includes `WHERE tenant_id = %s`. The existing `list_documents()`, `register_document()`, and `save_feedback()` functions in `apps/api/src/infrastructure/db/postgres.py` would receive `tenant_id` as an additional parameter.
- For stronger isolation, PostgreSQL **Row-Level Security (RLS)** policies can enforce tenant filtering at the database level, so even a bug in application code cannot leak data across tenants.

**4. MinIO/S3: tenant-prefixed object paths**

The MVP stores uploaded PDFs in a flat bucket. For multi-tenancy:

- Prefix every object key with the tenant ID: `legal-documents/{tenant_id}/{document_id}/original.pdf`.
- IAM policies (or MinIO bucket policies) can restrict each tenant's access to its own prefix.
- This requires no structural change to the `ObjectStore` port — only the path construction in `minio_store.py` changes.

**5. Worker: tenant-aware ingestion**

The ingestion pipeline already receives metadata (title_year, title_number) from the upload endpoint. Adding `tenant_id` means:

- The upload endpoint (`apps/api/src/api/routes/upload.py`) passes `tenant_id` to the background task.
- The worker stamps every chunk with `tenant_id` before indexing.
- The title_number uniqueness check becomes per-tenant: different tenants can each have their own "Title 1" without conflict.

**6. Frontend: tenant context**

The Next.js frontend (`apps/web/`) would resolve the tenant from the authenticated session. All API calls would include the tenant identifier in headers. The UI itself does not change — the same query form, upload section, and Documents modal work identically, but each tenant sees only its own documents.

#### Isolation strategies compared

| Strategy                     | Tenants      | Isolation                      | Cost                      | Complexity                        |
| ---------------------------- | ------------ | ------------------------------ | ------------------------- | --------------------------------- |
| **Shared index + filter**    | Up to 10,000 | Logical (application-enforced) | Lowest                    | Lowest — add a field and a filter |
| **Index-per-tenant aliases** | Up to 1,000  | Stronger (index-level)         | Medium — more shards      | Medium — alias management         |
| **Cluster-per-tenant**       | Hundreds     | Physical (network-level)       | Highest — dedicated infra | Highest — orchestration overhead  |
| **Schema-per-tenant (PG)**   | Up to 10,000 | Schema-level                   | Low                       | Medium — migration per tenant     |

For a SaaS platform serving thousands of law firms, the **shared index with `tenant_id` filtering** approach is the right starting point. It requires the fewest infrastructure changes, works with the existing Elasticsearch cluster, and scales to tens of thousands of tenants. Tenants with unusually large corpora can be transparently migrated to dedicated indices using aliases without changing any application code.

## Project Structure

```
analyse_contract/
  README.md                    # This file
  docker-compose.yml           # Infrastructure services
  Makefile                     # Build and test targets
  env.example                  # Environment variable template
  prompts/
    legal_qa_v1.yaml           # Versioned prompt charter
  packages/shared_py/          # Shared config, schemas, IDs, enums
  apps/
    api/                       # FastAPI service (retrieval + answer generation)
    worker/                    # PDF ingestion pipeline
    eval/                      # Evaluation harness and test cases
    web/                       # Next.js frontend
  infra/
    elasticsearch/             # Index template
    postgres/                  # Schema initialization
    minio/                     # Bucket creation
  tests/
    unit/                      # Unit tests (shared, worker, API)
    integration/               # Health checks against live infra
    runtime/                   # Synthetic canary queries
    smoke/                     # End-to-end ingestion + query tests
  docs/
    design.md                  # Detailed design decisions
    prompt-charter.md          # Prompt charter explanation
    evaluation.md              # Eval strategy and metrics
    sample-queries.md          # Example queries for reviewers
  Samples/                     # Sample CFR PDFs
  data/sample_docs/            # Additional sample documents
```

## Documentation

- **[Design Document](docs/design.md)** -- Parser design, chunking strategy, retrieval, prompt charter, citation assembly, SOLID principles.
- **[Prompt Charter](docs/prompt-charter.md)** -- Why versioned prompts, charter structure, guardrails rationale, failure behaviors.
- **[Evaluation Strategy](docs/evaluation.md)** -- What is tested, metrics, how to run eval, how to add cases, regression prevention.
- **[Sample Queries](docs/sample-queries.md)** -- 10 example queries with expected behaviors for reviewers.
