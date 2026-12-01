# AIM API Design

## REST API Specification

### Base Configuration
- **Base URL**: `http://localhost:8000/api/v1`
- **Authentication**: Bearer token (API Key) or mTLS
- **Content-Type**: `application/json`
- **Versioning**: URL path (`/api/v1/`)

### Common Headers

| Header | Required | Description |
|--------|----------|-------------|
| `Authorization` | Yes | `Bearer <api_key>` |
| `X-AIM-Project` | Yes | Project ID for multi-project deployments |
| `X-AIM-Agent` | Auto | Agent ID (resolved from credential) |
| `X-Request-ID` | No | Client-generated correlation ID |
| `If-Match` | Conditional | Expected version for optimistic locking |

### Standard Response Format

```json
{
  "data": {},
  "meta": {
    "request_id": "uuid",
    "timestamp": "ISO8601"
  }
}
```

### Error Response Format

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable description",
    "details": {}
  },
  "meta": {
    "request_id": "uuid",
    "timestamp": "ISO8601"
  }
}
```

### HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created |
| 204 | No Content |
| 400 | Bad Request (validation) |
| 401 | Unauthorized (invalid/missing credential) |
| 403 | Forbidden (insufficient capabilities) |
| 404 | Not Found |
| 409 | Conflict (version mismatch) |
| 413 | Payload Too Large |
| 422 | Unprocessable Entity (semantic validation) |
| 429 | Too Many Requests |
| 500 | Internal Server Error |
| 503 | Service Unavailable |

---

## Projects

### Create Project
```
POST /projects
```

**Request**:
```json
{
  "name": "my-project",
  "description": "Project description",
  "config": {}
}
```

**Response** (201):
```json
{
  "data": {
    "project_id": "uuid",
    "name": "my-project",
    "description": "Project description",
    "status": "active",
    "created_at": "ISO8601",
    "updated_at": "ISO8601",
    "config": {}
  }
}
```

### List Projects
```
GET /projects?status=active&limit=50&offset=0
```

**Response** (200):
```json
{
  "data": [
    {"project_id": "uuid", "name": "...", "status": "active", "created_at": "..."}
  ],
  "meta": {"total": 1, "limit": 50, "offset": 0}
}
```

### Get Project
```
GET /projects/{project_id}
```

### Update Project
```
PATCH /projects/{project_id}
```

### Archive Project
```
POST /projects/{project_id}/archive
```

---

## Agents

### Register Agent
```
POST /agents
```

**Request**:
```json
{
  "name": "coder",
  "description": "Code generation agent",
  "role": "coder",
  "credential_type": "api_key"
}
```

**Response** (201):
```json
{
  "data": {
    "agent_id": "uuid",
    "project_id": "uuid",
    "name": "coder",
    "description": "Code generation agent",
    "role": "coder",
    "credential": "aim_proj_agent_xxxxxxxxxxxx",  // Only returned once!
    "credential_type": "api_key",
    "status": "active",
    "created_at": "ISO8601"
  }
}
```

### List Agents
```
GET /agents?project_id={project_id}&status=active&limit=50&offset=0
```

### Get Agent
```
GET /agents/{agent_id}
```

### Update Agent
```
PATCH /agents/{agent_id}
```

### Suspend/Activate Agent
```
POST /agents/{agent_id}/suspend
POST /agents/{agent_id}/activate
```

### Rotate Credential
```
POST /agents/{agent_id}/rotate-credential
```

---

## Partitions

### List Partitions
```
GET /partitions?project_id={project_id}&type=agent_private
```

### Get Partition
```
GET /partitions/{partition_id}
```

---

## Memories

### Create Memory
```
POST /memories
```

**Request**:
```json
{
  "project_id": "uuid",
  "partition_id": "uuid",
  "memory_type": "semantic",
  "visibility": "agent_private",
  "title": "API Design Decision",
  "content": "We decided to use REST over GraphQL because...",
  "tags": ["architecture", "api", "decision"],
  "metadata": {"source": "team_meeting", "date": "2026-11-30"}
}
```

**Response** (201):
```json
{
  "data": {
    "memory_id": "uuid",
    "project_id": "uuid",
    "partition_id": "uuid",
    "owner_agent_id": "uuid",
    "memory_type": "semantic",
    "visibility": "agent_private",
    "status": "active",
    "current_version": 1,
    "title": "API Design Decision",
    "tags": ["architecture", "api", "decision"],
    "metadata": {"source": "team_meeting", "date": "2026-11-30"},
    "created_at": "ISO8601",
    "updated_at": "ISO8601"
  }
}
```

### Get Memory
```
GET /memories/{memory_id}?version=latest
```

**Response** (200):
```json
{
  "data": {
    "memory_id": "uuid",
    "project_id": "uuid",
    "partition_id": "uuid",
    "owner_agent_id": "uuid",
    "memory_type": "semantic",
    "visibility": "agent_private",
    "status": "active",
    "current_version": 3,
    "title": "API Design Decision",
    "content": "Updated content...",
    "tags": ["architecture", "api", "decision"],
    "metadata": {},
    "version": {
      "version_id": "uuid",
      "version_number": 3,
      "content": "Updated content...",
      "change_reason": "Added GraphQL consideration",
      "created_by": "uuid",
      "created_at": "ISO8601"
    },
    "created_at": "ISO8601",
    "updated_at": "ISO8601"
  }
}
```

### Update Memory
```
PATCH /memories/{memory_id}
```

**Request**:
```json
{
  "content": "Updated content...",
  "change_reason": "Added GraphQL consideration",
  "expected_version": 2
}
```

**Headers**: `If-Match: 2` (alternative to expected_version)

**Response** (200): Updated memory with new version

**Error** (409): Version mismatch
```json
{
  "error": {
    "code": "VERSION_CONFLICT",
    "message": "Memory has been modified by another agent",
    "details": {"expected": 2, "actual": 3}
  }
}
```

### Delete Memory (Archive)
```
DELETE /memories/{memory_id}
```
Actually archives (status → archived). Use `?permanent=true` for hard delete (admin only).

### List Memories
```
GET /memories?project_id={project_id}&partition_id={partition_id}&type=semantic&visibility=agent_private&status=active&limit=50&offset=0
```

### Publish Memory
```
POST /memories/{memory_id}/publish
```

**Request**:
```json
{
  "target_partition_id": "uuid",  // project_shared partition
  "change_reason": "Sharing architecture decision with team"
}
```

**Response** (200): Published memory in shared partition (new memory_id, same content, provenance preserved)

### Restore Memory Version
```
POST /memories/{memory_id}/restore
```

**Request**:
```json
{
  "version_number": 1,
  "change_reason": "Reverting to original decision"
}
```

Creates new version based on historical version.

### Get Memory History
```
GET /memories/{memory_id}/history?limit=20&offset=0
```

**Response** (200):
```json
{
  "data": [
    {"version_id": "uuid", "version_number": 3, "change_reason": "...", "created_by": "uuid", "created_at": "..."},
    {"version_id": "uuid", "version_number": 2, "change_reason": "...", "created_by": "uuid", "created_at": "..."},
    {"version_id": "uuid", "version_number": 1, "change_reason": "Initial creation", "created_by": "uuid", "created_at": "..."}
  ]
}
```

---

## Search

### Search Memories
```
POST /search
```

**Request**:
```json
{
  "project_id": "uuid",
  "query": "API design decision",
  "partitions": ["uuid1", "uuid2"],  // Optional: specific partitions
  "memory_types": ["semantic", "episodic"],
  "visibility": ["agent_private", "project_shared"],
  "tags": ["architecture"],
  "date_from": "2026-01-01",
  "date_to": "2026-12-31",
  "limit": 20,
  "offset": 0,
  "rank_by": "relevance"  // relevance, recency, hybrid
}
```

**Response** (200):
```json
{
  "data": [
    {
      "memory_id": "uuid",
      "title": "API Design Decision",
      "snippet": "We decided to use REST over GraphQL because...",
      "memory_type": "semantic",
      "partition_id": "uuid",
      "owner_agent_id": "uuid",
      "version": 3,
      "score": 0.95,
      "created_at": "ISO8601",
      "updated_at": "ISO8601"
    }
  ],
  "meta": {"total": 1, "limit": 20, "offset": 0, "query_time_ms": 12}
}
```

---

## Context

### Construct Context
```
POST /context
```

**Request**:
```json
{
  "project_id": "uuid",
  "requesting_agent_id": "uuid",
  "request_description": "Implement user authentication module",
  "partitions": ["uuid1", "uuid2"],  // Optional: specific partitions
  "memory_types": ["semantic", "procedural"],
  "max_tokens": 4000,
  "max_memories": 20,
  "include_private": true,
  "include_shared": true,
  "rank_by": "relevance",
  "filters": {"tags": ["auth", "security"]}
}
```

**Response** (200):
```json
{
  "data": {
    "context_id": "uuid",
    "project_id": "uuid",
    "requesting_agent_id": "uuid",
    "request_description": "Implement user authentication module",
    "memories": [
      {
        "memory_id": "uuid",
        "version_id": "uuid",
        "version_number": 3,
        "title": "Auth Architecture",
        "content": "Use JWT with short expiry...",
        "memory_type": "semantic",
        "partition_id": "uuid",
        "owner_agent_id": "uuid",
        "rank": 1,
        "relevance_score": 0.98
      }
    ],
    "warnings": [
      {"type": "stale", "memory_id": "uuid", "message": "Memory not updated in 90 days"},
      {"type": "conflict", "memory_id": "uuid", "message": "Contradicts memory xyz"}
    ],
    "token_estimate": 2340,
    "retrieval_params": {...},
    "created_at": "ISO8601"
  }
}
```

### Get Context Snapshot
```
GET /context/{context_id}
```

---

## Audit

### Query Audit Log
```
GET /audit?project_id={project_id}&actor_id={agent_id}&operation=MEMORY_UPDATE&target_type=memory&target_id={memory_id}&result=denied&from=2026-01-01&to=2026-12-31&limit=100&offset=0
```

**Response** (200):
```json
{
  "data": [
    {
      "event_id": "uuid",
      "project_id": "uuid",
      "actor_id": "uuid",
      "operation": "MEMORY_UPDATE",
      "target_type": "memory",
      "target_id": "uuid",
      "result": "denied",
      "expected_version": 2,
      "actual_version": 3,
      "error_message": "Version conflict",
      "request_metadata": {},
      "response_metadata": {},
      "timestamp": "ISO8601",
      "correlation_id": "uuid"
    }
  ],
  "meta": {"total": 1, "limit": 100, "offset": 0}
}
```

---

## Access Policies

### Grant Capability
```
POST /policies
```

**Request**:
```json
{
  "project_id": "uuid",
  "agent_id": "uuid",
  "partition_id": "uuid",  // Optional: null for project-wide
  "capabilities": ["READ", "WRITE"],
  "expires_at": "2026-12-31T23:59:59Z"
}
```

### List Policies
```
GET /policies?project_id={project_id}&agent_id={agent_id}&partition_id={partition_id}
```

### Revoke Policy
```
DELETE /policies/{policy_id}
```

---

## Health & Metrics

### Health Check
```
GET /health
```

**Response** (200):
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "database": "connected",
  "uptime_seconds": 3600
}
```

