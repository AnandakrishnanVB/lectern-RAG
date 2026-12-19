from pathlib import Path
from lectern.config import default_folder_location

def test_default_location_ends_in_desktop():
    location = default_folder_location()
    assert isinstance(location, Path)
    assert location.name == "Desktop"