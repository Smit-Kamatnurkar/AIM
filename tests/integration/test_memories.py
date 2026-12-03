from __future__ import annotations

import pytest

from core.aim.memories.models import MemoryService, SearchRequest
from core.aim.partitions.models import PartitionService


class TestMemoryOperations:
    @pytest.mark.asyncio
    async def test_create_memory(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)
        partition_service = PartitionService(db)

        # Register agent
        agent_result = await agent_service.register(project_id, "memory-agent", None, "role")
        agent_id = str(agent_result.agent_id)

        # Get private partition
        private = await partition_service.get_private(project_id, agent_id)
        assert private is not None

        # Create memory
        memory_service = MemoryService(db)
        memory = await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="semantic",
            visibility="agent_private",
            title="Test Memory",
            content="This is test content",
            tags=["test", "semantic"],
            metadata={"source": "test"},
        )

        assert memory.memory_id is not None
        assert memory.title == "Test Memory"
        assert memory.memory_type == "semantic"
        assert memory.visibility == "agent_private"
        assert memory.current_version == 1
        assert memory.version is not None
        assert memory.version.content == "This is test content"

    @pytest.mark.asyncio
    async def test_get_memory(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)
        partition_service = PartitionService(db)

        agent_result = await agent_service.register(project_id, "get-mem-agent", None, "role")
        agent_id = str(agent_result.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        memory_service = MemoryService(db)
        created = await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="episodic",
            visibility="agent_private",
            title="Get Test",
            content="Get content",
            tags=[],
            metadata={},
        )

        retrieved = await memory_service.get(str(created.memory_id))
        assert retrieved is not None
        assert retrieved.memory_id == created.memory_id
        assert retrieved.title == "Get Test"
        assert retrieved.version.content == "Get content"

    @pytest.mark.asyncio
    async def test_update_memory(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)
        partition_service = PartitionService(db)

        agent_result = await agent_service.register(project_id, "update-mem-agent", None, "role")
        agent_id = str(agent_result.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        memory_service = MemoryService(db)
        created = await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="working",
            visibility="agent_private",
            title="Update Test",
            content="Original content",
            tags=[],
            metadata={},
        )

        # Update with correct version
        updated = await memory_service.update(
            memory_id=str(created.memory_id),
            owner_agent_id=agent_id,
            content="Updated content",
            change_reason="Updated for testing",
            expected_version=1,
        )

        assert updated is not None
        assert updated.current_version == 2
        assert updated.version.content == "Updated content"
        assert updated.version.change_reason == "Updated for testing"

    @pytest.mark.asyncio
    async def test_update_memory_version_conflict(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)
        partition_service = PartitionService(db)

        agent_result = await agent_service.register(project_id, "conflict-agent", None, "role")
        agent_id = str(agent_result.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        memory_service = MemoryService(db)
        created = await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="procedural",
            visibility="agent_private",
            title="Conflict Test",
            content="Original",
            tags=[],
            metadata={},
        )

        # First update succeeds
        await memory_service.update(
            memory_id=str(created.memory_id),
            owner_agent_id=agent_id,
            content="Update 1",
            expected_version=1,
        )

        # Second update with stale version should fail
        from core.aim.exceptions import VersionConflictError
        with pytest.raises(VersionConflictError):
            await memory_service.update(
                memory_id=str(created.memory_id),
                owner_agent_id=agent_id,
                content="Stale update",
                expected_version=1,  # Stale - current version is now 2
            )

    @pytest.mark.asyncio
    async def test_archive_memory(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)
        partition_service = PartitionService(db)

        agent_result = await agent_service.register(project_id, "archive-agent", None, "role")
        agent_id = str(agent_result.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        memory_service = MemoryService(db)
        created = await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="semantic",
            visibility="agent_private",
            title="Archive Test",
            content="To archive",
            tags=[],
            metadata={},
        )

        success = await memory_service.archive(str(created.memory_id))
        assert success is True

        archived = await memory_service.get(str(created.memory_id))
        assert archived.status == "archived"

    @pytest.mark.asyncio
    async def test_delete_memory(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)
        partition_service = PartitionService(db)

        agent_result = await agent_service.register(project_id, "delete-agent", None, "role")
        agent_id = str(agent_result.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        memory_service = MemoryService(db)
        created = await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="working",
            visibility="agent_private",
            title="Delete Test",
            content="To delete",
            tags=[],
            metadata={},
        )

        success = await memory_service.delete(str(created.memory_id))
        assert success is True

        deleted = await memory_service.get(str(created.memory_id))
        assert deleted is None

    @pytest.mark.asyncio
    async def test_list_memories(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)
        partition_service = PartitionService(db)

        agent_result = await agent_service.register(project_id, "list-mem-agent", None, "role")
        agent_id = str(agent_result.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        memory_service = MemoryService(db)
        await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="semantic",
            visibility="agent_private",
            title="List 1",
            content="Content 1",
            tags=["tag1"],
            metadata={},
        )
        await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="episodic",
            visibility="agent_private",
            title="List 2",
            content="Content 2",
            tags=["tag2"],
            metadata={},
        )

        result = await memory_service.list(project_id)
        assert result.meta["total"] >= 2
        assert len(result.data) >= 2

    @pytest.mark.asyncio
    async def test_get_history(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)
        partition_service = PartitionService(db)

        agent_result = await agent_service.register(project_id, "history-agent", None, "role")
        agent_id = str(agent_result.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        memory_service = MemoryService(db)
        created = await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="semantic",
            visibility="agent_private",
            title="History Test",
            content="Version 1",
            tags=[],
            metadata={},
        )

        await memory_service.update(
            memory_id=str(created.memory_id),
            owner_agent_id=agent_id,
            content="Version 2",
            expected_version=1,
        )

        history = await memory_service.get_history(str(created.memory_id))
        assert len(history.data) == 2
        assert history.data[0].version_number == 2
        assert history.data[1].version_number == 1

    @pytest.mark.asyncio
    async def test_restore_version(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)
        partition_service = PartitionService(db)

        agent_result = await agent_service.register(project_id, "restore-agent", None, "role")
        agent_id = str(agent_result.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        memory_service = MemoryService(db)
        created = await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="semantic",
            visibility="agent_private",
            title="Restore Test",
            content="Original",
            tags=[],
            metadata={},
        )

        await memory_service.update(
            memory_id=str(created.memory_id),
            owner_agent_id=agent_id,
            content="Modified",
            expected_version=1,
        )

        # Restore to version 1
        restored = await memory_service.restore_version(
            memory_id=str(created.memory_id),
            owner_agent_id=agent_id,
            version_number=1,
            change_reason="Restored to original",
        )

        assert restored is not None
        assert restored.current_version == 3
        assert restored.version.content == "Original"

    @pytest.mark.asyncio
    async def test_publish_memory(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)
        partition_service = PartitionService(db)

        agent_result = await agent_service.register(project_id, "publish-agent", None, "role")
        agent_id = str(agent_result.agent_id)
        private = await partition_service.get_private(project_id, agent_id)
        shared = await partition_service.get_shared(project_id)
        if shared is None:
            shared = await partition_service.create_shared_partition(project_id)

        memory_service = MemoryService(db)
        created = await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="semantic",
            visibility="agent_private",
            title="Publish Test",
            content="Private content to publish",
            tags=["publish"],
            metadata={},
        )

        published = await memory_service.publish(
            memory_id=str(created.memory_id),
            owner_agent_id=agent_id,
            target_partition_id=str(shared.partition_id),
            change_reason="Published to shared",
        )

        assert published is not None
        assert published.visibility == "project_shared"
        assert published.partition_id == shared.partition_id
        assert "published_from" in published.metadata

    @pytest.mark.asyncio
    async def test_search_memories(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)
        partition_service = PartitionService(db)

        agent_result = await agent_service.register(project_id, "search-agent", None, "role")
        agent_id = str(agent_result.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        memory_service = MemoryService(db)
        await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="semantic",
            visibility="agent_private",
            title="Search Test",
            content="This is about Python programming",
            tags=["python"],
            metadata={},
        )
        await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="episodic",
            visibility="agent_private",
            title="Another",
            content="JavaScript development",
            tags=["javascript"],
            metadata={},
        )

        # Search for Python
        request = SearchRequest(
            project_id=project_id,
            query="Python",
            limit=10,
        )
        results = await memory_service.search(request)
        assert len(results.data) >= 1
        assert "Python" in results.data[0].snippet or "python" in results.data[0].snippet.lower()

        # Search with memory type filter
        request = SearchRequest(
            project_id=project_id,
            query="development",
            memory_types=["episodic"],
            limit=10,
        )
        results = await memory_service.search(request)
        assert len(results.data) >= 1
        assert results.data[0].memory_type == "episodic"