### Metrics (Prometheus format)
```
GET /metrics
```

---

## OpenAPI Documentation

Available at:
- `/docs` - Swagger UI
- `/redoc` - ReDoc
- `/openapi.json` - OpenAPI 3.1 spec

---

## MCP Server Tools

The MCP server exposes these tools (using official MCP SDK):

### `aim_list_projects`
List all projects the authenticated agent can access.

### `aim_get_project_context`
Get project overview including agents, partitions, memory counts.

### `aim_search_memory`
Search memories with full query parameters.

### `aim_store_memory`
Create a new memory in the agent's private partition.

### `aim_update_memory`
Update an existing memory with optimistic concurrency.

### `aim_publish_memory`
Publish a private memory to the shared partition.

### `aim_get_memory_history`
Retrieve version history for a memory.

---

## Python SDK Usage

```python
from aim import AIMClient

client = AIMClient(
    base_url="http://localhost:8000/api/v1",
    api_key="aim_proj_agent_xxxxxxxxxxxx"
)

# Create memory
memory = client.memories.create(
    project_id="uuid",
    partition_id="uuid",
    memory_type="semantic",
    title="Decision",
    content="We chose X..."
)

# Search
results = client.search.query(
    project_id="uuid",
    query="authentication",
    limit=10
)

# Context
context = client.context.construct(
    project_id="uuid",
    request="Implement OAuth2",
    max_tokens=4000
)

# Update with version check
updated = client.memories.update(
    memory_id="uuid",
    content="New content",
    expected_version=3
)
```

---

## CLI Commands

```bash
# Project management
aim project create --name "My Project" --description "..."

# Agent management
aim agent register --project "My Project" --name "coder" --role "coder"

# Memory operations
aim memory add --project "My Project" --type semantic --title "Decision" --content "..."

# Search
aim memory search --project "My Project" --query "authentication"

# Context
aim context get --project "My Project" --request "Implement auth"

# Audit
aim audit list --project "My Project" --operation MEMORY_UPDATE
```

---

## Rate Limits

| Endpoint Category | Limit |
|-------------------|-------|
| Read operations (GET) | 1000/min |
| Write operations (POST/PATCH/DELETE) | 200/min |
| Search/Context | 100/min |
| Admin operations | 50/min |

Exceeding limits returns 429 with `Retry-After` header.

---

## Webhooks (Future)

For event-driven integrations:
- `memory.created`
- `memory.updated`
- `memory.published`
- `agent.registered`
- `policy.changed`

Configured per-project with HMAC-signed payloads.