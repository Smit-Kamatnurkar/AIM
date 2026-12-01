# ADR-009: MCP Server Integration Approach

## Status
Accepted

## Context
AIM must expose capabilities via Model Context Protocol (MCP) for integration with AI assistants (Claude, Cursor, etc.). Requirements:
- Use official Python MCP SDK
- Expose focused, safe tools (not raw database access)
- Reuse existing AIM application services
- Authentication via existing credential model
- Standard MCP transport (stdio, SSE)

## Decision
Implement **MCP server as thin adapter over AIM services** with scoped toolset.

### Architecture
```
MCP Client (Claude, etc.)
        │
        ▼
┌───────────────────┐
│  MCP Server       │  (apps/mcp/server.py)
│  • Transport      │
│  • Tool Registry  │
│  • Request Auth   │
└─────────┬─────────┘
          │
          ▼
┌───────────────────┐
│  AIM Services     │  (core/aim/* - same as REST API)
│  • MemoryService  │
│  • SearchService  │
│  • ContextService │
│  • AuthService    │
└───────────────────┘
```

### Exposed Tools

| Tool | Description | Parameters |
|------|-------------|------------|
| `aim_list_projects` | List accessible projects | — |
| `aim_get_project_context` | Project overview (agents, partitions, counts) | `project_id` |
| `aim_search_memory` | Search memories | `project_id`, `query`, `filters...` |
| `aim_store_memory` | Create memory in agent's private partition | `project_id`, `type`, `title`, `content`, `tags` |
| `aim_update_memory` | Update memory with version check | `memory_id`, `content`, `expected_version` |
| `aim_publish_memory` | Publish private memory to shared | `memory_id`, `target_partition_id` |
| `aim_get_memory_history` | Version history for a memory | `memory_id` |

### Authentication
- MCP server runs as **trusted local process** (same user as AIM API)
- Credential passed via MCP initialization or environment
- Tool calls include `agent_id` resolved from credential
- Same capability checks as REST API

### Transport
- **Primary**: stdio (for local IDE integration)
- **Secondary**: SSE (for remote access, behind reverse proxy)

### Tool Design Principles
1. **No raw SQL**: Tools call service methods, not database directly
2. **Agent-scoped**: Tools operate as the authenticated agent
3. **Safe defaults**: Private partition by default, explicit publish
4. **Structured output**: Typed responses matching REST API
5. **Error mapping**: MCP errors map to AIM error codes

### Example Tool Definition
```python
@mcp.tool()
async def aim_search_memory(
    project_id: str,
    query: str,
    memory_types: list[str] | None = None,
    limit: int = 20
) -> list[MemorySearchResult]:
    """Search memories in a project."""
    agent = await get_authenticated_agent()
    return await search_service.search(
        project_id=project_id,
        agent_id=agent.agent_id,
        query=query,
        memory_types=memory_types,
        limit=limit
    )
```

## Consequences

### Positive
- Reuses all business logic, authorization, audit
- Minimal code duplication
- Consistent behavior across interfaces
- Standard MCP integration for AI assistants

### Negative
- MCP server must run with AIM API access (same process or network)
- stdio transport limits to local machine
- Tool set must be curated (not all REST endpoints exposed)

### Risks
- MCP protocol changes (mitigation: pin SDK version)
- Tool proliferation (mitigation: strict review for new tools)
- Authentication confusion (mitigation: clear docs)

## Alternatives Considered
1. **Separate MCP implementation**: Duplicates logic, divergence risk
2. **Expose all REST endpoints as tools**: Too granular, unsafe
3. **No MCP**: Misses key integration point

## Implementation Notes
- Server in `apps/mcp/server.py`
- Uses `mcp` package (official SDK)
- Tool definitions in `apps/mcp/tools/`
- Shared service layer with REST API
- Configuration: `mcp_transport`, `mcp_port` (for SSE)
- Entry point: `aim-mcp` console script