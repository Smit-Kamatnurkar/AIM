# ADR-008: Context Construction Pipeline

## Status
Accepted

## Context
AIM's core value is constructing relevant, authoritative context for agents. Need a deterministic, auditable pipeline that:
- Respects permissions at every step
- Provides traceability to source memories
- Detects conflicts and staleness
- Stays within token budgets
- Works without LLM (keyword-based initially)

## Decision
Implement a **multi-stage retrieval and assembly pipeline** with explicit checkpoints.

### Pipeline Stages

```
Request → Partition Discovery → Permission Filter → Retrieval → 
Ranking → Conflict/Staleness Detection → Assembly → Snapshot
```

### Stage Details

#### 1. Partition Discovery
- Input: `requesting_agent_id`, `project_id`, optional `partition_ids`
- Output: Set of accessible partition IDs
- Logic: Agent's private + authorized shared partitions

#### 2. Permission Filter
- Input: Partition set, agent capabilities
- Output: Filtered partition set with per-partition capabilities
- Enforced at storage layer (no post-filtering)

#### 3. Retrieval
- Input: Query, filters (type, date, tags), partition set
- Output: Candidate memory versions (up to 10x final limit)
- Methods: FTS5 keyword search + metadata filtering

#### 4. Ranking
- Input: Candidates, request context
- Output: Scored, ordered memories
- Factors:
  - Text relevance (BM25 via FTS5)
  - Recency decay (exponential, half-life configurable)
  - Type priority (procedural > semantic > episodic > working)
  - Source authority (owner vs published)
  - Explicit tags/boosts

#### 5. Conflict/Staleness Detection
- Input: Ranked memories
- Output: Annotated memories with warnings
- Checks:
  - **Staleness**: Memory not updated > threshold (configurable, default 90 days)
  - **Contradiction**: Semantic similarity + opposite sentiment (future: embeddings)
  - **Supersession**: Newer version in same memory exists but not retrieved
  - **Partition conflict**: Same info in private + shared with differences

#### 6. Assembly
- Input: Annotated memories, token budget
- Output: Ordered context blocks with citations
- Strategy:
  - Greedy fill by rank until token budget
  - Include: memory_id, version_id, title, content, type, source, rank
  - Reserve tokens for warnings and metadata

#### 7. Snapshot Creation
- Persist `ContextSnapshot` record with:
  - Full retrieval parameters
  - Included memory versions (with version_ids)
  - Warnings
  - Token estimate
- Return `context_id` for traceability

### Token Estimation
- Rough: 1 token ≈ 4 characters (English)
- Precise: tiktoken encoder (optional dependency)
- Include overhead for citations and formatting

### Configuration
```toml
[context]
max_tokens = 8000
max_memories = 50
recency_half_life_days = 30
staleness_threshold_days = 90
type_weights = { procedural=1.5, semantic=1.2, episodic=1.0, working=0.8 }
enable_conflict_detection = true
enable_staleness_detection = true
```

## Consequences

### Positive
- Deterministic, reproducible context
- Full audit trail via ContextSnapshot
- Permission enforcement before content exposure
- Explicit conflict/staleness warnings
- Works without LLM (FTS5 + heuristics)

### Negative
- Pipeline complexity
- Token estimation approximate
- Conflict detection limited without embeddings
- Ranking weights require tuning

### Risks
- Context too large for downstream LLM
- Important memories filtered by token budget
- Staleness thresholds arbitrary

## Alternatives Considered
1. **Single SQL query with ORDER BY**: Simpler but no conflict detection, no token budget
2. **LLM-based selection**: Non-deterministic, requires LLM, circular dependency
3. **Vector search only**: Requires embeddings, not available by default

## Implementation Notes
- Pipeline in `core/aim/context/pipeline.py`
- Each stage is a callable with clear input/output types
- Stages composable for testing
- `ContextSnapshot` persisted for every construction
- CLI: `aim context get --request "..." --project "..."`
- API: `POST /context`