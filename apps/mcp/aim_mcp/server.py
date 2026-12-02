"""AIM MCP Server - Model Context Protocol integration for AI assistants."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from typing import Any, Optional

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    CallToolRequest,
    CallToolResult,
    ListToolsRequest,
    ListToolsResult,
    TextContent,
    Tool,
    PaginatedRequestParams,
)
from mcp.server.lowlevel.server import ServerRequestContext

from aim_sdk import AIMClient, ProjectCreate, AgentCreate, MemoryCreate, SearchRequest
from aim_sdk.client import AIMError, NotFoundError, AuthorizationError


class AIMMCPServer:
    """MCP Server for AIM - exposes memory management tools to AI assistants."""

    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.client: Optional[AIMClient] = None
        self.project_id: Optional[str] = None
        self.credential: Optional[str] = None
        self.agent_id: Optional[str] = None

    async def initialize(self, project_name: str, agent_name: str) -> dict:
        """Initialize connection to AIM server and set up project/agent."""
        self.client = AIMClient(base_url=self.base_url)
        
        # Create or get project
        try:
            project = self.client.create_project(ProjectCreate(
                name=project_name,
                description=f"MCP project for {project_name}"
            ))
        except Exception as e:
            if "already exists" in str(e):
                # Try to find existing project
                projects = self.client.list_projects()
                project = next((p for p in projects if p.name == project_name), None)
                if not project:
                    raise
            else:
                raise
        
        self.project_id = str(project.project_id)
        
        # Register or get agent
        try:
            agent = self.client.register_agent(self.project_id, AgentCreate(
                name=agent_name,
                description=f"MCP agent for {agent_name}",
                role="assistant"
            ))
        except Exception as e:
            if "already exists" in str(e):
                agents = self.client.list_agents(self.project_id)
                agent = next((a for a in agents if a.name == agent_name), None)
                if not agent:
                    raise
            else:
                raise
        
        self.agent_id = str(agent.agent_id)
        self.credential = agent.credential
        
        return {
            "project_id": self.project_id,
            "agent_id": self.agent_id,
            "credential": self.credential
        }

    async def close(self):
        """Close the client connection."""
        if self.client:
            self.client.close()
            self.client = None

    # Tool implementations
    async def list_projects(self) -> list[dict]:
        """List all projects."""
        projects = self.client.list_projects()
        return [{"project_id": str(p.project_id), "name": p.name, "status": p.status} for p in projects]

    async def get_project_context(self, project_id: Optional[str] = None) -> dict:
        """Get project overview including agents, partitions, memory counts."""
        pid = project_id or self.project_id
        if not pid:
            raise ValueError("No project ID specified")
        
        project = self.client.get_project(pid)
        agents = self.client.list_agents(pid)
        partitions = self.client.list_partitions(pid)
        
        # Get memory counts per partition
        memory_counts = {}
        for partition in partitions:
            try:
                memories = self.client.list_memories(pid, partition_id=str(partition.partition_id), api_key=self.credential, agent_id=self.agent_id)
                memory_counts[str(partition.partition_id)] = len(memories)
            except Exception:
                memory_counts[str(partition.partition_id)] = 0
        
        return {
            "project": {
                "project_id": str(project.project_id),
                "name": project.name,
                "status": project.status,
                "description": project.description,
            },
            "agents": [
                {"agent_id": str(a.agent_id), "name": a.name, "role": a.role, "status": a.status}
                for a in agents
            ],
            "partitions": [
                {
                    "partition_id": str(p.partition_id),
                    "type": p.partition_type,
                    "visibility": p.visibility,
                    "owner_agent_id": str(p.owner_agent_id) if p.owner_agent_id else None,
                    "memory_count": memory_counts.get(str(p.partition_id), 0),
                }
                for p in partitions
            ],
        }

    async def search_memory(self, query: str, limit: int = 10, memory_types: Optional[list[str]] = None) -> list[dict]:
        """Search memories across accessible partitions."""
        if not self.project_id or not self.credential or not self.agent_id:
            raise ValueError("Not initialized. Call initialize() first.")
        
        results = self.client.search_memories(
            project_id=self.project_id,
            request=SearchRequest(
                project_id=self.project_id,
                query=query,
                limit=limit,
                memory_types=memory_types,
            ),
            api_key=self.credential,
            agent_id=self.agent_id
        )
        
        return [
            {
                "memory_id": str(r.memory_id),
                "title": r.title,
                "snippet": r.snippet,
                "memory_type": r.memory_type,
                "partition_id": str(r.partition_id),
                "score": r.score,
            }
            for r in results
        ]

    async def store_memory(self, title: str, content: str, memory_type: str = "semantic", tags: Optional[list[str]] = None) -> dict:
        """Store a new memory in the agent's private partition."""
        if not self.project_id or not self.credential or not self.agent_id:
            raise ValueError("Not initialized. Call initialize() first.")
        
        private_partition = self.client.get_private_partition(self.project_id, self.agent_id)
        
        memory = self.client.create_memory(
            project_id=self.project_id,
            memory=MemoryCreate(
                partition_id=str(private_partition.partition_id),
                memory_type=memory_type,
                visibility="agent_private",
                title=title,
                content=content,
                tags=tags or [],
            ),
            api_key=self.credential,
            agent_id=self.agent_id
        )
        
        return {
            "memory_id": str(memory.memory_id),
            "title": memory.title,
            "partition_id": str(memory.partition_id),
        }

    async def update_memory(self, memory_id: str, content: str, change_reason: str, expected_version: int) -> dict:
        """Update an existing memory with optimistic concurrency."""
        if not self.project_id or not self.credential or not self.agent_id:
            raise ValueError("Not initialized. Call initialize() first.")
        
        from aim_sdk import MemoryUpdate
        updated = self.client.update_memory(
            project_id=self.project_id,
            memory_id=memory_id,
            update=MemoryUpdate(
                content=content,
                change_reason=change_reason,
                expected_version=expected_version,
            ),
            api_key=self.credential,
            agent_id=self.agent_id
        )
        
        return {
            "memory_id": str(updated.memory_id),
            "version": updated.current_version,
        }

    async def publish_memory(self, memory_id: str, change_reason: Optional[str] = None) -> dict:
        """Publish a private memory to the shared partition."""
        if not self.project_id or not self.credential or not self.agent_id:
            raise ValueError("Not initialized. Call initialize() first.")
        
        shared_partition = self.client.get_shared_partition(self.project_id)
        
        published = self.client.publish_memory(
            project_id=self.project_id,
            memory_id=memory_id,
            target_partition_id=str(shared_partition.partition_id),
            api_key=self.credential,
            agent_id=self.agent_id
        )
        
        return {
            "memory_id": str(published.memory_id),
            "partition_id": str(published.partition_id),
        }

    async def get_memory_history(self, memory_id: str, limit: int = 20) -> list[dict]:
        """Get version history for a memory."""
        if not self.project_id or not self.credential or not self.agent_id:
            raise ValueError("Not initialized. Call initialize() first.")
        
        history = self.client.get_memory_history(
            project_id=self.project_id,
            memory_id=memory_id,
            limit=limit,
            api_key=self.credential,
            agent_id=self.agent_id
        )
        
        return [
            {
                "version_number": h["version_number"],
                "change_reason": h.get("change_reason"),
                "created_by": str(h["created_by"]),
                "created_at": h["created_at"],
            }
            for h in history
        ]


