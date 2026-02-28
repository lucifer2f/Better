"""JSON Schema validation for AI outputs.

Uses jsonschema to validate that AI-generated data conforms
to the output_schema defined on a Step. Raises SchemaValidationError
on mismatch so the step can fail cleanly.
"""

from __future__ import annotations

from typing import Any

import jsonschema

from app.domain.exceptions import SchemaValidationError


def validate(data: dict[str, Any], schema: dict[str, Any]) -> None:
    """Validate data against a JSON schema.

    An empty schema ({}) accepts any data — this is intentional
    to allow optional schema enforcement.

    Raises:
        SchemaValidationError: If validation fails.
    """
    if not schema:
        return

    try:
        jsonschema.validate(instance=data, schema=schema)
    except jsonschema.ValidationError as exc:
        raise SchemaValidationError(str(exc.message)) from exc
