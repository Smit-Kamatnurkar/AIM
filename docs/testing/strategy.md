# AIM Testing Strategy

## Overview

Testing is a first-class concern for AIM. Given the security-critical nature of memory infrastructure, we adopt a multi-layered testing approach with emphasis on security-negative testing.

## Test Pyramid

```
                    ┌─────────────┐
                    │   E2E       │  ← Few, critical user journeys
                    │  (5-10)     │
               ┌────┴──────┬─────┐
               │           │     │
         ┌─────┴────┐ ┌────┴────┐
         │Security  │ │Integration│  ← Security: 50+, Integration: 50+
         │  Tests   │ │  Tests   │
         └──────────┘ └──────────┘
        ┌────┴────┐ ┌────┴────┐
        │         │ │         │
   ┌────┴──┐ ┌───┴┴──┐ ┌────┴────┐
   │ Unit  │ │ Unit  │ │ Unit    │  ← Many, fast, isolated
   │Tests  │ │Tests  │ │Tests    │
   └───────┘ └───────┘ └─────────┘
```

## Test Categories

### 1. Unit Tests (`tests/unit/`)
- **Scope**: Single module/class/function in isolation
- **Dependencies**: Mocked (databases, external services, time)
- **Speed**: < 100ms per test
- **Coverage Target**: 90%+ for domain logic

**Structure**:
```
tests/unit/
├── test_identity/
├── test_projects/
├── test_agents/
├── test_partitions/
├── test_memories/
├── test_permissions/
├── test_transactions/
├── test_versioning/
├── test_audit/
├── test_retrieval/
├── test_context/
├── test_intelligence/
└── test_storage/
```

**Patterns**:
- Use `pytest.fixture` for common mocks
- Test pure functions directly
- Test service methods with mocked repositories
- Validate Pydantic model constraints

### 2. Integration Tests (`tests/integration/`)
- **Scope**: Multiple modules working together with real database
- **Dependencies**: Real SQLite (temp file), no external services
- **Speed**: < 5s per test
- **Coverage Target**: All API endpoints, critical paths

**Scenarios**:
- Project lifecycle (create, list, get, archive)
- Agent registration & credential rotation
- Memory CRUD with versioning
- Optimistic concurrency control
- Partition isolation
- Search & context construction
- Audit event generation

**Database Strategy**:
- Each test gets fresh SQLite `:memory:` or temp file
- Alembic migrations applied in `pytest_sessionstart`
- Transaction rollback between tests (where possible)

### 3. Security Tests (`tests/security/`)
- **Scope**: Negative testing - verify system rejects unauthorized actions
- **Philosophy**: "If it should fail, test that it fails"
- **Coverage Target**: 100% of threat model scenarios

**Test Matrix** (from ADR-001, Security Model):

| Test ID | Category | Description | Expected |
|---------|----------|-------------|----------|
| SEC-001 | Isolation | Agent A reads Agent B private memory | 403 |
| SEC-002 | Isolation | Agent A writes Agent B private partition | 403 |
| SEC-003 | Integrity | Agent modifies another's memory | 403 |
| SEC-004 | Privilege | Agent modifies policies without MANAGE_POLICIES | 403 |
| SEC-005 | Isolation | Cross-project memory access | 403 |
| SEC-006 | Auth | Forged agent identity (replay) | 401 |
| SEC-007 | Auth | Expired credential used | 401 |
| SEC-008 | Auth | Revoked agent attempts operation | 403 |
| SEC-009 | Concurrency | Stale version update | 409 |
| SEC-010 | Injection | SQL injection in search | 400/500 |
| SEC-011 | Traversal | Path traversal in export | 400 |
| SEC-012 | DoS | Oversized request | 413 |
| SEC-013 | Audit | Unauthorized audit log access | 403 |
| SEC-014 | Local | Direct DB access (documented limitation) | N/A |

**Implementation**:
- Each test creates scenario, attempts operation, asserts denial
- Use parameterized tests for similar patterns
- Document which threat each test covers

### 4. End-to-End Tests (`tests/end_to_end/`)
- **Scope**: Full user journeys via CLI/API
- **Dependencies**: Running AIM server (test fixture)
- **Speed**: < 30s per test
- **Count**: 5-10 critical paths

