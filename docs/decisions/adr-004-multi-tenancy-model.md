# ADR-004: Multi-Tenancy Model - Process Isolation

## Status
Proposed

## Context
AIM supports multiple projects within a single installation. Need to decide isolation model:
- Shared process, shared database (current design)
- Shared process, database per project
- Process per project
- Container per project

Requirements:
- Data isolation between projects
- Resource isolation (memory, CPU)
- Fault isolation (crash in one project doesn't affect others)
- Operational simplicity for initial release
- Path to stronger isolation for enterprise

## Decision
**Phase 1 (Initial): Modular monolith with database-per-project**
- Single AIMer process
- One SQLite database per project (`~/.aim/projects/{name}/memory.db`)
- Shared registry database (`~/.aim/registry/registry.db`)
- Logical isolation enforced by AIMer control plane

**Phase 2 (Future): Process-per-project with shared registry**
- Registry service (lightweight, multi-project)
- Project workers (one per active project)
- Communication via Unix sockets or gRPC
- Registry handles auth, routing, project lifecycle

**Phase 3 (Enterprise): Container/VM per project**
- Full OS-level isolation
- Dedicated resources
- Network policies
- Audit log shipping to central collector

## Consequences

### Positive (Phase 1)
- Simple deployment (single binary/process)
- Low resource overhead
- Easy debugging and profiling
- ACID transactions within project
- Clear migration path

### Negative (Phase 1)
- No resource isolation (one project's load affects others)
- Single point of failure
- No fault isolation
- Logical isolation only (compromised process = all projects)

### Risks
- "Noisy neighbor" problem
- Credential leakage across projects if process compromised
- Schema migration requires all projects compatible

## Alternatives Considered
1. **Single database, multi-tenant tables**: Simpler but weaker isolation, harder backup/recovery per project
2. **Process-per-project from start**: Operational complexity, service discovery needed
3. **SQLite in-memory per request**: No persistence, not viable

## Implementation Notes
- Project database path: `projects/{project_id}/memory.db`
- Registry stores project metadata and database paths
- Connection pooling per project database
- Migration runner executes per-project
- Health checks per project database
- Configuration: `max_concurrent_projects` limit