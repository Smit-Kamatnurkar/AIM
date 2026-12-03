"""AIM Python SDK - Client library for AI Intelligent Memory."""

from .client import AIMClient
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

__version__ = "0.1.0"
__all__ = [
    "AIMClient",
    "Agent",
    "AgentCreate",
    "Memory",
    "MemoryCreate",
    "MemoryUpdate",
    "Partition",
    "Project",
    "ProjectCreate",
    "ProjectUpdate",
    "SearchRequest",
    "SearchResult",
]