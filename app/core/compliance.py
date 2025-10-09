"""
Brand compliance and legal content checking engine
Automated validation of brand guidelines and legal requirements
"""
import logging
import os
import json
from typing import Dict, List, Optional, Any
from PIL import Image, ImageStat
import numpy as np
from datetime import datetime
import re
from pathlib import Path

logger = logging.getLogger(__name__)

class ComplianceEngine:
    """Engine for brand compliance and legal content validation"""
    
    def __init__(self):
        self.prohibited_words = self._load_prohibited_words()
        self.brand_detection_enabled = self._check_brand_detection_api()
        
        logger.info("Compliance Engine initialized")
    
    def _load_prohibited_words(self) -> Dict[str, List[str]]:
        """Load prohibited words by region"""
        return {
            'global': [
                # General prohibited words
                'fake', 'scam', 'illegal', 'guaranteed', 'miracle',
                'instant wealth', 'get rich quick', 'free money',
                'work from home', 'no risk', 'easy money'
            ],
            'US': [
                # US-specific COPPA and FTC compliance
                'kids', 'children under 13', 'child-directed',
                'collect personal information', 'share with friends'
            ],
            'EU': [
                # GDPR compliance
                'automatic data collection', 'track users',
                'share personal data', 'no privacy policy'
            ],
            'medical': [
                # Medical/health claims
                'cure', 'treatment', 'diagnose', 'prevent disease',
                'medical breakthrough', 'FDA approved' 
            ]
        }
    
    def _check_brand_detection_api(self) -> bool:
        """Check if brand detection API is available"""
        # In a real implementation, this would check for API credentials
        # and test the brand detection service
        return bool(os.environ.get('BRAND_DETECTION_API_KEY'))
    
    def check_brand_compliance(self, campaign_id: str, asset_path: str) -> dict:
        """
        Check if generated asset complies with brand guidelines
        
        Args:
            campaign_id: Campaign identifier
            asset_path: Path to the generated asset
            
        Returns:
            dict: Compliance check results
        """
        try:
            # Basic compliance checks
            compliance_results = {
                "campaign_id": campaign_id,
                "asset_path": asset_path,
                "timestamp": datetime.now().isoformat(),
                "status": "compliant",
                "checks": {
                    "image_exists": False,
                    "valid_format": False,
                    "size_check": False
                },
                "details": []
            }

            # Check if image exists
            image_path = Path(asset_path)
            if not image_path.exists():
                compliance_results["status"] = "non_compliant"
                compliance_results["details"].append("Image file not found")
                return compliance_results

            compliance_results["checks"]["image_exists"] = True

            # Check file format
            if not image_path.suffix.lower() in ['.png', '.jpg', '.jpeg']:
                compliance_results["status"] = "non_compliant"
                compliance_results["details"].append("Invalid image format")
                return compliance_results

            compliance_results["checks"]["valid_format"] = True

            # Check file size
            file_size = image_path.stat().st_size
            if file_size > 5 * 1024 * 1024:  # 5MB limit
                compliance_results["status"] = "non_compliant"
                compliance_results["details"].append("File size exceeds 5MB limit")
                return compliance_results

            compliance_results["checks"]["size_check"] = True

            # If all checks pass
            if not compliance_results["details"]:
                compliance_results["details"].append("All compliance checks passed")

            return compliance_results

        except Exception as e:
            logger.error(f"Compliance check failed: {e}")
            return {
                "campaign_id": campaign_id,
                "asset_path": asset_path,
                "timestamp": datetime.now().isoformat(),
                "status": "error",
                "error": str(e)
            }
    
    def check_legal_compliance(self, content_text: str, legal_requirements: Dict) -> Dict:
        """Check legal compliance of campaign content"""
        try:
            compliance_result = {
                'timestamp': datetime.utcnow().isoformat(),
                'passed': True,
                'violations': [],
                'checks_performed': []
            }
            
            # Check prohibited words
            violations = self._check_prohibited_words(content_text, legal_requirements)
            compliance_result['violations'].extend(violations)
            compliance_result['checks_performed'].append('prohibited_words')
            
            # COPPA compliance check
            if legal_requirements.get('age_appropriate'):
                coppa_violations = self._check_coppa_compliance(content_text)
                compliance_result['violations'].extend(coppa_violations)
                compliance_result['checks_performed'].append('coppa_compliance')
            
            # GDPR compliance check
            if 'GDPR' in legal_requirements.get('region_specific', []):
                gdpr_violations = self._check_gdpr_compliance(content_text)
                compliance_result['violations'].extend(gdpr_violations)
                compliance_result['checks_performed'].append('gdpr_compliance')
            
            # Medical/health claims check
            health_violations = self._check_health_claims(content_text)
            compliance_result['violations'].extend(health_violations)
            compliance_result['checks_performed'].append('health_claims')
            
            # Overall pass/fail
            compliance_result['passed'] = len(compliance_result['violations']) == 0
            
            logger.info(f"Legal compliance check: {len(compliance_result['violations'])} violations found")
            
            return compliance_result
            
        except Exception as e:
            logger.error(f"Legal compliance check failed: {e}")
            return {
                'timestamp': datetime.utcnow().isoformat(),
                'passed': False,
                'error': str(e)
            }
    
    def _check_prohibited_words(self, text: str, requirements: Dict) -> List[str]:
        """Check for prohibited words based on region"""
        violations = []
        text_lower = text.lower()
        
        # Check global prohibited words
        for word in self.prohibited_words['global']:
            if word.lower() in text_lower:
                violations.append(f"Prohibited word detected: '{word}'")
        
        # Check region-specific words
        region = requirements.get('region', 'global')
        if region in self.prohibited_words:
            for word in self.prohibited_words[region]:
                if word.lower() in text_lower:
                    violations.append(f"Region-prohibited word detected: '{word}' (region: {region})")
        
        return violations
    
    def _check_coppa_compliance(self, text: str) -> List[str]:
        """Check COPPA compliance for child-directed content"""
        violations = []
        text_lower = text.lower()
        
        # COPPA-related patterns
        coppa_patterns = [
            r'\bkids?\b',
            r'\bchildren\b',
            r'\bunder 13\b',
            r'\bpersonal information\b',
            r'\bcollect.*data\b'
        ]
        
        for pattern in coppa_patterns:
            if re.search(pattern, text_lower):
                violations.append(f"COPPA concern: Content may target children - '{pattern}'")
        
        return violations
    
    def _check_gdpr_compliance(self, text: str) -> List[str]:
        """Check GDPR compliance for EU markets"""
        violations = []
        text_lower = text.lower()
        
        # GDPR-related patterns
        gdpr_patterns = [
            r'\btrack\b.*\busers?\b',
            r'\bcollect\b.*\bdata\b',
            r'\bshare\b.*\binformation\b',
            r'\bno privacy policy\b'
        ]
        
        for pattern in gdpr_patterns:
            if re.search(pattern, text_lower):
                violations.append(f"GDPR concern: Data handling statement - '{pattern}'")
        
        return violations
    
    def _check_health_claims(self, text: str) -> List[str]:
        """Check for unauthorized health/medical claims"""
        violations = []
        text_lower = text.lower()
        
        # Health claim patterns
        health_patterns = [
            r'\bcure\b',
            r'\btreat\b.*\bdisease\b',
            r'\bprevent\b.*\billness\b',
            r'\bmedical breakthrough\b',
            r'\bfda approved\b',
            r'\bmiracle\b.*\bcure\b'
        ]
        
        for pattern in health_patterns:
            if re.search(pattern, text_lower):
                violations.append(f"Health claim violation: '{pattern}'")
        
        return violations
    
    def generate_compliance_report(self, campaign_id: str, brand_results: List[Dict], 
                                 legal_results: Dict) -> Dict:
        """Generate comprehensive compliance report"""
        try:
            report = {
                'campaign_id': campaign_id,
                'generated_at': datetime.utcnow().isoformat(),
                'brand_compliance': {
                    'total_assets_checked': len(brand_results),
                    'passed_assets': len([r for r in brand_results if r.get('passed', False)]),
                    'average_score': sum(r.get('score', 0) for r in brand_results) / len(brand_results) if brand_results else 0,
                    'common_issues': self._extract_common_issues(brand_results)
                },
                'legal_compliance': legal_results,
                'overall_status': 'compliant',
                'recommendations': []
            }
            
            # Determine overall status
            brand_pass_rate = report['brand_compliance']['passed_assets'] / report['brand_compliance']['total_assets_checked'] if report['brand_compliance']['total_assets_checked'] > 0 else 0
            legal_passed = legal_results.get('passed', True)
            
            if brand_pass_rate < 0.8 or not legal_passed:
                report['overall_status'] = 'non_compliant'
            elif brand_pass_rate < 0.9:
                report['overall_status'] = 'needs_review'
            
            # Generate recommendations
            if brand_pass_rate < 0.9:
                report['recommendations'].append('Review brand guidelines compliance for generated assets')
            
            if not legal_passed:
                report['recommendations'].append('Address legal compliance violations before campaign launch')
            
            if report['brand_compliance']['average_score'] < 0.8:
                report['recommendations'].append('Consider refining generation prompts for better brand alignment')
            
            return report
            
        except Exception as e:
            logger.error(f"Compliance report generation failed: {e}")
            return {
                'campaign_id': campaign_id,
                'error': str(e),
                'generated_at': datetime.utcnow().isoformat()
            }
    
    def _extract_common_issues(self, brand_results: List[Dict]) -> List[str]:
        """Extract most common brand compliance issues"""
        issue_counts = {}
        
        for result in brand_results:
            for issue in result.get('issues', []):
                issue_counts[issue] = issue_counts.get(issue, 0) + 1
        
        # Return top 5 most common issues
        sorted_issues = sorted(issue_counts.items(), key=lambda x: x[1], reverse=True)
        return [issue for issue, count in sorted_issues[:5]]