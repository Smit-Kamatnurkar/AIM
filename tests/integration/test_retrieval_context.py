from __future__ import annotations

import pytest

from core.aim.retrieval import RetrievalService, RetrievalConfig
from core.aim.context import ContextBuilder, ContextConfig, ContextConstructionRequest


class TestRetrieval:
    @pytest.mark.asyncio
    async def test_search_by_text(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        from core.aim.memories.models import MemoryService
        from core.aim.partitions.models import PartitionService

        agent_service = AgentService(db)
        partition_service = PartitionService(db)
        memory_service = MemoryService(db)

        agent = await agent_service.register(project_id, "retrieval-agent", None, "role")
        agent_id = str(agent.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        # Create memories with different content
        await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="semantic",
            visibility="agent_private",
            title="Python Guide",
            content="Python is a programming language with simple syntax",
            tags=["python", "guide"],
            metadata={},
        )
        await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="episodic",
            visibility="agent_private",
            title="Debugging Session",
            content="Debugged a memory leak in the Python application",
            tags=["debugging", "python"],
            metadata={},
        )
        await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="procedural",
            visibility="agent_private",
            title="Deployment Checklist",
            content="Deploy the application using Docker and Kubernetes",
            tags=["deployment", "kubernetes"],
            metadata={},
        )

        retrieval = RetrievalService(db)

        # Search for Python
        results = await retrieval.search_by_text(
            project_id=project_id,
            query="Python",
            limit=10,
        )

        assert len(results) >= 2
        # Results should be ranked by relevance
        assert all("Python" in r.content or "python" in r.content.lower() for r in results)

    @pytest.mark.asyncio
    async def test_search_by_recency(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        from core.aim.memories.models import MemoryService
        from core.aim.partitions.models import PartitionService

        agent_service = AgentService(db)
        partition_service = PartitionService(db)
        memory_service = MemoryService(db)

        agent = await agent_service.register(project_id, "recency-agent", None, "role")
        agent_id = str(agent.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        # Create memories
        for i in range(5):
            await memory_service.create(
                project_id=project_id,
                partition_id=str(private.partition_id),
                owner_agent_id=agent_id,
                memory_type="working",
                visibility="agent_private",
                title=f"Working {i}",
                content=f"Working memory {i}",
                tags=[],
                metadata={},
            )

        retrieval = RetrievalService(db)
        results = await retrieval.search_by_recency(
            project_id=project_id,
            limit=3,
        )

        assert len(results) == 3
        # Should be ordered by recency (newest first)
        for i in range(len(results) - 1):
            assert results[i].updated_at >= results[i + 1].updated_at

    @pytest.mark.asyncio
    async def test_search_with_type_filter(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        from core.aim.memories.models import MemoryService
        from core.aim.partitions.models import PartitionService

        agent_service = AgentService(db)
        partition_service = PartitionService(db)
        memory_service = MemoryService(db)

        agent = await agent_service.register(project_id, "type-filter-agent", None, "role")
        agent_id = str(agent.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="semantic",
            visibility="agent_private",
            title="Semantic 1",
            content="Semantic content",
            tags=[],
            metadata={},
        )
        await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="episodic",
            visibility="agent_private",
            title="Episodic 1",
            content="Episodic content",
            tags=[],
            metadata={},
        )
        await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="procedural",
            visibility="agent_private",
            title="Procedural 1",
            content="Procedural content",
            tags=[],
            metadata={},
        )

        retrieval = RetrievalService(db)
        results = await retrieval.get_memories_by_type(
            project_id=project_id,
            memory_type="semantic",
            limit=10,
        )

        assert len(results) >= 1
        assert all(r.memory_type == "semantic" for r in results)

    @pytest.mark.asyncio
    async def test_ranking_with_type_weights(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        from core.aim.memories.models import MemoryService
        from core.aim.partitions.models import PartitionService

        agent_service = AgentService(db)
        partition_service = PartitionService(db)
        memory_service = MemoryService(db)

        agent = await agent_service.register(project_id, "rank-agent", None, "role")
        agent_id = str(agent.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        # Create same content in different types
        await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="procedural",
            visibility="agent_private",
            title="Proc Test",
            content="Test content for ranking",
            tags=[],
            metadata={},
        )
        await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="working",
            visibility="agent_private",
            title="Work Test",
            content="Test content for ranking",
            tags=[],
            metadata={},
        )

        config = RetrievalConfig(type_weights={"procedural": 2.0, "working": 0.5})
        retrieval = RetrievalService(db, config)

        results = await retrieval.search_by_text(
            project_id=project_id,
            query="Test content",
            limit=10,
        )

        assert len(results) >= 2
        # Procedural should rank higher than working due to type weight
        proc_results = [r for r in results if r.memory_type == "procedural"]
        work_results = [r for r in results if r.memory_type == "working"]
        if proc_results and work_results:
            assert proc_results[0].score >= work_results[0].score


class TestContextConstruction:
    @pytest.mark.asyncio
    async def test_construct_context_basic(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        from core.aim.memories.models import MemoryService
        from core.aim.partitions.models import PartitionService

        agent_service = AgentService(db)
        partition_service = PartitionService(db)
        memory_service = MemoryService(db)

        agent = await agent_service.register(project_id, "context-agent", None, "role")
        agent_id = str(agent.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        # Create some memories
        for i in range(3):
            await memory_service.create(
                project_id=project_id,
                partition_id=str(private.partition_id),
                owner_agent_id=agent_id,
                memory_type="semantic",
                visibility="agent_private",
                title=f"Memory {i}",
                content=f"This is memory content number {i} with some details",
                tags=[f"tag{i}"],
                metadata={},
            )

        config = ContextConfig(max_tokens=2000, max_memories=5)
        builder = ContextBuilder(db, config)

        request = ContextConstructionRequest(
            project_id=project_id,
            requesting_agent_id=agent_id,
            request_description="Get all my memories",
            max_tokens=2000,
            max_memories=5,
        )

        response = await builder.construct_context(request)

        assert response.context_id is not None
        assert len(response.blocks) > 0
        assert response.total_tokens > 0
        assert len(response.blocks) <= 5

    @pytest.mark.asyncio
    async def test_construct_context_with_search(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        from core.aim.memories.models import MemoryService
        from core.aim.partitions.models import PartitionService

        agent_service = AgentService(db)
        partition_service = PartitionService(db)
        memory_service = MemoryService(db)

        agent = await agent_service.register(project_id, "search-ctx-agent", None, "role")
        agent_id = str(agent.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="semantic",
            visibility="agent_private",
            title="Python Guide",
            content="Python is a versatile programming language",
            tags=["python"],
            metadata={},
        )
        await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="episodic",
            visibility="agent_private",
            title="JavaScript Notes",
            content="JavaScript runs in browsers and Node.js",
            tags=["javascript"],
            metadata={},
        )

        config = ContextConfig(max_tokens=2000, max_memories=5)
        builder = ContextBuilder(db, config)

        request = ContextConstructionRequest(
            project_id=project_id,
            requesting_agent_id=agent_id,
            request_description="Find Python information",
            search_query="Python",
            max_tokens=2000,
            max_memories=5,
        )

        response = await builder.construct_context(request)

        assert response.context_id is not None
        assert len(response.blocks) > 0
        # Should find the Python memory
        python_blocks = [b for b in response.blocks if "Python" in b.content or "python" in b.content.lower()]
        assert len(python_blocks) > 0

    @pytest.mark.asyncio
    async def test_context_token_budget(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        from core.aim.memories.models import MemoryService
        from core.aim.partitions.models import PartitionService

        agent_service = AgentService(db)
        partition_service = PartitionService(db)
        memory_service = MemoryService(db)

        agent = await agent_service.register(project_id, "budget-agent", None, "role")
        agent_id = str(agent.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        # Create memories with lots of content
        for i in range(10):
            await memory_service.create(
                project_id=project_id,
                partition_id=str(private.partition_id),
                owner_agent_id=agent_id,
                memory_type="semantic",
                visibility="agent_private",
                title=f"Large Memory {i}",
                content="X" * 500,  # Smaller content to fit in token budget
                tags=[],
                metadata={},
            )

        config = ContextConfig(max_tokens=1000, max_memories=10, reserve_tokens_for_warnings=100)
        builder = ContextBuilder(db, config)

        request = ContextConstructionRequest(
            project_id=project_id,
            requesting_agent_id=agent_id,
            request_description="Get memories within budget",
            max_tokens=1000,
            max_memories=10,
        )

        response = await builder.construct_context(request)

        assert response.total_tokens <= 1000
        assert len(response.blocks) > 0

    @pytest.mark.asyncio
    async def test_context_snapshot_saved(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        from core.aim.memories.models import MemoryService
        from core.aim.partitions.models import PartitionService

        agent_service = AgentService(db)
        partition_service = PartitionService(db)
        memory_service = MemoryService(db)

        agent = await agent_service.register(project_id, "snapshot-agent", None, "role")
        agent_id = str(agent.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="semantic",
            visibility="agent_private",
            title="Snapshot Test",
            content="Content for snapshot",
            tags=[],
            metadata={},
        )

        config = ContextConfig(max_tokens=2000, max_memories=5)
        builder = ContextBuilder(db, config)

        request = ContextConstructionRequest(
            project_id=project_id,
            requesting_agent_id=agent_id,
            request_description="Test snapshot",
            max_tokens=2000,
            max_memories=5,
        )

        response = await builder.construct_context(request)

        # Verify snapshot was saved
        snapshots = await db.fetchall(
            "SELECT * FROM context_snapshots WHERE context_id = ?",
            (response.context_id,),
        )
        assert len(snapshots) == 1
        snapshot = snapshots[0]
        assert snapshot["requesting_agent_id"] == agent_id
        assert snapshot["token_estimate"] > 0