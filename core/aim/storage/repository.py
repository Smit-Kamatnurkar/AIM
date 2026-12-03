from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any, TypeVar

import aiosqlite

from core.aim.storage.project_db import ProjectDatabase

if TYPE_CHECKING:
    pass

T = TypeVar("T")


class RepositoryError(Exception):
    """Base exception for repository errors."""

    pass


class NotFoundError(RepositoryError):
    """Entity not found."""

    pass


class ConflictError(RepositoryError):
    """Optimistic concurrency conflict."""

    pass


class ConstraintError(RepositoryError):
    """Database constraint violation."""

    pass


class BaseRepository[T](ABC):
    """Base repository with common CRUD operations."""

    def __init__(self, db: ProjectDatabase) -> None:
        self.db = db

    @property
    @abstractmethod
    def table_name(self) -> str:
        """Table name for this repository."""

    @property
    @abstractmethod
    def id_column(self) -> str:
        """Primary key column name."""

    @staticmethod
    def _row_to_dict(row: aiosqlite.Row) -> dict[str, Any] | None:
        """Convert sqlite row to dict."""
        return dict(row) if row else None

    async def get_by_id(self, entity_id: str) -> T | None:
        """Get entity by ID."""
        query = f"SELECT * FROM {self.table_name} WHERE {self.id_column} = ?"
        row = await self.db.fetchone(query, (entity_id,))
        return self._map_row(row) if row else None

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[T]:
        """List all entities."""
        query = f"SELECT * FROM {self.table_name} LIMIT ? OFFSET ?"
        rows = await self.db.fetchall(query, (limit, offset))
        return [self._map_row(row) for row in rows]

    async def count_all(self) -> int:
        """Count all entities."""
        query = f"SELECT COUNT(*) FROM {self.table_name}"
        row = await self.db.fetchone(query)
        return row[0] if row else 0

    async def delete(self, entity_id: str) -> bool:
        """Delete entity by ID."""
        query = f"DELETE FROM {self.table_name} WHERE {self.id_column} = ?"
        cursor = await self.db.execute(query, (entity_id,))
        return cursor.rowcount > 0

    @abstractmethod
    def _map_row(self, row: aiosqlite.Row) -> T:
        """Map database row to entity."""

    @abstractmethod
    async def create(self, entity: T) -> T:
        """Create new entity."""

    @abstractmethod
    async def update(self, entity: T) -> T:
        """Update existing entity."""


class TransactionManager:
    """Manages database transactions with retry logic."""

    def __init__(self, db: ProjectDatabase, max_retries: int = 3, base_delay_ms: int = 50) -> None:
        self.db = db
        self.max_retries = max_retries
        self.base_delay_ms = base_delay_ms

    @asynccontextmanager
    async def transaction(self) -> AsyncGenerator[aiosqlite.Connection, None]:
        """Execute a transaction with automatic retry on busy."""
        pool = await self.db._get_pool()
        attempt = 0

        while True:
            async with pool.acquire() as conn:
                try:
                    await conn.execute("BEGIN IMMEDIATE TRANSACTION")
                    yield conn
                    await conn.commit()
                except aiosqlite.OperationalError as e:
                    await conn.rollback()
                    if "database is locked" in str(e) or "SQLITE_BUSY" in str(e):
                        attempt += 1
                        if attempt >= self.max_retries:
                            msg = f"Transaction failed after {self.max_retries} retries: {e}"
                            raise RepositoryError(msg) from e
                        delay = self.base_delay_ms * (2 ** (attempt - 1)) / 1000
                        await asyncio.sleep(delay)
                        continue
                    raise RepositoryError(f"Transaction error: {e}") from e
                except Exception:
                    await conn.rollback()
                    raise
                else:
                    return

    async def execute_in_transaction(
        self, operations: list[Callable[[aiosqlite.Connection], Awaitable[Any]]]
    ) -> list[Any]:
        """Execute multiple operations in a single transaction."""
        results = []
        async with self.transaction() as conn:
            for op in operations:
                result = await op(conn)
                results.append(result)
        return results
