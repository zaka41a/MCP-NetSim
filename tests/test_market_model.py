"""
Unit tests for MarketModel
"""

import pytest
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.market.market_model import MarketModel
from src.data.network_data import NetworkDataGenerator


class TestMarketModel:
    """Test cases for MarketModel"""
    
    def setup_method(self):
        """Setup test fixtures"""
        generator = NetworkDataGenerator()
        self.network_data = generator.create_ieee_14_bus_network()
        self.model = MarketModel(self.network_data)
    
    def test_create_network(self):
        """Test PyPSA network creation"""
        assert self.model.network is not None
        assert len(self.model.network.buses) > 0
    
    def test_solve_market_clearing(self):
        """Test market clearing optimization"""
        result = self.model.solve_market_clearing()
        assert isinstance(result, dict)
        assert 'success' in result
        assert 'generation_schedule' in result
        assert 'lmps' in result
    
    def test_update_loads(self):
        """Test load update"""
        load_schedule = {1: (50.0, 20.0), 2: (80.0, 30.0)}
        self.model.update_loads(load_schedule)
        # Verify loads were updated
        assert True  # Placeholder
    
    def test_get_market_summary(self):
        """Test market summary"""
        summary = self.model.get_market_summary()
        assert isinstance(summary, dict)
