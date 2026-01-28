#!/usr/bin/env python3
"""
Quick setup checker for MCP-NetSim
Checks if all dependencies and solvers are properly installed
"""

import sys
import os
import subprocess
import warnings

# Suppress warnings for cleaner output
warnings.filterwarnings('ignore')
os.environ['PYTHONWARNINGS'] = 'ignore'

def print_header(text):
    """Print a formatted header"""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60)

def print_success(text):
    """Print success message"""
    print(f"✅ {text}")

def print_error(text):
    """Print error message"""
    print(f"❌ {text}")

def print_warning(text):
    """Print warning message"""
    print(f"⚠️  {text}")

def check_python_version():
    """Check Python version"""
    print_header("Python Version Check")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print_success(f"Python {version.major}.{version.minor}.{version.micro} (OK)")
        return True
    else:
        print_error(f"Python {version.major}.{version.minor}.{version.micro} (Need 3.8+)")
        return False

def check_imports():
    """Check if required Python packages are installed"""
    print_header("Python Package Check")
    packages = {
        'numpy': 'NumPy',
        'pandas': 'Pandas',
        'pypsa': 'PyPSA',
        'pandapower': 'pandapower',
        'plotly': 'Plotly',
        'streamlit': 'Streamlit',
        'yaml': 'PyYAML',
    }
    
    all_ok = True
    for module, name in packages.items():
        try:
            __import__(module)
            print_success(f"{name} installed")
        except ImportError as e:
            print_error(f"{name} NOT installed")
            print(f"   Install with: pip install {module}")
            all_ok = False
        except Exception as e:
            print_error(f"{name} - Error checking: {e}")
            all_ok = False
    
    return all_ok

def check_solver():
    """Check if optimization solver is available"""
    print_header("Optimization Solver Check")
    
    try:
        import pypsa
        import logging
        # Suppress PyPSA logging
        logging.getLogger('pypsa').setLevel(logging.ERROR)
        logging.getLogger('linopy').setLevel(logging.ERROR)
    except ImportError:
        print_error("PyPSA not installed - cannot check solver")
        print("   Install with: pip install pypsa")
        return False
    
    try:
        # Suppress stdout/stderr during optimization test
        import io
        from contextlib import redirect_stdout, redirect_stderr
        
        # Try different solvers
        solvers_tested = []
        solver_found = False
        
        for solver_name in ['cbc', 'glpk', None]:
            try:
                # Create a fresh network for each solver test
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    n_test = pypsa.Network()
                    n_test.set_snapshots([0])
                    n_test.add('Bus', 'bus1', v_nom=110)
                    n_test.add('Generator', 'gen1', bus='bus1', p_nom=100, marginal_cost=30)
                    n_test.add('Load', 'load1', bus='bus1', p_set=50)
                    
                    if solver_name:
                        n_test.optimize(solver_name=solver_name)
                    else:
                        n_test.optimize()  # Default solver
                
                # Check if optimization succeeded
                if hasattr(n_test, 'objective') and n_test.objective is not None:
                    # Check if objective is a valid number
                    try:
                        obj_val = float(n_test.objective)
                        if not (obj_val == float('inf') or obj_val == float('-inf')):
                            solver_found = True
                            solver_display = solver_name if solver_name else 'default'
                            print_success(f"Solver '{solver_display}' works!")
                            return True
                    except (ValueError, TypeError):
                        pass
                        
            except Exception as e:
                solvers_tested.append(solver_name or 'default')
                continue
        
        if not solver_found:
            print_error("No working solver found!")
            print_warning("PyPSA requires an optimization solver to work")
            print("\nInstall a solver:")
            print("  macOS:   brew install cbc")
            print("  Linux:   sudo apt-get install coinor-cbc")
            print("  Windows: Use WSL and install CBC there")
            return False
            
    except Exception as e:
        print_error(f"Error testing solver: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_network_data():
    """Check if network data can be generated"""
    print_header("Network Data Check")
    
    try:
        import sys
        import os
        project_root = os.path.dirname(os.path.abspath(__file__))
        if project_root not in sys.path:
            sys.path.insert(0, project_root)
        from src.data.network_data import NetworkDataGenerator
        
        generator = NetworkDataGenerator()
        data = generator.create_ieee_14_bus_network()
        
        print_success("Network data generation works")
        print(f"   Buses: {len(data['buses'])}")
        print(f"   Lines: {len(data['lines'])}")
        print(f"   Loads: {len(data['loads'])}")
        print(f"   Generators: {len(data['generators'])}")
        
        # Check load vs generation
        total_load = sum(load[1] for load in data['loads'])
        total_gen_capacity = sum(gen[4] for gen in data['generators'])
        
        print(f"\n   Total Load: {total_load:.2f} MW")
        print(f"   Total Generation Capacity: {total_gen_capacity:.2f} MW")
        
        if total_gen_capacity >= total_load:
            print_success("Generation capacity sufficient")
        else:
            print_error("Generation capacity < Load!")
            return False
        
        return True
        
    except Exception as e:
        print_error(f"Network data generation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_market_model():
    """Check if market model can be created and optimized"""
    print_header("Market Model Check")
    
    try:
        import sys
        import os
        import io
        from contextlib import redirect_stdout, redirect_stderr
        
        project_root = os.path.dirname(os.path.abspath(__file__))
        if project_root not in sys.path:
            sys.path.insert(0, project_root)
        from src.data.network_data import NetworkDataGenerator
        from src.market.market_model import MarketModel
        
        generator = NetworkDataGenerator()
        data = generator.create_ieee_14_bus_network()
        
        print("Creating market model...")
        try:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                market_model = MarketModel(data)
            print_success("Market model created")
        except Exception as e:
            print_error(f"Failed to create market model: {e}")
            return False
        
        print("Running optimization...")
        try:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                result = market_model.solve_market_clearing()
        except Exception as e:
            print_error(f"Optimization raised exception: {e}")
            return False
        
        if result['success']:
            print_success("Market optimization works!")
            print(f"   Total Cost: {result['total_cost']:.2f} €")
            gen_schedule = result.get('generation_schedule', {})
            total_gen = sum(gen_schedule.values())
            print(f"   Total Generation: {total_gen:.2f} MW")
            return True
        else:
            error_msg = result.get('error', 'Unknown error')
            print_error(f"Market optimization failed: {error_msg}")
            print("\nTroubleshooting:")
            print("  1. Verify solver is installed: brew install cbc")
            print("  2. Check generation capacity >= total load")
            print("  3. Ensure network is properly configured")
            return False
            
    except Exception as e:
        print_error(f"Market model check failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all checks"""
    print("\n" + "=" * 60)
    print("  MCP-NetSim Setup Checker")
    print("=" * 60)
    
    checks = [
        ("Python Version", check_python_version),
        ("Python Packages", check_imports),
        ("Optimization Solver", check_solver),
        ("Network Data", check_network_data),
        ("Market Model", check_market_model),
    ]
    
    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except KeyboardInterrupt:
            print("\n\n⚠️  Check interrupted by user")
            return 1
        except Exception as e:
            print_error(f"{name} check failed with exception: {e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))
    
    # Summary
    print_header("Summary")
    
    all_passed = True
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {name}")
        if not result:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print_success("All checks passed! System is ready.")
        print("\nYou can now run:")
        print("  python3 -m streamlit run app.py")
        return 0
    else:
        print_error("Some checks failed. Please fix the issues above.")
        print("\nMost common issue: Solver not installed")
        print("Quick fix: brew install cbc (macOS) or sudo apt-get install coinor-cbc (Linux)")
        return 1

if __name__ == "__main__":
    sys.exit(main())
