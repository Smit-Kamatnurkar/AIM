# ADR-010: Database-per-Project Architecture

## Status
Accepted

## Context
AIM supports multiple projects. Need to decide database topology:
- Single database with project_id column on all tables
- One database per project
- Hybrid: shared registry + per-project databases

Requirements:
- Strong data isolation between projects
- Independent backup/restore per project
- Independent schema migration per project
- Operational simplicity
- No cross-project queries (by design)

## Decision
**Hybrid: Shared registry database + one SQLite database per project**

### Registry Database (`~/.aim/registry/registry.db`)
- Projects table (metadata, status, config)
- Global settings
- Cross-project audit index (optional, for admin)
- Small, rarely written

### Project Database (`~/.aim/projects/{project_id}/memory.db`)
- All domain tables: agents, partitions, memories, versions, policies, audit, contexts, sources, indexes
- Complete project data isolation
- Independent WAL, checkpoints, vacuum

### Rationale
| Concern | Single DB | Per-Project DB | Hybrid |
|---------|-----------|----------------|--------|
| Isolation | Row-level | Physical | Physical (data) + Logical (registry) |
| Backup | All or nothing | Per-project | Per-project |
| Migration | All projects | Per-project | Per-project |
| Cross-project queries | Easy | Hard | Not needed |
| Operational complexity | Low | Medium | Medium |
| Connection pooling | Shared | Per-project | Per-project |

### Connection Management
- Registry: Single connection pool (small, read-heavy)
- Projects: Connection pool per active project (LRU cache, max 10)
- Pool size: 5 connections per project (configurable)

### Migration Strategy
- Registry migrations: Run at AIM startup
- Project migrations: Run on first project access (lazy)
- Version tracking: `alembic_version` table in each database
- Rollback: Per-database

### Backup/Recovery
- Registry: Standard SQLite backup
- Projects: Independent backup (see ADR-005)
- Restore: Project database restored to `~/.aim/projects/{id}/memory.db`

## Consequences

### Positive
- Complete data isolation (filesystem + database)
- Independent operations per project
- No "noisy neighbor" at storage layer
- Simple mental model: one directory = one project
- Portable (copy project directory = copy project)

### Negative
- More file descriptors (one DB per active project)
- Connection pool per project (memory overhead)
- Schema changes must be applied to all projects
- Cross-project analytics require ETL

### Risks
- Project database corruption affects only that project
- Registry becomes single point of failure (mitigate: simple, backed up)
- Too many open databases (mitigate: LRU pool, max limit)

## Alternatives Considered
1. **Single database**: Simpler but weaker isolation, harder backup
2. **Database per agent**: Overkill, too many files, complex joins
3. **PostgreSQL schemas**: Adds dependency, not local-first

## Implementation Notes
- Registry path: `config.registry_path`
- Project DB path: `projects/{project_id}/memory.db`
- `ProjectDatabase` class manages per-project connection pool
- `RegistryDatabase` class for registry
- Lazy initialization: project DB opened on first access
- Health check verifies both registry and project DB accessibility