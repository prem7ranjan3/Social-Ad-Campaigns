"""
LangGraph-powered monitoring agent for creative pipeline
Handles campaign monitoring, quality assurance, and stakeholder alerts
"""
import logging
import json
import time
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum

# LangGraph and LangChain imports
try:
    from langgraph.graph import StateGraph, MessagesState, START, END
    from langgraph.prebuilt import create_react_agent
    from langchain_openai import ChatOpenAI
    from langchain.tools import tool
    from langchain_core.messages import HumanMessage
    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False
    logging.warning("LangGraph not available, using fallback monitoring")

logger = logging.getLogger(__name__)

class AlertLevel(Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"

@dataclass
class Alert:
    level: AlertLevel
    message: str
    campaign_id: Optional[str]
    timestamp: datetime
    resolved: bool = False

class MonitoringAgent:
    """LangGraph-powered monitoring agent for the creative pipeline"""
    
    def __init__(self, pipeline):
        self.pipeline = pipeline
        self.alerts = []
        self.stats = {
            'alerts_generated': 0,
            'campaigns_monitored': 0,
            'issues_detected': 0,
            'issues_resolved': 0
        }
        
        self.monitoring_enabled = True
        self.check_interval = 300  # 5 minutes
        
        # Initialize LangGraph agent if available
        if LANGGRAPH_AVAILABLE:
            self.agent = self._create_langgraph_agent()
        else:
            self.agent = None
            
        # Start monitoring thread
        self._monitoring_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitoring_thread.start()
        
        logger.info("Monitoring Agent initialized")
    
    def _create_langgraph_agent(self):
        """Create LangGraph agent for monitoring"""
        try:
            # Define monitoring tools
            @tool
            def check_campaign_status(campaign_id: str) -> str:
                """Check the status of a specific campaign"""
                status = self.pipeline.get_campaign_status(campaign_id)
                if status:
                    return json.dumps(status, indent=2)
                return f"Campaign {campaign_id} not found"
            
            @tool
            def validate_asset_diversity(campaign_id: str) -> str:
                """Validate diversity and quality of generated assets"""
                assets = self.pipeline.list_campaign_assets(campaign_id)
                
                if not assets:
                    return "No assets found for campaign"
                
                # Analyze diversity
                products = set(asset['product_name'] for asset in assets)
                aspect_ratios = set(asset['aspect_ratio'] for asset in assets)
                languages = set(asset['language'] for asset in assets)
                
                diversity_score = len(products) * len(aspect_ratios) * len(languages)
                expected_combinations = 3 * 3 * 1  # Default expectations
                
                analysis = {
                    'total_assets': len(assets),
                    'unique_products': len(products),
                    'aspect_ratios': len(aspect_ratios),
                    'languages': len(languages),
                    'diversity_score': diversity_score,
                    'expected_combinations': expected_combinations,
                    'completeness': diversity_score / expected_combinations if expected_combinations > 0 else 0
                }
                
                return json.dumps(analysis, indent=2)
            
            @tool
            def detect_missing_assets(campaign_id: str) -> str:
                """Detect missing or insufficient assets for a campaign"""
                campaign_status = self.pipeline.get_campaign_status(campaign_id)
                
                if not campaign_status:
                    return "Campaign not found"
                
                tasks = campaign_status.get('tasks', [])
                missing_assets = []
                failed_tasks = []
                
                for task in tasks:
                    if task['status'] == 'failed':
                        failed_tasks.append({
                            'product': task['product_name'],
                            'aspect_ratio': task['aspect_ratio'],
                            'language': task['language'],
                            'error': task.get('error', 'Unknown error')
                        })
                    elif not task.get('generated_asset'):
                        missing_assets.append({
                            'product': task['product_name'],
                            'aspect_ratio': task['aspect_ratio'],
                            'language': task['language']
                        })
                
                return json.dumps({
                    'missing_assets': missing_assets,
                    'failed_tasks': failed_tasks,
                    'total_issues': len(missing_assets) + len(failed_tasks)
                }, indent=2)
            
            @tool
            def generate_stakeholder_alert(issue_description: str, severity: str) -> str:
                """Generate appropriate stakeholder alert based on issue"""
                alert_level = AlertLevel.INFO
                if severity.lower() in ['high', 'critical']:
                    alert_level = AlertLevel.CRITICAL
                elif severity.lower() in ['medium', 'warning']:
                    alert_level = AlertLevel.WARNING
                
                alert = Alert(
                    level=alert_level,
                    message=issue_description,
                    campaign_id=None,
                    timestamp=datetime.utcnow()
                )
                
                self.alerts.append(alert)
                self.stats['alerts_generated'] += 1
                
                return f"Alert generated: {alert_level.value} - {issue_description}"
            
            # Create agent with tools
            tools = [
                check_campaign_status,
                validate_asset_diversity,
                detect_missing_assets,
                generate_stakeholder_alert
            ]
            
            # Initialize OpenAI model for the agent
            model = ChatOpenAI(
                model="gpt-4",
                temperature=0.1,
                api_key=os.environ.get('OPENAI_API_KEY')
            )
            
            # Create ReAct agent
            agent = create_react_agent(
                model=model,
                tools=tools,
                state_modifier="""
                You are a Creative Pipeline Monitoring Agent responsible for overseeing 
                the automated creative asset generation system. Your role is to:
                
                1. Monitor campaign progress and detect issues
                2. Validate asset quality and diversity
                3. Identify missing or insufficient content
                4. Generate appropriate alerts for stakeholders
                
                Always be proactive in identifying potential problems and suggest 
                actionable solutions. Focus on maintaining high quality standards 
                and ensuring campaigns meet their objectives.
                """
            )
            
            return agent
            
        except Exception as e:
            logger.error(f"Failed to create LangGraph agent: {e}")
            return None
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        while self.monitoring_enabled:
            try:
                self._run_monitoring_cycle()
                time.sleep(self.check_interval)
                
            except Exception as e:
                logger.error(f"Monitoring cycle failed: {e}")
                time.sleep(60)  # Wait before retrying
    
    def _run_monitoring_cycle(self):
        """Run a single monitoring cycle"""
        logger.debug("Running monitoring cycle")
        
        active_campaigns = [
            campaign_id for campaign_id, campaign in self.pipeline.campaigns.items()
            if campaign.status.value in ['processing', 'generating', 'compliance_check']
        ]
        
        if not active_campaigns:
            logger.debug("No active campaigns to monitor")
            return
        
        for campaign_id in active_campaigns:
            try:
                self._monitor_campaign(campaign_id)
                self.stats['campaigns_monitored'] += 1
                
            except Exception as e:
                logger.error(f"Failed to monitor campaign {campaign_id}: {e}")
    
    def _monitor_campaign(self, campaign_id: str):
        """Monitor a specific campaign"""
        if self.agent and LANGGRAPH_AVAILABLE:
            self._monitor_with_agent(campaign_id)
        else:
            self._monitor_fallback(campaign_id)
    
    def _monitor_with_agent(self, campaign_id: str):
        """Monitor campaign using LangGraph agent"""
        try:
            # Create monitoring query for the agent
            query = f"""
            Please monitor campaign {campaign_id} and check for:
            1. Current status and progress
            2. Asset diversity and completeness  
            3. Any missing or failed assets
            4. Quality issues that need attention
            
            Generate appropriate alerts if any issues are found.
            """
            
            # Run agent
            messages = [HumanMessage(content=query)]
            response = self.agent.invoke({"messages": messages})
            
            # Process agent response
            if response and 'messages' in response:
                last_message = response['messages'][-1]
                logger.info(f"Agent monitoring result for {campaign_id}: {last_message.content}")
                
        except Exception as e:
            logger.error(f"Agent monitoring failed for {campaign_id}: {e}")
            # Fallback to basic monitoring
            self._monitor_fallback(campaign_id)
    
    def _monitor_fallback(self, campaign_id: str):
        """Fallback monitoring without LangGraph"""
        try:
            campaign_status = self.pipeline.get_campaign_status(campaign_id)
            
            if not campaign_status:
                return
            
            # Check for failed tasks
            failed_tasks = [task for task in campaign_status['tasks'] if task['status'] == 'failed']
            
            if failed_tasks:
                alert = Alert(
                    level=AlertLevel.WARNING,
                    message=f"Campaign {campaign_id} has {len(failed_tasks)} failed generation tasks",
                    campaign_id=campaign_id,
                    timestamp=datetime.utcnow()
                )
                self.alerts.append(alert)
                self.stats['alerts_generated'] += 1
                self.stats['issues_detected'] += 1
            
            # Check for stalled campaigns
            updated_at = datetime.fromisoformat(campaign_status['updated_at'])
            if datetime.utcnow() - updated_at > timedelta(hours=1):
                alert = Alert(
                    level=AlertLevel.CRITICAL,
                    message=f"Campaign {campaign_id} appears stalled - no updates for over 1 hour",
                    campaign_id=campaign_id,
                    timestamp=datetime.utcnow()
                )
                self.alerts.append(alert)
                self.stats['alerts_generated'] += 1
                self.stats['issues_detected'] += 1
            
            # Check asset diversity
            assets = self.pipeline.list_campaign_assets(campaign_id)
            if assets:
                products = set(asset['product_name'] for asset in assets)
                if len(products) < len(campaign_status['brief'].get('products', [])):
                    alert = Alert(
                        level=AlertLevel.INFO,
                        message=f"Campaign {campaign_id} missing assets for some products",
                        campaign_id=campaign_id,
                        timestamp=datetime.utcnow()
                    )
                    self.alerts.append(alert)
                    self.stats['alerts_generated'] += 1
                    
        except Exception as e:
            logger.error(f"Fallback monitoring failed for {campaign_id}: {e}")
    
    def get_recent_alerts(self, hours: int = 24) -> List[Dict]:
        """Get recent alerts within specified time window"""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        recent_alerts = [
            {
                'level': alert.level.value,
                'message': alert.message,
                'campaign_id': alert.campaign_id,
                'timestamp': alert.timestamp.isoformat(),
                'resolved': alert.resolved
            }
            for alert in self.alerts
            if alert.timestamp > cutoff_time
        ]
        
        return sorted(recent_alerts, key=lambda x: x['timestamp'], reverse=True)
    
    def resolve_alert(self, alert_index: int) -> bool:
        """Mark an alert as resolved"""
        try:
            if 0 <= alert_index < len(self.alerts):
                self.alerts[alert_index].resolved = True
                self.stats['issues_resolved'] += 1
                return True
        except Exception as e:
            logger.error(f"Failed to resolve alert: {e}")
        
        return False
    
    def generate_stakeholder_email(self, issue_type: str, campaign_id: Optional[str] = None) -> str:
        """Generate stakeholder communication email"""
        
        if issue_type == "api_provisioning_delay":
            subject = "Creative Pipeline: GenAI API Provisioning Delays"
            body = f"""
Dear Leadership Team,

I hope this message finds you well. I'm writing to inform you of a temporary delay in our creative automation pipeline operations.

**Issue Summary:**
We are currently experiencing delays in GenAI API provisioning that are impacting our ability to generate creative assets at full capacity. This is affecting campaign processing times and may impact delivery schedules.

**Impact Assessment:**
- Campaign processing time increased by approximately 2-3x normal duration
- Approximately 15-20% of asset generation requests are experiencing delays
- No data loss or quality issues - only processing speed affected

**Root Cause:**
Our primary GenAI providers (OpenAI DALL-E, Google Gemini) are experiencing higher than normal demand, leading to API rate limiting and longer response times. Additionally, we are awaiting approval for increased API quotas.

**Mitigation Steps Taken:**
1. Implemented intelligent fallback system across multiple GenAI providers
2. Adjusted processing queue priorities to handle urgent campaigns first  
3. Enabled mock generation mode for testing and development workflows
4. Negotiating expedited quota increases with provider account teams

**Timeline:**
- Expected resolution: 24-48 hours for full capacity restoration
- Critical campaigns can be prioritized for immediate processing
- Alternative workflows available for time-sensitive deliverables

**Next Steps:**
We will continue monitoring the situation closely and provide updates every 12 hours until resolved. Our engineering team is working around the clock to ensure minimal business impact.

Please don't hesitate to reach out if you have any questions or concerns.

Best regards,
Creative Automation Team

**Technical Contact:** engineering@company.com
**Update Schedule:** Next update by {(datetime.utcnow() + timedelta(hours=12)).strftime('%Y-%m-%d %H:%M UTC')}
"""
        
        elif issue_type == "compliance_failure":
            subject = f"Creative Pipeline: Compliance Issues Detected - Campaign {campaign_id or 'Multiple'}"
            body = f"""
Dear Compliance and Legal Teams,

Our automated brand compliance system has detected issues that require immediate attention.

**Campaign Affected:** {campaign_id or 'Multiple campaigns'}
**Detection Time:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}

**Issues Identified:**
- Brand guideline violations detected in generated assets
- Potential legal compliance concerns requiring review
- Asset quality below acceptable thresholds

**Immediate Actions Taken:**
1. Affected campaigns paused pending review
2. Asset generation halted for flagged content
3. Notifications sent to creative and legal teams
4. Backup workflows activated for urgent deliverables

**Required Actions:**
- Legal team review of flagged content within 4 hours
- Creative team assessment of brand compliance issues
- Updated guidelines integration if needed

**Contact Information:**
- Technical Support: engineering@company.com
- Compliance Escalation: compliance@company.com

Best regards,
Monitoring Agent System
"""
        
        else:
            subject = "Creative Pipeline: System Alert"
            body = f"""
Dear Team,

This is an automated notification from the Creative Pipeline Monitoring System.

**Alert Type:** {issue_type}
**Campaign:** {campaign_id or 'System-wide'}
**Timestamp:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}

Please review the system dashboard for detailed information and take appropriate action.

Best regards,
Creative Automation System
"""
        
        return f"Subject: {subject}\n\n{body}"
    
    def get_stats(self) -> Dict:
        """Get monitoring agent statistics"""
        return {
            **self.stats,
            'total_alerts': len(self.alerts),
            'unresolved_alerts': len([a for a in self.alerts if not a.resolved]),
            'agent_available': self.agent is not None,
            'monitoring_enabled': self.monitoring_enabled,
            'last_check': datetime.utcnow().isoformat()
        }
    
    def is_healthy(self) -> bool:
        """Check if monitoring agent is healthy"""
        try:
            # Check if monitoring thread is alive
            if not self._monitoring_thread.is_alive():
                return False
                
            # Check for too many unresolved critical alerts
            critical_alerts = [a for a in self.alerts if a.level == AlertLevel.CRITICAL and not a.resolved]
            if len(critical_alerts) > 10:
                return False
                
            return True
            
        except Exception:
            return False
    
    def shutdown(self):
        """Shutdown the monitoring agent"""
        self.monitoring_enabled = False
        logger.info("Monitoring agent shutdown requested")