# Global server instance
_server: Optional[AIMMCPServer] = None


def create_server(base_url: str = "http://localhost:8000") -> AIMMCPServer:
    """Create or get the global server instance."""
    global _server
    if _server is None:
        _server = AIMMCPServer(base_url=base_url)
    return _server


# MCP Tool definitions
TOOLS = [
    Tool(
        name="aim_list_projects",
        description="List all AIM projects",
        inputSchema={
            "type": "object",
            "properties": {},
            "required": [],
        },
    ),
    Tool(
        name="aim_get_project_context",
        description="Get project overview including agents, partitions, and memory counts",
        inputSchema={
            "type": "object",
            "properties": {
                "project_id": {"type": "string", "description": "Project ID (optional, uses current project if not specified)"},
            },
            "required": [],
        },
    ),
    Tool(
        name="aim_search_memory",
        description="Search memories across accessible partitions",
        inputSchema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "limit": {"type": "integer", "description": "Maximum results", "default": 10},
                "memory_types": {"type": "array", "items": {"type": "string"}, "description": "Filter by memory types"},
            },
            "required": ["query"],
        },
    ),
    Tool(
        name="aim_store_memory",
        description="Store a new memory in the agent's private partition",
        inputSchema={
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Memory title"},
                "content": {"type": "string", "description": "Memory content"},
                "memory_type": {"type": "string", "description": "Memory type (working, episodic, semantic, procedural)", "default": "semantic"},
                "tags": {"type": "array", "items": {"type": "string"}, "description": "Optional tags"},
            },
            "required": ["title", "content"],
        },
    ),
    Tool(
        name="aim_update_memory",
        description="Update an existing memory with optimistic concurrency",
        inputSchema={
            "type": "object",
            "properties": {
                "memory_id": {"type": "string", "description": "Memory ID to update"},
                "content": {"type": "string", "description": "New content"},
                "change_reason": {"type": "string", "description": "Reason for change"},
                "expected_version": {"type": "integer", "description": "Expected current version for optimistic concurrency"},
            },
            "required": ["memory_id", "content", "change_reason", "expected_version"],
        },
    ),
    Tool(
        name="aim_publish_memory",
        description="Publish a private memory to the shared partition",
        inputSchema={
            "type": "object",
            "properties": {
                "memory_id": {"type": "string", "description": "Memory ID to publish"},
                "change_reason": {"type": "string", "description": "Reason for publishing"},
            },
            "required": ["memory_id"],
        },
    ),
    Tool(
        name="aim_get_memory_history",
        description="Get version history for a memory",
        inputSchema={
            "type": "object",
            "properties": {
                "memory_id": {"type": "string", "description": "Memory ID"},
                "limit": {"type": "integer", "description": "Maximum versions to return", "default": 20},
            },
            "required": ["memory_id"],
        },
    ),
]


