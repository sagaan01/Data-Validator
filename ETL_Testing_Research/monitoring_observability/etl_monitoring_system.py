#!/usr/bin/env python3
"""
ETL Monitoring and Observability System
Handles the sixth most common ETL testing pain point: Monitoring & Observability
"""

import json
import time
import threading
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable
import logging
import psutil
import redis
import sqlite3
import tempfile
import os
from collections import defaultdict, deque
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from prometheus_client import Counter, Histogram, Gauge, start_http_server
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MetricsCollector:
    """Collects various metrics for ETL monitoring"""
    
    def __init__(self):
        self.metrics = defaultdict(deque)
        self.max_metrics_history = 1000
        self.collection_interval = 1.0  # seconds
        
    def start_collection(self):
        """Start background metrics collection"""
        self.running = True
        self.collection_thread = threading.Thread(target=self._collect_metrics_loop)
        self.collection_thread.daemon = True
        self.collection_thread.start()
        logger.info("Started metrics collection")
    
    def stop_collection(self):
        """Stop metrics collection"""
        self.running = False
        if hasattr(self, 'collection_thread'):
            self.collection_thread.join()
        logger.info("Stopped metrics collection")
    
    def _collect_metrics_loop(self):
        """Main metrics collection loop"""
        while self.running:
            try:
                self._collect_system_metrics()
                self._collect_etl_metrics()
                time.sleep(self.collection_interval)
            except Exception as e:
                logger.error(f"Error in metrics collection: {e}")
    
    def _collect_system_metrics(self):
        """Collect system-level metrics"""
        timestamp = datetime.now()
        
        # CPU metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count()
        
        # Memory metrics
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        memory_available = memory.available / (1024**3)  # GB
        
        # Disk metrics
        disk = psutil.disk_usage('/')
        disk_percent = disk.percent
        disk_free = disk.free / (1024**3)  # GB
        
        # Network metrics
        network = psutil.net_io_counters()
        bytes_sent = network.bytes_sent
        bytes_recv = network.bytes_recv
        
        # Store metrics
        self._store_metric("system.cpu.percent", timestamp, cpu_percent)
        self._store_metric("system.cpu.count", timestamp, cpu_count)
        self._store_metric("system.memory.percent", timestamp, memory_percent)
        self._store_metric("system.memory.available_gb", timestamp, memory_available)
        self._store_metric("system.disk.percent", timestamp, disk_percent)
        self._store_metric("system.disk.free_gb", timestamp, disk_free)
        self._store_metric("system.network.bytes_sent", timestamp, bytes_sent)
        self._store_metric("system.network.bytes_recv", timestamp, bytes_recv)
    
    def _collect_etl_metrics(self):
        """Collect ETL-specific metrics"""
        timestamp = datetime.now()
        
        # Simulate ETL metrics (in real implementation, these would come from actual ETL processes)
        etl_jobs_running = np.random.randint(0, 10)
        etl_jobs_completed = np.random.randint(100, 1000)
        etl_jobs_failed = np.random.randint(0, 5)
        etl_data_processed_mb = np.random.uniform(100, 1000)
        etl_processing_time_avg = np.random.uniform(0.5, 5.0)
        
        # Store ETL metrics
        self._store_metric("etl.jobs.running", timestamp, etl_jobs_running)
        self._store_metric("etl.jobs.completed", timestamp, etl_jobs_completed)
        self._store_metric("etl.jobs.failed", timestamp, etl_jobs_failed)
        self._store_metric("etl.data.processed_mb", timestamp, etl_data_processed_mb)
        self._store_metric("etl.processing.time_avg_seconds", timestamp, etl_processing_time_avg)
    
    def _store_metric(self, metric_name: str, timestamp: datetime, value: float):
        """Store a metric with timestamp"""
        if metric_name not in self.metrics:
            self.metrics[metric_name] = deque(maxlen=self.max_metrics_history)
        
        self.metrics[metric_name].append({
            "timestamp": timestamp,
            "value": value
        })
    
    def get_metric(self, metric_name: str, minutes_back: int = 60) -> List[Dict[str, Any]]:
        """Get metric data for the last N minutes"""
        if metric_name not in self.metrics:
            return []
        
        cutoff_time = datetime.now() - timedelta(minutes=minutes_back)
        return [
            {"timestamp": m["timestamp"], "value": m["value"]}
            for m in self.metrics[metric_name]
            if m["timestamp"] >= cutoff_time
        ]
    
    def get_metric_summary(self, metric_name: str, minutes_back: int = 60) -> Dict[str, Any]:
        """Get summary statistics for a metric"""
        data = self.get_metric(metric_name, minutes_back)
        if not data:
            return {"count": 0, "min": 0, "max": 0, "avg": 0, "latest": 0}
        
        values = [d["value"] for d in data]
        return {
            "count": len(values),
            "min": min(values),
            "max": max(values),
            "avg": sum(values) / len(values),
            "latest": values[-1] if values else 0
        }

