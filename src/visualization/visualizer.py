"""
Module for visualization des results
Create graphiques pour price, génération, congestion, voltage
"""

import matplotlib.pyplot as plt
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import os


class Visualizer:
    """
    Class for visualiser les results de simulation
    """
    
    def __init__(self, output_dir: str = "results/plots"):
        """
        Initialize the visualiseur
        
        Args:
            output_dir: Répertoire pour sauvegarder les graphiques
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def plot_lmp_map(self, lmps: Dict[int, float], network_data: Dict, 
                    title: str = "Carte des Prix Marginaux Locaux (LMP)",
                    save_path: Optional[str] = None):
        """
        Create ae carte des LMPs (Locational Marginal Prices) par bus
        
        Args:
            lmps: Dictionary {bus_id: lmp_eur_per_mwh}
            network_data: Données network pour obtenir positions des buses
            title: Titre du graphique
            save_path: Chemin pour sauvegarder (optional)
        """
        bus_ids = list(lmps.keys())
        lmp_values = list(lmps.values())
        
        fig = go.Figure(data=go.Scatter(
            x=bus_ids,
            y=lmp_values,
            mode='markers+lines',
            marker=dict(
                size=15,
                color=lmp_values,
                colorscale='Viridis',
                showscale=True,
                colorbar=dict(title="LMP (€/MWh)")
            ),
            text=[f"Bus {bid}<br>LMP: {lmp:.2f} €/MWh" for bid, lmp in zip(bus_ids, lmp_values)],
            hovertemplate='%{text}<extra></extra>'
        ))
        
        fig.update_layout(
            title=title,
            xaxis_title="Bus ID",
            yaxis_title="LMP (€/MWh)",
            template="plotly_white",
            height=500
        )
        
        if save_path:
            fig.write_html(save_path)
        else:
            fig.write_html(os.path.join(self.output_dir, "lmp_map.html"))
        
        return fig
    
    def plot_generation_schedule(self, generation_schedule: Dict[int, float],
                                title: str = "Planification de Génération",
                                save_path: Optional[str] = None):
        """
        Create a graphique en barres du schedule de génération
        
        Args:
            generation_schedule: Dictionary {bus_id: p_mw}
            title: Titre du graphique
            save_path: Chemin pour sauvegarder (optional)
        """
        bus_ids = list(generation_schedule.keys())
        generation = list(generation_schedule.values())
        
        fig = go.Figure(data=go.Bar(
            x=[f"Bus {bid}" for bid in bus_ids],
            y=generation,
            marker_color='steelblue',
            text=[f"{g:.1f} MW" for g in generation],
            textposition='outside'
        ))
        
        fig.update_layout(
            title=title,
            xaxis_title="Générateur (Bus)",
            yaxis_title="Puissance (MW)",
            template="plotly_white",
            height=400
        )
        
        if save_path:
            fig.write_html(save_path)
        else:
            fig.write_html(os.path.join(self.output_dir, "generation_schedule.html"))
        
        return fig
    
    def plot_line_loading(self, line_loading_df: pd.DataFrame,
                         title: str = "Chargement des Lignes",
                         save_path: Optional[str] = None):
        """
        Create a graphique du loadment des lines
        
        Args:
            line_loading_df: DataFrame with columns: from_bus, to_bus, loading_percent
            title: Titre du graphique
            save_path: Chemin pour sauvegarder (optional)
        """
        if line_loading_df.empty:
            print("Aucune donnée de loadment de line available")
            return None
        
        line_labels = [
            f"{int(row['from_bus'])}-{int(row['to_bus'])}"
            for _, row in line_loading_df.iterrows()
        ]
        loading = line_loading_df['loading_percent'].values
        
        # Couleur selon le niveau de loadment
        colors = ['green' if l < 80 else 'orange' if l < 90 else 'red' for l in loading]
        
        fig = go.Figure(data=go.Bar(
            x=line_labels,
            y=loading,
            marker_color=colors,
            text=[f"{l:.1f}%" for l in loading],
            textposition='outside'
        ))
        
        # Ligne de seuil de congestion
        fig.add_hline(y=90, line_dash="dash", line_color="red", 
                     annotation_text="Seuil de congestion (90%)")
        
        fig.update_layout(
            title=title,
            xaxis_title="Ligne (From-To)",
            yaxis_title="Chargement (%)",
            template="plotly_white",
            height=500
        )
        
        if save_path:
            fig.write_html(save_path)
        else:
            fig.write_html(os.path.join(self.output_dir, "line_loading.html"))
        
        return fig
    
    def plot_voltage_profilee(self, voltage_profilee_df: pd.DataFrame,
                            title: str = "Profil de Tension",
                            save_path: Optional[str] = None):
        """
        Create a graphique du profile de voltage
        
        Args:
            voltage_profilee_df: DataFrame with columns: bus_idx, vm_pu
            title: Titre du graphique
            save_path: Chemin pour sauvegarder (optional)
        """
        if voltage_profilee_df.empty:
            print("Aucune donnée de voltage available")
            return None
        
        bus_ids = voltage_profilee_df['bus_idx'].values
        voltages = voltage_profilee_df['vm_pu'].values
        
        fig = go.Figure()
        
        # Addr les voltages
        fig.add_trace(go.Scatter(
            x=bus_ids,
            y=voltages,
            mode='markers+lines',
            marker=dict(size=12, color='blue'),
            name='Tension (pu)'
        ))
        
        # Addr les limites
        fig.add_hline(y=1.05, line_dash="dash", line_color="red", 
                     annotation_text="Limite max (1.05 pu)")
        fig.add_hline(y=0.95, line_dash="dash", line_color="red", 
                     annotation_text="Limite min (0.95 pu)")
        
        fig.update_layout(
            title=title,
            xaxis_title="Bus ID",
            yaxis_title="Tension (pu)",
            template="plotly_white",
            height=400
        )
        
        if save_path:
            fig.write_html(os.path.join(self.output_dir, save_path))
        else:
            fig.write_html(os.path.join(self.output_dir, "voltage_profilee.html"))
        
        return fig
    
    def plot_multi_timestep_results(self, results_df: pd.DataFrame,
                                   title: str = "Results Multi-Timestep",
                                   save_path: Optional[str] = None):
        """
        Create graphiques pour une simulation multi-timestep
        
        Args:
            results_df: DataFrame with columns: hour, total_cost, generation_schedule, etc.
            title: Titre du graphique
            save_path: Chemin pour sauvegarder (optional)
        """
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=('Coût Total', 'Génération Totale', 
                          'Lignes Congestionnées', 'Violations de Tension'),
            specs=[[{"secondary_y": False}, {"secondary_y": False}],
                   [{"secondary_y": False}, {"secondary_y": False}]]
        )
        
        hours = results_df['hour'].values if 'hour' in results_df.columns else range(len(results_df))
        
        # Coût total
        if 'total_cost' in results_df.columns:
            fig.add_trace(
                go.Scatter(x=hours, y=results_df['total_cost'], name='Coût (€)',
                          line=dict(color='blue')),
                row=1, col=1
            )
        
        # Total generation
        if 'generation_schedule' in results_df.columns:
            total_gen = [
                sum(gs.values()) if isinstance(gs, dict) else 0
                for gs in results_df['generation_schedule']
            ]
            fig.add_trace(
                go.Scatter(x=hours, y=total_gen, name='Génération (MW)',
                          line=dict(color='green')),
                row=1, col=2
            )
        
        # Congested lines
        if 'network_summary' in results_df.columns:
            n_congested = [
                ns.get('n_congested_lines', 0) if isinstance(ns, dict) else 0
                for ns in results_df['network_summary']
            ]
            fig.add_trace(
                go.Scatter(x=hours, y=n_congested, name='Congested lines',
                          line=dict(color='red')),
                row=2, col=1
            )
        
        # Voltage violations
        if 'network_summary' in results_df.columns:
            n_violations = [
                ns.get('n_voltage_violations', 0) if isinstance(ns, dict) else 0
                for ns in results_df['network_summary']
            ]
            fig.add_trace(
                go.Scatter(x=hours, y=n_violations, name='Violations voltage',
                          line=dict(color='orange')),
                row=2, col=2
            )
        
        fig.update_layout(
            title=title,
            height=800,
            template="plotly_white",
            showlegend=True
        )
        
        if save_path:
            fig.write_html(save_path)
        else:
            fig.write_html(os.path.join(self.output_dir, "multi_timestep_results.html"))
        
        return fig
    
    def create_dashboard(self, results: Dict, network_data: Dict,
                        line_loading_df: pd.DataFrame,
                        voltage_profilee_df: pd.DataFrame):
        """
        Create a tableau de bord complet avec all the graphiques
        
        Args:
            results: Results de la simulation
            network_data: Données network
            line_loading_df: DataFrame de loadment des lines
            voltage_profilee_df: DataFrame de profile de voltage
        """
        print("Création du tableau de bord...")
        
        # LMP Map
        if 'lmps' in results:
            self.plot_lmp_map(results['lmps'], network_data)
        
        # Generation Schedule
        if 'generation_schedule' in results:
            self.plot_generation_schedule(results['generation_schedule'])
        
        # Line Loading
        if not line_loading_df.empty:
            self.plot_line_loading(line_loading_df)
        
        # Voltage Profile
        if not voltage_profilee_df.empty:
            self.plot_voltage_profilee(voltage_profilee_df)
        
        print(f"Tableau de bord créé dans {self.output_dir}")
