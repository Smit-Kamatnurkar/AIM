# AIM Implementation Plan: Milestones 0 & 1

## Milestone 0 — Architecture & Project Foundation

**Goal**: Establish repository, configuration, documentation, and development environment.

### Deliverables

| ID | Deliverable | Status |
|----|-------------|--------|
| M0-1 | Repository structure created | ✅ |
| M0-2 | System architecture documented | ✅ |
| M0-3 | Data model & database schema designed | ✅ |
| M0-4 | Security model & threat analysis documented | ✅ |
| M0-5 | API contract designed (REST, MCP, SDK, CLI) | ✅ |
| M0-6 | Architecture Decision Records (10) created | ✅ |
| M0-7 | Project configuration (pyproject.toml, settings.toml) | ✅ |
| M0-8 | Settings loader implementation | ✅ |
| M0-9 | Development environment verified (Python 3.13, deps) | ✅ |
| M0-10 | Testing strategy documented | 📋 |
| M0-11 | Initial README & documentation index | ✅ |

### Remaining M0 Tasks

#### M0-10: Testing Strategy Document
Create `docs/testing/strategy.md` covering:
- Unit test structure (per module)
- Integration test scenarios (API, database, auth)
- Security negative test matrix
- End-to-end test scenarios (DEMO proof-of-concept)
- CI/CD pipeline design
- Coverage targets (80% overall, 100% security-critical)

#### M0-12: Development Tooling
- Pre-commit hooks configuration
- GitHub Actions CI workflow
- Dependabot configuration
- Makefile / justfile for common tasks

### Acceptance Criteria
- [ ] All architecture documents reviewed and approved
- [ ] ADRs cover all major decisions
- [ ] `pip install -e .[dev]` works in clean environment
- [ ] `pytest` runs (even with 0 tests initially)
- [ ] `ruff check .` and `mypy core` pass
- [ ] Settings load from TOML with environment override

---

## Milestone 1 — AIM Core

**Goal**: Implement core memory infrastructure with SQLite persistence.

### Scope
- Project registry
- Agent registration
- Partition management
- Memory CRUD operations
- SQLite persistence with migrations
- Basic validation

### Module Breakdown

#### 1.1 Storage Layer (`core/aim/storage/`)
| Task | Description | Effort |
|------|-------------|--------|
| 1.1.1 | SQLite connection pool manager | M |
| 1.1.2 | Registry database (projects table) | S |
| 1.1.3 | Project database schema (DDL) | M |
| 1.1.4 | Alembic migration setup | M |
| 1.1.5 | Base repository pattern | M |
| 1.1.6 | Transaction context manager | S |

#### 1.2 Identity & Projects (`core/aim/identity/`, `core/aim/projects/`)
| Task | Description | Effort |
|------|-------------|--------|
| 1.2.1 | Project entity & repository | S |
| 1.2.2 | Project service (create, list, get, archive) | M |
| 1.2.3 | Project API endpoints | M |
| 1.2.4 | Agent entity & repository | S |
| 1.2.5 | Agent registration with credential generation | M |
| 1.2.6 | Agent service (register, list, get, suspend, rotate) | M |
| 1.2.7 | Agent API endpoints | M |

#### 1.3 Partitions (`core/aim/partitions/`)
| Task | Description | Effort |
|------|-------------|--------|
| 1.3.1 | Partition entity & repository | S |
| 1.3.2 | Auto-create private partition on agent registration | S |
| 1.3.3 | Auto-create shared partition on project creation | S |
| 1.3.4 | Partition service & API | M |

#### 1.4 Memories (`core/aim/memories/`)
| Task | Description | Effort |
|------|-------------|--------|
| 1.4.1 | Memory entity, repository, version entity | M |
| 1.4.2 | Memory CRUD service (create, read, update, delete/archive) | L |
| 1.4.3 | Memory type validation (working/episodic/semantic/procedural) | S |
| 1.4.4 | Visibility enforcement (agent_private/project_shared) | S |
| 1.4.5 | FTS5 index maintenance triggers | S |
| 1.4.6 | Memory API endpoints | M |

