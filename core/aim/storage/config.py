from __future__ import annotations

import os
import sys
from pathlib import Path

# Use built-in tomllib on Python 3.11+, fall back to tomli for older versions
if sys.version_info >= (3, 11):
    import tomllib as tomli
else:
    import tomli  # type: ignore[import-not-found]
import tomli_w
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseModel):
    name: str = "aim"
    version: str = "0.1.0-dev"
    environment: str = "development"
    data_dir: str = "~/.aim"
    log_level: str = "INFO"
    log_format: str = "json"


class ServerSettings(BaseModel):
    host: str = "127.0.0.1"
    port: int = 8000
    workers: int = 1
    reload: bool = True
    timeout_keep_alive: int = 30


class DatabaseSettings(BaseModel):
    registry_path: str = "~/.aim/registry/registry.db"
    projects_dir: str = "~/.aim/projects"
    wal_mode: bool = True
    foreign_keys: bool = True
    busy_timeout_ms: int = 5000
    synchronous: str = "NORMAL"
    wal_autocheckpoint: int = 1000
    registry_pool_size: int = 2
    project_pool_size: int = 5
    project_pool_max: int = 10
    pool_recycle_seconds: int = 3600


class SecuritySettings(BaseModel):
    credential_type: str = "api_key"
    api_key_prefix: str = "aim_"
    api_key_entropy_bits: int = 256
    jwt_algorithm: str = "RS256"
    jwt_issuer: str = "aim"
    jwt_audience: str = "aim-api"
    jwt_private_key_path: str = "~/.aim/keys/jwt_private.pem"
    jwt_public_key_path: str = "~/.aim/keys/jwt_public.pem"
    api_key_rotation_days: int = 90
    jwt_access_token_ttl_minutes: int = 15
    jwt_refresh_token_ttl_days: int = 30
    argon2_memory_cost_kib: int = 65536
    argon2_time_cost: int = 3
    argon2_parallelism: int = 4
    default_agent_capabilities: list[str] = Field(
        default_factory=lambda: ["READ", "WRITE", "ARCHIVE", "PUBLISH"]
    )
    require_explicit_shared_write: bool = True
    audit_retention_days: int = 2555
    hash_chain_audit_log: bool = False
    require_tls: bool = False
    tls_min_version: str = "1.3"
    tls_cert_path: str = "~/.aim/keys/tls_cert.pem"
    tls_key_path: str = "~/.aim/keys/tls_key.pem"
    cors_allowed_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000", "http://localhost:5173"])
    max_requests_per_minute: int = 1000
    max_request_size_mb: int = 10
    max_concurrent_sessions_per_agent: int = 10


class EmbeddingsSettings(BaseModel):
    provider: str = "null"
    model: str = "all-MiniLM-L6-v2"
    batch_size: int = 32
    cache_embeddings: bool = True
    cache_ttl_hours: int = 168
    dimensions: int = 384
    openai_api_key_env: str = "OPENAI_API_KEY"
    openai_model: str = "text-embedding-3-small"
    openai_base_url: str = "https://api.openai.com/v1"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "nomic-embed-text"


class ContextSettings(BaseModel):
    max_tokens: int = 8000
    max_memories: int = 50
    recency_half_life_days: int = 30
    staleness_threshold_days: int = 90
    type_weights: dict[str, float] = Field(default_factory=lambda: {
        "procedural": 1.5,
        "semantic": 1.2,
        "episodic": 1.0,
        "working": 0.8,
    })
    enable_conflict_detection: bool = True
    enable_staleness_detection: bool = True


class BackupSettings(BaseModel):
    enabled: bool = True
    snapshot_interval_hours: int = 24
    wal_archive_interval_minutes: int = 5
    retention_days: int = 30
    compression: str = "gzip"
    encryption: str = "age"
    age_public_key_path: str = "~/.aim/keys/backup.pub"
    age_private_key_path: str = "~/.aim/keys/backup.key"
    max_parallel_backups: int = 2


class MCPSettings(BaseModel):
    transport: str = "stdio"
    host: str = "127.0.0.1"
    port: int = 8001
    sse_path: str = "/mcp"


class DashboardSettings(BaseModel):
    enabled: bool = False
    host: str = "127.0.0.1"
    port: int = 3000


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AIM_",
        env_nested_delimiter="__",
        case_sensitive=False,
        extra="ignore",
    )

    app: AppSettings = Field(default_factory=AppSettings)
    server: ServerSettings = Field(default_factory=ServerSettings)
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    embeddings: EmbeddingsSettings = Field(default_factory=EmbeddingsSettings)
    context: ContextSettings = Field(default_factory=ContextSettings)
    backup: BackupSettings = Field(default_factory=BackupSettings)
    mcp: MCPSettings = Field(default_factory=MCPSettings)
    dashboard: DashboardSettings = Field(default_factory=DashboardSettings)

    @classmethod
    def from_toml(cls, path: str | Path) -> Settings:
        path = Path(path).expanduser()
        if not path.exists():
            return cls()
        with Path(path).open("rb") as f:
            data = tomli.load(f)
        return cls(**data)

    def to_toml(self, path: str | Path) -> None:
        path = Path(path).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        data = self.model_dump()
        with Path(path).open("wb") as f:
            tomli_w.dump(data, f)

    def expand_paths(self) -> Settings:
        """Expand ~ in all path fields."""
        for section_name in ["database", "security", "embeddings", "backup", "app"]:
            section = getattr(self, section_name)
            for field_name, value in section.model_dump().items():
                if isinstance(value, str) and value.startswith("~"):
                    setattr(section, field_name, str(Path(value).expanduser()))
        return self


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings  # noqa: PLW0603
    if _settings is None:
        config_path = os.environ.get("AIM_CONFIG", "~/.aim/config/settings.toml")
        _settings = Settings.from_toml(config_path).expand_paths()
    return _settings


def reload_settings() -> Settings:
    global _settings  # noqa: PLW0603
    config_path = os.environ.get("AIM_CONFIG", "~/.aim/config/settings.toml")
    _settings = Settings.from_toml(config_path).expand_paths()
    return _settings


def get_registry_db_path() -> Path:
    """Get the registry database path."""
    settings = get_settings()
    return Path(settings.database.registry_path).expanduser()


def get_project_db_path(project_id: str) -> Path:
    """Get the project database path."""
    settings = get_settings()
    return Path(settings.database.projects_dir).expanduser() / project_id / "memory.db"


def ensure_directories() -> None:
    """Ensure all required directories exist."""
    settings = get_settings()
    Path(settings.database.registry_path).expanduser().parent.mkdir(
        parents=True, exist_ok=True
    )
    Path(settings.database.projects_dir).expanduser().mkdir(
        parents=True, exist_ok=True
    )
    Path(settings.app.data_dir).expanduser().mkdir(parents=True, exist_ok=True)
    Path(settings.security.jwt_private_key_path).expanduser().parent.mkdir(
        parents=True, exist_ok=True
    )
    Path(settings.backup.age_public_key_path).expanduser().parent.mkdir(
        parents=True, exist_ok=True
    )
