# Flask Application Entry Point
from flask import Flask, request, jsonify, render_template
from flask_socketio import SocketIO, emit
import os
import json
import logging
from datetime import datetime
from pathlib import Path

# Import core modules
from app.core.pipeline import CreativePipeline
from app.core.genai_client import GenAIClientManager
from app.core.compliance import ComplianceEngine
from app.agents.monitoring_agent import MonitoringAgent
from app.utils.storage import StorageManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_app(config=None):
    """Application factory pattern"""
    app = Flask(__name__)
    
     # Development configuration
    app.config['TESTING'] = True
    app.config['SECRET_KEY'] = 'dev-secret-key'
    app.config['BYPASS_AUTH'] = True
    # Configuration
    #app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')
    app.config['STORAGE_PATH'] = os.environ.get('LOCAL_STORAGE_PATH', './storage')
    #app.config['DEBUG'] = os.environ.get('FLASK_DEBUG', '0') == '1'
    
    # Initialize extensions
    socketio = SocketIO(app, cors_allowed_origins="*")
    
    # Initialize core components
    storage_manager = StorageManager(app.config['STORAGE_PATH'])
    genai_manager = GenAIClientManager()
    compliance_engine = ComplianceEngine()
    pipeline = CreativePipeline(storage_manager, genai_manager, compliance_engine)
    monitoring_agent = MonitoringAgent(pipeline)
    
    @app.route('/health')
    def health_check():
        """System health check endpoint"""
        try:
            # Check storage accessibility
            storage_ok = storage_manager.health_check()
            
            # Check GenAI providers
            genai_status = genai_manager.health_check()
            
            # Check agent status
            agent_ok = monitoring_agent.is_healthy()
            
            status = {
                'status': 'healthy' if all([storage_ok, any(genai_status.values()), agent_ok]) else 'degraded',
                'timestamp': datetime.utcnow().isoformat(),
                'components': {
                    'storage': 'ok' if storage_ok else 'error',
                    'genai_providers': genai_status,
                    'monitoring_agent': 'ok' if agent_ok else 'error'
                }
            }
            
            return jsonify(status), 200 if status['status'] == 'healthy' else 503
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return jsonify({'status': 'error', 'message': str(e)}), 500

    @app.route('/')
    def index():
        """Main dashboard page"""
        return render_template('index.html')

    @app.route('/api/campaigns', methods=['POST'])
    def create_campaign():
        """Create new campaign from brief"""
        try:
            # Handle both JSON and file upload
            if request.is_json:
                brief_data = request.get_json()
            else:
                if 'brief_file' not in request.files:
                    return jsonify({'error': 'No brief file provided'}), 400
                
                brief_file = request.files['brief_file']
                brief_data = json.load(brief_file)
            
            # Validate required fields
            required_fields = ['campaign_id', 'products', 'target_region', 'campaign_message']
            for field in required_fields:
                if field not in brief_data:
                    return jsonify({'error': f'Missing required field: {field}'}), 400
            
            # Process campaign
            campaign_id = pipeline.process_campaign_brief(brief_data)
            
            return jsonify({
                'success': True,
                'campaign_id': campaign_id,
                'message': 'Campaign processing started'
            }), 201
            
        except Exception as e:
            logger.error(f"Campaign creation failed: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route('/api/campaigns/<campaign_id>', methods=['GET'])
    def get_campaign_status(campaign_id):
        """Get status of a specific campaign"""
        try:
            # Check if campaign exists in storage
            campaign_data = storage_manager.get_campaign_brief(campaign_id)
            if not campaign_data:
                return jsonify({
                    "error": "Campaign not found",
                    "campaign_id": campaign_id
                }), 404

            # Get campaign assets
            asset_paths = storage_manager.list_campaign_assets(campaign_id)
            
            # Prepare response
            response = {
                "campaign_id": campaign_id,
                "status": "completed" if asset_paths else "processing",
                "brief": campaign_data,
                "assets": [str(path) for path in asset_paths] if asset_paths else [],
                "last_updated": campaign_data.get('last_updated', None)
            }

            return jsonify(response), 200

        except Exception as e:
            logger.error(f"Error getting campaign status: {e}")
            return jsonify({
                "error": "Failed to get campaign status",
                "details": str(e)
            }), 500

    @app.route('/api/campaigns/<campaign_id>/generate', methods=['POST'])
    def regenerate_assets(campaign_id):
        """Regenerate specific assets for campaign"""
        try:
            params = request.get_json() or {}
            
            # Start regeneration process
            task_id = pipeline.regenerate_assets(
                campaign_id, 
                products=params.get('products'),
                aspect_ratios=params.get('aspect_ratios'),
                force=params.get('force', False)
            )
            
            return jsonify({
                'success': True,
                'task_id': task_id,
                'message': 'Asset regeneration started'
            })
            
        except Exception as e:
            logger.error(f"Asset regeneration failed: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route('/api/campaigns/<campaign_id>/assets', methods=['GET'])
    def get_campaign_assets(campaign_id):
        """Get all assets for a specific campaign"""
        try:
            # First check if campaign exists
            campaign_data = storage_manager.get_campaign_brief(campaign_id)
            if not campaign_data:
                return jsonify({
                    "error": "Campaign not found",
                    "campaign_id": campaign_id
                }), 404

            # Get assets for the campaign
            assets = storage_manager.list_campaign_assets(campaign_id)
            
            response = {
                "campaign_id": campaign_id,
                "total_assets": len(assets),
                "assets": assets,
                "campaign_brief": campaign_data
            }

            # Add debug logging
            logger.info(f"Retrieved {len(assets)} assets for campaign {campaign_id}")
            logger.debug(f"Response data: {response}")

            return jsonify(response), 200

        except Exception as e:
            logger.error(f"Error getting campaign assets: {e}")
            return jsonify({
                "error": "Failed to get campaign assets",
                "details": str(e)
            }), 500

    @app.route('/api/campaigns/<campaign_id>/compliance', methods=['GET'])
    def get_campaign_compliance(campaign_id):
        """Get compliance status for a campaign's assets"""
        try:
            # Check if campaign exists
            campaign_data = storage_manager.get_campaign_brief(campaign_id)
            if not campaign_data:
                return jsonify({
                    "error": "Campaign not found",
                    "campaign_id": campaign_id
                }), 404

            # Get campaign assets
            assets = storage_manager.list_campaign_assets(campaign_id)
            if not assets:
                return jsonify({
                    "error": "No assets found for campaign",
                    "campaign_id": campaign_id
                }), 404

            # Check compliance for each asset
            compliance_results = []
            for asset in assets:
                asset_path = asset.get('path')
                if asset_path:
                    result = compliance_engine.check_brand_compliance(
                        campaign_id=campaign_id,
                        asset_path=asset_path
                    )
                    compliance_results.append(result)

            response = {
                "campaign_id": campaign_id,
                "total_assets": len(assets),
                "compliance_results": compliance_results,
                "timestamp": datetime.now().isoformat()
            }

            return jsonify(response), 200

        except Exception as e:
            logger.error(f"Error checking compliance: {e}")
            return jsonify({
                "error": "Failed to check compliance",
                "details": str(e)
            }), 500

    @app.route('/api/metrics')
    def get_metrics():
        """Get system performance metrics"""
        try:
            metrics = {
                'pipeline_stats': pipeline.get_stats(),
                'genai_stats': genai_manager.get_usage_stats(),
                'agent_stats': monitoring_agent.get_stats(),
                'system_stats': {
                    'uptime': datetime.utcnow().isoformat(),
                    'storage_usage': storage_manager.get_usage_stats()
                }
            }
            
            return jsonify(metrics)
            
        except Exception as e:
            logger.error(f"Failed to get metrics: {e}")
            return jsonify({'error': str(e)}), 500

    # WebSocket events for real-time updates
    @socketio.on('connect')
    def handle_connect():
        """Handle client connection"""
        logger.info("Client connected to WebSocket")
        emit('connected', {'status': 'Connected to Creative Pipeline'})

    @socketio.on('subscribe_campaign')
    def handle_campaign_subscription(data):
        """Subscribe to campaign updates"""
        campaign_id = data.get('campaign_id')
        if campaign_id:
            # Join campaign-specific room
            from flask_socketio import join_room
            join_room(campaign_id)
            logger.info(f"Client subscribed to campaign {campaign_id}")

    # Pipeline event handlers for real-time updates
    def on_generation_progress(campaign_id, progress_data):
        """Emit generation progress updates"""
        socketio.emit('generation_progress', {
            'campaign_id': campaign_id,
            'progress': progress_data
        }, room=campaign_id)

    def on_compliance_update(campaign_id, compliance_data):
        """Emit compliance check updates"""
        socketio.emit('compliance_update', {
            'campaign_id': campaign_id,
            'compliance': compliance_data
        }, room=campaign_id)

    def on_campaign_complete(campaign_id, results):
        """Emit campaign completion"""
        socketio.emit('campaign_complete', {
            'campaign_id': campaign_id,
            'results': results
        }, room=campaign_id)

    # Register pipeline event callbacks
    pipeline.on_generation_progress = on_generation_progress
    pipeline.on_compliance_update = on_compliance_update
    pipeline.on_campaign_complete = on_campaign_complete

    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Not found'}), 404

    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal error: {error}")
        return jsonify({'error': 'Internal server error'}), 500

    return app, socketio

# CLI interface for command-line usage
if __name__ == '__main__':
    import argparse
    import sys
    
    parser = argparse.ArgumentParser(description='Creative Automation Pipeline')
    parser.add_argument('--mode', choices=['web', 'cli'], default='web', help='Run mode')
    parser.add_argument('--brief', help='Path to campaign brief JSON file')
    parser.add_argument('--campaign-id', help='Campaign ID for status check')
    parser.add_argument('--port', type=int, default=5000, help='Port for web server')
    
    args = parser.parse_args()
    
    if args.mode == 'cli':
        # CLI mode for direct processing
        if args.brief:
            app, _ = create_app()
            with app.app_context():
                try:
                    with open(args.brief, 'r') as f:
                        brief_data = json.load(f)
                    
                    pipeline = CreativePipeline(
                        StorageManager('./storage'),
                        GenAIClientManager(),
                        ComplianceEngine()
                    )
                    
                    campaign_id = pipeline.process_campaign_brief(brief_data)
                    print(f"Campaign processing started: {campaign_id}")
                    
                except Exception as e:
                    print(f"Error processing campaign: {e}")
                    sys.exit(1)
                    
        elif args.campaign_id:
            # Check campaign status
            app, _ = create_app()
            with app.app_context():
                pipeline = CreativePipeline(
                    StorageManager('./storage'),
                    GenAIClientManager(),
                    ComplianceEngine()
                )
                
                status = pipeline.get_campaign_status(args.campaign_id)
                if status:
                    print(json.dumps(status, indent=2))
                else:
                    print(f"Campaign {args.campaign_id} not found")
                    
        else:
            parser.print_help()
            
    else:
        # Web mode
        app, socketio = create_app()
        socketio.run(app, 
                    host='0.0.0.0', 
                    port=args.port, 
                    debug=app.config['DEBUG'])