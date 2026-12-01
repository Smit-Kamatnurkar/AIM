# AIM Security Model

## Threat Model

### Assets to Protect
1. **Agent Memory**: Private memories, proprietary code, sensitive data
2. **Agent Identity**: Credentials, authentication state
3. **Access Policies**: Authorization rules, privilege assignments
4. **Audit History**: Tamper-evident operation logs
5. **Project Isolation**: Cross-project data leakage prevention

### Threat Actors
1. **Malicious External Agent**: Compromised or rogue AI agent
2. **Malicious Local Process**: Untrusted code running on same host
3. **Insider Threat**: Authorized agent exceeding permissions
4. **Network Attacker**: Intercepting API communications
5. **Supply Chain**: Compromised dependencies

### Trust Boundaries

```
┌─────────────────────────────────────────────────────────────────┐
│                      TRUSTED COMPUTING BASE                      │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                  AIMer Control Plane                      │   │
│  │  • Authentication & Identity Verification                 │   │
│  │  • Capability-Based Authorization                         │   │
│  │  • Transaction Management (ACID)                          │   │
│  │  • Audit Logging (append-only)                            │   │
│  │  • Partition Isolation Enforcement                        │   │
│  └─────────────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                  Storage Layer                            │   │
│  │  • SQLite WAL Mode (ACID)                                 │   │
│  │  • Foreign Key Enforcement                                │   │
│  │  • Row-Level Security (via application logic)             │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              ▲
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
    ┌───────────────┐ ┌───────────────┐ ┌───────────────┐
    │  REST API     │ │  MCP Server   │ │    CLI        │
    │  (TLS + Auth) │ │  (TLS + Auth) │ │  (Local Only) │
    └───────────────┘ └───────────────┘ └───────────────┘
              │               │               │
              └───────────────┼───────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    UNTRUSTED CONSUMERS                          │
│  AI Agents • Applications • Humans • Agent Frameworks           │
└─────────────────────────────────────────────────────────────────┘
```

## Authentication

### Credential Model

Each agent receives a **scoped credential** at registration:

```
Credential = {
    agent_id: UUID,
    project_id: UUID,
    credential_type: "api_key" | "jwt" | "mtls",
    secret_hash: SHA-256(secret),  -- Never stored in plaintext
    capabilities: CapabilitySet,    -- Baseline capabilities
    issued_at: Timestamp,
    expires_at: Timestamp | null,
    rotation_policy: RotationPolicy
}
```

### Supported Credential Types

1. **API Key** (Default): Opaque token, validated via hash comparison
   - Format: `aim_<project>_<agent>_<random>`
   - Stored as Argon2id hash

2. **JWT**: Short-lived tokens with claims
   - Issued by external IdP or AIM itself
   - Validated via JWKS or shared secret

3. **mTLS**: Certificate-based mutual authentication
   - For high-security deployments
   - Certificate rotation via ACME or internal CA

### Authentication Flow

```
Agent Request
     │
     ▼
┌─────────────────┐
│  Extract Cred   │◄── Authorization header / mTLS cert
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Validate Cred  │
│  • Exists?      │
│  • Not expired? │
│  • Hash match?  │
│  • Project OK?  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Resolve Agent  │◄── Agent identity + Project context
└─────────────────┘
```

### Session Management

- **Stateless**: No server-side sessions; each request authenticated independently
- **Short-lived tokens**: JWT TTL ≤ 15 minutes; API keys rotated per policy
- **Credential rotation**: Automated rotation with overlap period
- **Revocation**: Immediate via status update in agent registry

## Authorization

### Capability-Based Access Control

Operations are authorized against **capabilities**, not roles.

| Capability | Description | Default Holder |
|------------|-------------|----------------|
| `READ` | Read memory/partition metadata | Owner agent |
| `WRITE` | Create/update memories in partition | Owner agent |
| `PUBLISH` | Move memory to shared partition | Owner agent + project admin |
| `ARCHIVE` | Mark memory inactive | Owner agent + project admin |
| `DELETE` | Permanently erase memory | Project admin only |
| `ADMINISTER` | Manage project settings | Project admin |
| `MANAGE_POLICIES` | Grant/revoke capabilities | Project admin |
| `READ_AUDIT` | Query audit log | Project admin |
| `MANAGE_AGENTS` | Register/suspend agents | Project admin |

