# AIM Python SDK

Client library for interacting with AIM (AI Intelligent Memory) REST API.

## Installation

```bash
pip install aim-sdk
```

Or install from source:

```bash
cd sdk/python
pip install -e .
```

## Quick Start

```python
from aim_sdk import AIMClient, ProjectCreate, AgentCreate, MemoryCreate

# Initialize client
client = AIMClient(base_url="http://localhost:8000")

# Create a project
project = client.create_project(ProjectCreate(
    name="my-project",
    description="My AI project"
))
print(f"Created project: {project.project_id}")

# Register an agent
agent = client.register_agent(str(project.project_id), AgentCreate(
    name="researcher",
    description="Research agent",
    role="researcher"
))
print(f"Registered agent: {agent.agent_id}")

# For authenticated operations, you need the agent's credential
# The credential is returned only once during registration
credential = agent.credential  # Save this!

# Get the agent's private partition
private_partition = client.get_private_partition(str(project.project_id), str(agent.agent_id))

# Create a memory
memory = client.create_memory(
    project_id=str(project.project_id),
    memory=MemoryCreate(
        partition_id=str(private_partition.partition_id),
        memory_type="semantic",
        visibility="agent_private",
        title="Research Finding",
        content="Important research finding...",
        tags=["research", "finding"],
    ),
    api_key=credential,
    agent_id=str(agent.agent_id)
)
print(f"Created memory: {memory.memory_id}")

# Search memories
results = client.search_memories(
    project_id=str(project.project_id),
    request=SearchRequest(
        project_id=str(project.project_id),
        query="research",
        limit=10
    ),
    api_key=credential,
    agent_id=str(agent.agent_id)
)
for result in results:
    print(f"  - {result.title}: {result.snippet}")

# Publish memory to shared partition
shared_partition = client.get_shared_partition(str(project.project_id))
published = client.publish_memory(
    project_id=str(project.project_id),
    memory_id=str(memory.memory_id),
    target_partition_id=str(shared_partition.partition_id),
    api_key=credential,
    agent_id=str(agent.agent_id)
)
print(f"Published memory: {published.memory_id}")
```

## Authentication

The SDK uses API key authentication. Each agent receives a credential at registration time. Include this credential in authenticated requests via the `api_key` parameter.

```python
# The credential is returned only once during agent registration
agent = client.register_agent(project_id, AgentCreate(name="my-agent"))
credential = agent.credential  # Save this securely!

# Use credential for authenticated operations
memory = client.create_memory(
    project_id=project_id,
    memory=memory_data,
    api_key=credential,
    agent_id=str(agent.agent_id)
)
```

## Error Handling

The SDK raises specific exceptions for different error conditions:

```python
from aim_sdk import (
    AIMClient,
    NotFoundError,
    AuthorizationError,
    AuthenticationError,
    VersionConflictError,
    ConflictError,
)

try:
    memory = client.get_memory(project_id, memory_id, api_key=credential, agent_id=agent_id)
except NotFoundError:
    print("Memory not found")
except AuthorizationError:
    print("Insufficient permissions")
except AuthenticationError:
    print("Invalid or expired credential")
except VersionConflictError as e:
    print(f"Version conflict: expected {e.details['expected_version']}, got {e.details['actual_version']}")
```

## Project Operations

```python
# Create project
project = client.create_project(ProjectCreate(name="my-project", description="Description"))

# Get project
project = client.get_project(project_id)

# List projects
projects = client.list_projects(status="active", limit=50)

# Update project
project = client.update_project(project_id, ProjectUpdate(description="New description"))

# Archive project
client.archive_project(project_id)
```

## Agent Operations

```python
# Register agent
agent = client.register_agent(project_id, AgentCreate(name="my-agent", role="researcher"))

# Get agent
agent = client.get_agent(project_id, agent_id)

# List agents
agents = client.list_agents(project_id, status="active")

# Rotate credential
new_credential = client.rotate_credential(project_id, agent_id)
```

## Memory Operations

```python
# Create memory
memory = client.create_memory(
    project_id=project_id,
    memory=MemoryCreate(
        partition_id=partition_id,
        memory_type="semantic",
        visibility="agent_private",
        title="Title",
        content="Content",
        tags=["tag1", "tag2"]
    ),
    api_key=credential,
    agent_id=agent_id
)

# Get memory
memory = client.get_memory(project_id, memory_id, api_key=credential, agent_id=agent_id)

# Update memory
memory = client.update_memory(
    project_id=project_id,
    memory_id=memory_id,
    update=MemoryUpdate(content="New content", expected_version=1),
    api_key=credential,
    agent_id=agent_id
)

# Delete memory (archive)
client.delete_memory(project_id, memory_id, api_key=credential, agent_id=agent_id)

# List memories
memories = client.list_memories(project_id, memory_type="semantic", api_key=credential, agent_id=agent_id)

# Search memories
results = client.search_memories(
    project_id=project_id,
    request=SearchRequest(project_id=project_id, query="search term", limit=10),
    api_key=credential,
    agent_id=agent_id
)

# Get history
history = client.get_memory_history(project_id, memory_id, api_key=credential, agent_id=agent_id)

# Publish to shared partition
published = client.publish_memory(
    project_id=project_id,
    memory_id=memory_id,
    target_partition_id=shared_partition_id,
    api_key=credential,
    agent_id=agent_id
)

# Restore version
restored = client.restore_memory_version(
    project_id=project_id,
    memory_id=memory_id,
    version_number=1,
    api_key=credential,
    agent_id=agent_id
)
```

## Partition Operations

```python
# List partitions
partitions = client.list_partitions(project_id, partition_type="agent_private")

# Get private partition for agent
private_partition = client.get_private_partition(project_id, agent_id)

# Get shared partition
shared_partition = client.get_shared_partition(project_id)
```

## Configuration

```python
# Custom base URL
client = AIMClient(base_url="https://aim.example.com")

# Custom timeout
client = AIMClient(timeout=60.0)

# Default API key (can be overridden per-call)
client = AIMClient(api_key="default-api-key")
```

## Development

```bash
# Install in development mode
cd sdk/python
pip install -e .[dev]

# Run tests
pytest
```

## License

MIT License