class AlertManager:
    """Manages alerts based on metric thresholds"""
    
    def __init__(self):
        self.alerts = []
        self.alert_rules = {}
        self.alert_history = deque(maxlen=1000)
        
    def add_alert_rule(self, rule_name: str, metric_name: str, condition: str, threshold: float, severity: str = "warning"):
        """Add an alert rule"""
        self.alert_rules[rule_name] = {
            "metric_name": metric_name,
            "condition": condition,  # "above", "below", "equals"
            "threshold": threshold,
            "severity": severity,
            "enabled": True
        }
        logger.info(f"Added alert rule: {rule_name}")
    
    def check_alerts(self, metrics_collector: MetricsCollector):
        """Check all alert rules and trigger alerts if needed"""
        for rule_name, rule in self.alert_rules.items():
            if not rule["enabled"]:
                continue
            
            metric_data = metrics_collector.get_metric(rule["metric_name"], minutes_back=5)
            if not metric_data:
                continue
            
            latest_value = metric_data[-1]["value"]
            should_alert = False
            
            if rule["condition"] == "above" and latest_value > rule["threshold"]:
                should_alert = True
            elif rule["condition"] == "below" and latest_value < rule["threshold"]:
                should_alert = True
            elif rule["condition"] == "equals" and latest_value == rule["threshold"]:
                should_alert = True
            
            if should_alert:
                self._trigger_alert(rule_name, rule, latest_value)
    
    def _trigger_alert(self, rule_name: str, rule: Dict[str, Any], current_value: float):
        """Trigger an alert"""
        alert = {
            "id": f"{rule_name}_{int(time.time())}",
            "rule_name": rule_name,
            "metric_name": rule["metric_name"],
            "severity": rule["severity"],
            "threshold": rule["threshold"],
            "current_value": current_value,
            "condition": rule["condition"],
            "timestamp": datetime.now().isoformat(),
            "acknowledged": False
        }
        
        self.alerts.append(alert)
        self.alert_history.append(alert)
        
        logger.warning(f"ALERT: {rule['severity'].upper()} - {rule_name}: {rule['metric_name']} = {current_value}")
    
    def acknowledge_alert(self, alert_id: str):
        """Acknowledge an alert"""
        for alert in self.alerts:
            if alert["id"] == alert_id:
                alert["acknowledged"] = True
                break
    
    def get_active_alerts(self) -> List[Dict[str, Any]]:
        """Get all active (unacknowledged) alerts"""
        return [alert for alert in self.alerts if not alert["acknowledged"]]
    
    def get_alert_history(self, hours_back: int = 24) -> List[Dict[str, Any]]:
        """Get alert history for the last N hours"""
        cutoff_time = datetime.now() - timedelta(hours=hours_back)
        return [
            alert for alert in self.alert_history
            if datetime.fromisoformat(alert["timestamp"]) >= cutoff_time
        ]

