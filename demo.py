#!/usr/bin/env python3
"""
Test script to demonstrate the Creative Automation Pipeline functionality
Run this script to see the system in action with sample data
"""
import json
import time
import sys
import os
from pathlib import Path

# Mock implementations for demo purposes
class MockGenAIManager:
    def __init__(self):
        self.stats = {'requests': 0, 'successes': 0}
    
    def generate_image(self, prompt, aspect_ratio):
        print(f"  🎨 Generating image: {prompt[:50]}... ({aspect_ratio})")
        time.sleep(2)  # Simulate generation time
        self.stats['requests'] += 1
        self.stats['successes'] += 1
        return b"mock_image_data"
    
    def health_check(self):
        return {'openai': True, 'mock': True}

class MockComplianceEngine:
    def check_brand_compliance(self, image_path, guidelines):
        print(f"  ✅ Brand compliance check: {os.path.basename(image_path)}")
        return {'passed': True, 'score': 0.92}
    
    def check_legal_compliance(self, text, requirements):
        print(f"  ⚖️  Legal compliance check: {text[:30]}...")
        return {'passed': True, 'violations': []}

class MockStorageManager:
    def __init__(self, path):
        self.path = Path(path)
        self.path.mkdir(exist_ok=True)
    
    def save_campaign_brief(self, campaign_id, brief):
        brief_file = self.path / f"{campaign_id}_brief.json"
        with open(brief_file, 'w') as f:
            json.dump(brief, f, indent=2)
        print(f"  💾 Saved campaign brief: {brief_file}")
    
    def save_generated_asset(self, campaign_id, product, asset_data, aspect_ratio, language):
        asset_file = self.path / f"{campaign_id}_{product}_{aspect_ratio}_{language}.jpg"
        with open(asset_file, 'wb') as f:
            f.write(asset_data)
        print(f"  📁 Saved asset: {asset_file}")
        return str(asset_file)

