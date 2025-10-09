"""
GenAI client manager with multi-provider support and fallback
Supports OpenAI DALL-E, Google Gemini, Adobe Firefly
"""
import os
import logging
from openai import OpenAI
from dotenv import load_dotenv

logger = logging.getLogger(__name__)
load_dotenv()

class GenAIClientManager:
    def __init__(self):
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            logger.error("OpenAI API key not found!")
            raise ValueError("OpenAI API key is required")
            
        self.client = OpenAI(api_key=api_key)
        self.max_prompt_length = 1000

    def _truncate_prompt(self, prompt: str) -> str:
        """Truncate prompt to max length while keeping it meaningful"""
        if len(prompt) <= self.max_prompt_length:
            return prompt
            
        # Truncate at the last complete sentence
        truncated = prompt[:self.max_prompt_length]
        last_period = truncated.rfind('.')
        if last_period > 0:
            truncated = truncated[:last_period + 1]
        
        logger.info(f"Prompt truncated from {len(prompt)} to {len(truncated)} characters")
        return truncated

    def generate_image(self, prompt: str, size: str = "1024x1024", **kwargs) -> str:
        """Generate image using DALL-E"""
        try:
            # Preprocess prompt
            processed_prompt = self._truncate_prompt(prompt)
            logger.info(f"Generating image with prompt ({len(processed_prompt)} chars)")
            
            response = self.client.images.generate(
                model="dall-e-2",
                prompt=processed_prompt,
                n=1,
                size=size
            )
            
            logger.info("OpenAI Response received")
            return response.data[0].url
            
        except Exception as e:
            logger.error(f"Image generation failed: {str(e)}")
            raise

    def health_check(self) -> dict:
        """
        Check connectivity to OpenAI and return a simple status dict.
        Does a lightweight call to list models (no billing impact).
        Returns:
            dict: {'openai': bool, 'details': ...}
        """
        try:
            if not hasattr(self, "client") or self.client is None:
                return {"openai": False, "error": "client_not_initialized"}

            # lightweight probe
            resp = self.client.models.list(limit=1)
            models_count = None
            if hasattr(resp, "data") and isinstance(resp.data, (list, tuple)):
                models_count = len(resp.data)

            return {"openai": True, "models_count": models_count}
        except Exception as e:
            logger.exception("OpenAI health check failed")
            return {"openai": False, "error": str(e)}