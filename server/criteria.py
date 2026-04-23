import json
from string import Template

from server.config import get_paths
from server.language import output_language_instruction


def load_criteria() -> dict:
    with get_paths().criteria_file.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_prompt_template() -> str:
    return get_paths().prompt_file.read_text(encoding="utf-8")


def build_prompt(article: str, criteria: dict) -> str:
    workflow_lines = "\n".join(
        f"{index + 1}. {step}" for index, step in enumerate(criteria["workflow"])
    )
    dimension_lines = "\n".join(
        (
            f"- {dimension['id']}: {dimension['label']} "
            f"(weight {dimension['weight']}, focus: {dimension['focus']})"
        )
        for dimension in criteria["dimensions"]
    )
    output_schema = json.dumps(criteria["expected_response"], indent=2)
    template = Template(load_prompt_template())
    return template.substitute(
        workflow=workflow_lines,
        dimensions=dimension_lines,
        output_schema=output_schema,
        language_instruction=output_language_instruction(article),
        article=article,
    )
