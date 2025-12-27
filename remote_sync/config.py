from pathlib import Path
import yaml

DEFAULT_CONFIG = "remote-sync.yaml"

def load_config(path: str | None = None) -> dict:
    cfg_path = Path(path or DEFAULT_CONFIG)

    if not cfg_path.exists():
        raise FileNotFoundError(f"Config file not found: {cfg_path}")

    with cfg_path.open() as f:
        return yaml.safe_load(f)
