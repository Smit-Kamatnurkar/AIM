from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path

import pytest
import pytest_asyncio

from core.aim.storage.config import AppSettings, DatabaseSettings, SecuritySettings, Settings
from core.aim.storage.pool import (
    RegistryPool,
    _ProjectPoolManagerHolder,
    close_storage,
)
from core.aim.storage.project_db import ProjectDatabase
from core.aim.storage.registry import RegistryDatabase


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test databases."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def test_settings(temp_dir):
    """Create test settings with temp directory."""
    return Settings(
        app=AppSettings(data_dir=str(temp_dir / "aim")),
        database=DatabaseSettings(
            registry_path=str(temp_dir / "aim" / "registry" / "registry.db"),
            projects_dir=str(temp_dir / "aim" / "projects"),
            wal_mode=True,
            foreign_keys=True,
            busy_timeout_ms=5000,
            synchronous="NORMAL",
            wal_autocheckpoint=1000,
            registry_pool_size=2,
            project_pool_size=2,
            project_pool_max=5,
        ),
        security=SecuritySettings(
            api_key_prefix="aim_",
            api_key_entropy_bits=256,
        ),
    )


@pytest_asyncio.fixture
async def registry_db(test_settings):
    """Create and initialize a test registry database."""
    # Override the global settings
    import core.aim.storage.config as config_module
    original_settings = config_module._settings
    config_module._settings = test_settings
    test_settings.expand_paths()

    # Initialize registry pool
    await RegistryPool.initialize()

    # Create registry database
    db = RegistryDatabase()
    await db.initialize()

    yield db

    # Cleanup
    await RegistryPool.close()
    config_module._settings = original_settings


@pytest_asyncio.fixture
async def project_db(test_settings, registry_db):
    """Create a test project and return its database."""
    # Create a test project
    from core.aim.projects.models import ProjectCreate
    project = await registry_db.create_project(ProjectCreate(
        name="test-project",
        description="Test project"
    ))

    # Initialize project pool manager with test settings
    import core.aim.storage.config as config_module
    config_module._settings = test_settings

    # Reset the pool manager
    _ProjectPoolManagerHolder.instance = None

    # Create project database
    db = ProjectDatabase(project["project_id"])
    await db.initialize()

    yield db, project["project_id"]

    # Cleanup
    await close_storage()
    _ProjectPoolManagerHolder.instance = None
