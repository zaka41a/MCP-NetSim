"""
Configuration loader for MCP-NetSim
Loads configuration from YAML file with defaults
"""

import yaml
import os
from typing import Dict, Any
from pathlib import Path


class ConfigLoader:
    """
    Loads and manages configuration from YAML file
    """
    
    _instance = None
    _config = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ConfigLoader, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._config is None:
            self._load_config()
    
    def _load_config(self):
        """Load configuration from YAML file"""
        config_path = Path(__file__).parent.parent.parent / "config" / "config.yaml"
        
        # Default configuration
        default_config = {
            'network': {
                'default_bus_voltage': 69.0,
                'voltage_limits': {'min': 0.95, 'max': 1.05},
                'congestion_threshold': 90.0
            },
            'market': {
                'solver': 'glpk',
                'max_iterations': 50,
                'convergence_tolerance': 1e-4
            },
            'coupling': {
                'max_iterations': 20,
                'convergence_tolerance': 1e-3,
                'congestion_threshold': 90.0,
                'voltage_min': 0.95,
                'voltage_max': 1.05
            },
            'scenarios': {
                'default_load_multiplier': 1.0,
                'renewable_capacity_mw': 80.0,
                'n1_outage': {'from_bus': 1, 'to_bus': 2}
            },
            'visualization': {
                'output_dir': 'results/plots',
                'figure_height': 500,
                'color_scheme': 'viridis'
            },
            'results': {
                'output_dir': 'results/data',
                'export_formats': ['csv', 'excel'],
                'auto_save': True
            },
            'logging': {
                'level': 'INFO',
                'format': 'json',
                'file': 'logs/mcpsim.log'
            }
        }
        
        # Load from file if exists
        if config_path.exists():
            try:
                with open(config_path, 'r') as f:
                    file_config = yaml.safe_load(f) or {}
                    # Merge with defaults
                    self._config = self._merge_dicts(default_config, file_config)
            except Exception as e:
                print(f"Warning: Could not load config file, using defaults: {e}")
                self._config = default_config
        else:
            self._config = default_config
    
    def _merge_dicts(self, default: Dict, override: Dict) -> Dict:
        """Recursively merge two dictionaries"""
        result = default.copy()
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_dicts(result[key], value)
            else:
                result[key] = value
        return result
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Get configuration value by dot-separated path
        
        Args:
            key_path: Dot-separated path (e.g., 'network.voltage_limits.min')
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        keys = key_path.split('.')
        value = self._config
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value
    
    def get_section(self, section: str) -> Dict:
        """
        Get entire configuration section
        
        Args:
            section: Section name (e.g., 'network', 'market')
            
        Returns:
            Configuration section dictionary
        """
        return self._config.get(section, {})
    
    @property
    def config(self) -> Dict:
        """Get full configuration dictionary"""
        return self._config.copy()