class DashboardGenerator:
    """Generates monitoring dashboards"""
    
    def __init__(self, metrics_collector: MetricsCollector, alert_manager: AlertManager):
        self.metrics_collector = metrics_collector
        self.alert_manager = alert_manager
        
    def generate_system_dashboard(self, save_path: str = "system_dashboard.html"):
        """Generate system monitoring dashboard"""
        # Create subplots
        fig = make_subplots(
            rows=3, cols=2,
            subplot_titles=('CPU Usage', 'Memory Usage', 'Disk Usage', 'Network I/O', 'ETL Jobs', 'Data Processing'),
            specs=[[{"secondary_y": False}, {"secondary_y": False}],
                   [{"secondary_y": False}, {"secondary_y": False}],
                   [{"secondary_y": False}, {"secondary_y": False}]]
        )
        
        # CPU Usage
        cpu_data = self.metrics_collector.get_metric("system.cpu.percent", minutes_back=60)
        if cpu_data:
            timestamps = [d["timestamp"] for d in cpu_data]
            values = [d["value"] for d in cpu_data]
            fig.add_trace(go.Scatter(x=timestamps, y=values, name="CPU %", line=dict(color='red')), row=1, col=1)
        
        # Memory Usage
        memory_data = self.metrics_collector.get_metric("system.memory.percent", minutes_back=60)
        if memory_data:
            timestamps = [d["timestamp"] for d in memory_data]
            values = [d["value"] for d in memory_data]
            fig.add_trace(go.Scatter(x=timestamps, y=values, name="Memory %", line=dict(color='blue')), row=1, col=2)
        
        # Disk Usage
        disk_data = self.metrics_collector.get_metric("system.disk.percent", minutes_back=60)
        if disk_data:
            timestamps = [d["timestamp"] for d in disk_data]
            values = [d["value"] for d in disk_data]
            fig.add_trace(go.Scatter(x=timestamps, y=values, name="Disk %", line=dict(color='green')), row=2, col=1)
        
        # Network I/O
        network_sent = self.metrics_collector.get_metric("system.network.bytes_sent", minutes_back=60)
        network_recv = self.metrics_collector.get_metric("system.network.bytes_recv", minutes_back=60)
        if network_sent and network_recv:
            timestamps = [d["timestamp"] for d in network_sent]
            sent_values = [d["value"] / (1024**2) for d in network_sent]  # Convert to MB
            recv_values = [d["value"] / (1024**2) for d in network_recv]  # Convert to MB
            fig.add_trace(go.Scatter(x=timestamps, y=sent_values, name="Bytes Sent (MB)", line=dict(color='orange')), row=2, col=2)
            fig.add_trace(go.Scatter(x=timestamps, y=recv_values, name="Bytes Received (MB)", line=dict(color='purple')), row=2, col=2)
        
        # ETL Jobs
        etl_running = self.metrics_collector.get_metric("etl.jobs.running", minutes_back=60)
        if etl_running:
            timestamps = [d["timestamp"] for d in etl_running]
            values = [d["value"] for d in etl_running]
            fig.add_trace(go.Scatter(x=timestamps, y=values, name="Jobs Running", line=dict(color='brown')), row=3, col=1)
        
        # Data Processing
        data_processed = self.metrics_collector.get_metric("etl.data.processed_mb", minutes_back=60)
        if data_processed:
            timestamps = [d["timestamp"] for d in data_processed]
            values = [d["value"] for d in values]
            fig.add_trace(go.Scatter(x=timestamps, y=values, name="Data Processed (MB)", line=dict(color='cyan')), row=3, col=2)
        
        # Update layout
        fig.update_layout(
            title="ETL System Monitoring Dashboard",
            height=1200,
            showlegend=True
        )
        
        # Save dashboard
        fig.write_html(save_path)
        logger.info(f"System dashboard saved to {save_path}")
        return fig
    
    def generate_alert_summary(self, save_path: str = "alert_summary.html"):
        """Generate alert summary dashboard"""
        active_alerts = self.alert_manager.get_active_alerts()
        alert_history = self.alert_manager.get_alert_history(hours_back=24)
        
        # Create alert summary
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=('Active Alerts by Severity', 'Alert History (24h)', 'Metrics with Alerts', 'Alert Timeline'),
            specs=[[{"type": "pie"}, {"type": "bar"}],
                   [{"type": "bar"}, {"type": "scatter"}]]
        )
        
        # Active Alerts by Severity
        severity_counts = defaultdict(int)
        for alert in active_alerts:
            severity_counts[alert["severity"]] += 1
        
        if severity_counts:
            fig.add_trace(go.Pie(
                labels=list(severity_counts.keys()),
                values=list(severity_counts.values()),
                name="Active Alerts"
            ), row=1, col=1)
        
        # Alert History (24h)
        if alert_history:
            history_by_hour = defaultdict(int)
            for alert in alert_history:
                hour = datetime.fromisoformat(alert["timestamp"]).strftime("%H:00")
                history_by_hour[hour] += 1
            
            hours = sorted(history_by_hour.keys())
            counts = [history_by_hour[hour] for hour in hours]
            
            fig.add_trace(go.Bar(x=hours, y=counts, name="Alerts per Hour"), row=1, col=2)
        
        # Metrics with Alerts
        if active_alerts:
            metric_counts = defaultdict(int)
            for alert in active_alerts:
                metric_counts[alert["metric_name"]] += 1
            
            metrics = list(metric_counts.keys())
            counts = list(metric_counts.values())
            
            fig.add_trace(go.Bar(x=metrics, y=counts, name="Alerts per Metric"), row=2, col=1)
        
        # Alert Timeline
        if alert_history:
            timestamps = [datetime.fromisoformat(alert["timestamp"]) for alert in alert_history]
            severities = [alert["severity"] for alert in alert_history]
            
            # Color map for severities
            color_map = {"critical": "red", "warning": "orange", "info": "blue"}
            colors = [color_map.get(sev, "gray") for sev in severities]
            
            fig.add_trace(go.Scatter(
                x=timestamps,
                y=severities,
                mode='markers',
                marker=dict(color=colors, size=10),
                name="Alert Timeline"
            ), row=2, col=2)
        
        # Update layout
        fig.update_layout(
            title="ETL Alert Summary Dashboard",
            height=1000,
            showlegend=True
        )
        
        # Save dashboard
        fig.write_html(save_path)
        logger.info(f"Alert summary dashboard saved to {save_path}")
        return fig

