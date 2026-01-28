"""
Structured logging for MCP-NetSim
Provides JSON-formatted logs for better analysis
"""

import logging
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from .config_loader import ConfigLoader


class StructuredLogger:
    """
    Structured logger that outputs JSON-formatted logs
    """
    
    def __init__(self, name: str = "MCP-NetSim"):
        """
        Initialize structured logger
        
        Args:
            name: Logger name
        """
        self.name = name
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        
        # Remove existing handlers
        self.logger.handlers = []
        
        # Get configuration
        config = ConfigLoader()
        log_level = getattr(logging, config.get('logging.level', 'INFO'))
        log_format = config.get('logging.format', 'json')
        log_file = config.get('logging.file', 'logs/mcpsim.log')
        
        # Create logs directory if needed
        if log_file:
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(log_level)
        
        if log_format == 'json':
            console_handler.setFormatter(JSONFormatter())
        else:
            console_handler.setFormatter(logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            ))
        
        self.logger.addHandler(console_handler)
        
        # File handler if specified
        if log_file:
            file_handler = logging.FileHandler(log_file)
            file_handler.setLevel(log_level)
            file_handler.setFormatter(JSONFormatter())
            self.logger.addHandler(file_handler)
    
    def _log_event(self, level: str, event: str, **kwargs):
        """Log a structured event"""
        log_data = {
            'timestamp': datetime.now().isoformat(),
            'level': level,
            'event': event,
            'logger': self.name,
            **kwargs
        }
        
        log_message = json.dumps(log_data)
        
        if level == 'DEBUG':
            self.logger.debug(log_message)
        elif level == 'INFO':
            self.logger.info(log_message)
        elif level == 'WARNING':
            self.logger.warning(log_message)
        elif level == 'ERROR':
            self.logger.error(log_message)
        elif level == 'CRITICAL':
            self.logger.critical(log_message)
    
    def simulation_start(self, scenario_name: str, **kwargs):
        """Log simulation start"""
        self._log_event('INFO', 'simulation_start', scenario=scenario_name, **kwargs)
    
    def simulation_end(self, scenario_name: str, converged: bool, iterations: int, **kwargs):
        """Log simulation end"""
        self._log_event('INFO', 'simulation_end', 
                       scenario=scenario_name, 
                       converged=converged,
                       iterations=iterations,
                       **kwargs)
    
    def convergence(self, converged: bool, iterations: int, **kwargs):
        """Log convergence status"""
        self._log_event('INFO', 'convergence', 
                       converged=converged,
                       iterations=iterations,
                       **kwargs)
    
    def market_optimization(self, success: bool, cost: float, **kwargs):
        """Log market optimization"""
        self._log_event('INFO', 'market_optimization',
                       success=success,
                       total_cost=cost,
                       **kwargs)
    
    def network_analysis(self, converged: bool, congested_lines: int, voltage_violations: int, **kwargs):
        """Log network analysis"""
        self._log_event('INFO', 'network_analysis',
                       converged=converged,
                       congested_lines=congested_lines,
                       voltage_violations=voltage_violations,
                       **kwargs)
    
    def error(self, error_type: str, message: str, **kwargs):
        """Log error"""
        self._log_event('ERROR', 'error',
                       error_type=error_type,
                       message=message,
                       **kwargs)
    
    def warning(self, message: str, **kwargs):
        """Log warning"""
        self._log_event('WARNING', 'warning',
                       message=message,
                       **kwargs)
    
    def debug(self, message: str, **kwargs):
        """Log debug message"""
        self._log_event('DEBUG', 'debug',
                       message=message,
                       **kwargs)


class JSONFormatter(logging.Formatter):
    """Custom formatter for JSON logs"""
    
    def format(self, record):
        """Format log record as JSON"""
        try:
            # Try to parse as JSON if it's already JSON
            log_data = json.loads(record.getMessage())
            return json.dumps(log_data)
        except (json.JSONDecodeError, ValueError):
            # If not JSON, create structured log
            log_data = {
                'timestamp': datetime.fromtimestamp(record.created).isoformat(),
                'level': record.levelname,
                'logger': record.name,
                'message': record.getMessage()
            }
            return json.dumps(log_data)
