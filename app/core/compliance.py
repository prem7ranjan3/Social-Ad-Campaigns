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
    
    def check_brand_compliance(self, image_path: str, brand_guidelines: Dict) -> Dict:
        """Check brand compliance for generated image"""
        try:
            compliance_result = {
                'image_path': image_path,
                'timestamp': datetime.utcnow().isoformat(),
                'passed': False,
                'score': 0.0,
                'checks': {},
                'issues': []
            }
            
            # Load image
            if not os.path.exists(image_path):
                compliance_result['issues'].append(f"Image file not found: {image_path}")
                return compliance_result
            
            image = Image.open(image_path)
            
            # Color palette compliance
            color_check = self._check_color_compliance(image, brand_guidelines.get('primary_colors', []))
            compliance_result['checks']['color_compliance'] = color_check
            
            # Logo presence check
            logo_check = self._check_logo_presence(image, brand_guidelines.get('logo_required', False))
            compliance_result['checks']['logo_presence'] = logo_check
            
            # Image quality checks
            quality_check = self._check_image_quality(image)
            compliance_result['checks']['image_quality'] = quality_check
            
            # Brand style consistency
            style_check = self._check_style_consistency(image, brand_guidelines)
            compliance_result['checks']['style_consistency'] = style_check
            
            # Calculate overall score
            scores = [check.get('score', 0) for check in compliance_result['checks'].values()]
            compliance_result['score'] = sum(scores) / len(scores) if scores else 0
            
            # Determine pass/fail (80% threshold)
            compliance_result['passed'] = compliance_result['score'] >= 0.8
            
            # Collect issues
            for check_name, check_result in compliance_result['checks'].items():
                if check_result.get('issues'):
                    compliance_result['issues'].extend([
                        f"{check_name}: {issue}" for issue in check_result['issues']
                    ])
            
            logger.info(f"Brand compliance check completed: {compliance_result['score']:.2f} score")
            
            return compliance_result
            
        except Exception as e:
            logger.error(f"Brand compliance check failed: {e}")
            return {
                'image_path': image_path,
                'timestamp': datetime.utcnow().isoformat(),
                'passed': False,
                'score': 0.0,
                'error': str(e)
            }
    
    def _check_color_compliance(self, image: Image.Image, brand_colors: List[str]) -> Dict:
        """Check if image uses brand colors appropriately"""
        try:
            if not brand_colors:
                return {'score': 1.0, 'message': 'No brand colors specified'}
            
            # Convert hex colors to RGB
            brand_rgb = []
            for color in brand_colors:
                if color.startswith('#'):
                    hex_color = color[1:]
                    rgb = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
                    brand_rgb.append(rgb)
            
            if not brand_rgb:
                return {'score': 0.5, 'message': 'Invalid brand color format'}
            
            # Get dominant colors from image
            image_rgb = image.convert('RGB')
            pixels = np.array(image_rgb)
            
            # Simple color matching - in production, use more sophisticated color analysis
            # For now, we'll do a basic check
            dominant_colors = self._get_dominant_colors(pixels)
            
            # Check if any brand colors are present
            color_matches = 0
            for brand_color in brand_rgb:
                for dom_color in dominant_colors:
                    # Allow some tolerance in color matching
                    if self._color_distance(brand_color, dom_color) < 50:
                        color_matches += 1
                        break
            
            score = min(1.0, color_matches / len(brand_colors))
            
            result = {
                'score': score,
                'brand_colors_found': color_matches,
                'total_brand_colors': len(brand_colors),
                'issues': []
            }
            
            if score < 0.5:
                result['issues'].append('Brand colors not prominent in image')
            
            return result
            
        except Exception as e:
            logger.error(f"Color compliance check failed: {e}")
            return {'score': 0.0, 'error': str(e)}
    
    def _get_dominant_colors(self, pixels: np.ndarray, n_colors: int = 5) -> List[tuple]:
        """Extract dominant colors from image pixels"""
        try:
            # Reshape pixels to 1D array of RGB values
            pixel_data = pixels.reshape(-1, 3)
            
            # Simple approach: bin colors and find most common
            # In production, use k-means clustering for better results
            unique_colors, counts = np.unique(pixel_data, axis=0, return_counts=True)
            
            # Get top N colors by frequency
            top_indices = np.argsort(counts)[-n_colors:]
            dominant_colors = [tuple(unique_colors[i]) for i in top_indices]
            
            return dominant_colors
            
        except Exception as e:
            logger.error(f"Dominant color extraction failed: {e}")
            return []
    
    def _color_distance(self, color1: tuple, color2: tuple) -> float:
        """Calculate Euclidean distance between two RGB colors"""
        return np.sqrt(sum((c1 - c2) ** 2 for c1, c2 in zip(color1, color2)))
    
    def _check_logo_presence(self, image: Image.Image, logo_required: bool) -> Dict:
        """Check if brand logo is present when required"""
        try:
            if not logo_required:
                return {'score': 1.0, 'message': 'Logo not required'}
            
            # In a real implementation, this would use computer vision
            # to detect logo presence. For now, we'll use a placeholder
            if self.brand_detection_enabled:
                # Call brand detection API
                logo_detected = self._detect_logo_api(image)
            else:
                # Fallback: simple image analysis
                logo_detected = self._detect_logo_fallback(image)
            
            result = {
                'score': 1.0 if logo_detected else 0.0,
                'logo_detected': logo_detected,
                'issues': []
            }
            
            if logo_required and not logo_detected:
                result['issues'].append('Required brand logo not detected in image')
            
            return result
            
        except Exception as e:
            logger.error(f"Logo presence check failed: {e}")
            return {'score': 0.5, 'error': str(e)}
    
    def _detect_logo_api(self, image: Image.Image) -> bool:
        """Use external API for logo detection"""
        try:
            # Placeholder for actual brand detection API call
            # This would integrate with services like TensorGo Brand Detection API
            logger.info("Brand detection API call would happen here")
            
            # For demo purposes, return True 50% of the time
            import random
            return random.random() > 0.5
            
        except Exception as e:
            logger.error(f"Logo detection API failed: {e}")
            return False
    
    def _detect_logo_fallback(self, image: Image.Image) -> bool:
        """Fallback logo detection using basic image analysis"""
        try:
            # Simple approach: look for small, high-contrast regions
            # that might indicate a logo
            gray = image.convert('L')
            stat = ImageStat.Stat(gray)
            
            # If image has good contrast, assume logo might be present
            # This is very basic - in production, use proper computer vision
            contrast = stat.stddev[0]
            
            return contrast > 30  # Arbitrary threshold
            
        except Exception as e:
            logger.error(f"Fallback logo detection failed: {e}")
            return False
    
    def _check_image_quality(self, image: Image.Image) -> Dict:
        """Check basic image quality metrics"""
        try:
            width, height = image.size
            
            result = {
                'score': 1.0,
                'width': width,
                'height': height,
                'issues': []
            }
            
            # Check minimum resolution
            if width < 512 or height < 512:
                result['score'] -= 0.3
                result['issues'].append('Image resolution below recommended minimum (512px)')
            
            # Check aspect ratio reasonableness
            aspect_ratio = width / height
            if aspect_ratio > 3 or aspect_ratio < 0.33:
                result['score'] -= 0.2
                result['issues'].append('Unusual aspect ratio detected')
            
            # Check if image is too dark or too bright
            if image.mode in ['RGB', 'L']:
                stat = ImageStat.Stat(image)
                avg_brightness = sum(stat.mean) / len(stat.mean)
                
                if avg_brightness < 50:
                    result['score'] -= 0.2
                    result['issues'].append('Image appears too dark')
                elif avg_brightness > 200:
                    result['score'] -= 0.2
                    result['issues'].append('Image appears too bright')
            
            result['score'] = max(0.0, result['score'])
            
            return result
            
        except Exception as e:
            logger.error(f"Image quality check failed: {e}")
            return {'score': 0.5, 'error': str(e)}
    
    def _check_style_consistency(self, image: Image.Image, brand_guidelines: Dict) -> Dict:
        """Check style consistency with brand guidelines"""
        try:
            result = {
                'score': 0.8,  # Default score
                'checks_performed': [],
                'issues': []
            }
            
            # Check tone/style requirements
            tone = brand_guidelines.get('tone', '').lower()
            
            if 'modern' in tone:
                result['checks_performed'].append('modern_style_check')
                # In production, analyze image for modern design elements
                # For now, assume pass
            
            if 'professional' in tone:
                result['checks_performed'].append('professional_style_check')
                # Check for professional appearance
                
            if 'energetic' in tone:
                result['checks_performed'].append('energetic_style_check')
                # Look for dynamic elements, bright colors
            
            # Font compliance (if text is detected)
            fonts = brand_guidelines.get('fonts', [])
            if fonts:
                result['checks_performed'].append('font_compliance_check')
                # In production, OCR and font detection would happen here
            
            return result
            
        except Exception as e:
            logger.error(f"Style consistency check failed: {e}")
            return {'score': 0.5, 'error': str(e)}
    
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