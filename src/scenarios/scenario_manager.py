"""
Simulation scenario management module
Gère différents scénarios: normal, congestion, renouvelables, N-1
"""

from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import pandas as pd
from ..data.network_data import NetworkDataGenerator


class ScenarioManager:
    """
    Manages the création et l'application de différents scénarios
    """
    
    def __init__(self, network_data_generator: NetworkDataGenerator):
        """
        Initialize the gestionnaire de scénarios
        
        Args:
            network_data_generator: Générateur data network
        """
        self.network_data_generator = network_data_generator
        self.current_scenario = None
        self.scenario_config = {}
    
    def create_scenario_normal(self) -> Dict:
        """
        Create a scénario de fonctionnement normal
        
        Returns:
            Dictionary avec configuration du scénario
        """
        network_data = self.network_data_generator.create_ieee_14_bus_network()
        
        return {
            'name': 'normal',
            'description': 'Fonctionnement normal of the network',
            'network_data': network_data,
            'line_outages': [],
            'load_multiplier': 1.0,
            'renewable_penetration': 0.0
        }
    
    def create_scenario_congestion(self) -> Dict:
        """
        Create a scénario avec congestion of the network
        Augmente the demand pour créer des surloads
        
        Returns:
            Dictionary avec configuration du scénario
        """
        network_data = self.network_data_generator.create_ieee_14_bus_network()
        
        # Augmenter the loads pour créer de congestion
        for load in network_data['loads']:
            load[1] *= 1.3  # Augmenter P de 30% (moins agressif pour éviter infeasibilité)
            load[2] *= 1.3  # Augmenter Q de 30%
        
        # Augmenter aussi légèrement the capacity des generators pour gérer the load
        for gen in network_data['generators']:
            gen[4] *= 1.2  # Augmenter max_p_mw de 20%
        
        return {
            'name': 'congestion',
            'description': 'Réseau avec congestion (demand élevée)',
            'network_data': network_data,
            'line_outages': [],
            'load_multiplier': 1.3,
            'renewable_penetration': 0.0
        }
    
    def create_scenario_renewable_heavy(self, renewable_capacity_mw: float = 100.0) -> Dict:
        """
        Create a scénario avec forte pénétration renouvelable
        
        Args:
            renewable_capacity_mw: Capacité totale renouvelable à ajouter
            
        Returns:
            Dictionary avec configuration du scénario
        """
        network_data = self.network_data_generator.create_ieee_14_bus_network()
        
        # Addr des generators renouvelables à certains buses
        # Format: [bus, p_mw, vm_pu, min_p_mw, max_p_mw, cost_per_mwh]
        renewable_buses = [3, 7, 10]  # Buses pour renouvelables
        capacity_per_bus = renewable_capacity_mw / len(renewable_buses)
        
        for bus in renewable_buses:
            network_data['generators'].append([
                bus, 0.0, 1.0, 0.0, capacity_per_bus, 0.0  # Coût marginal = 0 pour renouvelables
            ])
        
        return {
            'name': 'renewable_heavy',
            'description': f'Réseau avec forte pénétration renouvelable ({renewable_capacity_mw} MW)',
            'network_data': network_data,
            'line_outages': [],
            'load_multiplier': 1.0,
            'renewable_penetration': renewable_capacity_mw,
            'renewable_buses': renewable_buses
        }
    
    def create_scenario_n1_outage(self, from_bus: int = 1, to_bus: int = 2) -> Dict:
        """
        Create a scénario avec panne de line (contingence N-1)
        
        Args:
            from_bus: Bus de départ de the line en panne
            to_bus: Bus d'arrivée de the line en panne
            
        Returns:
            Dictionary avec configuration du scénario
        """
        network_data = self.network_data_generator.create_ieee_14_bus_network()
        
        return {
            'name': 'n1_outage',
            'description': f'Contingence N-1: panne de line {from_bus}-{to_bus}',
            'network_data': network_data,
            'line_outages': [(from_bus, to_bus)],
            'load_multiplier': 1.0,
            'renewable_penetration': 0.0
        }
    
    def create_scenario_custom(self, name: str, network_data: Dict,
                               line_outages: List[Tuple[int, int]] = None,
                               load_multiplier: float = 1.0,
                               renewable_penetration: float = 0.0) -> Dict:
        """
        Create a scénario personnalisé
        
        Args:
            name: Nom du scénario
            network_data: Données network
            line_outages: List de tuples (from_bus, to_bus) pour lines en panne
            load_multiplier: Multiplicateur de load
            renewable_penetration: Pénétration renouvelable in MW
            
        Returns:
            Dictionary avec configuration du scénario
        """
        return {
            'name': name,
            'description': f'Scénario personnalisé: {name}',
            'network_data': network_data,
            'line_outages': line_outages or [],
            'load_multiplier': load_multiplier,
            'renewable_penetration': renewable_penetration
        }
    
    def apply_scenario(self, scenario: Dict, network_model, market_model) -> None:
        """
        Apply un scénario aux modèles network et market
        
        Args:
            scenario: Dictionary de configuration du scénario
            network_model: Pandapower network model
            market_model: PyPSA market model
        """
        self.current_scenario = scenario
        
        # Applyr les pannes de lines
        for from_bus, to_bus in scenario.get('line_outages', []):
            network_model.apply_line_outage(from_bus, to_bus)
        
        # Les modèles network et market doivent être recréés with the nouvelthe data
        # Cette fonction est appelée avant la création des modèles in the workflow principal
    
    def get_scenario_summary(self) -> Dict[str, Any]:
        """
        Get un résumé du scénario actuel
        
        Returns:
            Dictionary avec résumé
        """
        if not self.current_scenario:
            return {'scenario': None}
        
        return {
            'scenario': self.current_scenario['name'],
            'description': self.current_scenario['description'],
            'n_line_outages': len(self.current_scenario.get('line_outages', [])),
            'load_multiplier': self.current_scenario.get('load_multiplier', 1.0),
            'renewable_penetration_mw': self.current_scenario.get('renewable_penetration', 0.0)
        }
    
    def list_available_scenarios(self) -> List[str]:
        """
        List the scénarios availables
        
        Returns:
            List des noms de scénarios
        """
        return ['normal', 'congestion', 'renewable_heavy', 'n1_outage']
