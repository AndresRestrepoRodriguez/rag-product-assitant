# RAG Product Assistant

A production-oriented proof-of-concept for an AI-powered product assistant that helps customers find pet products and answers questions grounded in a provided product catalog.

---

## High-Level Design

### Components Overview

```
  Client
    │
    ▼
┌──────────────────────────────────────────────┐
│              FastAPI Backend                 │──────────► Gemini API
│                                              │            (external)
│  Haystack RAG Pipeline:                      │
│    LangfuseConnector                         │
│    GoogleGenAITextEmbedder                   │
│    PgvectorEmbeddingRetriever                │
│    PromptBuilder                             │
│    LiteLLMGenerator                         │
└────────────────┬─────────────────────────────┘
                 │                    │
                 ▼                    ▼
          ┌───────────┐        ┌──────────────┐
          │ pgvector  │        │   Langfuse   │
          │  (Docker) │        │   (Docker)   │
          └───────────┘        └──────────────┘
```

The system has two separate pipelines: an **offline ingestion pipeline** that indexes the product catalog once, and an **online RAG pipeline** that serves each chat request.

### Ingestion (offline, one-time)

```
product_catalog_dataset.json
        │
        ▼
┌─────────────────────────┐
│  CatalogJSONConverter   │  strips HTML from description,
│  (Haystack component)   │  assembles semantic content field,
│                         │  sets stable ID (article+variant+site)
└────────────┬────────────┘
             │  300 Documents
             ▼
┌─────────────────────────┐
│ GoogleGenAIDocumentEmb. │  calls gemini-embedding-2
│  (google-genai-haystack)│  → 3072-dim float vector per document
└────────────┬────────────┘
             │  Documents + embeddings
             ▼
┌─────────────────────────┐
│   PgvectorDocumentStore │  persists content, metadata (JSONB),
│   (postgres + pgvector) │  and embedding vector(3072) per row
└─────────────────────────┘
```

### Query (online, per request)

```
POST /chat  { "site_id": 3, "query": "…" }
        │
        ▼
┌────────────────────┐
│    FastAPI router  │
│    /chat           │
└────────┬───────────┘
         │  ChatService.chat(site_id, query)
         │  asyncio.to_thread ──────────────────────────┐
         ▼                                               │
┌─────────────────────────┐                             │
│   LangfuseConnector     │  traces pipeline execution  │
│   (observability)       │  → Langfuse UI              │
└────────────┬────────────┘                             │
             │                                          │
             ▼                                          │
┌─────────────────────────┐                             │
│  GoogleGenAITextEmbedder│  embed query string         │
│  gemini-embedding-2     │  → 3072-dim vector          │
└────────────┬────────────┘                             │
             │                                          │
             ▼                                          │
┌─────────────────────────┐                             │
│ PgvectorEmbeddingRetr.  │  filter: meta.site_id == N  │
│  top_k = 5              │  ANN search, pre-filtered   │
└────────────┬────────────┘                             │
             │  5 Documents                             │
             ▼                                          │
┌─────────────────────────┐                             │
│    PromptBuilder        │  Jinja2 + XML tags render   │
│    (Jinja2)             │  <context> + <question>     │
└────────────┬────────────┘                             │
             │                                          │
             ▼                                          │
┌─────────────────────────┐                             │
│   LiteLLMGenerator      │  system_prompt (guardrail)  │
│   gemini-2.5-flash      │  + user_prompt (products)   │
│   max_tokens=512        │  → generated answer         │
└────────────┬────────────┘                             │
             │  ◄──────────────────────────────────────┘
             ▼
{ "answer": "…", "retrieved_products": […] }
```

### Stack

| Concern | Choice |
|---|---|
| API framework | FastAPI + uvicorn |
| Pipeline orchestration | Haystack AI |
| Vector store | pgvector (Docker) |
| Embeddings | `google-genai-haystack` → `gemini-embedding-2` (3072 dims) |
| Generation | LiteLLM → `gemini/gemini-2.5-flash` |
| Observability | Langfuse self-hosted v2 |
| Config | pydantic-settings |
| Task runner | Taskfile |
| Dependency management | uv |

---