async def handle_list_tools(request: ListToolsRequest) -> ListToolsResult:
    """Handle list_tools request."""
    return ListToolsResult(tools=TOOLS)


async def handle_call_tool(request: CallToolRequest) -> CallToolResult:
    """Handle call_tool request."""
    server = create_server()
    
    try:
        if request.name == "aim_list_projects":
            result = await server.list_projects()
            return CallToolResult(content=[TextContent(type="text", text=json.dumps(result, indent=2))])
        
        elif request.name == "aim_get_project_context":
            project_id = request.arguments.get("project_id")
            result = await server.get_project_context(project_id)
            return CallToolResult(content=[TextContent(type="text", text=json.dumps(result, indent=2))])
        
        elif request.name == "aim_search_memory":
            query = request.arguments["query"]
            limit = request.arguments.get("limit", 10)
            memory_types = request.arguments.get("memory_types")
            result = await server.search_memory(query, limit, memory_types)
            return CallToolResult(content=[TextContent(type="text", text=json.dumps(result, indent=2))])
        
        elif request.name == "aim_store_memory":
            title = request.arguments["title"]
            content = request.arguments["content"]
            memory_type = request.arguments.get("memory_type", "semantic")
            tags = request.arguments.get("tags")
            result = await server.store_memory(title, content, memory_type, tags)
            return CallToolResult(content=[TextContent(type="text", text=json.dumps(result, indent=2))])
        
        elif request.name == "aim_update_memory":
            memory_id = request.arguments["memory_id"]
            content = request.arguments["content"]
            change_reason = request.arguments["change_reason"]
            expected_version = request.arguments["expected_version"]
            result = await server.update_memory(memory_id, content, change_reason, expected_version)
            return CallToolResult(content=[TextContent(type="text", text=json.dumps(result, indent=2))])
        
        elif request.name == "aim_publish_memory":
            memory_id = request.arguments["memory_id"]
            change_reason = request.arguments.get("change_reason")
            result = await server.publish_memory(memory_id, change_reason)
            return CallToolResult(content=[TextContent(type="text", text=json.dumps(result, indent=2))])
        
        elif request.name == "aim_get_memory_history":
            memory_id = request.arguments["memory_id"]
            limit = request.arguments.get("limit", 20)
            result = await server.get_memory_history(memory_id, limit)
            return CallToolResult(content=[TextContent(type="text", text=json.dumps(result, indent=2))])
        
        else:
            return CallToolResult(
                content=[TextContent(type="text", text=f"Unknown tool: {request.name}")],
                isError=True,
            )
    
    except Exception as e:
        return CallToolResult(
            content=[TextContent(type="text", text=f"Error: {str(e)}")],
            isError=True,
        )


async def main():
    """Main entry point for MCP server."""
    # Initialize server with defaults or from environment
    base_url = os.environ.get("AIM_API_URL", "http://localhost:8000")
    project_name = os.environ.get("AIM_PROJECT_NAME", "mcp-project")
    agent_name = os.environ.get("AIM_AGENT_NAME", "mcp-assistant")
    
    server = create_server(base_url)
    
    # Initialize connection
    try:
        init_result = await server.initialize(project_name, agent_name)
        print(f"Initialized: project={init_result['project_id']}, agent={init_result['agent_id']}", file=sys.stderr)
    except Exception as e:
        print(f"Failed to initialize: {e}", file=sys.stderr)
        # Continue anyway - tools will fail with appropriate errors
    
    # Define handlers
    async def list_tools(
        context: ServerRequestContext,
        params: PaginatedRequestParams | None = None,
    ) -> ListToolsResult:
        return ListToolsResult(tools=TOOLS)
    
    async def call_tool(
        context: ServerRequestContext,
        params: dict,
    ) -> CallToolResult:
        request = CallToolRequest(name=params["name"], arguments=params.get("arguments", {}))
        result = await handle_call_tool(request)
        return CallToolResult(content=result.content)
    
    # Run MCP server
    async with stdio_server() as (read_stream, write_stream):
        from mcp.server import Server
        from mcp.server.models import InitializationOptions
        from mcp.types import ServerCapabilities
        
        mcp_server = Server(
            "aim",
            on_list_tools=list_tools,
            on_call_tool=call_tool,
        )
        
        init_options = InitializationOptions(
            server_name="aim",
            server_version="0.1.0",
            capabilities=ServerCapabilities(),
        )
        
        await mcp_server.run(read_stream, write_stream, init_options)


if __name__ == "__main__":
    asyncio.run(main())