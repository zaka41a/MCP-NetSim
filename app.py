"""
MCP-NetSim Web Interface
Modern and professional web interface built with Streamlit
"""

import streamlit as st
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.data.network_data import NetworkDataGenerator
from src.network.network_model import NetworkModel
from src.market.market_model import MarketModel
from src.coupling.coupling_logic import CouplingLogic
from src.scenarios.scenario_manager import ScenarioManager
from src.visualization.visualizer import Visualizer
from src.results.results_export import ResultsExport
from src.utils.logger import StructuredLogger
from src.utils.config_loader import ConfigLoader
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np


# Page configuration
st.set_page_config(
    page_title="MCP-NetSim Dashboard",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize logger and config
logger = StructuredLogger("MCP-NetSim-Web")
config = ConfigLoader()

# Custom CSS for ultra-modern interface
st.markdown("""
<style>
    /* Import Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500;600&display=swap');
    
    /* CSS Variables - Modern Dark Mode Compatible */
    :root {
        --primary-color: #6366f1;
        --primary-dark: #4f46e5;
        --secondary-color: #8b5cf6;
        --success-color: #10b981;
        --success-light: #d1fae5;
        --warning-color: #f59e0b;
        --warning-light: #fef3c7;
        --danger-color: #ef4444;
        --danger-light: #fee2e2;
        --info-color: #3b82f6;
        --info-light: #dbeafe;
        --bg-primary: #ffffff;
        --bg-secondary: #f8fafc;
        --text-primary: #1e293b;
        --text-secondary: #64748b;
        --border-color: #e2e8f0;
        --shadow-sm: 0 1px 3px rgba(0,0,0,0.08);
        --shadow-md: 0 4px 12px rgba(0,0,0,0.1);
        --shadow-lg: 0 10px 30px rgba(0,0,0,0.12);
        --gradient-primary: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        --gradient-success: linear-gradient(135deg, #10b981 0%, #059669 100%);
        --gradient-warning: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
        --gradient-danger: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
        --dark-bg: #0f172a;
        --card-bg: #ffffff;
        --text-primary: #1e293b;
        --text-secondary: #64748b;
        --border-color: #e2e8f0;
    }
    
    /* Global Styles */
    .stApp {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        font-family: 'Inter', sans-serif;
    }
    
    /* Custom Header */
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 20px;
        margin-bottom: 2rem;
        box-shadow: 0 10px 40px rgba(0,0,0,0.1);
        color: white;
    }
    
    .main-header h1 {
        color: white;
        font-weight: 800;
        font-size: 2.5rem;
        margin-bottom: 0.5rem;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.2);
    }
    
    .main-header p {
        color: rgba(255,255,255,0.9);
        font-size: 1.1rem;
        margin: 0;
    }
    
    /* Styled Buttons */
    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 10px;
        padding: 0.75rem 2rem;
        font-weight: 600;
        font-size: 1rem;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(102, 126, 234, 0.6);
    }
    
    /* Custom Scrollbar */
    ::-webkit-scrollbar {
        width: 10px;
    }
    
    ::-webkit-scrollbar-track {
        background: #f1f1f1;
        border-radius: 10px;
    }
    
    ::-webkit-scrollbar-thumb {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)

# Main header
st.markdown("""
<div class="main-header">
    <h1>⚡ MCP-NetSim</h1>
    <p>Market Clearing Problem Dashboard • Power System Simulation and Analysis</p>
</div>
""", unsafe_allow_html=True)

# Sidebar
st.sidebar.markdown("""
<div style='text-align: center; padding: 1rem; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 15px; margin-bottom: 2rem;'>
    <h2 style='color: white; margin: 0; font-size: 1.5rem;'>⚙️ Configuration</h2>
</div>
""", unsafe_allow_html=True)

# ============================================================================
# DATA SOURCE SELECTION
# ============================================================================
st.sidebar.markdown("### 📂 Data Source")

data_source = st.sidebar.radio(
    "Choose data source:",
    options=["📊 Built-in Scenarios", "📤 Upload My Data"],
    index=0,
    help="Use built-in scenarios or upload your own network data"
)

# Initialize session state for uploaded data
if 'uploaded_network_data' not in st.session_state:
    st.session_state['uploaded_network_data'] = None
if 'use_uploaded_data' not in st.session_state:
    st.session_state['use_uploaded_data'] = False

# ============================================================================
# UPLOAD SECTION
# ============================================================================
if data_source == "📤 Upload My Data":
    st.sidebar.markdown("---")
    st.sidebar.markdown("**Upload CSV Files**")
    st.sidebar.caption("Upload your network data files")
    
    # File uploaders
    buses_file = st.sidebar.file_uploader("🔵 Buses", type=['csv'], key='buses_upload',
                                         help="bus_id, vn_kv, type")
    lines_file = st.sidebar.file_uploader("🔌 Lines", type=['csv'], key='lines_upload',
                                         help="from_bus, to_bus, length_km, r, x, c, max_i")
    loads_file = st.sidebar.file_uploader("📊 Loads", type=['csv'], key='loads_upload',
                                         help="bus_id, p_mw, q_mvar")
    gens_file = st.sidebar.file_uploader("⚡ Generators", type=['csv'], key='gens_upload',
                                        help="bus_id, p_mw, vm_pu, min_p, max_p, cost")
    trafos_file = st.sidebar.file_uploader("🔄 Transformers (optional)", type=['csv'], key='trafos_upload')
    
    # Process uploaded files
    if buses_file and lines_file and loads_file and gens_file:
        try:
            from src.data.data_importer import DataImporter
            
            # Read uploaded files
            buses_df = pd.read_csv(buses_file)
            lines_df = pd.read_csv(lines_file)
            loads_df = pd.read_csv(loads_file)
            gens_df = pd.read_csv(gens_file)
            
            # Convert to network_data format
            uploaded_data = {
                'buses': buses_df.values.tolist(),
                'lines': lines_df.values.tolist(),
                'loads': loads_df.values.tolist(),
                'generators': gens_df.values.tolist(),
                'trafos': []
            }
            
            if trafos_file:
                trafos_df = pd.read_csv(trafos_file)
                uploaded_data['trafos'] = trafos_df.values.tolist()
            
            # Validate data
            importer = DataImporter()
            is_valid, errors = importer.validate_network_data(uploaded_data)
            
            if is_valid:
                st.session_state['uploaded_network_data'] = uploaded_data
                st.session_state['use_uploaded_data'] = True
                
                # Summary
                total_load = sum(load[1] for load in uploaded_data['loads'])
                total_gen = sum(gen[4] for gen in uploaded_data['generators'])
                
                st.sidebar.success(f"✅ Data validated!")
                st.sidebar.info(f"""**Network Summary:**
- {len(uploaded_data['buses'])} buses
- {len(uploaded_data['lines'])} lines
- {len(uploaded_data['loads'])} loads ({total_load:.1f} MW)
- {len(uploaded_data['generators'])} generators ({total_gen:.1f} MW)
""")
            else:
                st.sidebar.error("❌ Validation failed:")
                for error in errors:
                    st.sidebar.caption(f"• {error}")
                st.session_state['use_uploaded_data'] = False
        except Exception as e:
            st.sidebar.error(f"❌ Error: {str(e)}")
            st.session_state['use_uploaded_data'] = False
    else:
        st.sidebar.info("📤 Upload required files: buses, lines, loads, generators")
        st.session_state['use_uploaded_data'] = False
    
    # Download templates button
    st.sidebar.markdown("**📥 Need Templates?**")
    
    col1, col2 = st.sidebar.columns(2)
    with col1:
        # Read template buses file
        if os.path.exists('data/template/buses.csv'):
            with open('data/template/buses.csv', 'rb') as f:
                st.download_button(
                    label="📥 Buses",
                    data=f.read(),
                    file_name="buses.csv",
                    mime="text/csv",
                    width='stretch'
                )
    with col2:
        if os.path.exists('data/template/lines.csv'):
            with open('data/template/lines.csv', 'rb') as f:
                st.download_button(
                    label="📥 Lines",
                    data=f.read(),
                    file_name="lines.csv",
                    mime="text/csv",
                    width='stretch'
                )
    
    col3, col4 = st.sidebar.columns(2)
    with col3:
        if os.path.exists('data/template/loads.csv'):
            with open('data/template/loads.csv', 'rb') as f:
                st.download_button(
                    label="📥 Loads",
                    data=f.read(),
                    file_name="loads.csv",
                    mime="text/csv",
                    width='stretch'
                )
    with col4:
        if os.path.exists('data/template/generators.csv'):
            with open('data/template/generators.csv', 'rb') as f:
                st.download_button(
                    label="📥 Gens",
                    data=f.read(),
                    file_name="generators.csv",
                    mime="text/csv",
                    width='stretch'
                )
    
    st.sidebar.caption("💡 Download templates, edit in Excel, then upload")
    
    st.sidebar.markdown("---")
    scenario_key = "custom"

# Scenario selection with descriptions
scenario_options = {
    "🟢 Normal": {
        "key": "normal",
        "desc": "Standard network operation",
        "color": "#10b981"
    },
    "🟠 Congestion": {
        "key": "congestion",
        "desc": "High demand scenario",
        "color": "#f59e0b"
    },
    "🌱 Renewables": {
        "key": "renewable_heavy",
        "desc": "High renewable penetration",
        "color": "#10b981"
    },
    "🔴 N-1 Outage": {
        "key": "n1_outage",
        "desc": "Line contingency",
        "color": "#ef4444"
    }
}

selected_scenario_display = st.sidebar.selectbox(
    "📋 Select Scenario",
    options=list(scenario_options.keys()),
    index=0,
    help="Choose the simulation scenario to execute"
)

scenario_info = scenario_options[selected_scenario_display]
scenario_key = scenario_info["key"]

# Display scenario description
st.sidebar.markdown(f"""
<div style='background: {scenario_info['color']}15; padding: 1rem; border-radius: 10px; border-left: 4px solid {scenario_info['color']}; margin: 1rem 0;'>
    <p style='margin: 0; color: {scenario_info['color']}; font-weight: 500;'>{scenario_info['desc']}</p>
</div>
""", unsafe_allow_html=True)

# Additional options
st.sidebar.markdown("### ⚙️ Options")
verbose = st.sidebar.checkbox("🔊 Verbose Mode", value=True, help="Display execution details")
save_results = st.sidebar.checkbox("💾 Save Results", value=True, help="Automatically export results")

# Run simulation button
st.sidebar.markdown("---")

# Quick diagnostic button
if st.sidebar.button("🔍 Check Setup", width='stretch', help="Verify that all dependencies and solvers are installed"):
    import subprocess
    import sys
    result = subprocess.run([sys.executable, "check_setup.py"], 
                          capture_output=True, text=True, cwd=os.path.dirname(os.path.abspath(__file__)))
    if result.returncode == 0:
        st.sidebar.success("✅ All checks passed!")
    else:
        st.sidebar.error("❌ Some checks failed. See terminal output.")
        with st.sidebar.expander("View diagnostic output"):
            st.code(result.stdout + result.stderr)

st.sidebar.markdown("---")
if st.sidebar.button("🚀 Run Simulation", type="primary", width='stretch'):
    # Determine scenario display name
    scenario_display = selected_scenario_display if data_source == "📊 Built-in Scenarios" else "Custom Data"
    
    with st.spinner(f"⚙️ Running {scenario_display} scenario..."):
        try:
            # Progress bar
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            # Check if using uploaded data
            if st.session_state.get('use_uploaded_data') and st.session_state.get('uploaded_network_data'):
                # Use uploaded data
                status_text.text("📤 Using uploaded data...")
                progress_bar.progress(40)
                network_data = st.session_state['uploaded_network_data']
                scenario = {
                    'name': 'custom',
                    'description': 'User uploaded data',
                    'network_data': network_data,
                    'line_outages': [],
                    'load_multiplier': 1.0,
                    'renewable_penetration': 0.0
                }
            else:
                # Use built-in scenarios
                status_text.text("📊 Generating network data...")
                progress_bar.progress(20)
                logger.simulation_start(scenario_key)
                data_generator = NetworkDataGenerator()
                scenario_manager = ScenarioManager(data_generator)
                
                # 2. Create scenario
                status_text.text("🔧 Creating scenario...")
                progress_bar.progress(40)
                if scenario_key == 'normal':
                    scenario = scenario_manager.create_scenario_normal()
                elif scenario_key == 'congestion':
                    scenario = scenario_manager.create_scenario_congestion()
                elif scenario_key == 'renewable_heavy':
                    scenario = scenario_manager.create_scenario_renewable_heavy(
                        renewable_capacity_mw=config.get('scenarios.renewable_capacity_mw', 80.0)
                    )
                elif scenario_key == 'n1_outage':
                    n1_config = config.get_section('scenarios').get('n1_outage', {})
                    scenario = scenario_manager.create_scenario_n1_outage(
                        from_bus=n1_config.get('from_bus', 1),
                        to_bus=n1_config.get('to_bus', 2)
                    )
                else:
                    scenario = scenario_manager.create_scenario_normal()
            
            # 3. Create models
            status_text.text("⚡ Initializing models...")
            progress_bar.progress(60)
            network_model = NetworkModel(scenario['network_data'])
            market_model = MarketModel(scenario['network_data'])
            
            # 4. Apply scenario
            status_text.text("🔌 Applying scenario...")
            progress_bar.progress(70)
            scenario_manager.apply_scenario(scenario, network_model, market_model)
            
            # 5. Create coupling logic
            status_text.text("🔄 Solving coupled problem...")
            progress_bar.progress(80)
            coupling_logic = CouplingLogic(network_model, market_model)
            
            # Update coupling parameters from config
            coupling_config = config.get_section('coupling')
            coupling_logic.max_iterations = coupling_config.get('max_iterations', 20)
            coupling_logic.convergence_tolerance = coupling_config.get('convergence_tolerance', 1e-3)
            coupling_logic.congestion_threshold = coupling_config.get('congestion_threshold', 90.0)
            coupling_logic.voltage_min = coupling_config.get('voltage_min', 0.95)
            coupling_logic.voltage_max = coupling_config.get('voltage_max', 1.05)
            
            # 6. Solve coupled problem
            status_text.text("⚙️ Optimizing...")
            progress_bar.progress(90)
            results = coupling_logic.solve_coupled_problem(verbose=verbose)
            
            # Store results in session
            st.session_state['results'] = results
            st.session_state['network_model'] = network_model
            st.session_state['scenario'] = scenario
            st.session_state['scenario_name'] = selected_scenario_display
            
            progress_bar.progress(100)
            status_text.text("✅ Simulation complete!")
            
            # Log results
            logger.simulation_end(
                scenario_key,
                results.get('converged', False),
                results.get('iterations', 0),
                total_cost=results.get('total_cost', 0)
            )
            
            # Success/warning message using st.markdown instead of st.success/st.warning
            converged = results.get('converged', False)
            iterations = results.get('iterations', 0)
            total_cost = results.get('total_cost', 0.0)
            gen_schedule = results.get('generation_schedule', {})
            total_gen = sum(gen_schedule.values()) if gen_schedule else 0.0
            
            # Check if market optimization failed (no generation = solver issue)
            market_result = results.get('market_result', {})
            market_error = market_result.get('error', '') if isinstance(market_result, dict) else ''
            
            if converged:
                st.markdown(f"""
                <div style='padding: 1rem; border-radius: 10px; background: #d1fae5; border-left: 4px solid #10b981; margin: 1rem 0;'>
                    <h3 style='color: #065f46; margin: 0;'>✅ Simulation Successful!</h3>
                    <p style='color: #065f46; margin: 0.5rem 0 0 0;'>Convergence achieved in {iterations} iterations</p>
                </div>
                """, unsafe_allow_html=True)
            elif total_gen == 0.0 and total_cost == 0.0:
                # No generation = solver not installed
                st.markdown(f"""
                <div style='padding: 1.5rem; border-radius: 10px; background: #fee2e2; border-left: 4px solid #ef4444; margin: 1rem 0;'>
                    <h3 style='color: #991b1b; margin: 0;'>❌ Simulation Failed: Solver Not Found</h3>
                    <p style='color: #991b1b; margin: 0.5rem 0 0 0; font-weight: 600;'>PyPSA requires an optimization solver to work.</p>
                    <p style='color: #991b1b; margin: 0.5rem 0 0 0;'><strong>Solution:</strong></p>
                    <div style='background: white; padding: 1rem; border-radius: 8px; margin-top: 0.5rem;'>
                        <p style='color: #1e293b; margin: 0;'><strong>macOS:</strong></p>
                        <code style='background: #f8fafc; padding: 0.5rem; border-radius: 5px; display: block; margin-top: 0.5rem; color: #1e293b;'>brew install cbc</code>
                        <p style='color: #1e293b; margin: 1rem 0 0 0;'><strong>Linux:</strong></p>
                        <code style='background: #f8fafc; padding: 0.5rem; border-radius: 5px; display: block; margin-top: 0.5rem; color: #1e293b;'>sudo apt-get install coinor-cbc</code>
                        <p style='color: #64748b; margin: 1rem 0 0 0; font-size: 0.9rem;'>After installing, restart the application and try again.</p>
                    </div>
                    {f'<p style="color: #991b1b; margin-top: 1rem; font-size: 0.9rem;"><strong>Error details:</strong> {market_error}</p>' if market_error else ''}
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div style='padding: 1rem; border-radius: 10px; background: #fef3c7; border-left: 4px solid #f59e0b; margin: 1rem 0;'>
                    <h3 style='color: #92400e; margin: 0;'>⚠️ Simulation Completed with Warnings</h3>
                    <p style='color: #92400e; margin: 0.5rem 0 0 0;'>Convergence not achieved after {iterations} iterations</p>
                    {f'<p style="color: #92400e; margin-top: 0.5rem; font-size: 0.9rem;"><strong>Error:</strong> {market_error}</p>' if market_error else ''}
                </div>
                """, unsafe_allow_html=True)
            
            # Refresh page to display results
            st.rerun()
            
        except Exception as e:
            logger.error("simulation_error", str(e))
            st.markdown(f"""
            <div style='padding: 1rem; border-radius: 10px; background: #fee2e2; border-left: 4px solid #ef4444; margin: 1rem 0;'>
                <h3 style='color: #991b1b; margin: 0;'>❌ Simulation Error</h3>
                <p style='color: #991b1b; margin: 0.5rem 0 0 0;'>{str(e)}</p>
            </div>
            """, unsafe_allow_html=True)
            st.exception(e)

# Display results if available
if 'results' in st.session_state:
    results = st.session_state['results']
    network_model = st.session_state.get('network_model')
    scenario = st.session_state.get('scenario', {})
    
    # Ensure results has required keys with defaults
    if 'converged' not in results:
        results['converged'] = False
    if 'iterations' not in results:
        results['iterations'] = 0
    if 'total_cost' not in results:
        results['total_cost'] = 0.0
    if 'generation_schedule' not in results:
        results['generation_schedule'] = {}
    if 'lmps' not in results:
        results['lmps'] = {}
    if 'network_summary' not in results:
        results['network_summary'] = {}
    
    # Results header with status badge
    converged = results.get('converged', False)
    converged_badge = "🟢 Converged" if converged else "🔴 Not Converged"
    st.markdown(f"""
    <div style='background: white; padding: 1.5rem; border-radius: 15px; margin-bottom: 2rem; box-shadow: 0 4px 20px rgba(0,0,0,0.08);'>
        <h2 style='margin: 0; color: #1e293b; display: flex; align-items: center; gap: 1rem;'>
            📊 Simulation Results
            <span style='background: {'#d1fae5' if converged else '#fee2e2'}; color: {'#065f46' if converged else '#991b1b'}; padding: 0.5rem 1rem; border-radius: 20px; font-size: 0.9rem; font-weight: 600;'>
                {converged_badge}
            </span>
        </h2>
    </div>
    """, unsafe_allow_html=True)
    
    # Main metrics with improved design
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        converged = results.get('converged', False)
        iterations = results.get('iterations', 0)
        st.markdown(f"""
        <div style='background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 1.5rem; border-radius: 15px; color: white; box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);'>
            <div style='font-size: 0.9rem; opacity: 0.9; margin-bottom: 0.5rem;'>Convergence</div>
            <div style='font-size: 2rem; font-weight: 700; margin-bottom: 0.5rem;'>
                {'✓' if converged else '✗'}
            </div>
            <div style='font-size: 0.85rem; opacity: 0.8;'>{iterations} iterations</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        total_gen = sum(results.get('generation_schedule', {}).values()) if results.get('generation_schedule') else 0
        total_cost = results.get('total_cost', 0.0)
        st.metric(
            "💰 Total Cost",
            f"{total_cost:.2f} €",
            delta=f"{total_gen:.1f} MW generated" if total_gen > 0 else "No generation",
            delta_color="normal"
        )
    
    with col3:
        network_summary = results.get('network_summary', {})
        n_congested = network_summary.get('n_congested_lines', 0)
        delta_color = "inverse" if n_congested > 0 else "normal"
        st.metric(
            "🔌 Congested Lines",
            n_congested,
            delta="overloaded lines" if n_congested > 0 else "none",
            delta_color=delta_color
        )
    
    with col4:
        n_violations = network_summary.get('n_voltage_violations', 0)
        delta_color = "inverse" if n_violations > 0 else "normal"
        st.metric(
            "📈 Voltage Violations",
            n_violations,
            delta="violations detected" if n_violations > 0 else "none",
            delta_color=delta_color
        )
    
    # Tabs for different visualizations
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "💰 Prices (LMPs)",
        "⚡ Generation",
        "🔌 Loading",
        "📈 Voltage",
        "📋 Details"
    ])
    
    with tab1:
        st.markdown("### 💰 Locational Marginal Prices (LMPs) Map")
        if 'lmps' in results and results['lmps']:
            lmps = results['lmps']
            bus_ids = list(lmps.keys())
            lmp_values = list(lmps.values())
            
            # Enhanced chart with gradient
            fig = go.Figure()
            
            # Line with color gradient
            fig.add_trace(go.Scatter(
                x=bus_ids,
                y=lmp_values,
                mode='lines+markers',
                line=dict(
                    color='rgba(102, 126, 234, 0.8)',
                    width=3,
                    shape='spline'
                ),
                marker=dict(
                    size=18,
                    color=lmp_values,
                    colorscale='Viridis',
                    showscale=True,
                    colorbar=dict(
                        title=dict(
                            text="LMP (€/MWh)",
                            font=dict(size=14)
                        ),
                        tickfont=dict(size=12)
                    ),
                    line=dict(width=2, color='white')
                ),
                text=[f"Bus {bid}<br>LMP: {lmp:.2f} €/MWh" for bid, lmp in zip(bus_ids, lmp_values)],
                hovertemplate='<b>%{text}</b><extra></extra>',
                name='LMP'
            ))
            
            fig.update_layout(
                title=dict(
                    text="Locational Marginal Prices (LMPs) by Bus",
                    font=dict(size=20, color='#1e293b')
                ),
                xaxis=dict(
                    title=dict(text="Bus ID", font=dict(size=14)),
                    gridcolor='rgba(0,0,0,0.1)'
                ),
                yaxis=dict(
                    title=dict(text="LMP (€/MWh)", font=dict(size=14)),
                    gridcolor='rgba(0,0,0,0.1)'
                ),
                template="plotly_white",
                height=500,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                hovermode='closest'
            )
            
            st.plotly_chart(fig, width='stretch')
            
            # LMP statistics
            col_stat1, col_stat2, col_stat3 = st.columns(3)
            with col_stat1:
                st.metric("Average Price", f"{np.mean(lmp_values):.2f} €/MWh")
            with col_stat2:
                st.metric("Minimum Price", f"{np.min(lmp_values):.2f} €/MWh")
            with col_stat3:
                st.metric("Maximum Price", f"{np.max(lmp_values):.2f} €/MWh")
        else:
            st.info("ℹ️ No LMP data available")
    
    with tab2:
        st.markdown("### ⚡ Generation Schedule")
        if 'generation_schedule' in results and results['generation_schedule']:
            gen_schedule = results['generation_schedule']
            bus_ids = list(gen_schedule.keys())
            generation = list(gen_schedule.values())
            
            # Enhanced bar chart
            fig = go.Figure(data=go.Bar(
                x=[f"Bus {bid}" for bid in bus_ids],
                y=generation,
                marker=dict(
                    color=generation,
                    colorscale='Blues',
                    showscale=True,
                    colorbar=dict(title="MW")
                ),
                text=[f"{g:.1f} MW" for g in generation],
                textposition='outside',
                hovertemplate='<b>%{x}</b><br>Generation: %{y:.1f} MW<extra></extra>'
            ))
            
            fig.update_layout(
                title=dict(
                    text="Generation Schedule by Bus",
                    font=dict(size=20, color='#1e293b')
                ),
                xaxis=dict(
                    title=dict(text="Generator (Bus)", font=dict(size=14))
                ),
                yaxis=dict(
                    title=dict(text="Power (MW)", font=dict(size=14))
                ),
                template="plotly_white",
                height=450,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)'
            )
            
            st.plotly_chart(fig, width='stretch')
            
            # Detailed table
            st.markdown("#### 📋 Generation Details")
            gen_df = pd.DataFrame([
                {'Bus': bus_id, 'Generation (MW)': f"{p_mw:.2f}"}
                for bus_id, p_mw in gen_schedule.items()
            ])
            st.dataframe(
                gen_df,
                width='stretch',
                hide_index=True
            )
        else:
            st.info("ℹ️ No generation data available")
    
    with tab3:
        st.markdown("### 🔌 Transmission Line Loading")
        try:
            if network_model is None:
                st.warning("⚠️ Network model not available")
            else:
                line_loading_df = network_model.get_line_loading()
                if not line_loading_df.empty:
                    line_labels = [
                        f"{int(row['from_bus'])}-{int(row['to_bus'])}"
                        for _, row in line_loading_df.iterrows()
                    ]
                    loading = line_loading_df['loading_percent'].values
                    
                    # Colors based on loading level
                    colors = []
                    for l in loading:
                        if l < 80:
                            colors.append('#10b981')  # Green
                        elif l < 90:
                            colors.append('#f59e0b')  # Orange
                        else:
                            colors.append('#ef4444')  # Red
                    
                    fig = go.Figure(data=go.Bar(
                        x=line_labels,
                        y=loading,
                        marker=dict(color=colors),
                        text=[f"{l:.1f}%" for l in loading],
                        textposition='outside',
                        hovertemplate='<b>Line %{x}</b><br>Loading: %{y:.1f}%<extra></extra>'
                    ))
                    
                    # Threshold line
                    fig.add_hline(
                        y=90,
                        line_dash="dash",
                        line_color="#ef4444",
                        annotation_text="Congestion Threshold (90%)",
                        annotation_position="right"
                    )
                    
                    fig.update_layout(
                        title=dict(
                            text="Transmission Line Loading",
                            font=dict(size=20, color='#1e293b')
                        ),
                        xaxis=dict(
                            title=dict(text="Line (From-To)", font=dict(size=14))
                        ),
                        yaxis=dict(
                            title=dict(text="Loading (%)", font=dict(size=14)),
                            range=[0, max(100, max(loading) * 1.1)]
                        ),
                        template="plotly_white",
                        height=500,
                        plot_bgcolor='rgba(0,0,0,0)',
                        paper_bgcolor='rgba(0,0,0,0)'
                    )
                    
                    st.plotly_chart(fig, width='stretch')
                    
                    # Detect congested lines
                    congested = line_loading_df[line_loading_df['loading_percent'] > 90]
                    if not congested.empty:
                        st.warning(f"⚠️ **{len(congested)} congested line(s) detected**")
                        st.dataframe(
                            congested[['from_bus', 'to_bus', 'loading_percent']].rename(
                                columns={'from_bus': 'From', 'to_bus': 'To', 'loading_percent': 'Loading (%)'}
                            ),
                            width='stretch',
                            hide_index=True
                        )
                else:
                    st.info("ℹ️ No line loading data available")
        except Exception as e:
            st.error(f"❌ Error loading data: {e}")
    
    with tab4:
        st.markdown("### 📈 Voltage Profile")
        try:
            if network_model is None:
                st.warning("⚠️ Network model not available")
            else:
                voltage_profile_df = network_model.get_voltage_profile()
                if not voltage_profile_df.empty:
                    bus_ids = voltage_profile_df['bus_idx'].values
                    voltages = voltage_profile_df['vm_pu'].values
                    
                    fig = go.Figure()
                    
                    # Safety zone
                    fig.add_hrect(
                        y0=0.95, y1=1.05,
                        fillcolor="rgba(16, 185, 129, 0.1)",
                        layer="below",
                        line_width=0
                    )
                    
                    # Voltage line
                    fig.add_trace(go.Scatter(
                        x=bus_ids,
                        y=voltages,
                        mode='lines+markers',
                        line=dict(color='#667eea', width=3, shape='spline'),
                        marker=dict(size=14, color='#667eea', line=dict(width=2, color='white')),
                        name='Voltage (pu)',
                        hovertemplate='<b>Bus %{x}</b><br>Voltage: %{y:.3f} pu<extra></extra>'
                    ))
                    
                    # Limits
                    fig.add_hline(
                        y=1.05,
                        line_dash="dash",
                        line_color="#ef4444",
                        annotation_text="Max Limit (1.05 pu)",
                        annotation_position="right"
                    )
                    fig.add_hline(
                        y=0.95,
                        line_dash="dash",
                        line_color="#ef4444",
                        annotation_text="Min Limit (0.95 pu)",
                        annotation_position="right"
                    )
                    
                    fig.update_layout(
                        title=dict(
                            text="Voltage Profile by Bus",
                            font=dict(size=20, color='#1e293b')
                        ),
                        xaxis=dict(
                            title=dict(text="Bus ID", font=dict(size=14))
                        ),
                        yaxis=dict(
                            title=dict(text="Voltage (pu)", font=dict(size=14)),
                            range=[0.9, 1.1]
                        ),
                        template="plotly_white",
                        height=450,
                        plot_bgcolor='rgba(0,0,0,0)',
                        paper_bgcolor='rgba(0,0,0,0)'
                    )
                    
                    st.plotly_chart(fig, width='stretch')
                    
                    # Detect violations
                    violations = voltage_profile_df[
                        (voltage_profile_df['vm_pu'] < 0.95) | 
                        (voltage_profile_df['vm_pu'] > 1.05)
                    ]
                    if not violations.empty:
                        st.warning(f"⚠️ **{len(violations)} voltage violation(s) detected**")
                        st.dataframe(
                            violations[['bus_idx', 'vm_pu']].rename(
                                columns={'bus_idx': 'Bus', 'vm_pu': 'Voltage (pu)'}
                            ),
                            width='stretch',
                            hide_index=True
                        )
                else:
                    st.info("ℹ️ No voltage data available")
        except Exception as e:
            st.error(f"❌ Error loading data: {e}")
    
    with tab5:
        st.markdown("### 📋 Simulation Details")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("#### 💼 Market Results")
            converged = results.get('converged', False)
            iterations = results.get('iterations', 0)
            total_cost = results.get('total_cost', 0.0)
            gen_schedule = results.get('generation_schedule', {})
            total_gen = sum(gen_schedule.values()) if gen_schedule else 0
            
            market_data = {
                'Convergence': '✓ Yes' if converged else '✗ No',
                'Iterations': iterations,
                'Total Cost': f"{total_cost:.2f} €",
                'Total Generation': f"{total_gen:.2f} MW"
            }
            for key, value in market_data.items():
                st.markdown(f"**{key}:** {value}")
            
            st.markdown("#### 📊 Generation by Bus")
            if gen_schedule:
                gen_df = pd.DataFrame([
                    {'Bus': bus_id, 'Power (MW)': f"{p_mw:.2f}"}
                    for bus_id, p_mw in gen_schedule.items()
                ])
                st.dataframe(gen_df, width='stretch', hide_index=True)
            else:
                st.info("No generation data available")
        
        with col2:
            st.markdown("#### 🔌 Network Summary")
            network_summary = results.get('network_summary', {})
            if network_summary:
                summary_data = {
                    'Total Load': f"{network_summary.get('total_load_mw', 0):.2f} MW",
                    'Total Generation': f"{network_summary.get('total_generation_mw', 0):.2f} MW",
                    'Congested Lines': network_summary.get('n_congested_lines', 0),
                    'Voltage Violations': network_summary.get('n_voltage_violations', 0),
                    'Max Line Loading': f"{network_summary.get('max_line_loading_percent', 0):.1f}%",
                    'Min Voltage': f"{network_summary.get('min_voltage_pu', 0):.3f} pu",
                    'Max Voltage': f"{network_summary.get('max_voltage_pu', 0):.3f} pu"
                }
                for key, value in summary_data.items():
                    st.markdown(f"**{key}:** {value}")
        
        # Export button
        st.markdown("---")
        col_exp1, col_exp2, col_exp3 = st.columns([1, 2, 1])
        with col_exp2:
            if st.button("💾 Export Results", width='stretch', type="primary"):
                try:
                    with st.spinner("Exporting..."):
                        results_export = ResultsExport(output_dir="results/data/web_export")
                        if network_model is not None:
                            line_loading_df = network_model.get_line_loading()
                            voltage_profile_df = network_model.get_voltage_profile()
                        else:
                            line_loading_df = pd.DataFrame()
                            voltage_profile_df = pd.DataFrame()
                        
                        export_paths = results_export.export_complete_results(
                            results, scenario, line_loading_df, voltage_profile_df,
                            scenario_name=scenario_key
                        )
                        st.success(f"✅ Results exported to: `{export_paths['excel_file']}`")
                except Exception as e:
                    st.error(f"❌ Export error: {e}")

