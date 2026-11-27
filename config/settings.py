"""
Arogya Dristhi application configuration.

Reads environment variables with safe defaults for local development.
All configuration values are validated and accessible through the Settings class.
"""
import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load root .env file reliably if present
load_dotenv(Path(__file__).parent.parent / ".env")


class Settings:
    """Application settings with validation and defaults."""

    def __init__(self):
        # Environment
        self.env: str = os.getenv("HEALTHINTEL_ENV", "local")
        self.log_level: str = os.getenv("HEALTHINTEL_LOG_LEVEL", "INFO").upper()

        # Host and port
        self.host: str = os.getenv("HEALTHINTEL_HOST", "127.0.0.1")
        self.port: int = int(os.getenv("HEALTHINTEL_PORT", "8501"))

        # Paths
        self.base_dir = Path(__file__).parent.parent
        self.model_dir = self._resolve_path("HEALTHINTEL_MODEL_DIR", "artifacts")
        self.module_config_dir = self._resolve_path("HEALTHINTEL_MODULE_CONFIG_DIR", "config/modules")
        self.data_dir = self._resolve_path("HEALTHINTEL_DATA_DIR", "data")

        # Upload limits
        self.max_upload_mb: int = int(os.getenv("HEALTHINTEL_MAX_UPLOAD_MB", "10"))
        self.max_upload_bytes: int = self.max_upload_mb * 1024 * 1024

        # Theme
        self.theme: str = os.getenv("HEALTHINTEL_THEME", "system")

        # Validate
        self._validate()

    def _resolve_path(self, env_var: str, default: str) -> Path:
        """Resolve a path from environment variable or default."""
        path_str = os.getenv(env_var, default)
        path = Path(path_str)
        if not path.is_absolute():
            path = self.base_dir / path
        return path

    def _validate(self):
        """Validate configuration values."""
        # Environment
        valid_envs = {"local", "demo", "staging", "production"}
        if self.env not in valid_envs:
            raise ValueError(f"HEALTHINTEL_ENV must be one of {valid_envs}, got '{self.env}'")

        # Log level
        valid_log_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if self.log_level not in valid_log_levels:
            raise ValueError(f"HEALTHINTEL_LOG_LEVEL must be one of {valid_log_levels}, got '{self.log_level}'")

        # Host
        if not self.host:
            raise ValueError("HEALTHINTEL_HOST cannot be empty")

        # Port
        if not (1 <= self.port <= 65535):
            raise ValueError(f"HEALTHINTEL_PORT must be between 1 and 65535, got {self.port}")

        # Upload size
        if self.max_upload_mb <= 0:
            raise ValueError(f"HEALTHINTEL_MAX_UPLOAD_MB must be positive, got {self.max_upload_mb}")

        # Theme
        valid_themes = {"light", "dark", "system"}
        if self.theme not in valid_themes:
            raise ValueError(f"HEALTHINTEL_THEME must be one of {valid_themes}, got '{self.theme}'")

        # Create directories if they don't exist
        self._ensure_directories()

    def _ensure_directories(self):
        """Ensure required directories exist."""
        directories = [self.model_dir, self.module_config_dir, self.data_dir]
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)

    def to_dict(self) -> dict:
        """Return settings as a dictionary (excluding sensitive paths)."""
        return {
            "env": self.env,
            "log_level": self.log_level,
            "host": self.host,
            "port": self.port,
            "max_upload_mb": self.max_upload_mb,
            "theme": self.theme,
            "base_dir": str(self.base_dir),
            "model_dir": str(self.model_dir),
            "module_config_dir": str(self.module_config_dir),
            "data_dir": str(self.data_dir),
        }


# Global settings instance
try:
    settings = Settings()
except ValueError as e:
    # Provide clear error message for configuration issues
    error_msg = f"Configuration error: {e}\n\n"
    error_msg += "Please check your environment variables or .env file.\n"
    error_msg += "See .env.example for the expected format and values."
    raise RuntimeError(error_msg) from e