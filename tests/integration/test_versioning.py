from __future__ import annotations

import pytest

from core.aim.versioning import (
    OptimisticLockManager,
    OptimisticLockResult,
    VersionConflict,
    VersionService,
    VersionStatus,
)


class TestVersioning:
    @pytest.mark.asyncio
    async def test_get_version_info(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        from core.aim.memories.models import MemoryService
        from core.aim.partitions.models import PartitionService

        agent_service = AgentService(db)
        partition_service = PartitionService(db)
        memory_service = MemoryService(db)

        agent = await agent_service.register(project_id, "version-agent", None, "role")
        agent_id = str(agent.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        # Create memory
        memory = await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="semantic",
            visibility="agent_private",
            title="Version Test",
            content="Original content",
            tags=[],
            metadata={},
        )

        version_service = VersionService(db)

        # Get version 1 info
        v1 = await version_service.get_version_info(str(memory.memory_id), 1)
        assert v1 is not None
        assert v1.version_number == 1
        assert v1.status == VersionStatus.CURRENT
        assert v1.change_reason == "Initial creation"

    @pytest.mark.asyncio
    async def test_list_versions(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        from core.aim.memories.models import MemoryService
        from core.aim.partitions.models import PartitionService

        agent_service = AgentService(db)
        partition_service = PartitionService(db)
        memory_service = MemoryService(db)

        agent = await agent_service.register(project_id, "list-ver-agent", None, "role")
        agent_id = str(agent.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        memory_service = MemoryService(db)
        memory = await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="semantic",
            visibility="agent_private",
            title="List Versions",
            content="Version 1",
            tags=[],
            metadata={},
        )

        # Update twice to create 3 versions
        await memory_service.update(
            memory_id=str(memory.memory_id),
            owner_agent_id=agent_id,
            content="Version 2",
            expected_version=1,
        )
        await memory_service.update(
            memory_id=str(memory.memory_id),
            owner_agent_id=agent_id,
            content="Version 3",
            expected_version=2,
        )

        version_service = VersionService(db)
        versions = await version_service.list_versions(str(memory.memory_id))

        assert len(versions) == 3
        assert versions[0].version_number == 3
        assert versions[0].status == VersionStatus.CURRENT
        assert versions[1].version_number == 2
        assert versions[1].status == VersionStatus.HISTORICAL
        assert versions[2].version_number == 1
        assert versions[2].status == VersionStatus.HISTORICAL

    @pytest.mark.asyncio
    async def test_compare_versions(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        from core.aim.memories.models import MemoryService
        from core.aim.partitions.models import PartitionService

        agent_service = AgentService(db)
        partition_service = PartitionService(db)
        memory_service = MemoryService(db)

        agent = await agent_service.register(project_id, "compare-agent", None, "role")
        agent_id = str(agent.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        memory = await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="semantic",
            visibility="agent_private",
            title="Compare Test",
            content="Content A",
            tags=[],
            metadata={},
        )

        await memory_service.update(
            memory_id=str(memory.memory_id),
            owner_agent_id=agent_id,
            content="Content B",
            expected_version=1,
        )

        version_service = VersionService(db)
        comparison = await version_service.compare_versions(
            str(memory.memory_id), 1, 2
        )

        assert comparison["version_a"]["version_number"] == 1
        assert comparison["version_b"]["version_number"] == 2
        assert comparison["same_content"] is False

        # Compare same content
        await memory_service.update(
            memory_id=str(memory.memory_id),
            owner_agent_id=agent_id,
            content="Content B",  # Same as version 2
            expected_version=2,
        )

        comparison = await version_service.compare_versions(
            str(memory.memory_id), 2, 3
        )
        assert comparison["same_content"] is True

    @pytest.mark.asyncio
    async def test_get_version_stats(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        from core.aim.memories.models import MemoryService
        from core.aim.partitions.models import PartitionService

        agent_service = AgentService(db)
        partition_service = PartitionService(db)
        memory_service = MemoryService(db)

        agent = await agent_service.register(project_id, "stats-agent", None, "role")
        agent_id = str(agent.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        memory = await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="semantic",
            visibility="agent_private",
            title="Stats Test",
            content="Content",
            tags=[],
            metadata={},
        )

        await memory_service.update(
            memory_id=str(memory.memory_id),
            owner_agent_id=agent_id,
            content="Content 2",
            expected_version=1,
        )
        await memory_service.update(
            memory_id=str(memory.memory_id),
            owner_agent_id=agent_id,
            content="Content 3",
            expected_version=2,
        )

        version_service = VersionService(db)
        stats = await version_service.get_version_stats(str(memory.memory_id))

        assert stats["total_versions"] == 3
        assert stats["current_version"] == 3
        assert stats["first_version_date"] is not None
        assert stats["last_version_date"] is not None


class TestOptimisticLocking:
    @pytest.mark.asyncio
    async def test_acquire_lock_success(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        from core.aim.memories.models import MemoryService
        from core.aim.partitions.models import PartitionService

        agent_service = AgentService(db)
        partition_service = PartitionService(db)
        memory_service = MemoryService(db)

        agent = await agent_service.register(project_id, "lock-agent", None, "role")
        agent_id = str(agent.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        memory = await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="semantic",
            visibility="agent_private",
            title="Lock Test",
            content="Original",
            tags=[],
            metadata={},
        )

        lock_manager = OptimisticLockManager(db)
        result = await lock_manager.acquire_lock(
            memory_id=str(memory.memory_id),
            expected_version=1,
            agent_id=agent_id,
        )

        assert result.success is True
        assert result.new_version == 2
        assert result.conflict is None

    @pytest.mark.asyncio
    async def test_acquire_lock_conflict(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        from core.aim.memories.models import MemoryService
        from core.aim.partitions.models import PartitionService

        agent_service = AgentService(db)
        partition_service = PartitionService(db)
        memory_service = MemoryService(db)

        agent = await agent_service.register(project_id, "conflict-lock-agent", None, "role")
        agent_id = str(agent.agent_id)
        private = await partition_service.get_private(project_id, agent_id)

        memory = await memory_service.create(
            project_id=project_id,
            partition_id=str(private.partition_id),
            owner_agent_id=agent_id,
            memory_type="semantic",
            visibility="agent_private",
            title="Conflict Lock",
            content="Original",
            tags=[],
            metadata={},
        )

        # First update succeeds
        lock_manager = OptimisticLockManager(db)
        result1 = await lock_manager.acquire_lock(
            memory_id=str(memory.memory_id),
            expected_version=1,
            agent_id=agent_id,
        )
        assert result1.success is True

        # Second attempt with stale version fails
        result2 = await lock_manager.acquire_lock(
            memory_id=str(memory.memory_id),
            expected_version=1,  # Stale - current is now 2
            agent_id=agent_id,
        )

        assert result2.success is False
        assert result2.conflict is not None
        assert isinstance(result2.conflict, VersionConflict)
        assert result2.conflict.expected_version == 1
        assert result2.conflict.actual_version == 2

    @pytest.mark.asyncio
    async def test_acquire_lock_nonexistent_memory(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService

        agent_service = AgentService(db)
        agent = await agent_service.register(project_id, "nonexist-agent", None, "role")
        agent_id = str(agent.agent_id)

        lock_manager = OptimisticLockManager(db)
        result = await lock_manager.acquire_lock(
            memory_id="00000000-0000-0000-0000-000000000000",
            expected_version=1,
            agent_id=agent_id,
        )

        assert result.success is False
        assert result.conflict is not None
        assert result.conflict.actual_version == 0