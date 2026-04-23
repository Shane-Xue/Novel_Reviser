import shutil
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def copy_if_missing(template: Path, target: Path, force: bool = False) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and not force:
        print(f"Keeping existing file: {target.relative_to(ROOT)}")
        return
    shutil.copyfile(template, target)
    print(f"Initialized: {target.relative_to(ROOT)}")


def main() -> None:
    force = "--force" in sys.argv

    copy_if_missing(ROOT / "auth" / "users_template.json", ROOT / "auth" / "users.json", force=force)
    copy_if_missing(ROOT / "auth" / "llm_settings_template.json", ROOT / "auth" / "llm_settings.json", force=force)
    copy_if_missing(ROOT / "config" / "runtime_template.json", ROOT / "config" / "runtime.json", force=force)

    print("Local state initialization complete.")


if __name__ == "__main__":
    main()
