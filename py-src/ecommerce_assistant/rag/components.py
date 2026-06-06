from typing import cast

import litellm
from haystack import component
from litellm import ModelResponse


@component
class LiteLLMGenerator:
    """Generates a chat completion via LiteLLM."""

    def __init__(
        self,
        model: str,
        api_key: str,
        system_prompt: str = "",
        max_tokens: int | None = None,
    ) -> None:
        self.model = model
        self.api_key = api_key
        self.system_prompt = system_prompt
        self.max_tokens = max_tokens

    @component.output_types(replies=list[str])
    def run(self, prompt: str) -> dict:
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": prompt},
        ]
        response = cast(
            ModelResponse,
            litellm.completion(
                model=self.model,
                messages=messages,
                api_key=self.api_key,
                max_tokens=self.max_tokens,
            ),
        )
        replies = [choice.message.content for choice in response.choices]
        return {"replies": replies}