def demo_pipeline():
    """Demonstrate the creative automation pipeline"""
    print("🚀 Creative Automation Pipeline Demo")
    print("=" * 50)
    
    # Load sample campaign brief
    sample_brief = {
        "campaign_id": "demo_campaign_001",
        "products": [
            {
                "name": "Wireless Headphones",
                "category": "electronics",
                "key_features": ["noise cancellation", "long battery life"],
                "existing_assets": []
            }
        ],
        "target_region": "North America",
        "target_audience": "tech-savvy millennials",
        "campaign_message": "Experience Premium Sound Quality",
        "brand_guidelines": {
            "primary_colors": ["#1E3A8A", "#F59E0B"],
            "tone": "modern and energetic",
            "logo_required": True
        },
        "localization": {
            "languages": ["en", "es"],
            "cultural_adaptations": True
        }
    }
    
    print("📋 Processing Campaign Brief:")
    print(f"  Campaign ID: {sample_brief['campaign_id']}")
    print(f"  Products: {len(sample_brief['products'])}")
    print(f"  Target Region: {sample_brief['target_region']}")
    print(f"  Languages: {', '.join(sample_brief['localization']['languages'])}")
    print()
    
    # Initialize components
    print("🔧 Initializing System Components...")
    storage_manager = MockStorageManager("./demo_storage")
    genai_manager = MockGenAIManager()
    compliance_engine = MockComplianceEngine()
    print("  ✅ All components initialized")
    print()
    
    # Save campaign brief
    print("💾 Saving Campaign Brief...")
    storage_manager.save_campaign_brief(
        sample_brief['campaign_id'], 
        sample_brief
    )
    print()
    
    # Generate assets for each product/language/aspect ratio combination
    print("🎨 Starting Asset Generation...")
    aspect_ratios = ["1x1", "9x16", "16x9"]
    languages = sample_brief['localization']['languages']
    
    generated_assets = []
    
    for product in sample_brief['products']:
        print(f"\n📱 Processing Product: {product['name']}")
        
        for aspect_ratio in aspect_ratios:
            for language in languages:
                print(f"  🌍 Generating {aspect_ratio} asset in {language}")
                
                # Create generation prompt
                prompt = f"""
                Create a professional social media advertisement for {product['name']}.
                Campaign: {sample_brief['campaign_message']}
                Features: {', '.join(product['key_features'])}
                Style: {sample_brief['brand_guidelines']['tone']}
                Language: {language}
                Format: {aspect_ratio}
                """
                
                # Generate image
                image_data = genai_manager.generate_image(prompt.strip(), aspect_ratio)
                
                if image_data:
                    # Save generated asset
                    asset_path = storage_manager.save_generated_asset(
                        sample_brief['campaign_id'],
                        product['name'].replace(' ', '_').lower(),
                        image_data,
                        aspect_ratio,
                        language
                    )
                    
                    generated_assets.append({
                        'product': product['name'],
                        'aspect_ratio': aspect_ratio,
                        'language': language,
                        'path': asset_path
                    })
    
    print(f"\n✅ Generated {len(generated_assets)} assets")
    print()
    
    # Run compliance checks
    print("🔍 Running Compliance Checks...")
    brand_results = []
    
    for asset in generated_assets:
        brand_result = compliance_engine.check_brand_compliance(
            asset['path'], 
            sample_brief['brand_guidelines']
        )
        brand_results.append(brand_result)
    
    legal_result = compliance_engine.check_legal_compliance(
        sample_brief['campaign_message'],
        sample_brief.get('compliance', {})
    )
    
    print(f"  📊 Brand compliance average score: {sum(r['score'] for r in brand_results) / len(brand_results):.2f}")
    print(f"  ⚖️  Legal compliance: {'✅ PASSED' if legal_result['passed'] else '❌ FAILED'}")
    print()
    
    # Generate summary report
    print("📈 Campaign Summary Report:")
    print("-" * 30)
    print(f"Campaign ID: {sample_brief['campaign_id']}")
    print(f"Products Processed: {len(sample_brief['products'])}")
    print(f"Assets Generated: {len(generated_assets)}")
    print(f"Languages: {len(languages)}")
    print(f"Aspect Ratios: {len(aspect_ratios)}")
    print(f"Brand Compliance Score: {sum(r['score'] for r in brand_results) / len(brand_results):.2f}/1.00")
    print(f"Legal Compliance: {'PASSED' if legal_result['passed'] else 'FAILED'}")
    print(f"Generation Success Rate: {(genai_manager.stats['successes'] / genai_manager.stats['requests'] * 100):.1f}%")
    print()
    
    # List generated files
    print("📁 Generated Files:")
    for asset in generated_assets:
        print(f"  • {os.path.basename(asset['path'])} ({asset['product']}, {asset['aspect_ratio']}, {asset['language']})")
    
    print(f"\n📂 All files saved to: {os.path.abspath('demo_storage')}")
    print()
    
    # Simulate monitoring agent
    print("🤖 Monitoring Agent Status:")
    agent_report = {
        'campaign_health': 'excellent',
        'issues_detected': 0,
        'asset_diversity': 1.0,
        'recommendation': 'Campaign ready for launch'
    }
    
    for key, value in agent_report.items():
        print(f"  • {key.replace('_', ' ').title()}: {value}")
    
    print("\n🎉 Demo completed successfully!")
    print("=" * 50)
    
    return {
        'campaign_id': sample_brief['campaign_id'],
        'assets_generated': len(generated_assets),
        'compliance_score': sum(r['score'] for r in brand_results) / len(brand_results),
        'success_rate': genai_manager.stats['successes'] / genai_manager.stats['requests']
    }

def main():
    """Main demo function"""
    try:
        print("Creative Automation Pipeline - Interactive Demo")
        print("This demo simulates the complete workflow without requiring API keys")
        print()
        
        # Run the demo
        results = demo_pipeline()
        
        print("\nDemo Results:")
        for key, value in results.items():
            print(f"  {key}: {value}")
        
        return 0
        
    except KeyboardInterrupt:
        print("\n\n🛑 Demo interrupted by user")
        return 1
    except Exception as e:
        print(f"\n❌ Demo failed with error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())