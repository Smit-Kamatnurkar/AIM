"""AIM Python SDK - Client library for AI Intelligent Memory."""

from .client import AIMClient
from .models import (
    Project,
    ProjectCreate,
    ProjectUpdate,
    Agent,
    AgentCreate,
    Memory,
    MemoryCreate,
    MemoryUpdate,
    SearchRequest,
    SearchResult,
    Partition,
)

__version__ = "0.1.0"
__all__ = [
    "AIMClient",
    "Project",
    "ProjectCreate",
    "ProjectUpdate",
    "Agent",
    "AgentCreate",
    "Memory",
    "MemoryCreate",
    "MemoryUpdate",
    "SearchRequest",
    "SearchResult",
    "Partition",
]