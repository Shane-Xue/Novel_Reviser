from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Paths:
    root: Path
    static_dir: Path
    criteria_file: Path
    prompt_file: Path
    users_file: Path
    users_template_file: Path
    llm_settings_file: Path
    llm_settings_template_file: Path
    runtime_config_file: Path
    runtime_config_template_file: Path
