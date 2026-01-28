"""
Unit tests for configuration loader
"""

import pytest
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils.config_loader import ConfigLoader


class TestConfigLoader:
    """Test cases for ConfigLoader"""
    
    def test_singleton(self):
        """Test that ConfigLoader is a singleton"""
        config1 = ConfigLoader()
        config2 = ConfigLoader()
        assert config1 is config2
    
    def test_get_config_value(self):
        """Test getting configuration values"""
        config = ConfigLoader()
        value = config.get('network.voltage_limits.min')
        assert isinstance(value, (int, float))
        assert 0 < value < 1
    
    def test_get_section(self):
        """Test getting configuration section"""
        config = ConfigLoader()
        network_config = config.get_section('network')
        assert isinstance(network_config, dict)
        assert 'voltage_limits' in network_config
    
    def test_default_values(self):
        """Test that defaults are used when config file doesn't exist"""
        config = ConfigLoader()
        # Should have defaults even if file doesn't exist
        assert config.get('network.congestion_threshold') is not None
