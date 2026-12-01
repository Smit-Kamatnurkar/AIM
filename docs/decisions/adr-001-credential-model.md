# ADR-001: Credential Model and Authentication

## Status
Accepted

## Context
AIM needs a secure, flexible authentication mechanism for agents. Requirements:
- Multiple agent types (local, remote, framework-integrated)
- Credential rotation without downtime
- No plaintext secret storage
- Support for different deployment security levels
- Stateless validation for horizontal scaling (future)

## Decision
Use **API Keys with Argon2id hashing** as the default credential type, with pluggable support for JWT and mTLS.

### Credential Format
```
aim_<project_prefix>_<agent_prefix>_<random_entropy>
```
Example: `aim_demo_coder_a1b2c3d4e5f6`

### Storage
- Only Argon2id hash stored: `argon2id$v=19$m=65536,t=3,p=4$salt$hash`
- Parameters: memory=64MB, time=3, parallelism=4
- Unique salt per credential

### Validation Flow
1. Extract credential from `Authorization: Bearer <cred>` header
2. Look up agent by credential prefix (project + agent identifiers)
3. Verify Argon2id hash matches
4. Check expiration and agent status
5. Return agent identity for authorization

### Rotation
- New credential generated with new hash
- Overlap period: both old and new valid for 24 hours
- Atomic swap in database transaction
- Audit events for both rotation and revocation

### Future Extensions
- **JWT**: For integration with external IdPs (Okta, Auth0, Keycloak)
- **mTLS**: For high-security deployments requiring mutual TLS

## Consequences

### Positive
- Simple, stateless, no session store needed
- Argon2id resistant to GPU/ASIC cracking
- Prefix allows efficient lookup without scanning all hashes
- Rotation without downtime
- Extensible to other credential types

### Negative
- API key in plaintext during transit (mitigated by mandatory TLS)
- Prefix exposes project/agent structure (acceptable for internal use)
- No built-in replay protection (relies on TLS)

### Risks
- Credential leakage = full agent compromise (mitigate: short TTL, rotation)
- Argon2id parameters may need tuning for hardware

## Alternatives Considered
1. **JWT only**: More complex, requires JWKS or shared secret management
2. **Opaque tokens with DB lookup**: Requires token store, more complex
3. **mTLS only**: High operational overhead for development

## Implementation Notes
- Credential generation in `core/aim/identity/credentials.py`
- Validation middleware in `apps/api/middleware/auth.py`
- Rotation endpoint: `POST /agents/{id}/rotate-credential`
- Configuration in `settings.toml` under `[security]`