# ADR-006: SQLite Concurrency and Write Serialization

## Status
Accepted

## Context
SQLite is the chosen database for AIM's initial implementation. Need to define concurrency model and write handling strategy.

Requirements:
- ACID transactions for memory operations
- Multiple concurrent readers
- Writers serialized (SQLite limitation)
- Optimistic concurrency control for memory updates
- No external locking service

## Decision
Use **SQLite WAL mode with application-level optimistic concurrency control**.

### Configuration
```sql
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;      -- Balanced durability/performance
PRAGMA foreign_keys = ON;
PRAGMA busy_timeout = 5000;       -- 5 second lock timeout
PRAGMA wal_autocheckpoint = 1000; -- Checkpoint every 1000 pages
```

### Concurrency Characteristics
| Operation | Concurrency |
|-----------|-------------|
| Read (SELECT) | Unlimited concurrent |
| Write (INSERT/UPDATE/DELETE) | Serialized (one at a time) |
| Read during write | Allowed (WAL) |
| Write during read | Allowed (WAL) |

### Optimistic Concurrency Control
Every memory update requires `expected_version`:
```sql
-- Application logic:
BEGIN IMMEDIATE TRANSACTION;
SELECT current_version FROM memories WHERE memory_id = ?;
-- If current_version != expected_version: ROLLBACK, return 409
UPDATE memories SET current_version = current_version + 1, updated_at = now() WHERE memory_id = ?;
INSERT INTO memory_versions (...) VALUES (...);
INSERT INTO audit_events (...) VALUES (...);
COMMIT;
```

### Write Serialization Strategy
1. **Short transactions**: Minimize time in `BEGIN IMMEDIATE`
2. **Batch operations**: Combine multiple writes where possible
3. **Connection pooling**: Per-project pool (default 5 connections)
4. **Retry with backoff**: On `SQLITE_BUSY`, retry up to 3 times

### Limitations Acknowledged
- **Not suitable for**: High-write-throughput scenarios (>50 writes/sec sustained)
- **Not suitable for**: Distributed deployments (single writer)
- **Mitigation**: Document clearly; future sharding or PostgreSQL migration path

## Consequences

### Positive
- Zero-configuration, no external dependencies
- Excellent read scalability
- ACID guarantees within single writer
- WAL provides crash recovery
- Simple operational model

### Negative
- Write throughput limited to single thread
- Long-running transactions block other writers
- No horizontal write scaling
- `SQLITE_BUSY` errors under contention

### Risks
- Unrealistic performance expectations
- Connection pool exhaustion under load
- WAL file growth under heavy write load

## Alternatives Considered
1. **PostgreSQL from start**: Adds dependency, operational complexity
2. **Redis + SQLite**: Cache layer adds complexity, not needed initially
3. **Custom write queue**: Reinvents what WAL already does

## Implementation Notes
- Connection pool in `core/aim/storage/pool.py`
- Transaction context manager with retry logic
- `expected_version` parameter on all mutating endpoints
- Metrics: `db_write_queue_depth`, `db_busy_retries`, `db_txn_duration`
- Configuration: `max_write_retries`, `write_retry_base_delay_ms`