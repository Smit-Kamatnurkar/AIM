# ADR-002: Audit Log Integrity Mechanism

## Status
Proposed

## Context
AIM's audit log must be tamper-evident to support compliance and forensic analysis. Requirements:
- Detect any modification to historical audit events
- Verify log completeness (no deleted events)
- Support efficient verification
- Work with SQLite storage
- Minimal performance overhead

## Decision
Implement **hash-chained audit log** with periodic anchoring.

### Structure
Each audit event includes:
```json
{
  "event_id": "uuid",
  "previous_hash": "sha256_hash_of_previous_event",
  "event_hash": "sha256_hash_of_this_event",
  "sequence_number": 12345,
  ... other fields ...
}
```

### Hash Computation
```
event_hash = SHA-256(
    event_id + "|" +
    previous_hash + "|" +
    sequence_number + "|" +
    project_id + "|" +
    actor_id + "|" +
    operation + "|" +
    target_type + "|" +
    target_id + "|" +
    result + "|" +
    timestamp + "|" +
    canonical_json(request_metadata) + "|" +
    canonical_json(response_metadata)
)
```

### Verification
- Forward verification: Recompute hashes from genesis, compare stored
- Backward verification: Verify each event's `previous_hash` matches prior event's `event_hash`
- Gap detection: Sequence numbers must be contiguous per project

### Anchoring (Future)
- Periodic Merkle root published to external log (transparency log, blockchain, HSM)
- Enables third-party verification without full log access

## Consequences

### Positive
- Tamper detection with single-event modification
- Deletion detection via sequence gaps
- No external dependencies for basic integrity
- Efficient verification (O(n) for full, O(1) for single event with context)

### Negative
- Write performance: hash computation per event
- Storage overhead: ~64 bytes per event for hashes
- Genesis event trust anchor required
- Anchoring adds operational complexity

### Risks
- If genesis compromised, entire chain suspect
- Hash chain doesn't prevent insertion at end (append-only assumption)
- Verification requires full log scan (mitigate: checkpoint hashes)

## Alternatives Considered
1. **Merkle Tree**: Better for sparse verification, more complex implementation
2. **External Append-Only Log** (CloudWatch, Kafka): Adds dependency, operational cost
3. **Digital Signatures**: Non-repudiation, but key management complexity
4. **WAL-only**: SQLite WAL provides some tamper evidence but not cryptographic

## Implementation Notes
- Hash computation in `core/aim/audit/integrity.py`
- Verification CLI command: `aim audit verify --project <id>`
- Genesis event created at project initialization
- Sequence numbers per-project (not global)
- Configuration: `hash_chain_audit_log = true` in settings.toml