#### 1.5 Validation & Error Handling
| Task | Description | Effort |
|------|-------------|--------|
| 1.5.1 | Pydantic schemas for all API models | M |
| 1.5.2 | Custom exception hierarchy | S |
| 1.5.3 | Global exception handlers | S |
| 1.5.4 | Request validation middleware | S |

### Dependencies Between Tasks
```
1.1.1 → 1.1.2 → 1.1.3 → 1.1.4
                    ↓
            1.1.5 → 1.1.6
                    ↓
1.2.1 ← 1.2.2 ← 1.2.3
1.2.4 ← 1.2.5 ← 1.2.6 ← 1.2.7
                    ↓
1.3.1 → 1.3.2 → 1.3.3 → 1.3.4
                    ↓
1.4.1 → 1.4.2 → 1.4.3 → 1.4.4 → 1.4.5 → 1.4.6
                    ↓
            1.5.1 → 1.5.2 → 1.5.3 → 1.5.4
```

### Test Requirements (Milestone 1)

#### Unit Tests
| Module | Tests |
|--------|-------|
| storage | Pool lifecycle, transaction commit/rollback, connection reuse |
| projects | CRUD, status transitions, config persistence |
| agents | Registration, credential generation, rotation, suspension |
| partitions | Auto-creation, type constraints, uniqueness |
| memories | CRUD, version creation, type validation, visibility |

#### Integration Tests
| Scenario | Description |
|----------|-------------|
| INT-001 | Create project → register agent → verify private partition exists |
| INT-002 | Store memory → read back → verify content and version |
| INT-003 | Update memory with correct version → verify new version |
| INT-004 | Update memory with stale version → expect 409 |
| INT-004 | Archive memory → verify status and readability |
| INT-005 | FTS5 search returns relevant results |

### Acceptance Criteria
- [ ] `aim init` creates registry and config
- [ ] `aim project create` works end-to-end
- [ ] `aim agent register` returns credential (once)
- [ ] `aim memory add` stores with version 1
- [ ] `aim memory show` retrieves latest version
- [ ] `aim memory update` with `expected_version` works
- [ ] `aim memory update` with wrong version returns 409
- [ ] `aim memory search` returns ranked results
- [ ] All tests pass: `pytest tests/unit tests/integration`
- [ ] Schema migrations apply cleanly to fresh database

---

## Milestone 1 Implementation Order (Recommended)

### Week 1: Foundation
1. Storage layer (1.1.1 - 1.1.6)
2. Project entity & repository (1.2.1)
3. Basic FastAPI app with health endpoint

### Week 2: Projects & Agents
1. Project service & API (1.2.2, 1.2.3)
2. Agent entity, registration, credentials (1.2.4, 1.2.5)
3. Agent service & API (1.2.6, 1.2.7)

### Week 3: Partitions & Memories
1. Partitions (1.3.1 - 1.3.4)
2. Memory entities, CRUD, versions (1.4.1, 1.4.2)
3. FTS5 triggers (1.4.5)

### Week 4: Polish & Tests
1. Validation, error handling (1.5.1 - 1.5.4)
2. Memory API endpoints (1.4.6)
3. Unit + integration tests
4. CLI commands for all operations

---

## Risk Mitigation

| Risk | Impact | Mitigation |
|------|--------|------------|
| SQLite concurrency issues | High | Use WAL, IMMEDIATE transactions, short txns |
| FTS5 trigger complexity | Medium | Test triggers independently, use simple content table |
| Credential handling bugs | High | Comprehensive security tests, no plaintext in logs |
| Migration failures | Medium | Test up/down on fresh and populated DBs |
| Scope creep | Medium | Strict milestone boundaries, defer to M2+ |

---

## Definition of Done (Milestone 1)
- All tasks marked complete
- All tests passing (unit + integration)
- Code coverage ≥ 80% for new code
- `ruff check .` and `mypy core` pass
- Documentation updated for implemented features
- Demo script runs end-to-end (create project, agent, memory, search)