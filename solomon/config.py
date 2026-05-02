import json
from pathlib import Path
from typing import Any, Dict


class Config:
    _root_dir = Path.home() / ".solomon"
    _config_file = _root_dir / "config.json"
    _sessions_dir = _root_dir / "sessions"
    _history_file = _root_dir / "prompt_history.txt"

    _cached_config: Dict[str, Any] = {}

    @classmethod
    def initialize(cls) -> None:
        """Ensure the necessary project directories exist."""
        cls._root_dir.mkdir(parents=True, exist_ok=True)
        cls._sessions_dir.mkdir(parents=True, exist_ok=True)
        # Ensure history file exists
        cls._history_file.touch(exist_ok=True)

    @classmethod
    def load(cls) -> Dict[str, Any]:
        """Load configuration from disk and cache it."""
        if not cls._cached_config:
            if cls._config_file.exists():
                try:
                    with open(cls._config_file, "r") as f:
                        cls._cached_config = json.load(f)
                except (json.JSONDecodeError, IOError):
                    cls._cached_config = {}
            else:
                cls._cached_config = {}
        return cls._cached_config

    @classmethod
    def save(cls, config: Dict[str, Any]) -> None:
        """Save configuration to disk and update cache."""
        cls._cached_config = config
        with open(cls._config_file, "w") as f:
            json.dump(config, f, indent=4)

    @classmethod
    def get(cls, key: str, default: Any = None) -> Any:
        """Retrieve a value from the configuration."""
        return cls.load().get(key, default)

    @classmethod
    def set(cls, key: str, value: Any) -> None:
        """Update a specific configuration value."""
        config = cls.load()
        config[key] = value
        cls.save(config)

    @classmethod
    def get_sessions_dir(cls) -> Path:
        return cls._sessions_dir

    @classmethod
    def get_history_path(cls) -> Path:
        return cls._history_file
