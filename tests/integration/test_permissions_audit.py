from __future__ import annotations

import pytest

from core.aim.permissions import Capability, PermissionService
from core.aim.audit import AuditEventResult, AuditService, AuditEventCreate


class TestPermissions:
    @pytest.mark.asyncio
    async def test_grant_access_partition(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)

        # Create two agents
        agent1 = await agent_service.register(project_id, "perm-agent1", None, "role")
        agent2 = await agent_service.register(project_id, "perm-agent2", None, "role")

        perm_service = PermissionService(db)

        # Grant agent2 read access to agent1's private partition
        private = await agent_service.partition_service.get_private(project_id, str(agent1.agent_id))
        assert private is not None

        policy = await perm_service.grant_access(
            project_id=project_id,
            actor_id=str(agent1.agent_id),
            agent_id=str(agent2.agent_id),
            partition_id=str(private.partition_id),
            capabilities=[Capability.READ],
        )

        assert policy.policy_id is not None
        assert policy.agent_id == str(agent2.agent_id)
        assert policy.partition_id == str(private.partition_id)
        assert Capability.READ in policy.capabilities

    @pytest.mark.asyncio
    async def test_grant_access_project_wide(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)

        agent1 = await agent_service.register(project_id, "admin-agent", None, "admin")
        agent2 = await agent_service.register(project_id, "user-agent", None, "user")

        perm_service = PermissionService(db)

        # Grant project-wide admin access
        policy = await perm_service.grant_access(
            project_id=project_id,
            actor_id=str(agent1.agent_id),
            agent_id=str(agent2.agent_id),
            partition_id=None,  # Project-wide
            capabilities=[Capability.ADMINISTER, Capability.READ, Capability.WRITE],
        )

        assert policy.partition_id is None
        assert Capability.ADMINISTER in policy.capabilities

    @pytest.mark.asyncio
    async def test_check_permission_partition(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)

        agent1 = await agent_service.register(project_id, "check-agent1", None, "role")
        agent2 = await agent_service.register(project_id, "check-agent2", None, "role")

        perm_service = PermissionService(db)
        private = await agent_service.partition_service.get_private(project_id, str(agent1.agent_id))

        # Grant read access
        await perm_service.grant_access(
            project_id=project_id,
            actor_id=str(agent1.agent_id),
            agent_id=str(agent2.agent_id),
            partition_id=str(private.partition_id),
            capabilities=[Capability.READ],
        )

        # Check permission
        has_read = await perm_service.check_permission(
            project_id=project_id,
            agent_id=str(agent2.agent_id),
            partition_id=str(private.partition_id),
            required_capability=Capability.READ,
        )
        assert has_read is True

        # Check write permission (should be false)
        has_write = await perm_service.check_permission(
            project_id=project_id,
            agent_id=str(agent2.agent_id),
            partition_id=str(private.partition_id),
            required_capability=Capability.WRITE,
        )
        assert has_write is False

    @pytest.mark.asyncio
    async def test_check_permission_project_wide(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)

        agent1 = await agent_service.register(project_id, "pw-agent1", None, "role")
        agent2 = await agent_service.register(project_id, "pw-agent2", None, "role")

        perm_service = PermissionService(db)

        # Grant project-wide read
        await perm_service.grant_access(
            project_id=project_id,
            actor_id=str(agent1.agent_id),
            agent_id=str(agent2.agent_id),
            partition_id=None,
            capabilities=[Capability.READ],
        )

        # Check permission on a partition (should inherit project-wide)
        private = await agent_service.partition_service.get_private(project_id, str(agent1.agent_id))
        has_read = await perm_service.check_permission(
            project_id=project_id,
            agent_id=str(agent2.agent_id),
            partition_id=str(private.partition_id),
            required_capability=Capability.READ,
        )
        assert has_read is True

    @pytest.mark.asyncio
    async def test_update_policy(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)

        agent1 = await agent_service.register(project_id, "update-agent1", None, "role")
        agent2 = await agent_service.register(project_id, "update-agent2", None, "role")

        perm_service = PermissionService(db)
        private = await agent_service.partition_service.get_private(project_id, str(agent1.agent_id))

        # Grant read only
        await perm_service.grant_access(
            project_id=project_id,
            actor_id=str(agent1.agent_id),
            agent_id=str(agent2.agent_id),
            partition_id=str(private.partition_id),
            capabilities=[Capability.READ],
        )

        # Update to include write
        updated = await perm_service.update_policy(
            project_id=project_id,
            agent_id=str(agent2.agent_id),
            partition_id=str(private.partition_id),
            capabilities=[Capability.READ, Capability.WRITE],
        )

        assert updated is not None
        assert Capability.WRITE in updated.capabilities

    @pytest.mark.asyncio
    async def test_revoke_access(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)

        agent1 = await agent_service.register(project_id, "revoke-agent1", None, "role")
        agent2 = await agent_service.register(project_id, "revoke-agent2", None, "role")

        perm_service = PermissionService(db)
        private = await agent_service.partition_service.get_private(project_id, str(agent1.agent_id))

        # Grant access
        await perm_service.grant_access(
            project_id=project_id,
            actor_id=str(agent1.agent_id),
            agent_id=str(agent2.agent_id),
            partition_id=str(private.partition_id),
            capabilities=[Capability.READ],
        )

        # Revoke access
        success = await perm_service.revoke_access(
            project_id=project_id,
            agent_id=str(agent2.agent_id),
            partition_id=str(private.partition_id),
        )
        assert success is True

        # Check permission is revoked
        has_read = await perm_service.check_permission(
            project_id=project_id,
            agent_id=str(agent2.agent_id),
            partition_id=str(private.partition_id),
            required_capability=Capability.READ,
        )
        assert has_read is False


