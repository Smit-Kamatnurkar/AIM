from __future__ import annotations

import hashlib
import json
import uuid
from enum import Enum
from typing import TYPE_CHECKING, Any, Optional

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from core.aim.storage.project_db import ProjectDatabase


class AuditEventResult(str, Enum):
    """Result of an audited operation."""
    SUCCESS = "success"
    FAILURE = "failure"
    DENIED = "denied"


class AuditEventBase(BaseModel):
    """Base audit event model."""
    project_id: str
    actor_id: str
    operation: str
    target_type: str
    target_id: str
    result: AuditEventResult
    expected_version: int | None = None
    actual_version: int | None = None
    error_message: str | None = None
    request_metadata: dict[str, Any] = Field(default_factory=dict)
    response_metadata: dict[str, Any] = Field(default_factory=dict)
    correlation_id: str | None = None


class AuditEventCreate(AuditEventBase):
    """Request to create an audit event."""
    pass


class AuditEvent(AuditEventBase):
    """Audit event with system-generated fields."""
    event_id: str
    timestamp: str
    previous_hash: str | None = None
    event_hash: str
    sequence_number: int


class AuditService:
    """Service for recording and verifying audit events with hash chain integrity."""

    def __init__(self, project_db: ProjectDatabase, enable_hash_chain: bool = False) -> None:
        self.db = project_db
        self.enable_hash_chain = enable_hash_chain

    async def record_event(self, event: AuditEventCreate) -> AuditEvent:
        """Record an audit event with hash chain integrity."""
        from core.aim.utils import utc_now

        event_id = str(uuid.uuid4())
        now = utc_now()

        # Get the previous event's hash for chaining
        previous_hash = None
        sequence_number = 1

        if self.enable_hash_chain:
            last_event = await self._get_last_event(event.project_id)
            if last_event:
                previous_hash = last_event.event_hash
                sequence_number = last_event.sequence_number + 1

        # Compute event hash
        event_hash = self._compute_hash(
            event_id=event_id,
            previous_hash=previous_hash or "",
            sequence_number=sequence_number,
            project_id=event.project_id,
            actor_id=event.actor_id,
            operation=event.operation,
            target_type=event.target_type,
            target_id=event.target_id,
            result=event.result.value,
            timestamp=now,
            request_metadata=event.request_metadata,
            response_metadata=event.response_metadata,
        )

        await self.db.execute(
            """
            INSERT INTO audit_events (event_id, project_id, actor_id, operation,
                                     target_type, target_id, result, expected_version,
                                     actual_version, error_message, request_metadata,
                                     response_metadata, timestamp, correlation_id,
                                     previous_hash, event_hash, sequence_number)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event_id,
                event.project_id,
                event.actor_id,
                event.operation,
                event.target_type,
                event.target_id,
                event.result.value,
                event.expected_version,
                event.actual_version,
                event.error_message,
                json.dumps(event.request_metadata),
                json.dumps(event.response_metadata),
                now,
                event.correlation_id,
                previous_hash,
                event_hash,
                sequence_number,
            ),
        )

        return AuditEvent(
            event_id=event_id,
            project_id=event.project_id,
            actor_id=event.actor_id,
            operation=event.operation,
            target_type=event.target_type,
            target_id=event.target_id,
            result=event.result,
            expected_version=event.expected_version,
            actual_version=event.actual_version,
            error_message=event.error_message,
            request_metadata=event.request_metadata,
            response_metadata=event.response_metadata,
            correlation_id=event.correlation_id,
            timestamp=now,
            previous_hash=previous_hash,
            event_hash=event_hash,
            sequence_number=sequence_number,
        )

    def _compute_hash(
        self,
        event_id: str,
        previous_hash: str,
        sequence_number: int,
        project_id: str,
        actor_id: str,
        operation: str,
        target_type: str,
        target_id: str,
        result: str,
        timestamp: str,
        request_metadata: dict[str, Any],
        response_metadata: dict[str, Any],
    ) -> str:
        """Compute SHA-256 hash of event for integrity chain."""
        canonical = (
            f"{event_id}|{previous_hash}|{sequence_number}|{project_id}|"
            f"{actor_id}|{operation}|{target_type}|{target_id}|{result}|{timestamp}|"
            f"{json.dumps(request_metadata, sort_keys=True)}|"
            f"{json.dumps(response_metadata, sort_keys=True)}"
        )
        return hashlib.sha256(canonical.encode()).hexdigest()

    async def _get_last_event(self, project_id: str) -> Optional[AuditEvent]:
        """Get the most recent audit event for a project."""
        row = await self.db.fetchone(
            """
            SELECT event_id, project_id, actor_id, operation, target_type, target_id,
                   result, expected_version, actual_version, error_message,
                   request_metadata, response_metadata, timestamp, correlation_id,
                   previous_hash, event_hash, sequence_number
            FROM audit_events
            WHERE project_id = ?
            ORDER BY sequence_number DESC
            LIMIT 1
            """,
            (project_id,),
        )
        if not row:
            return None

        data = dict(row)
        data["result"] = AuditEventResult(data["result"])
        data["request_metadata"] = json.loads(data["request_metadata"] or "{}")
        data["response_metadata"] = json.loads(data["response_metadata"] or "{}")
        return AuditEvent(**data)

    async def get_events(
        self,
        project_id: str,
        actor_id: str | None = None,
        target_type: str | None = None,
        target_id: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AuditEvent]:
        """Query audit events with filters."""
        query = """
            SELECT event_id, project_id, actor_id, operation, target_type, target_id,
                   result, expected_version, actual_version, error_message,
                   request_metadata, response_metadata, timestamp, correlation_id,
                   previous_hash, event_hash, sequence_number
            FROM audit_events
            WHERE project_id = ?
        """
        params: list[str | int] = [project_id]

        if actor_id:
            query += " AND actor_id = ?"
            params.append(actor_id)

        if target_type:
            query += " AND target_type = ?"
            params.append(target_type)

        if target_id:
            query += " AND target_id = ?"
            params.append(target_id)

        query += " ORDER BY sequence_number DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        rows = await self.db.fetchall(query, tuple(params))
        results = []
        for row in rows:
            data = dict(row)
            data["result"] = AuditEventResult(data["result"])
            data["request_metadata"] = json.loads(data["request_metadata"] or "{}")
            data["response_metadata"] = json.loads(data["response_metadata"] or "{}")
            results.append(AuditEvent(**data))
        return results

    async def verify_integrity(self, project_id: str) -> tuple[bool, list[str]]:
        """Verify hash chain integrity for a project's audit events."""
        # Get events in ascending order (oldest first) for proper chain verification
        events = await self.get_events(project_id, limit=10000, offset=0)
        events = list(reversed(events))  # Now oldest first
        errors = []

        if not events:
            return True, []

        prev_hash = None
        for event in events:
            # Verify event hash
            expected_hash = self._compute_hash(
                event_id=event.event_id,
                previous_hash=event.previous_hash or "",
                sequence_number=event.sequence_number,
                project_id=event.project_id,
                actor_id=event.actor_id,
                operation=event.operation,
                target_type=event.target_type,
                target_id=event.target_id,
                result=event.result.value,
                timestamp=event.timestamp,
                request_metadata=event.request_metadata,
                response_metadata=event.response_metadata,
            )

            if event.event_hash != expected_hash:
                errors.append(f"Event {event.event_id} (seq {event.sequence_number}): hash mismatch")

            # Verify chain linkage
            if prev_hash is not None and event.previous_hash != prev_hash:
                errors.append(f"Event {event.event_id} (seq {event.sequence_number}): broken chain linkage")

            prev_hash = event.event_hash

        # Verify sequence numbers are contiguous (1, 2, 3, ...)
        expected_seq = 1
        for event in events:
            if event.sequence_number != expected_seq:
                errors.append(f"Sequence gap at {event.event_id}: expected {expected_seq}, got {event.sequence_number}")
            expected_seq += 1

        return len(errors) == 0, errors


async def get_audit_service(project_id: str, enable_hash_chain: bool = False) -> AuditService:
    """Dependency injection for FastAPI."""
    from core.aim.storage import get_project_pool_manager
    from core.aim.storage.project_db import ProjectDatabase

    manager = get_project_pool_manager()
    pool = await manager.get_pool(project_id)
    project_db = ProjectDatabase(project_id)
    project_db._pool = pool
    await project_db.initialize()
    return AuditService(project_db, enable_hash_chain=enable_hash_chain)