else:
    # Welcome page with modern design
    st.markdown("""
    <div style='background: white; padding: 3rem; border-radius: 20px; text-align: center; box-shadow: 0 4px 20px rgba(0,0,0,0.08);'>
        <div style='font-size: 4rem; margin-bottom: 1rem;'>⚡</div>
        <h2 style='color: #1e293b; margin-bottom: 1rem;'>Welcome to MCP-NetSim</h2>
        <p style='color: #64748b; font-size: 1.1rem; margin-bottom: 2rem;'>
            Choose your data source in the sidebar:<br>
            <strong style='color: #667eea;'>📊 Built-in Scenarios</strong> or <strong style='color: #8b5cf6;'>📤 Upload My Data</strong>
        </p>
        <div style='display: flex; justify-content: center; gap: 2rem; margin-top: 2rem;'>
            <div style='background: #f8fafc; padding: 1.5rem; border-radius: 15px; width: 200px;'>
                <div style='font-size: 2rem; margin-bottom: 0.5rem;'>📊</div>
                <div style='font-weight: 600; color: #1e293b;'>Built-in Data</div>
                <div style='font-size: 0.85rem; color: #64748b;'>4 scenarios</div>
            </div>
            <div style='background: #f8fafc; padding: 1.5rem; border-radius: 15px; width: 200px;'>
                <div style='font-size: 2rem; margin-bottom: 0.5rem;'>📤</div>
                <div style='font-weight: 600; color: #1e293b;'>Upload CSV</div>
                <div style='font-size: 0.85rem; color: #64748b;'>Your data</div>
            </div>
            <div style='background: #f8fafc; padding: 1.5rem; border-radius: 15px; width: 200px;'>
                <div style='font-size: 2rem; margin-bottom: 0.5rem;'>🗂️</div>
                <div style='font-weight: 600; color: #1e293b;'>32 Data Files</div>
                <div style='font-size: 0.85rem; color: #64748b;'>Ready to use</div>
            </div>
        </div>
        <div style='margin-top: 2rem; padding: 1rem; background: #eff6ff; border-radius: 10px; border-left: 4px solid #3b82f6;'>
            <div style='font-weight: 600; color: #1e40af; margin-bottom: 0.5rem;'>💡 New Feature: Upload Your Data!</div>
            <div style='color: #1e40af; font-size: 0.9rem;'>
                Use the <strong>📤 Upload My Data</strong> option to analyze your own network.<br>
                Templates available in: <code>data/template/</code>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Instructions for uploading data
    st.markdown("---")
    st.markdown("### 📚 How to Upload Your Data")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        **Step 1: Download Templates**
        
        Click 📥 buttons in sidebar to download CSV templates:
        - `buses.csv`
        - `lines.csv`
        - `loads.csv`
        - `generators.csv`
        """)
    
    with col2:
        st.markdown("""
        **Step 2: Edit in Excel**
        
        Open templates and fill with your data:
        - Bus IDs, voltages
        - Line parameters
        - Load values
        - Generator capacities & costs
        """)
    
    with col3:
        st.markdown("""
        **Step 3: Upload & Simulate**
        
        Select **📤 Upload My Data** and:
        - Upload your CSV files
        - Validate automatically
        - Click **🚀 Run Simulation**
        """)
    
    # Show data examples
    st.markdown("---")
    st.markdown("### 📊 Available Data Sets")
    
    data_col1, data_col2, data_col3 = st.columns(3)
    
    with data_col1:
        st.markdown("""
        **🗂️ Networks**
        - IEEE 14-bus (14 buses, 17 lines)
        - IEEE 30-bus (30 buses, 36 lines)
        
        Location: `data/networks/`
        """)
    
    with data_col2:
        st.markdown("""
        **📈 Profiles**
        - Renewable (4 seasons × 168h)
        - Demand (weekly + 15-min)
        - Weather data (temp, wind, solar)
        - Prices & emissions
        
        Location: `data/profiles/`
        """)
    
    with data_col3:
        st.markdown("""
        **⚡ Advanced**
        - 10 generator technologies
        - 8 storage units
        - 6 fuel price scenarios
        - 5 carbon constraints
        
        Total: **32 CSV files**
        """)
    
    # Example code
    with st.expander("💻 Example: Load Data Programmatically"):
        st.code("""
# Import your network from CSV
from src.data.data_importer import DataImporter

importer = DataImporter()

# Load IEEE 30-bus network
network_30 = importer.import_from_csv("data/networks/ieee30")

# Load renewabthe profilees
import pandas as pd
renewables = pd.read_csv("data/profiles/renewable_summer.csv")

# Load emissions data
emissions = pd.read_csv("data/profiles/emission_factors.csv")

# Create models and simulate
from src.network.network_model import NetworkModel
from src.market.market_model import MarketModel

network_model = NetworkModel(network_30)
market_model = MarketModel(network_30)
result = market_model.solve_market_clearing()

print(f"Total cost: {result['total_cost']:.2f} €")
        """, language="python")

# Styled footer
st.markdown("""
<div style='margin-top: 3rem; padding: 2rem; text-align: center; color: rgba(255,255,255,0.8); font-size: 0.9rem;'>
    <p><strong>MCP-NetSim v1.0.0</strong> • Power System Market Simulation</p>
    <p style='font-size: 0.8rem; opacity: 0.7;'>Developed for academic research and industrial use</p>
</div>
""", unsafe_allow_html=True)
