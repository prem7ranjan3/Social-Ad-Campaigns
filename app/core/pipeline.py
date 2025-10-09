"""
Core pipeline for creative automation
Handles campaign processing, asset generation, and orchestration
"""
import json
import logging
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
import uuid

logger = logging.getLogger(__name__)

class CampaignStatus(Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    GENERATING = "generating"
    COMPLIANCE_CHECK = "compliance_check"
    COMPLETED = "completed"
    FAILED = "failed"

@dataclass
class GenerationTask:
    product_name: str
    aspect_ratio: str
    language: str
    prompt: str
    existing_asset: Optional[str] = None
    status: str = "pending"
    generated_asset: Optional[str] = None
    error: Optional[str] = None

@dataclass
class Campaign:
    campaign_id: str
    brief: Dict[str, Any]
    status: CampaignStatus
    created_at: datetime
    updated_at: datetime
    tasks: List[GenerationTask]
    compliance_report: Optional[Dict] = None
    metrics: Optional[Dict] = None

class CreativePipeline:
    """Main pipeline orchestrator for creative automation"""
    
    def __init__(self, storage_manager, genai_manager, compliance_engine):
        self.storage_manager = storage_manager
        self.genai_manager = genai_manager
        self.compliance_engine = compliance_engine
        
        # Event callbacks for real-time updates
        self.on_generation_progress = None
        self.on_compliance_update = None
        self.on_campaign_complete = None
        
        # Campaign tracking
        self.campaigns: Dict[str, Campaign] = {}
        self.processing_queue = []
        self.stats = {
            'campaigns_processed': 0,
            'assets_generated': 0,
            'success_rate': 0.0,
            'average_processing_time': 0.0
        }
        
        # Start background processing thread
        self._processing_thread = threading.Thread(target=self._process_queue, daemon=True)
        self._processing_thread.start()
        
        logger.info("Creative Pipeline initialized")

    def process_campaign_brief(self, brief_data):
        try:
            campaign_id = brief_data.get('campaign_id')
            if not campaign_id:
                raise ValueError("Campaign ID is required")

            prompt = brief_data.get('campaign_message', '').strip()
            if not prompt:
                raise ValueError("campaign_message / prompt is required")

            # Generate image (make sure generate_image returns a URL string)
            image_url = self.genai_manager.generate_image(prompt=prompt,
                                                         size=brief_data.get('image_size', '1024x1024'))
            # Validate image URL returned by provider
            if not image_url or not isinstance(image_url, str) or not image_url.startswith(('http://', 'https://')):
                raise ValueError(f"Invalid image URL returned by provider: {image_url!r}")

            # Save generated asset (download & store) and metadata
            local_path = self.storage_manager.save_generated_asset(
                campaign_id,
                image_url,
                prompt=prompt,
                size=brief_data.get('image_size'),
                products=brief_data.get('products')
            )

            # Update and persist brief
            brief_data['generated_image_url'] = image_url
            brief_data['generated_image_path'] = local_path
            self.storage_manager.save_campaign_brief(campaign_id, brief_data)

            logger.info(f"Campaign {campaign_id} processed, image saved to {local_path}")
            return campaign_id

        except Exception as e:
            logger.error(f"Failed to process campaign brief: {e}")
            raise

    def _validate_brief(self, brief_data: Dict[str, Any]) -> None:
        """Validate campaign brief structure and required fields"""
        required_fields = ['products', 'target_region', 'campaign_message']
        
        for field in required_fields:
            if field not in brief_data:
                raise ValueError(f"Missing required field: {field}")
        
        if not isinstance(brief_data['products'], list) or not brief_data['products']:
            raise ValueError("Products must be a non-empty list")
        
        for product in brief_data['products']:
            if 'name' not in product:
                raise ValueError("Each product must have a 'name' field")

    def _generate_tasks(self, brief_data: Dict[str, Any]) -> List[GenerationTask]:
        """Generate all required tasks for the campaign"""
        tasks = []
        
        # Standard aspect ratios
        aspect_ratios = ['1x1', '9x16', '16x9']
        
        # Languages for localization
        languages = brief_data.get('localization', {}).get('languages', ['en'])
        
        for product in brief_data['products']:
            for aspect_ratio in aspect_ratios:
                for language in languages:
                    # Generate prompt for this combination
                    prompt = self._generate_prompt(product, brief_data, aspect_ratio, language)
                    
                    # Check for existing assets
                    existing_asset = None
                    if 'existing_assets' in product and product['existing_assets']:
                        existing_asset = product['existing_assets'][0]  # Use first available
                    
                    task = GenerationTask(
                        product_name=product['name'],
                        aspect_ratio=aspect_ratio,
                        language=language,
                        prompt=prompt,
                        existing_asset=existing_asset
                    )
                    
                    tasks.append(task)
        
        return tasks

    def _generate_prompt(self, product: Dict, brief_data: Dict, aspect_ratio: str, language: str) -> str:
        """Generate AI prompt for asset creation"""
        base_prompt = f"""
        Create a professional social media advertisement for {product['name']}.
        
        Campaign Message: {brief_data['campaign_message']}
        Target Audience: {brief_data.get('target_audience', 'general audience')}
        Target Region: {brief_data['target_region']}
        
        Product Features: {', '.join(product.get('key_features', []))}
        
        Style Requirements:
        - Aspect ratio: {aspect_ratio}
        - Professional and engaging design
        - Include space for text overlay
        - High quality, commercial-grade appearance
        """
        
        # Add brand guidelines if available
        if 'brand_guidelines' in brief_data:
            guidelines = brief_data['brand_guidelines']
            base_prompt += f"""
            
            Brand Guidelines:
            - Primary colors: {', '.join(guidelines.get('primary_colors', []))}
            - Brand tone: {guidelines.get('tone', 'professional')}
            - Include brand logo if specified: {guidelines.get('logo_required', False)}
            """
        
        # Add localization considerations
        if language != 'en':
            base_prompt += f"""
            
            Localization:
            - Adapt for {language} language market
            - Consider cultural preferences for {brief_data['target_region']}
            - Ensure visual elements are culturally appropriate
            """
        
        return base_prompt.strip()

    def _process_queue(self) -> None:
        """Background thread to process campaign queue"""
        while True:
            try:
                if self.processing_queue:
                    campaign_id = self.processing_queue.pop(0)
                    self._process_campaign(campaign_id)
                else:
                    time.sleep(5)  # Wait before checking queue again
                    
            except Exception as e:
                logger.error(f"Error in processing queue: {e}")
                time.sleep(10)

    def _process_campaign(self, campaign_id: str) -> None:
        """Process a single campaign"""
        start_time = time.time()
        
        try:
            campaign = self.campaigns[campaign_id]
            campaign.status = CampaignStatus.PROCESSING
            campaign.updated_at = datetime.utcnow()
            
            logger.info(f"Starting processing for campaign {campaign_id}")
            
            # Process each generation task
            total_tasks = len(campaign.tasks)
            completed_tasks = 0
            
            for task in campaign.tasks:
                try:
                    # Update campaign status to generating
                    if campaign.status != CampaignStatus.GENERATING:
                        campaign.status = CampaignStatus.GENERATING
                        
                    # Generate asset
                    generated_asset = self._generate_asset(campaign_id, task)
                    
                    if generated_asset:
                        task.status = "completed"
                        task.generated_asset = generated_asset
                        self.stats['assets_generated'] += 1
                    else:
                        task.status = "failed"
                        task.error = "Generation failed"
                    
                    completed_tasks += 1
                    
                    # Emit progress update
                    if self.on_generation_progress:
                        self.on_generation_progress(campaign_id, {
                            'completed': completed_tasks,
                            'total': total_tasks,
                            'current_task': f"{task.product_name} ({task.aspect_ratio}, {task.language})"
                        })
                    
                except Exception as e:
                    logger.error(f"Task failed for {task.product_name}: {e}")
                    task.status = "failed"
                    task.error = str(e)
                    completed_tasks += 1
            
            # Run compliance checks
            campaign.status = CampaignStatus.COMPLIANCE_CHECK
            compliance_report = self._run_compliance_checks(campaign_id, campaign)
            campaign.compliance_report = compliance_report
            
            if self.on_compliance_update:
                self.on_compliance_update(campaign_id, compliance_report)
            
            # Calculate metrics
            processing_time = time.time() - start_time
            successful_tasks = len([t for t in campaign.tasks if t.status == "completed"])
            
            campaign.metrics = {
                'processing_time_seconds': processing_time,
                'total_tasks': total_tasks,
                'successful_tasks': successful_tasks,
                'success_rate': successful_tasks / total_tasks if total_tasks > 0 else 0,
                'assets_generated': successful_tasks
            }
            
            # Update campaign status
            campaign.status = CampaignStatus.COMPLETED if successful_tasks > 0 else CampaignStatus.FAILED
            campaign.updated_at = datetime.utcnow()
            
            # Update global stats
            self.stats['campaigns_processed'] += 1
            self._update_global_stats()
            
            # Emit completion event
            if self.on_campaign_complete:
                self.on_campaign_complete(campaign_id, {
                    'status': campaign.status.value,
                    'metrics': campaign.metrics,
                    'compliance': compliance_report
                })
            
            logger.info(f"Campaign {campaign_id} completed in {processing_time:.1f}s")
            
        except Exception as e:
            logger.error(f"Campaign {campaign_id} processing failed: {e}")
            if campaign_id in self.campaigns:
                self.campaigns[campaign_id].status = CampaignStatus.FAILED
                self.campaigns[campaign_id].updated_at = datetime.utcnow()

    def _generate_asset(self, campaign_id: str, task: GenerationTask) -> Optional[str]:
        """Generate a single asset using GenAI"""
        try:
            # If existing asset available, use it and just resize
            if task.existing_asset:
                logger.info(f"Using existing asset for {task.product_name}")
                output_path = self.storage_manager.process_existing_asset(
                    campaign_id, 
                    task.product_name,
                    task.existing_asset,
                    task.aspect_ratio,
                    task.language
                )
                return output_path
            
            # Generate new asset using GenAI
            logger.info(f"Generating new asset for {task.product_name} ({task.aspect_ratio}, {task.language})")
            
            generated_image = self.genai_manager.generate_image(
                prompt=task.prompt,
                aspect_ratio=task.aspect_ratio,
                style="professional advertisement"
            )
            
            if generated_image:
                # Save generated asset
                output_path = self.storage_manager.save_generated_asset(
                    campaign_id,
                    task.product_name,
                    generated_image,
                    task.aspect_ratio,
                    task.language
                )
                
                return output_path
            
            return None
            
        except Exception as e:
            logger.error(f"Asset generation failed: {e}")
            return None

    def _run_compliance_checks(self, campaign_id: str, campaign: Campaign) -> Dict:
        """Run brand compliance and legal checks"""
        try:
            logger.info(f"Running compliance checks for campaign {campaign_id}")
            
            compliance_report = {
                'campaign_id': campaign_id,
                'timestamp': datetime.utcnow().isoformat(),
                'brand_compliance': {},
                'legal_compliance': {},
                'overall_status': 'pending'
            }
            
            # Get generated assets
            generated_assets = [task.generated_asset for task in campaign.tasks 
                             if task.generated_asset]
            
            if not generated_assets:
                compliance_report['overall_status'] = 'no_assets'
                return compliance_report
            
            # Brand compliance checks
            brand_guidelines = campaign.brief.get('brand_guidelines', {})
            brand_results = []
            
            for asset_path in generated_assets:
                if asset_path:
                    brand_check = self.compliance_engine.check_brand_compliance(
                        asset_path, brand_guidelines
                    )
                    brand_results.append(brand_check)
            
            compliance_report['brand_compliance'] = {
                'total_assets': len(generated_assets),
                'checked_assets': len(brand_results),
                'passed': len([r for r in brand_results if r.get('passed', False)]),
                'issues': [r.get('issues', []) for r in brand_results],
                'average_score': sum(r.get('score', 0) for r in brand_results) / len(brand_results) if brand_results else 0
            }
            
            # Legal compliance checks
            legal_requirements = campaign.brief.get('compliance', {})
            legal_check = self.compliance_engine.check_legal_compliance(
                campaign.brief['campaign_message'],
                legal_requirements
            )
            
            compliance_report['legal_compliance'] = legal_check
            
            # Overall status
            brand_passed = compliance_report['brand_compliance']['passed'] > 0
            legal_passed = legal_check.get('passed', True)
            
            compliance_report['overall_status'] = (
                'passed' if brand_passed and legal_passed else 'issues_found'
            )
            
            # Save compliance report
            self.storage_manager.save_compliance_report(campaign_id, compliance_report)
            
            return compliance_report
            
        except Exception as e:
            logger.error(f"Compliance check failed: {e}")
            return {
                'campaign_id': campaign_id,
                'timestamp': datetime.utcnow().isoformat(),
                'overall_status': 'error',
                'error': str(e)
            }

    def _update_global_stats(self) -> None:
        """Update global pipeline statistics"""
        if self.campaigns:
            completed_campaigns = [c for c in self.campaigns.values() 
                                 if c.status == CampaignStatus.COMPLETED]
            
            if completed_campaigns:
                success_rates = [c.metrics['success_rate'] for c in completed_campaigns 
                               if c.metrics]
                processing_times = [c.metrics['processing_time_seconds'] for c in completed_campaigns 
                                  if c.metrics]
                
                self.stats['success_rate'] = sum(success_rates) / len(success_rates) if success_rates else 0
                self.stats['average_processing_time'] = sum(processing_times) / len(processing_times) if processing_times else 0

    def get_campaign_status(self, campaign_id: str) -> Optional[Dict]:
        """Get current status of a campaign"""
        if campaign_id not in self.campaigns:
            return None
        
        campaign = self.campaigns[campaign_id]
        
        return {
            'campaign_id': campaign_id,
            'status': campaign.status.value,
            'created_at': campaign.created_at.isoformat(),
            'updated_at': campaign.updated_at.isoformat(),
            'brief': campaign.brief,
            'tasks': [
                {
                    'product_name': task.product_name,
                    'aspect_ratio': task.aspect_ratio,
                    'language': task.language,
                    'status': task.status,
                    'generated_asset': task.generated_asset,
                    'error': task.error
                }
                for task in campaign.tasks
            ],
            'compliance_report': campaign.compliance_report,
            'metrics': campaign.metrics
        }

    def list_campaign_assets(self, campaign_id: str) -> List[Dict]:
        """List all generated assets for a campaign"""
        if campaign_id not in self.campaigns:
            return []
        
        campaign = self.campaigns[campaign_id]
        assets = []
        
        for task in campaign.tasks:
            if task.generated_asset:
                asset_info = {
                    'product_name': task.product_name,
                    'aspect_ratio': task.aspect_ratio,
                    'language': task.language,
                    'file_path': task.generated_asset,
                    'url': f"/api/assets/{campaign_id}/{task.product_name}/{task.aspect_ratio}/{task.language}"
                }
                assets.append(asset_info)
        
        return assets

    def get_compliance_report(self, campaign_id: str) -> Optional[Dict]:
        """Get compliance report for a campaign"""
        if campaign_id not in self.campaigns:
            return None
            
        return self.campaigns[campaign_id].compliance_report

    def regenerate_assets(self, campaign_id: str, products: Optional[List[str]] = None, 
                         aspect_ratios: Optional[List[str]] = None, force: bool = False) -> str:
        """Regenerate specific assets for a campaign"""
        if campaign_id not in self.campaigns:
            raise ValueError(f"Campaign {campaign_id} not found")
        
        campaign = self.campaigns[campaign_id]
        
        # Filter tasks to regenerate
        tasks_to_regenerate = []
        for task in campaign.tasks:
            if products and task.product_name not in products:
                continue
            if aspect_ratios and task.aspect_ratio not in aspect_ratios:
                continue
            if not force and task.status == "completed":
                continue
                
            # Reset task status
            task.status = "pending"
            task.generated_asset = None
            task.error = None
            tasks_to_regenerate.append(task)
        
        if tasks_to_regenerate:
            # Add back to processing queue
            self.processing_queue.append(campaign_id)
            campaign.status = CampaignStatus.PENDING
            campaign.updated_at = datetime.utcnow()
        
        task_id = str(uuid.uuid4())
        logger.info(f"Queued {len(tasks_to_regenerate)} tasks for regeneration (task_id: {task_id})")
        
        return task_id

    def get_stats(self) -> Dict:
        """Get pipeline performance statistics"""
        return {
            **self.stats,
            'active_campaigns': len([c for c in self.campaigns.values() 
                                   if c.status in [CampaignStatus.PROCESSING, CampaignStatus.GENERATING]]),
            'queue_length': len(self.processing_queue),
            'total_campaigns': len(self.campaigns)
        }