class ETLMonitoringSystem:
    """Main ETL Monitoring and Observability System"""
    
    def __init__(self):
        self.metrics_collector = MetricsCollector()
        self.alert_manager = AlertManager()
        self.dashboard_generator = DashboardGenerator(self.metrics_collector, self.alert_manager)
        self.running = False
        
    def setup_alert_rules(self):
        """Setup default alert rules"""
        # System alerts
        self.alert_manager.add_alert_rule("high_cpu", "system.cpu.percent", "above", 80, "warning")
        self.alert_manager.add_alert_rule("critical_cpu", "system.cpu.percent", "above", 95, "critical")
        self.alert_manager.add_alert_rule("high_memory", "system.memory.percent", "above", 85, "warning")
        self.alert_manager.add_alert_rule("critical_memory", "system.memory.percent", "above", 95, "critical")
        self.alert_manager.add_alert_rule("high_disk", "system.disk.percent", "above", 90, "warning")
        self.alert_manager.add_alert_rule("low_disk", "system.disk.free_gb", "below", 10, "warning")
        
        # ETL alerts
        self.alert_manager.add_alert_rule("etl_jobs_failed", "etl.jobs.failed", "above", 3, "warning")
        self.alert_manager.add_alert_rule("etl_processing_slow", "etl.processing.time_avg_seconds", "above", 10, "warning")
        self.alert_manager.add_alert_rule("etl_no_jobs", "etl.jobs.running", "equals", 0, "info")
        
        logger.info("Setup alert rules")
    
    def start_monitoring(self):
        """Start the monitoring system"""
        self.running = True
        
        # Start metrics collection
        self.metrics_collector.start_collection()
        
        # Start alert checking in background
        self.alert_thread = threading.Thread(target=self._alert_checking_loop)
        self.alert_thread.daemon = True
        self.alert_thread.start()
        
        logger.info("Started ETL monitoring system")
    
    def stop_monitoring(self):
        """Stop the monitoring system"""
        self.running = False
        self.metrics_collector.stop_collection()
        
        if hasattr(self, 'alert_thread'):
            self.alert_thread.join()
        
        logger.info("Stopped ETL monitoring system")
    
    def _alert_checking_loop(self):
        """Background loop for checking alerts"""
        while self.running:
            try:
                self.alert_manager.check_alerts(self.metrics_collector)
                time.sleep(10)  # Check every 10 seconds
            except Exception as e:
                logger.error(f"Error in alert checking: {e}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get overall system status"""
        # Get latest metrics
        cpu_summary = self.metrics_collector.get_metric_summary("system.cpu.percent", minutes_back=5)
        memory_summary = self.metrics_collector.get_metric_summary("system.memory.percent", minutes_back=5)
        disk_summary = self.metrics_collector.get_metric_summary("system.disk.percent", minutes_back=5)
        
        # Get active alerts
        active_alerts = self.alert_manager.get_active_alerts()
        critical_alerts = [a for a in active_alerts if a["severity"] == "critical"]
        warning_alerts = [a for a in active_alerts if a["severity"] == "warning"]
        
        # Determine overall status
        if critical_alerts:
            overall_status = "critical"
        elif warning_alerts:
            overall_status = "warning"
        else:
            overall_status = "healthy"
        
        return {
            "timestamp": datetime.now().isoformat(),
            "overall_status": overall_status,
            "system_metrics": {
                "cpu": cpu_summary,
                "memory": memory_summary,
                "disk": disk_summary
            },
            "alerts": {
                "total_active": len(active_alerts),
                "critical": len(critical_alerts),
                "warning": len(warning_alerts)
            },
            "etl_metrics": {
                "jobs_running": self.metrics_collector.get_metric_summary("etl.jobs.running", minutes_back=5),
                "jobs_completed": self.metrics_collector.get_metric_summary("etl.jobs.completed", minutes_back=5),
                "data_processed": self.metrics_collector.get_metric_summary("etl.data.processed_mb", minutes_back=5)
            }
        }
    
    def generate_dashboards(self):
        """Generate all monitoring dashboards"""
        logger.info("Generating monitoring dashboards...")
        
        # Generate system dashboard
        system_dashboard = self.dashboard_generator.generate_system_dashboard()
        
        # Generate alert summary
        alert_dashboard = self.dashboard_generator.generate_alert_summary()
        
        logger.info("Dashboards generated successfully")
        return {
            "system_dashboard": system_dashboard,
            "alert_dashboard": alert_dashboard
        }
    
    def save_monitoring_data(self, filename: str = "monitoring_data.json"):
        """Save monitoring data to JSON file"""
        data = {
            "system_status": self.get_system_status(),
            "active_alerts": self.alert_manager.get_active_alerts(),
            "alert_history": self.alert_manager.get_alert_history(hours_back=24),
            "metrics_summary": {
                metric: self.metrics_collector.get_metric_summary(metric, minutes_back=60)
                for metric in self.metrics_collector.metrics.keys()
            }
        }
        
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        
        logger.info(f"Monitoring data saved to {filename}")

def main():
    """Main execution function demonstrating monitoring and observability capabilities"""
    print("🚀 Starting ETL Monitoring and Observability Demo")
    print("=" * 50)
    
    # Initialize monitoring system
    monitoring_system = ETLMonitoringSystem()
    
    # Setup alert rules
    print("🔔 Setting up alert rules...")
    monitoring_system.setup_alert_rules()
    
    # Start monitoring
    print("\n📊 Starting monitoring system...")
    monitoring_system.start_monitoring()
    
    # Let it run for a bit to collect data
    print("\n⏳ Collecting metrics for 30 seconds...")
    time.sleep(30)
    
    # Get system status
    print("\n📋 Current System Status:")
    status = monitoring_system.get_system_status()
    print(f"Overall Status: {status['overall_status'].upper()}")
    print(f"Active Alerts: {status['alerts']['total_active']}")
    print(f"CPU Usage: {status['system_metrics']['cpu']['latest']:.1f}%")
    print(f"Memory Usage: {status['system_metrics']['memory']['latest']:.1f}%")
    print(f"Disk Usage: {status['system_metrics']['disk']['latest']:.1f}%")
    
    # Show active alerts
    active_alerts = monitoring_system.alert_manager.get_active_alerts()
    if active_alerts:
        print(f"\n⚠️  Active Alerts ({len(active_alerts)}):")
        for alert in active_alerts[:5]:  # Show first 5
            print(f"  - {alert['severity'].upper()}: {alert['metric_name']} = {alert['current_value']}")
    
    # Generate dashboards
    print("\n📈 Generating monitoring dashboards...")
    dashboards = monitoring_system.generate_dashboards()
    
    # Save monitoring data
    monitoring_system.save_monitoring_data()
    
    # Stop monitoring
    monitoring_system.stop_monitoring()
    
    print("\n✅ ETL Monitoring and Observability Demo Completed!")
    print("Dashboards saved as HTML files")
    print("Monitoring data saved to monitoring_data.json")

if __name__ == "__main__":
    main()
