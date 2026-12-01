# ADR-007: Memory Classification Taxonomy

## Status
Accepted

## Context
AIM needs a clear, extensible classification system for memories. Requirements:
- Distinct semantic meaning for each type
- Useful for retrieval filtering and context construction
- Extensible without breaking changes
- Aligns with cognitive science concepts
- Simple enough for agents to use correctly

## Decision
Adopt **four primary memory types** based on cognitive architecture, with optional subtypes.

### Primary Types

| Type | Purpose | Examples | TTL Guidance |
|------|---------|----------|--------------|
| `working` | Current task context, transient observations | "User asked for auth module", "File X at line 42 has bug" | Hours-Days |
| `episodic` | Specific events, interactions, experiences | "Code review on PR #123 at 2026-11-30", "Debugging session for memory leak" | Weeks-Months |
| `semantic` | Established facts, knowledge, concepts | "Project uses FastAPI", "Database is SQLite", "Auth uses JWT" | Long-term |
| `procedural` | Workflows, instructions, methods | "How to deploy", "Code review checklist", "Migration steps" | Long-term |

### Subtypes (Optional, via tags)
- `working`: `observation`, `intent`, `intermediate_result`, `tool_output`
- `episodic`: `interaction`, `decision`, `error`, `session`
- `semantic`: `fact`, `concept`, `definition`, `architecture`, `constraint`
- `procedural`: `workflow`, `checklist`, `template`, `script`, `procedure`

### Classification Rules
1. **Agent-assigned at creation**: Agent chooses type based on content
2. **Immutable after creation**: Type cannot change (would require new memory)
3. **AIMer may suggest**: Intelligence engine can propose re-classification
4. **Validation**: Type must be one of the four primary values

### Retrieval Implications
- `working`: High recency weight, low relevance weight
- `episodic`: Temporal queries, causal chains
- `semantic`: High relevance weight, concept-based search
- `procedural`: Task-matched retrieval, step-by-step inclusion

### Context Construction Priority
1. `procedural` (task-relevant procedures)
2. `semantic` (domain knowledge)
3. `episodic` (relevant past experiences)
4. `working` (current context)

## Consequences

### Positive
- Clear mental model for agents and developers
- Enables type-aware retrieval strategies
- Aligns with how agents naturally categorize information
- Extensible via tags without schema changes

### Negative
- Agents may misclassify (mitigation: intelligence suggestions)
- Boundaries can be fuzzy (e.g., is a decision episodic or semantic?)
- Requires discipline to maintain

### Risks
- Type proliferation if subtypes become primary
- Inconsistent classification across agents

## Alternatives Considered
1. **Free-form tags only**: No structure, hard to build type-aware features
2. **Hierarchical taxonomy**: Too rigid, complex to maintain
3. **Single "memory" type**: Loses semantic value for retrieval

## Implementation Notes
- Enum in `core/aim/memories/models.py`: `MemoryType`
- Validation in Pydantic schemas
- Default retrieval weights per type in `core/aim/retrieval/ranking.py`
- Intelligence module: `classify_memory(content, context) -> MemoryType`