### Policy Evaluation Algorithm

```
function authorize(agent, project, partition, operation, target):
    # 1. Verify project membership
    if not agent.project_id == project:
        return DENY
    
    # 2. Check agent status
    if agent.status != 'active':
        return DENY
    
    # 3. Get applicable policies
    policies = get_policies(project, agent, partition)
    
    # 4. Check explicit capabilities
    for policy in policies:
        if operation in policy.capabilities:
            if not policy.expired:
                return ALLOW
    
    # 5. Check ownership defaults
    if partition.owner_agent_id == agent.agent_id:
        if operation in {READ, WRITE, ARCHIVE}:
            return ALLOW
    
    # 6. Shared partition defaults
    if partition.partition_type == 'project_shared':
        if operation == READ and agent.has_capability(project, READ):
            return ALLOW
    
    # 7. Default deny
    return DENY
```

### Default Policies (Created at Project Initialization)

```json
{
  "project_admin": {
    "capabilities": ["READ", "WRITE", "PUBLISH", "ARCHIVE", "DELETE", "ADMINISTER", "MANAGE_POLICIES", "READ_AUDIT", "MANAGE_AGENTS"],
    "scope": "project"
  },
  "agent_private": {
    "capabilities": ["READ", "WRITE", "ARCHIVE", "PUBLISH"],
    "scope": "own_partition_only"
  },
  "agent_shared_read": {
    "capabilities": ["READ"],
    "scope": "project_shared_partition"
  }
}
```

### Partition Isolation Enforcement

| Partition Type | Access Rules |
|----------------|--------------|
| `agent_private` | Only owner agent + project admin can access. Other agents denied by default. |
| `project_shared` | Agents with `READ` on shared partition can read. `WRITE` requires explicit grant. |
| `user_global` | Future: cross-project with explicit user consent |

**Critical**: Logical partitioning alone is NOT a security boundary for untrusted local processes. For genuinely untrusted agents, deploy AIMer in separate process/container with OS-level isolation (seccomp, namespaces, capability dropping).

## Audit and Accountability

### Audit Event Structure

```json
{
  "event_id": "uuid",
  "project_id": "uuid",
  "actor_id": "uuid",
  "operation": "MEMORY_CREATE | MEMORY_READ | MEMORY_UPDATE | MEMORY_DELETE | MEMORY_PUBLISH | MEMORY_RESTORE | POLICY_GRANT | POLICY_REVOKE | AGENT_REGISTER | AGENT_SUSPEND | PROJECT_CREATE | CONTEXT_CONSTRUCT",
  "target_type": "memory | partition | agent | policy | project | context",
  "target_id": "uuid",
  "result": "success | failure | denied",
  "expected_version": 5,
  "actual_version": 5,
  "error_message": null,
  "request_metadata": {"ip": "127.0.0.1", "user_agent": "aim-sdk/0.1"},
  "response_metadata": {"memory_id": "uuid", "version": 6},
  "timestamp": "2026-11-30T10:00:00Z",
  "correlation_id": "uuid"
}
```

### Audit Guarantees

1. **Append-Only**: Audit events never modified or deleted via API
2. **Before Commit**: Audit event written within same transaction as operation
3. **Immutable Storage**: Stored in dedicated table with no UPDATE/DELETE permissions
4. **Integrity**: Future: hash-chained log (each event includes hash of previous)
5. **Retention**: Configurable retention policy (default: 7 years)

### Operations That Generate Audit Events

- All memory CRUD operations
- Memory publication and restoration
- Partition creation/modification
- Agent registration/status changes
- Access policy grants/revokes
- Project creation/archival
- Context construction requests
- Authentication successes/failures
- Administrative operations

## Data Protection

### At Rest
- SQLite database files: OS filesystem permissions (600 for AIM process user)
- Credential hashes: Argon2id with per-credential salt
- Optional: Full-disk encryption (LUKS, FileVault, BitLocker)
- Optional: Application-level encryption for sensitive memory content (future)

### In Transit
- **Mandatory TLS 1.3** for all network interfaces
- Certificate pinning for MCP/REST clients (optional)
- mTLS for high-security deployments

