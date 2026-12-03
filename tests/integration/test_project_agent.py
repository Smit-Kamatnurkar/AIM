from __future__ import annotations

import pytest

from core.aim.agents.models import AgentService, AgentUpdate
from core.aim.partitions.models import PartitionService
from core.aim.projects.models import ProjectCreate, ProjectService, ProjectUpdate


class TestProjectOperations:
    @pytest.mark.asyncio
    async def test_create_project(self, registry_db):
        project_data = ProjectCreate(
            name="my-test-project",
            description="A test project"
        )
        project = await registry_db.create_project(project_data)

        assert project["project_id"] is not None
        assert project["name"] == "my-test-project"
        assert project["description"] == "A test project"
        assert project["status"] == "active"

    @pytest.mark.asyncio
    async def test_get_project(self, registry_db):
        project_data = ProjectCreate(name="get-test", description="Get test")
        created = await registry_db.create_project(project_data)

        retrieved = await registry_db.get_project(created["project_id"])
        assert retrieved is not None
        assert retrieved["project_id"] == created["project_id"]
        assert retrieved["name"] == "get-test"

    @pytest.mark.asyncio
    async def test_get_project_by_name(self, registry_db):
        project_data = ProjectCreate(name="by-name-test", description="By name test")
        await registry_db.create_project(project_data)

        retrieved = await registry_db.get_project_by_name("by-name-test")
        assert retrieved is not None
        assert retrieved["name"] == "by-name-test"

    @pytest.mark.asyncio
    async def test_list_projects(self, registry_db):
        await registry_db.create_project(ProjectCreate(name="list-1", description="List 1"))
        await registry_db.create_project(ProjectCreate(name="list-2", description="List 2"))

        projects = await registry_db.list_projects()
        assert len(projects) >= 2

        # Test with status filter
        active_projects = await registry_db.list_projects(status="active")
        assert all(p["status"] == "active" for p in active_projects)

    @pytest.mark.asyncio
    async def test_update_project(self, registry_db):
        project_data = ProjectCreate(name="update-test", description="Original")
        created = await registry_db.create_project(project_data)

        update = ProjectUpdate(description="Updated description")
        updated = await registry_db.update_project(created["project_id"], update)

        assert updated is not None
        assert updated["description"] == "Updated description"

    @pytest.mark.asyncio
    async def test_archive_project(self, registry_db):
        project_data = ProjectCreate(name="archive-test", description="To archive")
        created = await registry_db.create_project(project_data)

        success = await registry_db.archive_project(created["project_id"])
        assert success is True

        archived = await registry_db.get_project(created["project_id"])
        assert archived["status"] == "archived"

    @pytest.mark.asyncio
    async def test_delete_project(self, registry_db):
        project_data = ProjectCreate(name="delete-test", description="To delete")
        created = await registry_db.create_project(project_data)

        success = await registry_db.delete_project(created["project_id"])
        assert success is True

        deleted = await registry_db.get_project(created["project_id"])
        assert deleted["status"] == "deleted"


class TestProjectService:
    @pytest.mark.asyncio
    async def test_service_create(self, registry_db):
        service = ProjectService(registry_db)
        project = await service.create(ProjectCreate(name="service-test", description="Service test"))

        assert project.project_id is not None
        assert project.name == "service-test"
        assert project.status == "active"

    @pytest.mark.asyncio
    async def test_service_get(self, registry_db):
        service = ProjectService(registry_db)
        created = await service.create(ProjectCreate(name="service-get", description="Get"))

        retrieved = await service.get(str(created.project_id))
        assert retrieved is not None
        assert retrieved.project_id == created.project_id

    @pytest.mark.asyncio
    async def test_service_list(self, registry_db):
        service = ProjectService(registry_db)
        await service.create(ProjectCreate(name="list-a", description="A"))
        await service.create(ProjectCreate(name="list-b", description="B"))

        result = await service.list()
        assert result.meta["total"] >= 2
        assert len(result.data) >= 2

    @pytest.mark.asyncio
    async def test_service_archive(self, registry_db):
        service = ProjectService(registry_db)
        created = await service.create(ProjectCreate(name="archive-service", description="Archive"))

        success = await service.archive(str(created.project_id))
        assert success is True

        archived = await service.get(str(created.project_id))
        assert archived.status == "archived"


