# ADR-003: Embedding Provider Abstraction

## Status
Proposed

## Context
AIM's Memory Intelligence Engine may use embeddings for semantic search, deduplication, and conflict detection. Requirements:
- Provider independence (OpenAI, local models, Cohere, etc.)
- No mandatory external API dependency
- Configurable model selection per project
- Consistent interface for indexing and querying
- Cost and latency transparency

## Decision
Define an **EmbeddingProvider abstract interface** with pluggable implementations.

### Interface
```python
class EmbeddingProvider(Protocol):
    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""
    
    async def embed_query(self, query: str) -> list[float]:
        """Generate embedding for a search query."""
    
    @property
    def dimensions(self) -> int:
        """Embedding vector dimensions."""
    
    @property
    def model_name(self) -> str:
        """Provider-specific model identifier."""
    
    @property
    def max_batch_size(self) -> int:
        """Maximum texts per batch request."""
    
    @property
    def estimated_cost_per_1k_tokens(self) -> float:
        """Approximate cost in USD."""
```

### Built-in Providers
1. **NullProvider**: Returns zero vectors (default, no external deps)
2. **SentenceTransformersProvider**: Local models (all-MiniLM-L6-v2, etc.)
3. **OpenAIProvider**: text-embedding-3-small/large
4. **OllamaProvider**: Local Ollama server
5. **Custom**: User-implemented providers

### Configuration
```toml
[embeddings]
provider = "sentence_transformers"  # null, sentence_transformers, openai, ollama
model = "all-MiniLM-L6-v2"
batch_size = 32
cache_embeddings = true
cache_ttl_hours = 168

[embeddings.openai]
api_key_env = "OPENAI_API_KEY"
model = "text-embedding-3-small"

[embeddings.ollama]
base_url = "http://localhost:11434"
model = "nomic-embed-text"
```

### Usage in Intelligence Engine
- Indexing: Generate embeddings for new memory versions (async, batched)
- Search: Embed query, vector similarity search (future: with pgvector/FAISS)
- Deduplication: Compare new memory embeddings against existing
- Conflict Detection: Semantic similarity between related memories

## Consequences

### Positive
- Zero external dependencies by default
- Easy to swap providers per project or globally
- Cost tracking built into interface
- Local-first with cloud option

### Negative
- Abstraction adds indirection
- Different models = incompatible embeddings (must re-index on change)
- Local models require CPU/GPU resources

### Risks
- Provider API changes break implementations
- Embedding drift over model versions
- Vector index rebuild required on model change

## Alternatives Considered
1. **Direct OpenAI integration**: Vendor lock-in, mandatory API key
2. **pgvector only**: Requires PostgreSQL, not SQLite
3. **No embeddings**: Limited to keyword search (FTS5)

## Implementation Notes
- Interface in `core/aim/intelligence/embeddings/base.py`
- Providers in `core/aim/intelligence/embeddings/providers/`
- Factory in `core/aim/intelligence/embeddings/factory.py`
- Indexing pipeline uses provider via dependency injection
- Migration tool for re-indexing on model change