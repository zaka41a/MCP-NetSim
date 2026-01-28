"""
Script to test that all imports work correctly
"""

import sys
import os

def test_imports():
    """Test all project imports"""
    print("Testing imports...")
    
    try:
        print("  ✓ numpy")
        import numpy as np
        
        print("  ✓ pandas")
        import pandas as pd
        
        print("  ✓ matplotlib")
        import matplotlib.pyplot as plt
        
        print("  ✓ plotly")
        import plotly.graph_objects as go
        
        print("  ✓ pypsa")
        import pypsa
        
        print("  ✓ pandapower")
        import pandapower as pp
        
        print("\nTesting project modules...")
        
        print("  ✓ data.network_data")
        from src.data.network_data import NetworkDataGenerator
        
        print("  ✓ network.network_model")
        from src.network.network_model import NetworkModel
        
        print("  ✓ market.market_model")
        from src.market.market_model import MarketModel
        
        print("  ✓ coupling.coupling_logic")
        from src.coupling.coupling_logic import CouplingLogic
        
        print("  ✓ renewables.renewable_integration")
        from src.renewables.renewable_integration import RenewableIntegration
        
        print("  ✓ renewables.storage_model")
        from src.renewables.storage_model import StorageModel
        
        print("  ✓ scenarios.scenario_manager")
        from src.scenarios.scenario_manager import ScenarioManager
        
        print("  ✓ visualization.visualizer")
        from src.visualization.visualizer import Visualizer
        
        print("  ✓ results.results_export")
        from src.results.results_export import ResultsExport
        
        print("  ✓ utils.config_loader")
        from src.utils.config_loader import ConfigLoader
        
        print("  ✓ utils.logger")
        from src.utils.logger import StructuredLogger
        
        print("  ✓ utils.exceptions")
        from src.utils.exceptions import MCPNetSimError
        
        print("\n" + "="*60)
        print("✓ ALL IMPORTS SUCCESSFUL!")
        print("="*60)
        return True
        
    except ImportError as e:
        print(f"\n✗ IMPORT ERROR: {e}")
        print("\nMake sure you have installed all dependencies:")
        print("  pip install -r requirements.txt")
        return False
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        return False


if __name__ == "__main__":
    success = test_imports()
    sys.exit(0 if success else 1)