**Scenarios**:
1. **DEMO Proof-of-Concept** (from spec):
   - Create project DEMO
   - Register coder, researcher, planner
   - Coder stores private memory
   - Researcher stores private memory
   - Planner attempts coder's memory → denied
   - Coder publishes memory
   - Planner retrieves published memory
   - Coder updates memory → new version
   - Previous version accessible
   - Unauthorized update rejected & audited
   - Context snapshot constructed

2. **Agent Onboarding**: Fresh install → project → agent → memory → search

3. **Context Construction**: Multiple memories → context with warnings

4. **Backup/Restore**: Create data → backup → restore → verify

5. **Multi-Project Isolation**: Two projects, verify no leakage

## Test Infrastructure

### Fixtures (`tests/conftest.py`)
```python
@pytest.fixture
def temp_db_path(tmp_path):
    return tmp_path / "test.db"

@pytest.fixture
def registry_db(temp_db_path):
    # Initialize registry schema
    yield RegistryDatabase(temp_db_path)

@pytest.fixture
def project_db(temp_db_path):
    # Initialize project schema with migrations
    yield ProjectDatabase(temp_db_path)

@pytest.fixture
def api_client(project_db):
    # FastAPI TestClient with dependency overrides
    yield TestClient(app)

@pytest.fixture
def authenticated_agent(api_client, project_db):
    # Register agent, return (client, agent_id, api_key)
    yield client, agent_id, api_key
```

### Test Data Builders
```python
# tests/builders.py
class ProjectBuilder:
    def with_name(self, name): ...
    def with_status(self, status): ...
    def build(self): ...

class MemoryBuilder:
    def of_type(self, memory_type): ...
    def in_partition(self, partition_id): ...
    def with_content(self, content): ...
    def with_version(self, version): ...
    def build(self): ...
```

### Assertion Helpers
```python
# tests/assertions.py
def assert_memory_equal(expected, actual): ...
def assert_version_chain_valid(versions): ...
def assert_audit_event_recorded(db, operation, target_id, result): ...
def assert_permission_denied(response): ...
```

## CI/CD Pipeline

### GitHub Actions Workflow
```yaml
# .github/workflows/ci.yml
on: [push, pull_request]

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install -e .[dev]
      - run: ruff check .
      - run: mypy core apps

  unit-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install -e .[dev]
      - run: pytest tests/unit -v --tb=short

  integration-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install -e .[dev]
      - run: pytest tests/integration -v --tb=short

  security-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install -e .[dev]
      - run: pytest tests/security -v --tb=short

  e2e-tests:
    runs-on: ubuntu-latest
    if: github.event_name == 'pull_request'
    steps:
      - uses: actions/checkout@v4
      - run: pip install -e .[dev]
      - run: pytest tests/end_to_end -v --tb=short

  coverage:
    needs: [unit-tests, integration-tests, security-tests]
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install -e .[dev]
      - run: pytest --cov=core --cov=apps --cov-fail-under=80
```

## Coverage Targets

| Layer | Target | Rationale |
|-------|--------|-----------|
| Domain logic (core/aim/*) | 90% | Business correctness critical |
| API endpoints | 85% | Contract compliance |
| Security tests | 100% (scenarios) | All threat model scenarios covered |
| Storage layer | 85% | Data integrity |
| CLI commands | 80% | User-facing functionality |

## Running Tests Locally

```bash
# All tests
pytest

# Specific layers
pytest tests/unit
pytest tests/integration
pytest tests/security
pytest tests/end_to_end

# With coverage
pytest --cov=core --cov=apps --cov-report=html

# Security only (CI gate)
pytest tests/security -v

# Watch mode (development)
ptw tests/unit --runner "pytest -x"
```

## Test Data Management

### Principles
- No shared mutable state between tests
- Each test creates its own data
- Builders for complex object graphs
- Cleanup via fixture finalizers or temp directories

### Sensitive Data
- Never use real credentials in tests
- Generate throwaway API keys per test
- Mock external services (LLM APIs, etc.)

## Performance Testing (Future)

### Benchmarks
- Memory CRUD latency (p50, p95, p99)
- Search query latency
- Context construction time
- Concurrent agent simulation
- Database size vs query time

### Tools
- `pytest-benchmark` for microbenchmarks
- Custom load test script for macrobenchmarks
- Run on dedicated hardware for consistency

## Mutation Testing (Future)
- Use `mutmut` to verify test quality
- Target: 80%+ mutation score for security-critical code

## Test Documentation
- Each test file has module-level docstring explaining scope
- Security tests reference threat model IDs
- Integration tests describe scenario in class docstring
- E2E tests map to user stories