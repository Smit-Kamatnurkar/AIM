# ADR-005: Backup and Recovery Strategy

## Status
Proposed

## Context
AIM must provide reliable backup and recovery for project data. Requirements:
- Point-in-time recovery (PITR)
- Minimal downtime for backups
- Encrypted backups at rest
- Automated scheduling
- Verifiable restore
- Cross-platform (Linux, macOS, Windows)

## Decision
Implement **dual-strategy backup**: continuous WAL archiving + periodic full snapshots.

### Strategy 1: WAL Archiving (Continuous)
- SQLite WAL mode enables incremental backup
- Archive WAL files to backup directory on checkpoint
- Allows PITR to any transaction
- Low overhead, near-zero RPO

### Strategy 2: Full Snapshots (Periodic)
- `VACUUM INTO` to create consistent snapshot
- Scheduled (daily by default)
- Compressed and encrypted
- Faster full restore

### Backup Format
```
backups/
├── wal_archive/
│   ├── 00000001.wal
│   ├── 00000002.wal
│   └── ...
├── snapshots/
│   ├── 2026-11-30_00-00-00.db.gz.age
│   └── ...
└── manifest.json
```

### Encryption
- **age** (modern, simple, CLI-friendly) for snapshot encryption
- Public key in `~/.aim/keys/backup.pub`
- Private key in `~/.aim/keys/backup.key` (protected, offline)
- WAL files encrypted individually or via age streaming

### Recovery Procedures
1. **PITR**: Restore latest snapshot + replay WAL to target timestamp
2. **Full Restore**: Decrypt and decompress latest snapshot
3. **Partial Restore**: Extract specific project from multi-project backup

### Scheduling
```toml
[backup]
enabled = true
snapshot_interval_hours = 24
wal_archive_interval_minutes = 5
retention_days = 30
compression = "gzip"
encryption = "age"
max_parallel_backups = 2
```

### Verification
- Automated restore test (weekly) to temporary location
- Checksum verification on creation
- Manifest includes: project list, timestamps, checksums, encryption info

## Consequences

### Positive
- Near-zero RPO with WAL archiving
- Encrypted at rest by default
- Standard tools (age, gzip) for recovery
- Automated verification catches corruption early
- Works with SQLite's native backup API

### Negative
- WAL archive grows continuously (retention policy critical)
- age encryption adds dependency
- PITR restore more complex than full restore
- Windows support for age CLI needs verification

### Risks
- Backup encryption key loss = unrecoverable data
- WAL archive corruption affects PITR
- Disk space for backups (monitor and alert)

## Alternatives Considered
1. **pg_dump style SQL dump**: Portable but slower, no PITR
2. **Filesystem snapshots (ZFS, LVM, APFS)**: Platform-dependent, not portable
3. **Replication to secondary**: Overkill for local-first, adds complexity
4. **Cloud backup (S3, etc.)**: Optional add-on, not core

## Implementation Notes
- Backup service in `core/aim/storage/backup.py`
- Uses SQLite backup API (`sqlite3_backup_*`)
- CLI: `aim backup create`, `aim backup restore`, `aim backup verify`
- Manifest schema in `docs/architecture/backup-manifest.json`
- Recovery tested in CI/CD pipeline