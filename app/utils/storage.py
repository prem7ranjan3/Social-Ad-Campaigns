import os
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

class StorageManager:
    def __init__(self, storage_path):
        self.storage_path = Path(storage_path)
        self.campaigns_path = self.storage_path / 'campaigns'
        self.assets_path = self.storage_path / 'assets'
        
        # Create directories if they don't exist
        os.makedirs(self.campaigns_path, exist_ok=True)
        os.makedirs(self.assets_path, exist_ok=True)

    def save_campaign_brief(self, campaign_id: str, brief_data: dict) -> bool:
        try:
            campaign_file = self.campaigns_path / f"{campaign_id}.json"
            with open(campaign_file, 'w') as f:
                json.dump(brief_data, f, indent=2)
            logger.info(f"Campaign brief saved: {campaign_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to save campaign brief: {e}")
            return False

    def get_campaign_brief(self, campaign_id: str) -> dict:
        try:
            campaign_file = self.campaigns_path / f"{campaign_id}.json"
            if campaign_file.exists():
                with open(campaign_file, 'r') as f:
                    return json.load(f)
            return None
        except Exception as e:
            logger.error(f"Failed to get campaign brief: {e}")
            return None

    def health_check(self):
        return True

    def get_usage_stats(self):
        return {}