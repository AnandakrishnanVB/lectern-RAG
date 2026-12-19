from pathlib import Path

def default_folder_location() -> Path:
    """Return the Desktop folder where new folders are created, following OneDrive redirection on Windows."""
    onedrive_desktop = Path.home() / "OneDrive" / "Desktop"
    if onedrive_desktop.exists():
        return onedrive_desktop
    return Path.home() / "Desktop"