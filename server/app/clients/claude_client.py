"""Claude, for answers in a fixed JSON format."""

from dataclasses import dataclass

import anthropic

_TIMEOUT_SECONDS = 60.0


@dataclass(frozen=True, slots=True)
class ClaudeAnswer:
    """Attributes:
    text: The JSON; ``None`` when the model refused or stopped before the end.
    """

    text: str | None
    input_tokens: int
    output_tokens: int


class ClaudeClient:
    """
    Args:
        http_client: Replaces the connection, in tests.
    """

    def __init__(self, api_key: str, model: str, http_client=None):
        self.model = model
        self._client = anthropic.Anthropic(
            api_key=api_key, timeout=_TIMEOUT_SECONDS, http_client=http_client
        )

    def ask(self, system: str, user: str, schema: dict, max_tokens: int) -> ClaudeAnswer:
        """
        Raises:
            anthropic.AnthropicError: The API refused the request or did not answer.
        """
        response = self._client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config={
                "effort": "low",
                "format": {"type": "json_schema", "schema": schema},
            },
        )
        text = "".join(block.text for block in response.content if block.type == "text")
        return ClaudeAnswer(
            text if response.stop_reason == "end_turn" else None,
            response.usage.input_tokens,
            response.usage.output_tokens,
        )
