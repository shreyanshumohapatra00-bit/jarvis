import os
from pathlib import Path

def get_user_data_dir() -> Path:
    # First priority: Current project directory (self-contained config/data)
    here = Path(__file__).resolve().parent.parent
    if (here / "config").exists():
        return here
    app_data = os.getenv('LOCALAPPDATA', os.path.expanduser('~'))
    d = Path(app_data) / 'JARVIS'
    d.mkdir(parents=True, exist_ok=True)
    return d
