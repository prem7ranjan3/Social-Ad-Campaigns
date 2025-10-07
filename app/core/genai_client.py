"""
GenAI client manager with multi-provider support and fallback
Supports OpenAI DALL-E, Google Gemini, Adobe Firefly
"""
import os
import logging
import requests
import base64
from typing import Dict, Optional, Any
from PIL import Image
import io
import time

logger = logging.getLogger(__name__)

class GenAIProvider:
    """Base class for GenAI providers"""
    
    def __init__(self, name: str):
        self.name = name
        self.available = False
        self.usage_stats = {
            'requests': 0,
            'successes': 0,
            'failures': 0,
            'total_cost': 0.0
        }
    
    def generate_image(self, prompt: str, aspect_ratio: str, **kwargs) -> Optional[bytes]:
        """Generate image from prompt"""
        raise NotImplementedError
    
    def health_check(self) -> bool:
        """Check if provider is available"""
        raise NotImplementedError

class OpenAIProvider(GenAIProvider):
    """OpenAI DALL-E integration"""
    
    def __init__(self):
        super().__init__("openai")
        self.api_key = os.environ.get('OPENAI_API_KEY')
        self.base_url = "https://api.openai.com/v1"
        self.cost_per_image = 0.040  # DALL-E 3 pricing
        
        if self.api_key:
            self.available = self.health_check()
        
        logger.info(f"OpenAI provider initialized: {'available' if self.available else 'unavailable'}")
    
    def generate_image(self, prompt: str, aspect_ratio: str, **kwargs) -> Optional[bytes]:
        """Generate image using DALL-E 3"""
        try:
            self.usage_stats['requests'] += 1
            
            # Map aspect ratios to DALL-E sizes
            size_mapping = {
                '1x1': '1024x1024',
                '9x16': '1024x1792',
                '16x9': '1792x1024'
            }
            
            size = size_mapping.get(aspect_ratio, '1024x1024')
            
            headers = {
                'Authorization': f'Bearer {self.api_key}',
                'Content-Type': 'application/json'
            }
            
            data = {
                'model': 'dall-e-3',
                'prompt': prompt,
                'n': 1,
                'size': size,
                'quality': 'standard',
                'response_format': 'b64_json'
            }
            
            response = requests.post(
                f'{self.base_url}/images/generations',
                headers=headers,
                json=data,
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                if result['data'] and result['data'][0]['b64_json']:
                    image_data = base64.b64decode(result['data'][0]['b64_json'])
                    
                    self.usage_stats['successes'] += 1
                    self.usage_stats['total_cost'] += self.cost_per_image
                    
                    return image_data
            else:
                logger.error(f"OpenAI API error: {response.status_code} - {response.text}")
                
        except Exception as e:
            logger.error(f"OpenAI generation failed: {e}")
        
        self.usage_stats['failures'] += 1
        return None
    
    def health_check(self) -> bool:
        """Check OpenAI API availability"""
        try:
            headers = {
                'Authorization': f'Bearer {self.api_key}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(
                f'{self.base_url}/models',
                headers=headers,
                timeout=10
            )
            
            return response.status_code == 200
            
        except Exception as e:
            logger.error(f"OpenAI health check failed: {e}")
            return False

class GoogleGeminiProvider(GenAIProvider):
    """Google Gemini/Imagen integration"""
    
    def __init__(self):
        super().__init__("google")
        self.api_key = os.environ.get('GOOGLE_API_KEY')
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"
        self.cost_per_image = 0.035  # Gemini pricing
        
        if self.api_key:
            self.available = self.health_check()
        
        logger.info(f"Google Gemini provider initialized: {'available' if self.available else 'unavailable'}")
    
    def generate_image(self, prompt: str, aspect_ratio: str, **kwargs) -> Optional[bytes]:
        """Generate image using Gemini"""
        try:
            self.usage_stats['requests'] += 1
            
            # Note: This is a simplified implementation
            # In production, you'd use the actual Google Gemini API
            headers = {
                'x-goog-api-key': self.api_key,
                'Content-Type': 'application/json'
            }
            
            data = {
                'prompt': {
                    'text': prompt
                },
                'generationConfig': {
                    'aspectRatio': aspect_ratio,
                    'quality': 'high'
                }
            }
            
            # Placeholder for actual Gemini API call
            # This would be replaced with the real Gemini endpoint
            logger.info(f"Would generate image with Gemini: {prompt[:50]}...")
            
            # For demo purposes, return None (fallback to next provider)
            self.usage_stats['failures'] += 1
            return None
            
        except Exception as e:
            logger.error(f"Google Gemini generation failed: {e}")
            self.usage_stats['failures'] += 1
            return None
    
    def health_check(self) -> bool:
        """Check Google API availability"""
        try:
            # Simplified health check
            if self.api_key and len(self.api_key) > 10:
                return True
            return False
            
        except Exception as e:
            logger.error(f"Google health check failed: {e}")
            return False

class AdobeFireflyProvider(GenAIProvider):
    """Adobe Firefly integration"""
    
    def __init__(self):
        super().__init__("adobe")
        self.client_id = os.environ.get('ADOBE_CLIENT_ID')
        self.client_secret = os.environ.get('ADOBE_CLIENT_SECRET')
        self.base_url = "https://firefly-api.adobe.io"
        self.cost_per_image = 0.030  # Firefly pricing
        self.access_token = None
        
        if self.client_id and self.client_secret:
            self._authenticate()
            self.available = self.health_check()
        
        logger.info(f"Adobe Firefly provider initialized: {'available' if self.available else 'unavailable'}")
    
    def _authenticate(self):
        """Authenticate with Adobe Firefly"""
        try:
            # Adobe OAuth flow would go here
            # For demo purposes, we'll simulate this
            logger.info("Adobe authentication would happen here")
            
        except Exception as e:
            logger.error(f"Adobe authentication failed: {e}")
    
    def generate_image(self, prompt: str, aspect_ratio: str, **kwargs) -> Optional[bytes]:
        """Generate image using Adobe Firefly"""
        try:
            self.usage_stats['requests'] += 1
            
            # Placeholder for actual Firefly API call
            logger.info(f"Would generate image with Firefly: {prompt[:50]}...")
            
            # For demo purposes, return None (fallback to next provider)
            self.usage_stats['failures'] += 1
            return None
            
        except Exception as e:
            logger.error(f"Adobe Firefly generation failed: {e}")
            self.usage_stats['failures'] += 1
            return None
    
    def health_check(self) -> bool:
        """Check Adobe API availability"""
        try:
            return bool(self.client_id and self.client_secret)
            
        except Exception as e:
            logger.error(f"Adobe health check failed: {e}")
            return False

class MockProvider(GenAIProvider):
    """Mock provider for testing and development"""
    
    def __init__(self):
        super().__init__("mock")
        self.available = True
        self.cost_per_image = 0.001  # Very cheap for testing
        
        logger.info("Mock provider initialized for development")
    
    def generate_image(self, prompt: str, aspect_ratio: str, **kwargs) -> Optional[bytes]:
        """Generate mock image"""
        try:
            self.usage_stats['requests'] += 1
            
            # Create a simple colored rectangle as mock image
            size_mapping = {
                '1x1': (512, 512),
                '9x16': (512, 912),
                '16x9': (912, 512)
            }
            
            size = size_mapping.get(aspect_ratio, (512, 512))
            
            # Create image with random color based on prompt hash
            import hashlib
            color_hash = int(hashlib.md5(prompt.encode()).hexdigest()[:6], 16)
            color = (
                (color_hash >> 16) & 255,
                (color_hash >> 8) & 255,
                color_hash & 255
            )
            
            image = Image.new('RGB', size, color)
            
            # Add some text to indicate it's a mock
            from PIL import ImageDraw, ImageFont
            draw = ImageDraw.Draw(image)
            
            try:
                # Try to load a font
                font = ImageFont.load_default()
            except:
                font = None
            
            text = f"MOCK IMAGE\n{aspect_ratio}\n{prompt[:20]}..."
            draw.text((10, 10), text, fill='white', font=font)
            
            # Convert to bytes
            img_buffer = io.BytesIO()
            image.save(img_buffer, format='PNG')
            
            self.usage_stats['successes'] += 1
            self.usage_stats['total_cost'] += self.cost_per_image
            
            return img_buffer.getvalue()
            
        except Exception as e:
            logger.error(f"Mock generation failed: {e}")
            self.usage_stats['failures'] += 1
            return None
    
    def health_check(self) -> bool:
        """Mock provider is always healthy"""
        return True

class GenAIClientManager:
    """Manager for multiple GenAI providers with fallback strategy"""
    
    def __init__(self):
        # Initialize providers in priority order
        self.providers = [
            OpenAIProvider(),
            GoogleGeminiProvider(), 
            AdobeFireflyProvider(),
            MockProvider()  # Always available as fallback
        ]
        
        # Filter to available providers
        self.available_providers = [p for p in self.providers if p.available]
        
        logger.info(f"GenAI Manager initialized with {len(self.available_providers)} providers: " +
                   ", ".join([p.name for p in self.available_providers]))
    
    def generate_image(self, prompt: str, aspect_ratio: str = "1x1", **kwargs) -> Optional[bytes]:
        """Generate image with fallback strategy"""
        
        for provider in self.available_providers:
            try:
                logger.info(f"Attempting generation with {provider.name}")
                
                image_data = provider.generate_image(prompt, aspect_ratio, **kwargs)
                
                if image_data:
                    logger.info(f"Successfully generated image with {provider.name}")
                    return image_data
                else:
                    logger.warning(f"Generation failed with {provider.name}, trying next provider")
                    
            except Exception as e:
                logger.error(f"Provider {provider.name} failed with error: {e}")
                continue
        
        logger.error("All providers failed to generate image")
        return None
    
    def health_check(self) -> Dict[str, bool]:
        """Check health of all providers"""
        return {provider.name: provider.health_check() for provider in self.providers}
    
    def get_usage_stats(self) -> Dict[str, Dict]:
        """Get usage statistics for all providers"""
        return {
            provider.name: {
                **provider.usage_stats,
                'success_rate': (
                    provider.usage_stats['successes'] / provider.usage_stats['requests'] 
                    if provider.usage_stats['requests'] > 0 else 0
                ),
                'available': provider.available
            }
            for provider in self.providers
        }
    
    def get_best_provider(self) -> Optional[GenAIProvider]:
        """Get the best available provider based on success rate"""
        available = [p for p in self.providers if p.available and p.usage_stats['requests'] > 0]
        
        if not available:
            return self.available_providers[0] if self.available_providers else None
        
        # Sort by success rate
        best = max(available, key=lambda p: (
            p.usage_stats['successes'] / p.usage_stats['requests']
            if p.usage_stats['requests'] > 0 else 0
        ))
        
        return best
    
    def estimate_cost(self, num_images: int, provider_name: Optional[str] = None) -> float:
        """Estimate cost for generating images"""
        if provider_name:
            provider = next((p for p in self.providers if p.name == provider_name), None)
            if provider:
                return num_images * provider.cost_per_image
        
        # Use best available provider for estimation
        best_provider = self.get_best_provider()
        if best_provider:
            return num_images * best_provider.cost_per_image
        
        return 0.0