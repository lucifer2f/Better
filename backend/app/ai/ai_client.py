"""Abstract interface and mock implementation for the AI client.

This module defines how the application interacts with AI models. 
It is intended to be used exclusively by the execution service to keep AI-related 
operations separated from the domain layer. To use a real language model, 
create a new class that implements the AIClient interface.
"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Any


class AIClient(ABC):
    """Abstract base class defining the standard interface for AI providers."""

    @abstractmethod
    def generate(self, prompt: str, context: dict[str, Any]) -> dict[str, Any]:
        """Generate a response from the AI model in JSON format.

        Args:
            prompt: The instruction or prompt provided to the AI.
            context: Additional contextual data necessary for generation.

        Returns:
            A dictionary containing the structured output from the AI.

        Raises:
            Exception: If the request to the AI provider fails.
        """
        ...


class MockAIClient(AIClient):
    """A simulated AI client designed for development and testing purposes.

    It defaults to echoing the provided context but can be configured to 
    return a fixed response to support deterministic testing scenarios.
    """

    def __init__(self, fixed_response: dict[str, Any] | None = None) -> None:
        self._fixed_response = fixed_response

    def generate(self, prompt: str, context: dict[str, Any]) -> dict[str, Any]:
        """Return the pre-configured fixed response, or echo the input context by default."""
        if self._fixed_response is not None:
            return self._fixed_response
        return {"result": "mock_ai_output", "input_received": context}