## Setup and Execution

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) (for postgres/pgvector + Langfuse)
- [uv](https://docs.astral.sh/uv/getting-started/installation/) — Python dependency manager
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```
- [Task](https://taskfile.dev/installation/) — task runner
  ```bash
  sh -c "$(curl --location https://taskfile.dev/install.sh)" -- -d -b ~/.local/bin
  ```
- A [Gemini API key](https://aistudio.google.com/app/apikey) — paid tier required for ingestion (free tier rate limits are too restrictive for batch embedding); free tier is sufficient for the chat API

### 1. Configure environment

```bash
cp .env.example .env
```

Open `.env` and set your API key:

```
GEMINI_API_KEY=your_key_here
```

### 2. Install dependencies

```bash
task setup
```

### 3. Start the database

```bash
task db
```

Postgres with pgvector will be available on port **5433**.

### 4. Ingest the product catalog

```bash
task ingest
```

Embeds all 300 products and writes them to pgvector.

### 5. Start the full stack

```bash
task run
```

Starts backend, postgres, and Langfuse via Docker Compose.

- Backend: **http://localhost:8002** — interactive docs at **http://localhost:8002/docs**
- Langfuse UI: **http://localhost:3001** (admin@example.com / password)

### 6. Test the endpoints

**Chat:**
```bash
curl -X POST http://localhost:8002/chat \
  -H "Content-Type: application/json" \
  -d '{"site_id": 3, "query": "best dry food for a puppy with sensitive stomach"}'
```

**Health check:**
```bash
curl http://localhost:8002/health
```

**Liveness probe:**
```bash
curl http://localhost:8002/liveness
```

---

## Decisions and Trade-offs

### One record = one document (no chunking)

Each JSON record maps to a single Haystack `Document`. The embedded content is assembled from the semantic text fields only (`product_name`, `variant_name`, `summary`, `ingredients`, `feeding_recommendations`).

**Why not chunk?** A product variant is already the smallest meaningful unit a customer can ask about. Splitting a record into sub-chunks would force the retriever to compete against fragments of the same product, diluting the signal. The description field is stripped of HTML and stored in metadata for LLM context only — not embedded.

**Production change:** If product descriptions became long, semantically distinct narratives, chunking those fields with metadata carry-through would make sense.

### Stable document IDs

Each document ID is set explicitly to `{article_id}_{variant_id}_{site_id}` rather than auto-generated from content hash. This ensures that re-running ingestion after a price or description change correctly overwrites the existing document via `DuplicatePolicy.OVERWRITE`. Content-hash IDs would create a new document on every field change, leaving stale entries in the store.

The source catalog contains genuinely duplicate records; stable IDs deduplicate them correctly on ingestion.

### Pre-filter by `site_id` before ANN search

Products are partitioned by site (one locale per site). The pgvector metadata filter is applied before the approximate nearest-neighbor search, shrinking the candidate set before any vector math runs.

**Why not post-filter?** Post-filtering wastes the `top_k` budget retrieving products from wrong sites and requires over-fetching to compensate. Pre-filtering is correctness by design.

### Guardrail via system prompt

Off-topic queries are declined by the model through instructions in the system prompt, not a separate classifier call.

**Trade-off accepted:** A dedicated intent classifier (e.g. a lightweight binary model) would be more reliable and faster. The system-prompt approach depends on the model following instructions, which it does well for obvious off-topic queries but may fail on edge cases. For a PoC this is the right complexity level.

### Embeddings via Haystack component, generation via LiteLLM

Embeddings use the native `google-genai-haystack` Haystack integration, which handles authentication correctly via Haystack's `Secret` type. Generation uses LiteLLM, which provides a provider-agnostic interface that keeps the generation layer flexible. Embeddings are locked to a vector space once ingested (changing providers requires full re-ingestion), so the abstraction adds no value there.

### XML tags in user prompt

The user prompt wraps retrieved products in `<context>` tags and the customer query in `<customer_question>` tags. This gives the model clear boundaries between data and instructions, reduces prompt injection risk (content inside `<context>` is treated as data, not instructions), and improves grounding reliability.

### Langfuse observability (self-hosted v2)

`LangfuseConnector` is added as the first component in the RAG pipeline. It auto-traces every downstream component with per-component latency, retrieved documents, rendered prompt, and token usage — with zero manual instrumentation. Langfuse v2 is chosen over v3 for simplicity: v3 requires additional services (ClickHouse, Redis, MinIO) which add significant infrastructure overhead for a PoC. v2 runs as a single container alongside postgres.

### Dependency injection

Config, infrastructure objects (document store), and services (chat service) are created once in the FastAPI lifespan and injected throughout the application via `app.state`. No component instantiates its own dependencies — this keeps ownership clear, enables a single shared connection pool, and makes testing straightforward.

---

## Future Roadmap

### 1. Evaluation pipeline

Build a golden evaluation set: a set of (query, `site_id`) pairs with expected retrieved products and acceptable answer criteria. Run RAGAS metrics (context recall, faithfulness, answer relevance) or a custom LLM-as-judge scorer on each release. Gate deployments on regression against baseline scores.

### 2. Production hardening

- **Streaming responses**: `/chat/stream` returning server-sent events as the model generates, for lower perceived latency
- **Retry + timeout policy**: LiteLLM supports automatic retries with backoff; add timeouts per component to prevent slow LLM calls from tying up threads
- **HNSW index**: switch pgvector from exact nearest-neighbor to HNSW for sub-linear ANN at scale (relevant once the catalog grows beyond ~100k documents)
- **Rate limiting**: per-API-key request limits at the gateway level
- **Kubernetes deployment**: the fully containerized stack (Docker Compose) maps directly to Kubernetes manifests; add Helm charts for production deployment with horizontal scaling and health-based rollouts
- **Observability**: application and infrastructure-level monitoring with Grafana and Loki for log aggregation and dashboards
- **Smarter ingestion deduplication**: skip re-embedding documents whose content has not changed, reducing API calls on incremental catalog updates
- **User feedback**: allow users to rate answers; use feedback signals to identify retrieval failures and improve the system over time

### 4. Richer retrieval

- **Hybrid search**: combine dense vector similarity with BM25 keyword matching; improves recall for exact product name queries
- **Re-ranking**: add a cross-encoder re-ranker pass after the initial `top_k` retrieval to re-score the candidates before assembling the prompt; significantly improves precision at the cost of one extra model call
- **Query expansion**: for short or ambiguous queries, generate 2–3 paraphrases before embedding and merge the retrieved sets; improves recall at the cost of extra embedding calls

