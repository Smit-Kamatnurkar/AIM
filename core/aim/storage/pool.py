from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

import aiosqlite

from core.aim.storage.config import get_settings

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class PoolConfig:
    """Configuration for connection pool."""
    db_path: str | Path
    pool_size: int = 5
    max_pool_size: int = 10
    pool_recycle_seconds: int = 3600
    wal_mode: bool = True
    foreign_keys: bool = True
    busy_timeout_ms: int = 5000
    synchronous: str = "NORMAL"
    wal_autocheckpoint: int = 1000


class ConnectionPool:
    """Async SQLite connection pool with WAL mode support."""

    def __init__(self, config: PoolConfig) -> None:
        self.config = config
        self.db_path = Path(config.db_path).expanduser()

        self._pool: asyncio.Queue[aiosqlite.Connection] = asyncio.Queue(
            maxsize=config.max_pool_size
        )
        self._created = 0
        self._lock = asyncio.Lock()
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize the pool with minimum connections."""
        if self._initialized:
            return

        async with self._lock:
            if self._initialized:
                return

            self.db_path.parent.mkdir(parents=True, exist_ok=True)

            # Initialize database with WAL mode once
            await self._initialize_database()

            for _ in range(self.config.pool_size):
                conn = await self._create_connection()
                self._pool.put_nowait(conn)

            self._initialized = True
            logger.info(
                "Connection pool initialized",
                extra={
                    "db_path": str(self.db_path),
                    "pool_size": self.config.pool_size,
                    "max_pool_size": self.config.max_pool_size,
                },
            )

    async def _initialize_database(self) -> None:
        """One-time database initialization with WAL mode."""
        conn = await aiosqlite.connect(
            self.db_path,
            timeout=self.config.busy_timeout_ms / 1000,
            isolation_level=None,
        )
        conn.row_factory = aiosqlite.Row
        try:
            fk = "ON" if self.config.foreign_keys else "OFF"
            await conn.execute(f"PRAGMA foreign_keys = {fk}")
            await conn.execute(f"PRAGMA synchronous = {self.config.synchronous}")
            await conn.execute(f"PRAGMA busy_timeout = {self.config.busy_timeout_ms}")
            await conn.execute(f"PRAGMA wal_autocheckpoint = {self.config.wal_autocheckpoint}")
            if self.config.wal_mode:
                await conn.execute("PRAGMA journal_mode = WAL")
            await conn.commit()
        finally:
            await conn.close()

    async def _create_connection(self) -> aiosqlite.Connection:
        """Create a new database connection (PRAGMAs already set during init)."""
        conn = await aiosqlite.connect(
            self.db_path,
            timeout=self.config.busy_timeout_ms / 1000,
            isolation_level=None,
        )
        conn.row_factory = aiosqlite.Row
        self._created += 1
        return conn

    @asynccontextmanager
    async def acquire(self) -> AsyncGenerator[aiosqlite.Connection, None]:
        """Acquire a connection from the pool."""
        if not self._initialized:
            await self.initialize()

        try:
            conn = self._pool.get_nowait()
        except asyncio.QueueEmpty:
            if self._created < self.config.max_pool_size:
                conn = await self._create_connection()
            else:
                conn = await asyncio.wait_for(self._pool.get(), timeout=10.0)

        try:
            yield conn
        finally:
            try:
                self._pool.put_nowait(conn)
            except asyncio.QueueFull:
                await conn.close()
                self._created -= 1

    async def close(self) -> None:
        """Close all connections in the pool."""
        while not self._pool.empty():
            try:
                conn = self._pool.get_nowait()
                await conn.close()
                self._created -= 1
            except asyncio.QueueEmpty:
                break

        self._initialized = False
        logger.info("Connection pool closed", extra={"db_path": str(self.db_path)})

    @property
    def size(self) -> int:
        return self._pool.qsize()

    @property
    def created(self) -> int:
        return self._created


class RegistryPool:
    """Singleton registry database connection pool."""

    _instance: RegistryPool | None = None
    _lock = asyncio.Lock()

    def __new__(cls) -> RegistryPool:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        if not hasattr(self, "_pool"):
            settings = get_settings()
            config = PoolConfig(
                db_path=settings.database.registry_path,
                pool_size=settings.database.registry_pool_size,
                max_pool_size=settings.database.registry_pool_size,
                pool_recycle_seconds=settings.database.pool_recycle_seconds,
                wal_mode=settings.database.wal_mode,
                foreign_keys=settings.database.foreign_keys,
                busy_timeout_ms=settings.database.busy_timeout_ms,
                synchronous=settings.database.synchronous,
                wal_autocheckpoint=settings.database.wal_autocheckpoint,
            )
            self._pool = ConnectionPool(config)

    @property
    def pool(self) -> ConnectionPool:
        return self._pool

    @classmethod
    async def initialize(cls) -> None:
        instance = cls()
        await instance._pool.initialize()

    @classmethod
    async def close(cls) -> None:
        if cls._instance:
            await cls._instance._pool.close()
            cls._instance = None


class ProjectPoolManager:
    """Manages connection pools for project databases with LRU eviction."""

    def __init__(self, projects_dir: str | Path, max_pools: int = 10) -> None:
        self.projects_dir = Path(projects_dir).expanduser()
        self.max_pools = max_pools
        self._pools: dict[str, ConnectionPool] = {}
        self._access_order: list[str] = []
        self._lock = asyncio.Lock()

    @staticmethod
    def _create_pool_config(project_db_path: Path) -> PoolConfig:
        """Create pool configuration from settings."""
        settings = get_settings()
        return PoolConfig(
            db_path=project_db_path,
            pool_size=settings.database.project_pool_size,
            max_pool_size=settings.database.project_pool_max,
            pool_recycle_seconds=settings.database.pool_recycle_seconds,
            wal_mode=settings.database.wal_mode,
            foreign_keys=settings.database.foreign_keys,
            busy_timeout_ms=settings.database.busy_timeout_ms,
            synchronous=settings.database.synchronous,
            wal_autocheckpoint=settings.database.wal_autocheckpoint,
        )

    async def get_pool(self, project_id: str) -> ConnectionPool:
        """Get or create a connection pool for a project."""
        async with self._lock:
            if project_id in self._pools:
                self._access_order.remove(project_id)
                self._access_order.append(project_id)
                return self._pools[project_id]

            if len(self._pools) >= self.max_pools:
                await self._evict_lru()

            project_db_path = self.projects_dir / project_id / "memory.db"
            config = self._create_pool_config(project_db_path)
            pool = ConnectionPool(config)
            await pool.initialize()

            self._pools[project_id] = pool
            self._access_order.append(project_id)
            return pool

    async def _evict_lru(self) -> None:
        """Evict the least recently used pool."""
        if not self._access_order:
            return

        lru_project = self._access_order.pop(0)
        pool = self._pools.pop(lru_project)
        await pool.close()
        logger.info("Evicted project pool", extra={"project_id": lru_project})

    async def close_all(self) -> None:
        """Close all project pools."""
        async with self._lock:
            for pool in self._pools.values():
                await pool.close()
            self._pools.clear()
            self._access_order.clear()

    async def close_project(self, project_id: str) -> None:
        """Close a specific project pool."""
        async with self._lock:
            if project_id in self._pools:
                pool = self._pools.pop(project_id)
                self._access_order.remove(project_id)
                await pool.close()


class _ProjectPoolManagerHolder:
    """Module-level singleton holder for ProjectPoolManager."""
    instance: ProjectPoolManager | None = None


def get_project_pool_manager() -> ProjectPoolManager:
    if _ProjectPoolManagerHolder.instance is None:
        settings = get_settings()
        _ProjectPoolManagerHolder.instance = ProjectPoolManager(
            projects_dir=settings.database.projects_dir,
            max_pools=settings.database.project_pool_max,
        )
    return _ProjectPoolManagerHolder.instance


async def initialize_storage() -> None:
    """Initialize all storage pools."""
    await RegistryPool.initialize()


async def close_storage() -> None:
    """Close all storage pools."""
    await RegistryPool.close()
    manager = get_project_pool_manager()
    await manager.close_all()
