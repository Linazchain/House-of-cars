import os
import shutil
import yaml
from pathlib import Path

PACKAGE_DEFAULT = Path(__file__).resolve().parent.parent / "config" / "default_config.yaml"
GLOBAL_CONFIG = Path.home() / ".config" / "coding-agent" / "config.yaml"


def _load_yaml(path: Path) -> dict:
    if path.exists():
        with open(path) as f:
            return yaml.safe_load(f) or {}
    return {}


def ensure_global_config():
    if not GLOBAL_CONFIG.exists():
        GLOBAL_CONFIG.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(PACKAGE_DEFAULT, GLOBAL_CONFIG)


def load_config(project_root: str) -> dict:
    ensure_global_config()
    config = _load_yaml(PACKAGE_DEFAULT)
    config.update(_load_yaml(GLOBAL_CONFIG))
    project_config_path = Path(project_root) / ".agent" / "config.yaml"
    config.update(_load_yaml(project_config_path))

    # Environment variables take highest precedence
    if os.environ.get("OLLAMA_HOST"):
        config["ollama_host"] = os.environ["OLLAMA_HOST"]
    if os.environ.get("CODING_AGENT_MODEL"):
        config["model"] = os.environ["CODING_AGENT_MODEL"]

    return config
