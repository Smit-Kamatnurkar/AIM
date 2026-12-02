"""AIM SDK Client - Main entry point for interacting with AIM."""

from __future__ import annotations

import json
from typing import Any, Optional
from urllib.parse import urljoin

import httpx

from .models import (
    Agent,
    AgentCreate,
    Memory,
    MemoryCreate,
    MemoryUpdate,
    Partition,
    Project,
    ProjectCreate,
    ProjectUpdate,
    SearchRequest,
    SearchResult,
)


class AIMError(Exception):
    """Base exception for AIM SDK errors."""

    def __init__(self, message: str, status_code: int = 0, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details = details or {}


class NotFoundError(AIMError):
    """Resource not found."""

    def __init__(self, resource: str, identifier: str):
        super().__init__(f"{resource} not found: {identifier}", 404, {"resource": resource, "identifier": identifier})


class ConflictError(AIMError):
    """Resource conflict."""

    def __init__(self, message: str, details: dict | None = None):
        super().__init__(message, 409, details)


class AuthorizationError(AIMError):
    """Authorization error."""

    def __init__(self, message: str = "Insufficient permissions", details: dict | None = None):
        super().__init__(message, 403, details)


class AuthenticationError(AIMError):
    """Authentication error."""

    def __init__(self, message: str = "Authentication failed", details: dict | None = None):
        super().__init__(message, 401, details)


class VersionConflictError(AIMError):
    """Optimistic concurrency version conflict."""

    def __init__(self, expected: int, actual: int):
        super().__init__(
            f"Version conflict: expected {expected}, actual {actual}",
            409,
            {"expected_version": expected, "actual_version": actual},
        )


def _handle_response(response: httpx.Response) -> dict:
    """Handle HTTP response and raise appropriate exceptions."""
    if response.status_code >= 400:
        try:
            error_data = response.json()
            error = error_data.get("error", {})
            message = error.get("message", response.text)
            code = error.get("code", "UNKNOWN_ERROR")
            details = error.get("details", {})
        except Exception:
            message = response.text
            code = "UNKNOWN_ERROR"
            details = {}

        if response.status_code == 404:
            raise NotFoundError("Resource", "unknown")
        elif response.status_code == 403:
            raise AuthorizationError(message, details)
        elif response.status_code == 401:
            raise AuthenticationError(message, details)
        elif response.status_code == 409:
            if "VERSION_CONFLICT" in code:
                raise VersionConflictError(details.get("expected_version", 0), details.get("actual_version", 0))
            raise ConflictError(message, details)
        else:
            raise AIMError(message, response.status_code, details)

    data = response.json()
    # List endpoints wrap in {"data": [...], "meta": {...}}
    # Single resource endpoints return data directly
    if isinstance(data, dict) and "data" in data and "meta" in data:
        return data
    # Single resource - wrap in "data" for consistent handling
    return {"data": data}


class AIMClient:
    """Client for interacting with AIM REST API."""

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        api_key: Optional[str] = None,
        timeout: float = 30.0,
    ):
        """
        Initialize AIM client.

        Args:
            base_url: Base URL of AIM API server (default: http://localhost:8000)
            api_key: API key for authentication (optional, can be set per-project)
            timeout: Request timeout in seconds (default: 30)
        """
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self._client: httpx.Client | None = None

    def __enter__(self):
        self._client = httpx.Client(
            base_url=self.base_url,
            timeout=self.timeout,
            headers={"Content-Type": "application/json"},
        )
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._client:
            self._client.close()
            self._client = None

    def _get_client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(
                base_url=self.base_url,
                timeout=self.timeout,
                headers={"Content-Type": "application/json"},
            )
        return self._client

    def _headers(self, project_id: str, api_key: Optional[str] = None, agent_id: Optional[str] = None) -> dict:
        headers = {"Content-Type": "application/json"}
        key = api_key or self.api_key
        if key:
            headers["Authorization"] = f"Bearer {key}"
        if agent_id:
            headers["X-AIM-Agent"] = agent_id
        return headers

    def close(self):
        """Close the HTTP client."""
        if self._client:
            self._client.close()
            self._client = None

    # Project operations
    def create_project(self, project: ProjectCreate) -> Project:
        """Create a new project."""
        client = self._get_client()
        resp = client.post("/api/v1/projects", json=project.model_dump())
        data = _handle_response(resp)
        return Project(**data["data"])

    def get_project(self, project_id: str) -> Project:
        """Get project by ID."""
        client = self._get_client()
        resp = client.get(f"/api/v1/projects/{project_id}")
        data = _handle_response(resp)
        return Project(**data["data"])

    def list_projects(self, status: Optional[str] = None, limit: int = 50, offset: int = 0) -> list[Project]:
        """List projects."""
        client = self._get_client()
        params = {"limit": limit, "offset": offset}
        if status:
            params["status"] = status
        resp = client.get("/api/v1/projects", params=params)
        data = _handle_response(resp)
        return [Project(**p) for p in data["data"]]

    def update_project(self, project_id: str, update: ProjectUpdate) -> Project:
        """Update project."""
        client = self._get_client()
        resp = client.patch(f"/api/v1/projects/{project_id}", json=update.model_dump(exclude_none=True))
        data = _handle_response(resp)
        return Project(**data["data"])

    def archive_project(self, project_id: str) -> None:
        """Archive a project."""
        client = self._get_client()
        resp = client.post(f"/api/v1/projects/{project_id}/archive")
        _handle_response(resp)

    # Agent operations
    def register_agent(self, project_id: str, agent: AgentCreate) -> Agent:
        """Register a new agent."""
        client = self._get_client()
        resp = client.post(f"/api/v1/projects/{project_id}/agents", json=agent.model_dump())
        data = _handle_response(resp)
        return Agent(**data["data"])

    def get_agent(self, project_id: str, agent_id: str) -> Agent:
        """Get agent by ID."""
        client = self._get_client()
        resp = client.get(f"/api/v1/projects/{project_id}/agents/{agent_id}")
        data = _handle_response(resp)
        return Agent(**data["data"])

    def list_agents(self, project_id: str, status: Optional[str] = None, limit: int = 50, offset: int = 0) -> list[Agent]:
        """List agents in a project."""
        client = self._get_client()
        params = {"limit": limit, "offset": offset}
        if status:
            params["status"] = status
        resp = client.get(f"/api/v1/projects/{project_id}/agents", params=params)
        data = _handle_response(resp)
        return [Agent(**a) for a in data["data"]]

    def rotate_credential(self, project_id: str, agent_id: str) -> str:
        """Rotate agent credential."""
        client = self._get_client()
        resp = client.post(f"/api/v1/projects/{project_id}/agents/{agent_id}/rotate-credential")
        data = _handle_response(resp)
        return data["data"]["credential"]

    # Memory operations
    def create_memory(self, project_id: str, memory: MemoryCreate, api_key: str, agent_id: str) -> Memory:
        """Create a new memory."""
        client = self._get_client()
        headers = self._headers(project_id, api_key, agent_id)
        resp = client.post(f"/api/v1/projects/{project_id}/memories", json=memory.model_dump(), headers=headers)
        data = _handle_response(resp)
        return Memory(**data["data"])

    def get_memory(self, project_id: str, memory_id: str, version: str = "latest", api_key: Optional[str] = None, agent_id: Optional[str] = None) -> Memory:
        """Get a memory by ID."""
        client = self._get_client()
        headers = self._headers(project_id, api_key, agent_id)
        params = {"version": version} if version != "latest" else {}
        resp = client.get(f"/api/v1/projects/{project_id}/memories/{memory_id}", headers=headers, params=params)
        data = _handle_response(resp)
        return Memory(**data["data"])

    def update_memory(self, project_id: str, memory_id: str, update: MemoryUpdate, api_key: str, agent_id: str) -> Memory:
        """Update a memory."""
        client = self._get_client()
        headers = self._headers(project_id, api_key, agent_id)
        resp = client.patch(f"/api/v1/projects/{project_id}/memories/{memory_id}", json=update.model_dump(), headers=headers)
        data = _handle_response(resp)
        return Memory(**data["data"])

    def delete_memory(self, project_id: str, memory_id: str, permanent: bool = False, api_key: str = "", agent_id: str = "") -> None:
        """Delete (archive) a memory."""
        client = self._get_client()
        headers = self._headers(project_id, api_key, agent_id)
        params = {"permanent": "true"} if permanent else {}
        resp = client.delete(f"/api/v1/projects/{project_id}/memories/{memory_id}", headers=headers, params=params)
        _handle_response(resp)

    def list_memories(
        self,
        project_id: str,
        partition_id: Optional[str] = None,
        memory_type: Optional[str] = None,
        visibility: Optional[str] = None,
        status: str = "active",
        limit: int = 50,
        offset: int = 0,
        api_key: Optional[str] = None,
        agent_id: Optional[str] = None,
    ) -> list[Memory]:
        """List memories."""
        client = self._get_client()
        headers = self._headers(project_id, api_key, agent_id)
        params = {"status": status, "limit": limit, "offset": offset}
        if partition_id:
            params["partition_id"] = partition_id
        if memory_type:
            params["memory_type"] = memory_type
        if visibility:
            params["visibility"] = visibility
        resp = client.get(f"/api/v1/projects/{project_id}/memories", headers=headers, params=params)
        data = _handle_response(resp)
        return [Memory(**m) for m in data["data"]]

    def search_memories(self, project_id: str, request: SearchRequest, api_key: str, agent_id: str) -> list[SearchResult]:
        """Search memories."""
        client = self._get_client()
        headers = self._headers(project_id, api_key, agent_id)
        resp = client.post(f"/api/v1/projects/{project_id}/search", json=request.model_dump(), headers=headers)
        data = _handle_response(resp)
        return [SearchResult(**r) for r in data["data"]]

    def get_memory_history(self, project_id: str, memory_id: str, limit: int = 20, offset: int = 0, api_key: Optional[str] = None, agent_id: Optional[str] = None) -> list[dict]:
        """Get memory version history."""
        client = self._get_client()
        headers = self._headers(project_id, api_key, agent_id)
        params = {"limit": limit, "offset": offset}
        resp = client.get(f"/api/v1/projects/{project_id}/memories/{memory_id}/history", headers=headers, params=params)
        data = _handle_response(resp)
        return data["data"]

    def publish_memory(self, project_id: str, memory_id: str, target_partition_id: str, change_reason: Optional[str] = None, api_key: str = "", agent_id: str = "") -> Memory:
        """Publish a memory to shared partition."""
        client = self._get_client()
        headers = self._headers(project_id, api_key, agent_id)
        payload = {"target_partition_id": target_partition_id}
        if change_reason:
            payload["change_reason"] = change_reason
        resp = client.post(f"/api/v1/projects/{project_id}/memories/{memory_id}/publish", json=payload, headers=headers)
        data = _handle_response(resp)
        return Memory(**data["data"])

    def restore_memory_version(self, project_id: str, memory_id: str, version_number: int, change_reason: Optional[str] = None, api_key: str = "", agent_id: str = "") -> Memory:
        """Restore a memory to a previous version."""
        client = self._get_client()
        headers = self._headers(project_id, api_key, agent_id)
        payload = {"version_number": version_number}
        if change_reason:
            payload["change_reason"] = change_reason
        resp = client.post(f"/api/v1/projects/{project_id}/memories/{memory_id}/restore", json=payload, headers=headers)
        data = _handle_response(resp)
        return Memory(**data["data"])

    # Partition operations
    def get_partition(self, project_id: str, partition_id: str, api_key: Optional[str] = None, agent_id: Optional[str] = None) -> Partition:
        """Get partition by ID."""
        client = self._get_client()
        headers = self._headers(project_id, api_key, agent_id)
        resp = client.get(f"/api/v1/projects/{project_id}/partitions/{partition_id}", headers=headers)
        data = _handle_response(resp)
        return Partition(**data["data"])

    def list_partitions(self, project_id: str, partition_type: Optional[str] = None, api_key: Optional[str] = None, agent_id: Optional[str] = None) -> list[Partition]:
        """List partitions."""
        client = self._get_client()
        headers = self._headers(project_id, api_key, agent_id)
        params = {}
        if partition_type:
            params["type"] = partition_type
        resp = client.get(f"/api/v1/projects/{project_id}/partitions", headers=headers, params=params)
        data = _handle_response(resp)
        return [Partition(**p) for p in data["data"]]

    def get_private_partition(self, project_id: str, agent_id: str, api_key: Optional[str] = None) -> Partition:
        """Get private partition for an agent."""
        partitions = self.list_partitions(project_id, partition_type="agent_private", api_key=api_key, agent_id=agent_id)
        agent_uuid = str(agent_id)
        for p in partitions:
            if str(p.owner_agent_id) == agent_uuid:
                return p
        raise NotFoundError("Private partition", agent_id)

    def get_shared_partition(self, project_id: str, api_key: Optional[str] = None, agent_id: Optional[str] = None) -> Partition:
        """Get shared partition for a project."""
        partitions = self.list_partitions(project_id, partition_type="project_shared", api_key=api_key, agent_id=agent_id)
        if partitions:
            return partitions[0]
        raise NotFoundError("Shared partition", project_id)