### In Memory
- Secrets zeroed after use (where Python allows)
- No logging of credentials, memory content, or audit details at INFO level
- Structured logging with automatic redaction of sensitive fields

## Security Testing Requirements

### Negative Test Cases (Must Pass)

| Test ID | Description | Expected Result |
|---------|-------------|-----------------|
| SEC-001 | Agent A reads Agent B private memory | DENIED (403) |
| SEC-002 | Agent A writes to Agent B private partition | DENIED (403) |
| SEC-003 | Agent modifies another agent's memory | DENIED (403) |
| SEC-004 | Agent modifies access policies without MANAGE_POLICIES | DENIED (403) |
| SEC-005 | Cross-project memory access | DENIED (403) |
| SEC-006 | Forged agent identity (replay attack) | DENIED (401) |
| SEC-007 | Expired credential used | DENIED (401) |
| SEC-008 | Revoked agent attempts operation | DENIED (403) |
| SEC-009 | Stale version update (optimistic concurrency) | CONFLICT (409) |
| SEC-010 | SQL injection in search query | SANITIZED / ERROR |
| SEC-011 | Path traversal in export | BLOCKED |
| SEC-012 | Oversized request (DoS) | REJECTED (413) |
| SEC-013 | Unauthorized audit log access | DENIED (403) |
| SEC-014 | Direct database file access (local process) | DOCUMENTED LIMITATION |

### Positive Test Cases

| Test ID | Description | Expected Result |
|---------|-------------|-----------------|
| SEC-100 | Owner reads own private memory | ALLOWED (200) |
| SEC-101 | Owner writes own private memory | ALLOWED (200) |
| SEC-102 | Owner publishes to shared | ALLOWED (200) |
| SEC-103 | Authorized agent reads shared | ALLOWED (200) |
| SEC-104 | Admin manages policies | ALLOWED (200) |
| SEC-105 | Audit log query by admin | ALLOWED (200) |

## Compliance Considerations

### GDPR / Privacy
- Right to erasure: `DELETE` capability (admin only, cascades to versions)
- Data portability: Export API (project-scoped)
- Data minimization: Only required fields stored
- Audit log retention: Configurable, documented

### SOC 2 / ISO 27001
- Access control: Capability-based, least privilege
- Audit logging: Comprehensive, tamper-evident
- Encryption: TLS 1.3, at-rest optional
- Incident response: Audit correlation IDs

## Security Configuration (settings.toml)

```toml
[security]
# Authentication
credential_type = "api_key"  # api_key, jwt, mtls
api_key_prefix = "aim_"
api_key_entropy_bits = 256
jwt_algorithm = "RS256"
jwt_issuer = "aim"
jwt_audience = "aim-api"

# Token lifetimes
api_key_rotation_days = 90
jwt_access_token_ttl_minutes = 15
jwt_refresh_token_ttl_days = 30

# Password hashing (for any user passwords)
argon2_memory_cost_kib = 65536
argon2_time_cost = 3
argon2_parallelism = 4

# Authorization
default_agent_capabilities = ["READ", "WRITE", "ARCHIVE", "PUBLISH"]
require_explicit_shared_write = true

# Audit
audit_retention_days = 2555  # 7 years
hash_chain_audit_log = false  # Future: true

# Network
require_tls = true
tls_min_version = "1.3"
cors_allowed_origins = []

# Rate limiting
max_requests_per_minute = 1000
max_request_size_mb = 10

# Session
max_concurrent_sessions_per_agent = 10
```

## Security Operations

### Incident Response
1. **Detection**: Audit log anomalies, failed auth spikes
2. **Containment**: Revoke agent credentials, suspend agent
3. **Investigation**: Query audit log by correlation_id, actor_id
4. **Recovery**: Restore from backup, rotate all credentials
5. **Postmortem**: Document, update threat model

### Key Rotation Procedure
1. Generate new credential
2. Update agent record with new hash (overlap period)
3. Distribute new credential to agent
4. Verify agent authentication with new credential
5. Revoke old credential
6. Audit log captures all steps

### Backup Security
- Backups encrypted at rest (age/GPG)
- Backup access logged
- Backup retention separate from primary
- Recovery tested quarterly