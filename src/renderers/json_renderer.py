"""JSON renderer for Capabilities."""
from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any

from src.models.capabilities import Capabilities, MultiCapabilities


def _convert_for_json(obj: Any) -> Any:
    """Convert dataclass models to JSON-serializable dicts."""
    if isinstance(obj, (Capabilities, MultiCapabilities)):
        d: dict[str, Any] = {}
        for k, v in obj.__dict__.items():
            d[k] = _convert_for_json(v)
        return d
    elif isinstance(obj, list):
        return [_convert_for_json(item) for item in obj]
    elif isinstance(obj, tuple):
        return [_convert_for_json(item) for item in obj]
    elif hasattr(obj, "__dict__") and hasattr(obj, "__dataclass_fields__"):
        return {k: _convert_for_json(v) for k, v in obj.__dict__.items()}
    elif isinstance(obj, bytes):
        return obj.hex()
    elif hasattr(obj, "value"):
        # Enum
        return obj.value
    elif isinstance(obj, (int, float, str, bool, type(None))):
        return obj
    else:
        return str(obj)


def to_json(cap: Capabilities | MultiCapabilities, indent: int = 2) -> str:
    """Render Capabilities as JSON string."""
    data = _convert_for_json(cap)
    return json.dumps(data, indent=indent, ensure_ascii=False)


def to_dict(cap: Capabilities | MultiCapabilities) -> dict[str, Any]:
    """Render Capabilities as a plain dict."""
    return _convert_for_json(cap)
