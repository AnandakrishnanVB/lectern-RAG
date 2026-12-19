from pathlib import Path
import sys
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

DEFAULT_DATA_DIR = Path(".lectern")
CONFIG_NAME = "config.toml"

DEFAULTS = {
    "chunk_size": 150,
    "overlap": 30,
    "top_k": 5,
}


def default_folder_location() -> Path:
    """Return the Desktop folder where new folders are created, following OneDrive redirection on Windows."""
    onedrive_desktop = Path.home() / "OneDrive" / "Desktop"
    if onedrive_desktop.exists():
        return onedrive_desktop
    return Path.home() / "Desktop"

def load_config(data_dir: Path = DEFAULT_DATA_DIR) -> dict:
    """Return the settings from config.toml in data_dir, filling any missing key with its default."""
    settings = dict(DEFAULTS)
    config_file = Path(data_dir) / CONFIG_NAME
    if config_file.exists():
        with open(config_file, "rb") as f:
            settings.update(tomllib.load(f))
    return settings