class TestAgentOperations:
    @pytest.mark.asyncio
    async def test_register_agent(self, project_db):
        db, project_id = project_db
        service = AgentService(db)

        result = await service.register(
            project_id=project_id,
            name="test-agent",
            description="A test agent",
            role="coder"
        )

        assert result.agent_id is not None
        assert result.name == "test-agent"
        assert result.role == "coder"
        assert result.credential is not None
        assert result.credential.startswith("aim_")
        assert result.status == "active"

    @pytest.mark.asyncio
    async def test_register_duplicate_agent_fails(self, project_db):
        db, project_id = project_db
        service = AgentService(db)

        await service.register(project_id, "dup-agent", None, "role")

        with pytest.raises(Exception) as exc_info:
            await service.register(project_id, "dup-agent", None, "role")

        assert "already exists" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_get_agent(self, project_db):
        db, project_id = project_db
        service = AgentService(db)

        result = await service.register(project_id, "get-agent", None, "role")
        retrieved = await service.get(project_id, str(result.agent_id))

        assert retrieved is not None
        assert retrieved.agent_id == result.agent_id
        assert retrieved.name == "get-agent"

    @pytest.mark.asyncio
    async def test_list_agents(self, project_db):
        db, project_id = project_db
        service = AgentService(db)

        await service.register(project_id, "list-1", None, "role1")
        await service.register(project_id, "list-2", None, "role2")

        result = await service.list(project_id)
        assert result.meta["total"] >= 2
        assert len(result.data) >= 2

    @pytest.mark.asyncio
    async def test_update_agent(self, project_db):
        db, project_id = project_db
        service = AgentService(db)

        result = await service.register(project_id, "update-agent", "Original", "role")
        update = AgentUpdate(description="Updated", role="new-role")
        updated = await service.update(project_id, str(result.agent_id), update)

        assert updated is not None
        assert updated.description == "Updated"
        assert updated.role == "new-role"

    @pytest.mark.asyncio
    async def test_suspend_and_activate_agent(self, project_db):
        db, project_id = project_db
        service = AgentService(db)

        result = await service.register(project_id, "suspend-agent", None, "role")

        # Suspend
        success = await service.suspend(project_id, str(result.agent_id))
        assert success is True

        suspended = await service.get(project_id, str(result.agent_id))
        assert suspended.status == "suspended"

        # Activate
        success = await service.activate(project_id, str(result.agent_id))
        assert success is True

        activated = await service.get(project_id, str(result.agent_id))
        assert activated.status == "active"

    @pytest.mark.asyncio
    async def test_rotate_credential(self, project_db):
        db, project_id = project_db
        service = AgentService(db)

        result = await service.register(project_id, "rotate-agent", None, "role")
        old_credential = result.credential

        new_credential = await service.rotate_credential(project_id, str(result.agent_id))
        assert new_credential is not None
        assert new_credential != old_credential
        assert new_credential.startswith("aim_")

    @pytest.mark.asyncio
    async def test_authenticate_agent(self, project_db):
        db, project_id = project_db
        service = AgentService(db)

        result = await service.register(project_id, "auth-agent", None, "role")
        credential = result.credential

        # Authenticate with valid credential
        authenticated = await service.authenticate(project_id, credential)
        assert authenticated is not None
        assert authenticated["agent_id"] == str(result.agent_id)

        # Authenticate with invalid credential
        invalid = await service.authenticate(project_id, "aim_invalid_credential")
        assert invalid is None


class TestPartitionOperations:
    @pytest.mark.asyncio
    async def test_create_private_partition(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)

        # Register agent first (creates private partition)
        result = await agent_service.register(project_id, "partition-agent", None, "role")
        partition_service = PartitionService(db)

        private = await partition_service.get_private(project_id, str(result.agent_id))
        assert private is not None
        assert private.partition_type == "agent_private"
        assert private.visibility == "agent_private"
        assert str(private.owner_agent_id) == str(result.agent_id)

    @pytest.mark.asyncio
    async def test_create_shared_partition(self, project_db):
        db, project_id = project_db
        partition_service = PartitionService(db)

        # Shared partition is created on demand or via ensure_default_partitions
        shared = await partition_service.create_shared_partition(project_id)
        assert shared is not None
        assert shared.partition_type == "project_shared"
        assert shared.visibility == "project_shared"
        assert shared.owner_agent_id is None

        # Now get_shared should work
        shared2 = await partition_service.get_shared(project_id)
        assert shared2 is not None
        assert shared2.partition_id == shared.partition_id

    @pytest.mark.asyncio
    async def test_ensure_default_partitions(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)
        partition_service = PartitionService(db)

        result = await agent_service.register(project_id, "ensure-agent", None, "role")
        private, shared = await partition_service.ensure_default_partitions(project_id, str(result.agent_id))

        assert private is not None
        assert shared is not None
        assert private.partition_type == "agent_private"
        assert shared.partition_type == "project_shared"

    @pytest.mark.asyncio
    async def test_list_partitions(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)
        partition_service = PartitionService(db)

        await agent_service.register(project_id, "list-part-agent", None, "role")
        result = await partition_service.list(project_id)

        assert result.meta["total"] >= 2  # private + shared
        assert len(result.data) >= 2
