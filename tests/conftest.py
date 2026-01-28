"""
Pytest configuration and fixtures
"""

import pytest
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture
def sample_network_data():
    """Fixture providing sample network data"""
    from src.data.network_data import NetworkDataGenerator
    generator = NetworkDataGenerator()
    return generator.create_ieee_14_bus_network()


@pytest.fixture
def sample_config():
    """Fixture providing configuration"""
    from src.utils.config_loader import ConfigLoader
    return ConfigLoader()
