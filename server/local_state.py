import shutil
from pathlib import Path


def ensure_json_file_from_template(target: Path, template: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        return
    shutil.copyfile(template, target)
