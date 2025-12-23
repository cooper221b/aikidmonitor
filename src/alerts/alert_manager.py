"""
Alert Management System
Handles alert distribution and notification to administrators
"""
import json
import asyncio
from typing import List, Set, Dict, Optional
from datetime import datetime
from dataclasses import asdict
from loguru import logger

from src.detection.danger_detector import DangerEvent
from config.settings import settings


class AlertManager:
    """
    Manages alert distribution and notification
    Handles WebSocket connections for real-time alerts
    """

    def __init__(self):
        """Initialize the alert manager"""
        self.active_connections: Set = set()
        self.alert_history: List[DangerEvent] = []
        self.alert_count = 0

        logger.info("Alert manager initialized")

    async def send_alert(self, event: DangerEvent):
        """
        Send alert to all connected clients

        Args:
            event: DangerEvent to broadcast
        """
        self.alert_count += 1
        self.alert_history.append(event)

        # Create alert message
        alert_message = self._format_alert(event)

        # Log the alert
        logger.warning(
            f"ALERT #{self.alert_count}: {event.danger_type} - "
            f"Child #{event.child_id} - Severity: {event.severity} - "
            f"Confidence: {event.confidence:.2f}"
        )

        # Send to all WebSocket connections
        if self.active_connections:
            await self._broadcast(alert_message)

        # For critical alerts, trigger additional notifications
        if event.severity == settings.SEVERITY_CRITICAL:
            await self._send_critical_alert(event)

    def _format_alert(self, event: DangerEvent) -> Dict:
        """
        Format danger event as alert message

        Args:
            event: DangerEvent to format

        Returns:
            Dictionary representation of the alert
        """
        return {
            "alert_id": event.event_id,
            "type": "danger_alert",
            "danger_type": event.danger_type,
            "child_id": event.child_id,
            "severity": event.severity,
            "confidence": event.confidence,
            "timestamp": event.timestamp.isoformat(),
            "location": {
                "x": event.location[0],
                "y": event.location[1]
            },
            "description": event.description,
            "frame_number": event.frame_number,
            "metadata": event.metadata
        }

    async def _broadcast(self, message: Dict):
        """
        Broadcast message to all connected WebSocket clients

        Args:
            message: Alert message to broadcast
        """
        disconnected = set()

        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Error sending alert to connection: {e}")
                disconnected.add(connection)

        # Remove disconnected clients
        self.active_connections -= disconnected

    async def _send_critical_alert(self, event: DangerEvent):
        """
        Send critical alert through additional channels

        Args:
            event: Critical danger event
        """
        logger.critical(
            f"CRITICAL ALERT: {event.danger_type} for Child #{event.child_id} - "
            f"{event.description}"
        )

        # In production, this would send emails, SMS, or push notifications
        # For now, we'll log it prominently
        print("\n" + "="*80)
        print("CRITICAL SAFETY ALERT")
        print("="*80)
        print(f"Type: {event.danger_type}")
        print(f"Child ID: {event.child_id}")
        print(f"Time: {event.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Description: {event.description}")
        print(f"Confidence: {event.confidence:.2%}")
        print("="*80 + "\n")

        # TODO: Implement email/SMS notifications
        # await self._send_email_alert(event)
        # await self._send_sms_alert(event)

    async def register_connection(self, websocket):
        """
        Register a new WebSocket connection

        Args:
            websocket: WebSocket connection to register
        """
        self.active_connections.add(websocket)
        logger.info(f"New alert connection registered. Total connections: {len(self.active_connections)}")

        # Send connection confirmation
        await websocket.send_json({
            "type": "connection_established",
            "message": "Connected to AikidMonitor alert system",
            "timestamp": datetime.now().isoformat()
        })

    async def unregister_connection(self, websocket):
        """
        Unregister a WebSocket connection

        Args:
            websocket: WebSocket connection to unregister
        """
        self.active_connections.discard(websocket)
        logger.info(f"Alert connection unregistered. Total connections: {len(self.active_connections)}")

    def get_alert_history(
        self,
        limit: Optional[int] = 100,
        severity: Optional[str] = None,
        danger_type: Optional[str] = None
    ) -> List[Dict]:
        """
        Get alert history with optional filtering

        Args:
            limit: Maximum number of alerts to return
            severity: Filter by severity level
            danger_type: Filter by danger type

        Returns:
            List of alert dictionaries
        """
        filtered_alerts = self.alert_history

        # Filter by severity
        if severity:
            filtered_alerts = [a for a in filtered_alerts if a.severity == severity]

        # Filter by danger type
        if danger_type:
            filtered_alerts = [a for a in filtered_alerts if a.danger_type == danger_type]

        # Limit results
        filtered_alerts = filtered_alerts[-limit:] if limit else filtered_alerts

        # Format as dictionaries
        return [self._format_alert(alert) for alert in filtered_alerts]

    def get_statistics(self) -> Dict:
        """
        Get alert statistics

        Returns:
            Dictionary of alert statistics
        """
        total_alerts = len(self.alert_history)

        if total_alerts == 0:
            return {
                "total_alerts": 0,
                "active_connections": len(self.active_connections),
                "by_severity": {},
                "by_type": {}
            }

        # Count by severity
        severity_counts = {}
        for alert in self.alert_history:
            severity_counts[alert.severity] = severity_counts.get(alert.severity, 0) + 1

        # Count by type
        type_counts = {}
        for alert in self.alert_history:
            type_counts[alert.danger_type] = type_counts.get(alert.danger_type, 0) + 1

        return {
            "total_alerts": total_alerts,
            "active_connections": len(self.active_connections),
            "by_severity": severity_counts,
            "by_type": type_counts
        }

    def clear_history(self):
        """Clear alert history"""
        self.alert_history.clear()
        self.alert_count = 0
        logger.info("Alert history cleared")


# Singleton instance
alert_manager = AlertManager()
