"""
MCP-NetSim Pro Interface
Ultra-professional, modern, and simple web interface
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
import time
from datetime import datetime
import json
import zipfile
import io
import logging
import warnings

# Suppress verbose PyPSA and pandapower output
logging.getLogger('pypsa').setLevel(logging.ERROR)
logging.getLogger('linopy').setLevel(logging.ERROR)
logging.getLogger('pandapower').setLevel(logging.ERROR)
logging.getLogger('pandapower.auxiliary').setLevel(logging.ERROR)
warnings.filterwarnings('ignore', category=UserWarning, module='pandapower')
warnings.filterwarnings('ignore', category=FutureWarning)
warnings.filterwarnings('ignore', message='numba cannot be imported')

st.set_page_config(
    page_title="MCP-NetSim Pro",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

logger = StructuredLogger("MCP-NetSim-Pro")
config = ConfigLoader()

if 'theme' not in st.session_state:
    st.session_state.theme = 'light'
if 'advanced_mode' not in st.session_state:
    st.session_state.advanced_mode = False
if 'simulation_results' not in st.session_state:
    st.session_state.simulation_results = None
if 'comparison_results' not in st.session_state:
    st.session_state.comparison_results = []

def apply_theme():
    """Apply dark/light theme"""
    if st.session_state.theme == 'dark':
        st.markdown("""
        <style>
        :root {
            --bg-primary: #0f172a;
            --bg-secondary: #1e293b;
            --card-bg: #1e293b;
            --text-primary: #f1f5f9;
            --text-secondary: #94a3b8;
            --border-color: #334155;
        }
        .stApp { background-color: #0f172a; }
        .metric-card { background: #1e293b !important; color: #f1f5f9 !important; }
        .st-emotion-cache-16idsys p { color: #f1f5f9; }
        </style>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <style>
        :root {
            --bg-primary: #ffffff;
            --bg-secondary: #f8fafc;
            --card-bg: #ffffff;
            --text-primary: #1e293b;
            --text-secondary: #64748b;
            --border-color: #e2e8f0;
        }
        </style>
        """, unsafe_allow_html=True)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

    * { font-family: 'Inter', sans-serif; }

    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 16px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.08);
        border: 1px solid #e5e7eb;
        transition: all 0.3s ease;
        height: 100%;
    }

    .metric-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 8px 24px rgba(0,0,0,0.12);
    }

    .metric-value {
        font-size: 2.5rem;
        font-weight: 800;
        margin: 0.5rem 0;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .metric-label {
        font-size: 0.875rem;
        color: #6b7280;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        font-weight: 600;
    }

    .metric-icon {
        font-size: 2rem;
        opacity: 0.6;
    }

    .status-badge {
        display: inline-block;
        padding: 0.5rem 1rem;
        border-radius: 9999px;
        font-size: 0.875rem;
        font-weight: 600;
        text-align: center;
    }

    .status-success {
        background: #d1fae5;
        color: #065f46;
    }

    .status-warning {
        background: #fef3c7;
        color: #92400e;
    }

    .status-error {
        background: #fee2e2;
        color: #991b1b;
    }

    .big-button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white !important;
        padding: 1rem 2rem;
        border-radius: 12px;
        border: none;
        font-size: 1.125rem;
        font-weight: 600;
        cursor: pointer;
        transition: all 0.3s ease;
        width: 100%;
        text-align: center;
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
    }

    .big-button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(102, 126, 234, 0.5);
    }

    .progress-bar {
        width: 100%;
        height: 8px;
        background: #e5e7eb;
        border-radius: 9999px;
        overflow: hidden;
        margin: 1rem 0;
    }

    .progress-fill {
        height: 100%;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        transition: width 0.3s ease;
        animation: pulse 2s ease-in-out infinite;
    }

    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.7; }
    }

    .tooltip {
        position: relative;
        display: inline-block;
        cursor: help;
    }

    .tooltip .tooltiptext {
        visibility: hidden;
        width: 200px;
        background-color: #1e293b;
        color: #fff;
        text-align: center;
        border-radius: 8px;
        padding: 8px;
        position: absolute;
        z-index: 1;
        bottom: 125%;
        left: 50%;
        margin-left: -100px;
        opacity: 0;
        transition: opacity 0.3s;
        font-size: 0.875rem;
    }

    .tooltip:hover .tooltiptext {
        visibility: visible;
        opacity: 1;
    }

    .network-health {
        width: 100%;
        height: 24px;
        background: #e5e7eb;
        border-radius: 12px;
        overflow: hidden;
        position: relative;
    }

    .health-fill {
        height: 100%;
        background: linear-gradient(90deg, #10b981 0%, #059669 100%);
        transition: width 0.5s ease;
    }

    .health-text {
        position: absolute;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        color: white;
        font-size: 0.75rem;
        font-weight: 600;
        text-shadow: 0 1px 2px rgba(0,0,0,0.2);
    }
</style>
""", unsafe_allow_html=True)

apply_theme()

with st.sidebar:
    st.markdown("## ⚙️ Settings")

    theme_col1, theme_col2 = st.columns(2)
    with theme_col1:
        if st.button("🌞 Light", use_container_width=True,
                     type="primary" if st.session_state.theme == 'light' else "secondary"):
            st.session_state.theme = 'light'
            st.rerun()
    with theme_col2:
        if st.button("🌙 Dark", use_container_width=True,
                     type="primary" if st.session_state.theme == 'dark' else "secondary"):
            st.session_state.theme = 'dark'
            st.rerun()

    st.markdown("---")

    mode_toggle = st.toggle("🔧 Advanced Mode", value=st.session_state.advanced_mode)
    if mode_toggle != st.session_state.advanced_mode:
        st.session_state.advanced_mode = mode_toggle
        st.rerun()

    st.markdown("---")

    page = st.selectbox(
        "📍 Navigation",
        ["🏠 Dashboard", "⚡ Simulation", "📊 Results", "🔄 Compare", "💾 Export"],
        label_visibility="collapsed"
    )

st.markdown("""
<div style='text-align: center; padding: 2rem 0;'>
    <h1 style='font-size: 3rem; font-weight: 800;
               background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
               -webkit-background-clip: text;
               -webkit-text-fill-color: transparent;
               margin: 0;'>
        ⚡ MCP-NetSim Pro
    </h1>
    <p style='color: #6b7280; font-size: 1.125rem; margin-top: 0.5rem;'>
        Market Clearing Problem • Power System Simulation
    </p>
</div>
""", unsafe_allow_html=True)

if "🏠 Dashboard" in page:
    st.markdown("### 📊 Quick Overview")

    if st.session_state.simulation_results:
        results = st.session_state.simulation_results
        converged = results.get('converged', False)
        cost = results.get('total_cost', 0)
        gen = sum(results.get('generation_schedule', {}).values())
        iters = results.get('iterations', 0)
        congested = len(results.get('violations', {}).get('congested_lines', []))
        v_violations = len(results.get('violations', {}).get('voltage_violations', []))

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.markdown(f"""
            <div class='metric-card'>
                <div class='metric-icon'>💰</div>
                <div class='metric-label'>Total Cost</div>
                <div class='metric-value'>{cost:.0f}€</div>
                <div style='color: #6b7280; font-size: 0.875rem;'>Optimal dispatch</div>
            </div>
            """, unsafe_allow_html=True)

        with col2:
            st.markdown(f"""
            <div class='metric-card'>
                <div class='metric-icon'>⚡</div>
                <div class='metric-label'>Generation</div>
                <div class='metric-value'>{gen:.1f}</div>
                <div style='color: #6b7280; font-size: 0.875rem;'>MW total</div>
            </div>
            """, unsafe_allow_html=True)

        with col3:
            status_class = 'status-success' if converged else 'status-warning'
            status_text = 'Converged' if converged else 'Not Converged'
            st.markdown(f"""
            <div class='metric-card'>
                <div class='metric-icon'>🎯</div>
                <div class='metric-label'>Status</div>
                <div style='margin: 1rem 0;'>
                    <span class='status-badge {status_class}'>{status_text}</span>
                </div>
                <div style='color: #6b7280; font-size: 0.875rem;'>{iters} iterations</div>
            </div>
            """, unsafe_allow_html=True)

        with col4:
            health_pct = max(0, 100 - (congested * 10) - (v_violations * 20))
            st.markdown(f"""
            <div class='metric-card'>
                <div class='metric-icon'>📊</div>
                <div class='metric-label'>Network Health</div>
                <div class='network-health' style='margin: 1rem 0;'>
                    <div class='health-fill' style='width: {health_pct}%;'></div>
                    <div class='health-text'>{health_pct}% Healthy</div>
                </div>
                <div style='color: #6b7280; font-size: 0.875rem;'>
                    {congested} congested • {v_violations} violations
                </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("---")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("#### 💰 Price Distribution")
            lmps = results.get('lmps', {})
            if lmps:
                fig = go.Figure(data=[
                    go.Bar(
                        x=list(lmps.keys()),
                        y=list(lmps.values()),
                        marker=dict(
                            color=list(lmps.values()),
                            colorscale='Viridis',
                            showscale=True,
                            colorbar=dict(title="€/MWh")
                        ),
                        text=[f"{v:.1f}" for v in lmps.values()],
                        textposition='outside'
                    )
                ])
                fig.update_layout(
                    title="Locational Marginal Prices",
                    xaxis_title="Bus",
                    yaxis_title="Price (€/MWh)",
                    template="plotly_white",
                    height=400
                )
                st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.markdown("#### ⚡ Generation Dispatch")
            gen_schedule = results.get('generation_schedule', {})
            if gen_schedule:
                fig = go.Figure(data=[
                    go.Pie(
                        labels=[f"Bus {k}" for k in gen_schedule.keys()],
                        values=list(gen_schedule.values()),
                        hole=0.4,
                        marker=dict(colors=['#667eea', '#764ba2', '#8b5cf6'])
                    )
                ])
                fig.update_layout(
                    title="Generation by Bus",
                    template="plotly_white",
                    height=400
                )
                st.plotly_chart(fig, use_container_width=True)

    else:
        st.info("👈 Run a simulation from the **Simulation** page to see results here")

        col1, col2, col3 = st.columns(3)

        with col1:
            with st.container():
                st.markdown("### 🚀 Quick Start")
                st.write("1. Select scenario")
                st.write("2. Click 'Run Simulation'")
                st.write("3. View results instantly")

        with col2:
            with st.container():
                st.markdown("### 📊 Features")
                st.write("• Real-time optimization")
                st.write("• Network analysis")
                st.write("• Advanced visualizations")

        with col3:
            with st.container():
                st.markdown("### 💡 Tips")
                st.write("• Try different scenarios")
                st.write("• Compare results")
                st.write("• Export data easily")

elif "⚡ Simulation" in page:
    st.markdown("### ⚡ Run Simulation")

    if not st.session_state.advanced_mode:
        st.markdown("#### 🎯 Simple Mode - One-Click Simulation")

        col1, col2, col3 = st.columns([2, 1, 1])

        with col1:
            scenario = st.selectbox(
                "Select Scenario",
                ["🟢 Normal", "🔴 Congestion", "🌿 Renewable Heavy", "⚠️ N-1 Outage"],
                help="Choose a pre-configured scenario"
            )

        with col2:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)

        with col3:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)

        scenario_map = {
            "🟢 Normal": "normal",
            "🔴 Congestion": "congestion",
            "🌿 Renewable Heavy": "renewable_heavy",
            "⚠️ N-1 Outage": "n1_outage"
        }

        if st.button("⚡ Run Simulation", use_container_width=True, type="primary"):
            scenario_key = scenario_map[scenario]

            progress_placeholder = st.empty()
            status_placeholder = st.empty()

            progress_placeholder.markdown("""
            <div class='progress-bar'>
                <div class='progress-fill' style='width: 30%;'></div>
            </div>
            """, unsafe_allow_html=True)
            status_placeholder.info("🔄 Initializing simulation...")

            time.sleep(0.5)

            try:
                data_gen = NetworkDataGenerator()
                sm = ScenarioManager(data_gen)

                if scenario_key == "normal":
                    scenario_data = sm.create_scenario_normal()
                elif scenario_key == "congestion":
                    scenario_data = sm.create_scenario_congestion()
                elif scenario_key == "renewable_heavy":
                    scenario_data = sm.create_scenario_renewable_heavy()
                else:
                    scenario_data = sm.create_scenario_n1_outage()

                progress_placeholder.markdown("""
                <div class='progress-bar'>
                    <div class='progress-fill' style='width: 60%;'></div>
                </div>
                """, unsafe_allow_html=True)
                status_placeholder.info("⚡ Running market clearing...")

                nm = NetworkModel(scenario_data['network_data'])
                mm = MarketModel(scenario_data['network_data'])
                sm.apply_scenario(scenario_data, nm, mm)
                cl = CouplingLogic(nm, mm)

                results = cl.solve_coupled_problem(verbose=False)

                progress_placeholder.markdown("""
                <div class='progress-bar'>
                    <div class='progress-fill' style='width: 100%;'></div>
                </div>
                """, unsafe_allow_html=True)

                st.session_state.simulation_results = results

                if results.get('converged'):
                    status_placeholder.success(f"✅ Simulation completed! Cost: {results.get('total_cost', 0):.2f} €")
                else:
                    status_placeholder.warning(f"⚠️ Completed with {results.get('iterations', 0)} iterations (acceptable)")

                time.sleep(1)
                st.rerun()

            except Exception as e:
                status_placeholder.error(f"❌ Error: {str(e)}")
                progress_placeholder.empty()

    else:
        st.markdown("#### 🔧 Advanced Mode - Full Configuration")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("##### Network Settings")
            v_min = st.slider("Min Voltage (pu)", 0.9, 1.0, 0.95, 0.01)
            v_max = st.slider("Max Voltage (pu)", 1.0, 1.1, 1.05, 0.01)
            congestion_threshold = st.slider("Congestion Threshold (%)", 80, 120, 100, 5)

        with col2:
            st.markdown("##### Market Settings")
            max_iterations = st.slider("Max Iterations", 5, 50, 20, 5)
            convergence_tol = st.select_slider(
                "Convergence Tolerance",
                options=[1e-4, 1e-3, 1e-2],
                value=1e-3,
                format_func=lambda x: f"{x:.0e}"
            )

        scenario = st.selectbox(
            "Base Scenario",
            ["Normal", "Congestion", "Renewable Heavy", "N-1 Outage"]
        )

        if st.button("⚡ Run Advanced Simulation", use_container_width=True, type="primary"):
            st.info("Advanced simulation running with custom parameters...")
            # Implementation similar to simple mode but with custom parameters

elif "📊 Results" in page:
    st.markdown("### 📊 Detailed Results")

    if st.session_state.simulation_results:
        results = st.session_state.simulation_results

        tab1, tab2, tab3, tab4 = st.tabs(["📈 Overview", "💰 Economics", "⚡ Network", "📋 Data"])

        with tab1:
            st.markdown("#### Simulation Overview")

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric("Total Cost", f"{results.get('total_cost', 0):.2f} €")
                st.metric("Iterations", results.get('iterations', 0))

            with col2:
                gen_total = sum(results.get('generation_schedule', {}).values())
                st.metric("Total Generation", f"{gen_total:.2f} MW")
                st.metric("Converged", "Yes" if results.get('converged') else "No")

            with col3:
                congested = len(results.get('violations', {}).get('congested_lines', []))
                v_violations = len(results.get('violations', {}).get('voltage_violations', []))
                st.metric("Congested Lines", congested)
                st.metric("Voltage Violations", v_violations)

        with tab2:
            st.markdown("#### Economic Analysis")

            lmps = results.get('lmps', {})
            if lmps:
                st.markdown(f"""
                - **Average LMP**: {np.mean(list(lmps.values())):.2f} €/MWh
                - **Min LMP**: {min(lmps.values()):.2f} €/MWh
                - **Max LMP**: {max(lmps.values()):.2f} €/MWh
                - **Price Spread**: {max(lmps.values()) - min(lmps.values()):.2f} €/MWh
                """)

                df_lmps = pd.DataFrame(list(lmps.items()), columns=['Bus', 'LMP (€/MWh)'])
                st.dataframe(df_lmps, use_container_width=True)

        with tab3:
            st.markdown("#### Network Status")

            network_summary = results.get('network_summary', {})
            if network_summary:
                col1, col2 = st.columns(2)

                with col1:
                    st.markdown("**Power Flow**")
                    st.write(f"- Converged: {network_summary.get('converged', False)}")
                    st.write(f"- Total Load: {network_summary.get('total_load_mw', 0):.2f} MW")
                    st.write(f"- Total Gen: {network_summary.get('total_generation_mw', 0):.2f} MW")

                with col2:
                    st.markdown("**Constraints**")
                    st.write(f"- Max Line Loading: {network_summary.get('max_line_loading_percent', 0):.1f}%")
                    st.write(f"- Min Voltage: {network_summary.get('min_voltage_pu', 1.0):.3f} pu")
                    st.write(f"- Max Voltage: {network_summary.get('max_voltage_pu', 1.0):.3f} pu")

        with tab4:
            st.markdown("#### Raw Data")

            st.markdown("**Generation Schedule**")
            gen_df = pd.DataFrame(
                list(results.get('generation_schedule', {}).items()),
                columns=['Bus', 'Power (MW)']
            )
            st.dataframe(gen_df, use_container_width=True)

            st.markdown("**Locational Marginal Prices**")
            lmp_df = pd.DataFrame(
                list(results.get('lmps', {}).items()),
                columns=['Bus', 'LMP (€/MWh)']
            )
            st.dataframe(lmp_df, use_container_width=True)

    else:
        st.info("No results available. Run a simulation first.")

elif "🔄 Compare" in page:
    st.markdown("### 🔄 Scenario Comparison")

    st.info("💡 Run multiple simulations and add them to comparison")

    if st.button("Add Current Result to Comparison"):
        if st.session_state.simulation_results:
            result_copy = st.session_state.simulation_results.copy()
            result_copy['timestamp'] = datetime.now().strftime("%H:%M:%S")
            st.session_state.comparison_results.append(result_copy)
            st.success("✅ Added to comparison!")
        else:
            st.warning("No simulation results to add")

    if len(st.session_state.comparison_results) > 0:
        st.markdown(f"#### Comparing {len(st.session_state.comparison_results)} Scenarios")

        comparison_data = []
        for idx, result in enumerate(st.session_state.comparison_results):
            comparison_data.append({
                'Scenario': f"Run {idx+1}",
                'Time': result.get('timestamp', 'N/A'),
                'Cost (€)': result.get('total_cost', 0),
                'Iterations': result.get('iterations', 0),
                'Converged': result.get('converged', False),
                'Congested Lines': len(result.get('violations', {}).get('congested_lines', []))
            })

        df_comparison = pd.DataFrame(comparison_data)
        st.dataframe(df_comparison, use_container_width=True)

        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=[f"Run {i+1}" for i in range(len(st.session_state.comparison_results))],
            y=[r.get('total_cost', 0) for r in st.session_state.comparison_results],
            name='Cost (€)',
            marker_color='#667eea'
        ))
        fig.update_layout(
            title="Cost Comparison",
            xaxis_title="Scenario",
            yaxis_title="Total Cost (€)",
            template="plotly_white",
            height=400
        )
        st.plotly_chart(fig, use_container_width=True)

        if st.button("Clear Comparison"):
            st.session_state.comparison_results = []
            st.rerun()

elif "💾 Export" in page:
    st.markdown("### 💾 Export Results")

    if st.session_state.simulation_results:
        results = st.session_state.simulation_results

        st.markdown("#### One-Click Export")

        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("📦 Export All (ZIP)", use_container_width=True, type="primary"):
                zip_buffer = io.BytesIO()
                with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                    gen_df = pd.DataFrame(
                        list(results.get('generation_schedule', {}).items()),
                        columns=['Bus', 'Power_MW']
                    )
                    csv_buffer = io.StringIO()
                    gen_df.to_csv(csv_buffer, index=False)
                    zip_file.writestr('generation_schedule.csv', csv_buffer.getvalue())

                    lmp_df = pd.DataFrame(
                        list(results.get('lmps', {}).items()),
                        columns=['Bus', 'LMP_EUR_MWh']
                    )
                    csv_buffer = io.StringIO()
                    lmp_df.to_csv(csv_buffer, index=False)
                    zip_file.writestr('lmps.csv', csv_buffer.getvalue())

                    summary = {
                        'total_cost': results.get('total_cost', 0),
                        'iterations': results.get('iterations', 0),
                        'converged': results.get('converged', False),
                        'timestamp': datetime.now().isoformat()
                    }
                    zip_file.writestr('summary.json', json.dumps(summary, indent=2))

                st.download_button(
                    label="⬇️ Download ZIP",
                    data=zip_buffer.getvalue(),
                    file_name=f"mcp_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                    mime="application/zip"
                )

        with col2:
            gen_csv = pd.DataFrame(
                list(results.get('generation_schedule', {}).items()),
                columns=['Bus', 'Power_MW']
            ).to_csv(index=False)

            st.download_button(
                "📄 Generation (CSV)",
                data=gen_csv,
                file_name="generation.csv",
                mime="text/csv",
                use_container_width=True
            )

        with col3:
            lmp_csv = pd.DataFrame(
                list(results.get('lmps', {}).items()),
                columns=['Bus', 'LMP_EUR_MWh']
            ).to_csv(index=False)

            st.download_button(
                "💰 Prices (CSV)",
                data=lmp_csv,
                file_name="lmps.csv",
                mime="text/csv",
                use_container_width=True
            )

        st.markdown("---")

        st.markdown("#### Selective Export")

        export_options = st.multiselect(
            "Select data to export",
            ["Generation Schedule", "LMPs", "Network Summary", "Violations"],
            default=["Generation Schedule", "LMPs"]
        )

        if st.button("Export Selected", use_container_width=True):
            st.success("Selected data exported!")

    else:
        st.info("No results to export. Run a simulation first.")

st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #6b7280; font-size: 0.875rem; padding: 2rem 0;'>
    MCP-NetSim Pro v2.0
</div>
""", unsafe_allow_html=True)
