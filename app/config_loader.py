import os
import re
from typing import Any, Dict

import yaml

_ENV_VAR_PATTERN = re.compile(r"^\$\{(.+?)\}$")


def load_yaml_with_env(path: str) -> Dict[str, Any]:
    """
    Load YAML and expand ${VAR} placeholders from the current environment.
    Raises when a referenced variable is missing so config errors are explicit.
    """
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return _expand_env_vars(data)


def _expand_env_vars(node: Any) -> Any:
    if isinstance(node, dict):
        return {k: _expand_env_vars(v) for k, v in node.items()}
    if isinstance(node, list):
        return [_expand_env_vars(item) for item in node]
    if isinstance(node, str):
        match = _ENV_VAR_PATTERN.match(node)
        if match:
            var = match.group(1)
            value = os.getenv(var)
            if value is None:
                raise ValueError(f"Environment variable '{var}' not set.")
            return value
    return node