class TestAudit:
    @pytest.mark.asyncio
    async def test_record_event(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)

        agent = await agent_service.register(project_id, "audit-agent", None, "role")
        agent_id = str(agent.agent_id)

        audit_service = AuditService(db, enable_hash_chain=True)

        event = await audit_service.record_event(AuditEventCreate(
            project_id=project_id,
            actor_id=agent_id,
            operation="memory_create",
            target_type="memory",
            target_id="test-memory-id",
            result=AuditEventResult.SUCCESS,
            request_metadata={"source": "test"},
            response_metadata={"memory_id": "test-memory-id"},
        ))

        assert event.event_id is not None
        assert event.sequence_number == 1
        assert event.previous_hash is None
        assert event.event_hash is not None
        assert len(event.event_hash) == 64  # SHA-256 hex

    @pytest.mark.asyncio
    async def test_record_multiple_events_chain(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)

        agent = await agent_service.register(project_id, "chain-agent", None, "role")
        agent_id = str(agent.agent_id)

        audit_service = AuditService(db, enable_hash_chain=True)

        # Record first event
        event1 = await audit_service.record_event(AuditEventCreate(
            project_id=project_id,
            actor_id=agent_id,
            operation="memory_create",
            target_type="memory",
            target_id="mem-1",
            result=AuditEventResult.SUCCESS,
        ))

        # Record second event
        event2 = await audit_service.record_event(AuditEventCreate(
            project_id=project_id,
            actor_id=agent_id,
            operation="memory_update",
            target_type="memory",
            target_id="mem-1",
            result=AuditEventResult.SUCCESS,
        ))

        assert event2.sequence_number == 2
        assert event2.previous_hash == event1.event_hash

        # Record third event
        event3 = await audit_service.record_event(AuditEventCreate(
            project_id=project_id,
            actor_id=agent_id,
            operation="memory_delete",
            target_type="memory",
            target_id="mem-1",
            result=AuditEventResult.SUCCESS,
        ))

        assert event3.sequence_number == 3
        assert event3.previous_hash == event2.event_hash

    @pytest.mark.asyncio
    async def test_verify_integrity(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)

        agent = await agent_service.register(project_id, "verify-agent", None, "role")
        agent_id = str(agent.agent_id)

        audit_service = AuditService(db, enable_hash_chain=True)

        # Record several events
        for i in range(5):
            await audit_service.record_event(AuditEventCreate(
                project_id=project_id,
                actor_id=agent_id,
                operation=f"operation_{i}",
                target_type="memory",
                target_id=f"mem-{i}",
                result=AuditEventResult.SUCCESS,
            ))

        # Verify integrity
        valid, errors = await audit_service.verify_integrity(project_id)
        assert valid is True
        assert len(errors) == 0

    @pytest.mark.asyncio
    async def test_query_events(self, project_db):
        db, project_id = project_db
        from core.aim.agents.models import AgentService
        agent_service = AgentService(db)

        agent = await agent_service.register(project_id, "query-agent", None, "role")
        agent_id = str(agent.agent_id)

        audit_service = AuditService(db, enable_hash_chain=True)

        # Record events with different operations
        await audit_service.record_event(AuditEventCreate(
            project_id=project_id,
            actor_id=agent_id,
            operation="memory_create",
            target_type="memory",
            target_id="mem-1",
            result=AuditEventResult.SUCCESS,
        ))
        await audit_service.record_event(AuditEventCreate(
            project_id=project_id,
            actor_id=agent_id,
            operation="memory_update",
            target_type="memory",
            target_id="mem-1",
            result=AuditEventResult.SUCCESS,
        ))
        await audit_service.record_event(AuditEventCreate(
            project_id=project_id,
            actor_id=agent_id,
            operation="memory_create",
            target_type="memory",
            target_id="mem-2",
            result=AuditEventResult.FAILURE,
        ))

        # Query all events
        events = await audit_service.get_events(project_id, limit=10)
        assert len(events) == 3

        # Query by actor
        events = await audit_service.get_events(project_id, actor_id=agent_id, limit=10)
        assert len(events) == 3

        # Query by result (filter in Python since API doesn't support it yet)
        events = await audit_service.get_events(project_id, limit=10)
        success_events = [e for e in events if e.result == AuditEventResult.SUCCESS]
        failure_events = [e for e in events if e.result == AuditEventResult.FAILURE]
        assert len(success_events) >= 2
        assert len(failure_events) >= 1