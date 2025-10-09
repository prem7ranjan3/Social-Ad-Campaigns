import os
import json
import requests
import logging
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)

class StorageManager:
    def __init__(self, storage_path):
        self.storage_path = Path(storage_path)
        self.campaigns_path = self.storage_path / 'campaigns'
        self.assets_path = self.storage_path / 'assets'
        
        # Create directories if they don't exist
        self.campaigns_path.mkdir(parents=True, exist_ok=True)
        self.assets_path.mkdir(parents=True, exist_ok=True)

    def process_existing_asset(self, campaign_id: str, asset_url: str, *args, **kwargs) -> str:
        """
        Process and store an existing asset URL with flexible arguments.

        Positional args (optional, in order):
            - aspect_ratio (str)
            - products (list)
            - description (str)
            - prompt (str)
            - size (str)

        Keyword args are merged into metadata.

        Returns path to saved asset file.
        """
        try:
            # Basic URL validation
            if not isinstance(asset_url, str) or not asset_url.startswith(("http://", "https://")):
                raise ValueError(f"Invalid image URL: {asset_url}")

            # Map positional args to known fields
            aspect_ratio = args[0] if len(args) > 0 else kwargs.get('aspect_ratio')
            products = args[1] if len(args) > 1 else kwargs.get('products')
            description = args[2] if len(args) > 2 else kwargs.get('description')
            prompt = args[3] if len(args) > 3 else kwargs.get('prompt')
            size = args[4] if len(args) > 4 else kwargs.get('size')

            # Ensure campaign directory exists
            campaign_dir = self.assets_path / campaign_id
            campaign_dir.mkdir(parents=True, exist_ok=True)

            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            asset_path = campaign_dir / f"asset_{timestamp}.png"

            # Download and save image
            resp = requests.get(asset_url, timeout=30)
            resp.raise_for_status()
            with open(asset_path, 'wb') as f:
                f.write(resp.content)

            # Build metadata
            metadata = {
                'original_url': asset_url,
                'stored_path': str(asset_path),
                'aspect_ratio': aspect_ratio,
                'products': products,
                'description': description,
                'prompt': prompt,
                'size': size,
                'created_at': timestamp
            }
            # Merge any extra kwargs (kwargs override positional mapped values)
            metadata.update({k: v for k, v in kwargs.items() if k not in metadata or kwargs.get(k) is not None})

            metadata_path = asset_path.with_suffix('.json')
            with open(metadata_path, 'w') as mf:
                json.dump(metadata, mf, indent=2)

            logger.info(f"Stored asset for campaign {campaign_id}: {asset_path}")
            return str(asset_path)

        except Exception as e:
            logger.error(f"Failed to process asset: {e}")
            raise

    def save_campaign_brief(self, campaign_id: str, brief_data: dict) -> bool:
        """
        Save campaign brief data to storage
        Args:
            campaign_id: Unique identifier for the campaign
            brief_data: Dictionary containing campaign brief data
        Returns:
            bool: True if save successful, False otherwise
        """
        try:
            brief_path = self.campaigns_path / f"{campaign_id}.json"
            
            # Add timestamp to brief data
            brief_data['created_at'] = datetime.now().isoformat()
            
            with open(brief_path, 'w') as f:
                json.dump(brief_data, f, indent=2)
            
            logger.info(f"Campaign brief saved: {campaign_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save campaign brief: {e}")
            return False

    def save_generated_asset(self, campaign_id: str, asset_url: str, **kwargs) -> str:
        """
        Save a generated asset from URL to local storage
        
        Args:
            campaign_id: Campaign identifier
            asset_url: URL of the generated image
            **kwargs: Additional metadata (prompt, size, etc.)
            
        Returns:
            str: Path to the saved asset
        """
        try:
            campaign_dir = self.assets_path / campaign_id
            campaign_dir.mkdir(exist_ok=True)
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            asset_path = campaign_dir / f"asset_{timestamp}.png"
            
            # Download and save image
            response = requests.get(asset_url)
            response.raise_for_status()
            
            with open(asset_path, 'wb') as f:
                f.write(response.content)
            
            # Save metadata
            metadata = {
                'original_url': asset_url,
                'timestamp': timestamp,
                **kwargs  # Include all additional metadata
            }
            
            metadata_path = asset_path.with_suffix('.json')
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            logger.info(f"Generated asset saved successfully: {asset_path}")
            return str(asset_path)
            
        except Exception as e:
            logger.error(f"Failed to save generated asset: {e}")
            raise