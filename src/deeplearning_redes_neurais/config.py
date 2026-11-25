"""Load YAML configuration using a caller-provided schema."""

from pathlib import Path

import yaml
from pydantic import BaseModel, ValidationError


class ConfigError(ValueError):
    """Invalid configuration with a diagnostic safe to log."""


def load_config[ConfigT: BaseModel](path: Path, schema: type[ConfigT]) -> ConfigT:
    try:
        with path.open(encoding="utf-8") as stream:
            document = yaml.safe_load(stream)
    except yaml.MarkedYAMLError as error:
        mark = error.problem_mark
        location = f" at line {mark.line + 1}, column {mark.column + 1}" if mark else ""
        raise ConfigError(f"{path}: invalid YAML{location}") from None
    except (yaml.YAMLError, UnicodeError):
        raise ConfigError(f"{path}: expected valid UTF-8 YAML") from None

    if not isinstance(document, dict):
        raise ConfigError(f"{path}: expected a YAML mapping")
    try:
        return schema.model_validate(document)
    except ValidationError as error:
        raise ConfigError(
            f"{path}: expected configuration matching {schema.__name__} "
            f"({error.error_count()} validation errors)"
        ) from None
