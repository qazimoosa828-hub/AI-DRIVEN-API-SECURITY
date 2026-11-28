"""Gemini AI client for communicating with Google's Generative AI API."""

import asyncio
from typing import Any, Optional

from app.core.config import settings


class GeminiClient:
    """Client for interacting with Gemini AI models."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        """Initialize the Gemini client.

        Args:
            api_key: Gemini API key. Defaults to settings.GEMINI_API_KEY.
            model: Model name. Defaults to settings.GEMINI_MODEL.
        """
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.model = model or settings.GEMINI_MODEL
        self._client = None

    def _get_client(self) -> Any:
        """Lazily initialize the Google GenAI client."""
        if not self.api_key:
            raise RuntimeError(
                "GEMINI_API_KEY is not configured. Set it in .env or application settings."
            )
        if self._client is None:
            from google import genai
            self._client = genai.Client(api_key=self.api_key)
        return self._client

    def generate(self, prompt: str, system_instruction: str = "") -> str:
        """Generate text from a prompt.

        Args:
            prompt: The user prompt.
            system_instruction: Optional system-level instruction.

        Returns:
            Generated text response.
        """
        client = self._get_client()
        config = {}
        if system_instruction:
            config["system_instruction"] = system_instruction
        response = client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=config if config else None,
        )
        return response.text

    async def generate_async(
        self, prompt: str, system_instruction: str = "", timeout: float = 10.0
    ) -> str:
        """Generate text asynchronously with strict bounded timeout to prevent blocking."""
        return await asyncio.wait_for(
            asyncio.to_thread(self.generate, prompt, system_instruction),
            timeout=timeout,
        )

    def is_configured(self) -> bool:
        """Check if the client is properly configured with an API key."""
        return bool(self.api_key)
