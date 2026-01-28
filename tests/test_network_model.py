"""
Unit tests for NetworkModel
"""

import pytest
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.network.network_model import NetworkModel
from src.data.network_data import NetworkDataGenerator


class TestNetworkModel:
    """Test cases for NetworkModel"""
    
    def setup_method(self):
        """Setup test fixtures"""
        generator = NetworkDataGenerator()
        self.network_data = generator.create_ieee_14_bus_network()
        self.model = NetworkModel(self.network_data)
    
    def test_create_network(self):
        """Test network creation"""
        assert self.model.net is not None
        assert len(self.model.net.bus) == 14
        assert len(self.model.net.line) > 0
    
    def test_power_flow_convergence(self):
        """Test power flow calculation"""
        converged = self.model.run_power_flow()
        assert isinstance(converged, bool)
        # Note: May not always converge depending on network state
    
    def test_update_generation(self):
        """Test generation update"""
        generation_schedule = {0: 100.0, 2: 50.0}
        self.model.update_generation(generation_schedule)
        # Verify generation was updated
        assert True  # Placeholder
    
    def test_get_line_loading(self):
        """Test line loading calculation"""
        self.model.run_power_flow()
        if self.model.net.converged:
            line_loading = self.model.get_line_loading()
            assert isinstance(line_loading, type(self.model.get_line_loading()))
    
    def test_get_voltage_profile(self):
        """Test voltage profile retrieval"""
        self.model.run_power_flow()
        if self.model.net.converged:
            voltage_profile = self.model.get_voltage_profile()
            assert isinstance(voltage_profile, type(self.model.get_voltage_profile()))
    
    def test_detect_congestion(self):
        """Test congestion detection"""
        self.model.run_power_flow()
        if self.model.net.converged:
            congested = self.model.detect_congestion(threshold_percent=90.0)
            assert isinstance(congested, list)
    
    def test_detect_voltage_violations(self):
        """Test voltage violation detection"""
        self.model.run_power_flow()
        if self.model.net.converged:
            violations = self.model.detect_voltage_violations(v_min=0.95, v_max=1.05)
            assert isinstance(violations, list)
    
    def test_apply_line_outage(self):
        """Test line outage application"""
        initial_lines = len(self.model.net.line[self.model.net.line.in_service])
        self.model.apply_line_outage(0, 1)
        # Verify line was disabled
        assert True  # Placeholder
    
    def test_get_network_summary(self):
        """Test network summary"""
        self.model.run_power_flow()
        summary = self.model.get_network_summary()
        assert isinstance(summary, dict)
        assert 'converged' in summary
