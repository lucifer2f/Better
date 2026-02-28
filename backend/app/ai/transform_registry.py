"""Transform registry — maps names to pure deterministic functions.

Step config references a transform name. The registry resolves it
to a callable. New transforms are added by registering a function;
no existing logic changes required.

All transform functions must be pure: no side effects, no global state.
Signature: (input_data: dict) -> dict
"""

from __future__ import annotations

from typing import Callable

TransformFn = Callable[[dict], dict]

_REGISTRY: dict[str, TransformFn] = {}


def register(name: str, fn: TransformFn) -> None:
    """Register a transform function by name."""
    _REGISTRY[name] = fn


def get(name: str) -> TransformFn:
    """Look up a registered transform. Raises KeyError if not found."""
    if name not in _REGISTRY:
        raise KeyError(f"Unknown transform: {name}")
    return _REGISTRY[name]


def available() -> list[str]:
    """List all registered transform names."""
    return list(_REGISTRY.keys())


# Built-in transforms

def _passthrough(data: dict) -> dict:
    """Identity transform — returns input unchanged."""
    return dict(data)


def _extract_keys(data: dict) -> dict:
    """Extract only the keys specified in 'keys' from input data."""
    keys = data.get("_extract_keys", [])
    return {k: data[k] for k in keys if k in data}


register("passthrough", _passthrough)
register("extract_keys", _extract_keys)
