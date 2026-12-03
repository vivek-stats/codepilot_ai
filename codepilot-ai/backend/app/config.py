import logging
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger("codepilot.config")

_backend_dir = Path(__file__).resolve().parent.parent
_repo_dir = _backend_dir.parent


class Settings(BaseSettings):
    app_env: str = "development"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    log_level: str = "INFO"

    # Scheduler (09:00 daily Asia/Kolkata)
    scheduler_enabled: bool = True
    scheduler_timezone: str = "Asia/Kolkata"
    scheduler_hour: int = 9
    scheduler_minute: int = 0

    # Security & API Authentication
    agent_api_key: str = "change-me-for-production"
    credential_encryption_key: str = ""
    max_request_body_bytes: int = 2 * 1024 * 1024  # 2MB

    # Storage (Persistent JSON files or MongoDB)
    data_dir: str = str(_backend_dir / "data")
    mongodb_uri: str = ""
    mongodb_database: str = "codepilot"

    # LLM: OpenAI-compatible endpoint (Ollama / Local or Remote)
    llm_api_key: str = "ollama"
    llm_base_url: str = "http://localhost:11434/v1"
    llm_model: str = "qwen2.5-coder:3b"

    # Stage 2: Sandboxed Docker Execution Limits
    sandbox_timeout_seconds: int = 10
    sandbox_compile_timeout_seconds: int = 15
    sandbox_memory_limit: str = "256m"
    sandbox_cpus_limit: str = "0.75"
    sandbox_pids_limit: int = 64
    sandbox_output_limit_chars: int = 5000
    sandbox_temp_dir: str = ""  # Configurable shared path for Docker Compose sibling containers

    # Frontend & Base URLs
    frontend_url: str = "http://localhost:3000"

    # Stage 3 & 7A: GitHub Integration & OAuth
    github_client_id: str = ""
    github_client_secret: str = ""
    github_oauth_callback_url: str = "http://localhost:8000/api/github/oauth/callback"
    github_oauth_scope: str = "repo"
    github_token: str = ""  # Legacy PAT fallback
    github_repo: str = ""
    github_branch: str = "main"

    # Stage 4: LeetCode Account Integration (Disabled by default)
    leetcode_session: str = ""
    leetcode_csrftoken: str = ""
    leetcode_auto_submit: bool = False
    leetcode_preferred_language: str = "python"

    model_config = SettingsConfigDict(
        env_file=(
            _repo_dir / ".env",
            _backend_dir / ".env",
            ".env",
            "../.env",
        ),
        extra="ignore",
    )


settings = Settings()


def validate_production_configuration() -> list[str]:
    """Validate runtime configuration and return any warnings or security issues."""
    warnings: list[str] = []

    # Ensure persistent data directory exists and is writable
    try:
        data_path = Path(settings.data_dir).resolve()
        data_path.mkdir(parents=True, exist_ok=True)
        test_file = data_path / ".writetest"
        test_file.write_text("ok", encoding="utf-8")
        test_file.unlink(missing_ok=True)
    except Exception as exc:
        warnings.append(f"Data directory '{settings.data_dir}' is not writable: {exc}")

    if settings.app_env.lower() == "production":
        if settings.agent_api_key == "change-me-for-production" or len(settings.agent_api_key) < 16:
            warnings.append("AGENT_API_KEY is using the default or a weak key. Configure a strong random key for production.")

        if not settings.credential_encryption_key:
            warnings.append("CREDENTIAL_ENCRYPTION_KEY is not set. Credentials at rest are using a derived fallback key.")

        if not settings.cors_origins or settings.cors_origins.strip() == "*":
            warnings.append("CORS_ORIGINS should be explicitly set to the production frontend domain instead of '*' or empty.")

    return warnings
