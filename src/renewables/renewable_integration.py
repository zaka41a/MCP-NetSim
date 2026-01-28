"""
Module forintégration des énergies renouvelables (éolien, solaire)
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple


class RenewableIntegration:
    """
    Manages theintégration des generators renouvelables in the système
    """
    
    def __init__(self):
        """Initialize the module d'intégration renouvelable"""
        self.wind_farms = {}  # {bus_id: {'capacity_mw': float, 'profilee': array}}
        self.solar_farms = {}  # {bus_id: {'capacity_mw': float, 'profilee': array}}
    
    def add_wind_farm(self, bus_id: int, capacity_mw: float, 
                     profilee: Optional[np.ndarray] = None):
        """
        Add a ferme éolienne au système
        
        Args:
            bus_id: Bus où connecter la ferme
            capacity_mw: Capacité nominale in MW
            profilee: Profil de production (0-1) for each pas de temps
        """
        self.wind_farms[bus_id] = {
            'capacity_mw': capacity_mw,
            'profilee': profilee if profilee is not None else np.ones(24) * 0.5,
            'type': 'wind'
        }
    
    def add_solar_farm(self, bus_id: int, capacity_mw: float,
                      profilee: Optional[np.ndarray] = None):
        """
        Add a ferme solaire au système
        
        Args:
            bus_id: Bus où connecter la ferme
            capacity_mw: Capacité nominale in MW
            profilee: Profil de production (0-1) for each pas de temps
        """
        self.solar_farms[bus_id] = {
            'capacity_mw': capacity_mw,
            'profilee': profilee if profilee is not None else np.ones(24) * 0.5,
            'type': 'solar'
        }
    
    def get_available_power(self, bus_id: int, timestep: int) -> float:
        """
        Get the power available d'un generator renouvelable
        
        Args:
            bus_id: Bus du generator
            timestep: Pas de temps (heure)
            
        Returns:
            Puissance available in MW
        """
        available = 0.0
        
        if bus_id in self.wind_farms:
            farm = self.wind_farms[bus_id]
            profilee_idx = timestep % len(farm['profilee'])
            available += farm['capacity_mw'] * farm['profilee'][profilee_idx]
        
        if bus_id in self.solar_farms:
            farm = self.solar_farms[bus_id]
            profilee_idx = timestep % len(farm['profilee'])
            available += farm['capacity_mw'] * farm['profilee'][profilee_idx]
        
        return available
    
    def get_all_renewable_power(self, timestep: int) -> Dict[int, float]:
        """
        Get the power available of all the generators renouvelables
        
        Args:
            timestep: Pas de temps
            
        Returns:
            Dictionary {bus_id: available_power_mw}
        """
        renewable_power = {}
        
        for bus_id in set(list(self.wind_farms.keys()) + list(self.solar_farms.keys())):
            renewable_power[bus_id] = self.get_available_power(bus_id, timestep)
        
        return renewable_power
    
    def analyze_impact(self, market_results: List[Dict], 
                      network_summaries: List[Dict]) -> pd.DataFrame:
        """
        Analyse l'impact des renouvelables on the système
        
        Args:
            market_results: List de results market for each pas de temps
            network_summaries: List de résumés network for each pas de temps
            
        Returns:
            DataFrame with analysis d'impact
        """
        analysis = []
        
        for timestep, (market_result, network_summary) in enumerate(
            zip(market_results, network_summaries)):
            
            total_renewable = sum(self.get_all_renewable_power(timestep).values())
            total_generation = sum(market_result.get('generation_schedule', {}).values())
            renewable_penetration = (total_renewable / total_generation * 100) if total_generation > 0 else 0
            
            analysis.append({
                'timestep': timestep,
                'total_renewable_mw': total_renewable,
                'total_generation_mw': total_generation,
                'renewable_penetration_percent': renewable_penetration,
                'market_cost_eur': market_result.get('total_cost', 0),
                'n_congested_lines': network_summary.get('n_congested_lines', 0),
                'n_voltage_violations': network_summary.get('n_voltage_violations', 0)
            })
        
        return pd.DataFrame(analysis)
