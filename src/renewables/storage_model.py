"""
Modeling module du stockage (batteries)
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple


class StorageModel:
    """
    Manages the storage model (batteries) in the système
    """
    
    def __init__(self):
        """Initialize the storage model"""
        self.storage_units = {}  # {bus_id: {'e_nom_mwh': float, 'p_nom_mw': float, 'soc': float, 'efficiency': float}}
    
    def add_storage_unit(self, bus_id: int, e_nom_mwh: float, p_nom_mw: float,
                        soc_initial: float = 0.5, efficiency: float = 0.9):
        """
        Add a unité de stockage
        
        Args:
            bus_id: Bus où connecter le stockage
            e_nom_mwh: Capacité énergétique nominale in MWh
            p_nom_mw: Puissance nominale in MW
            soc_initial: État de load initial (0-1)
            efficiency: Efficacité de load/déload
        """
        self.storage_units[bus_id] = {
            'e_nom_mwh': e_nom_mwh,
            'p_nom_mw': p_nom_mw,
            'soc': soc_initial,  # State of Charge (0-1)
            'efficiency': efficiency,
            'energy_mwh': e_nom_mwh * soc_initial
        }
    
    def optimize_storage_dispatch(self, prices: Dict[int, float], 
                                 timestep: int, dt_hours: float = 1.0) -> Dict[int, float]:
        """
        Optimise le dispatch du stockage basé on the prices (arbitrage)
        
        Stratégie simple: loadr quand price bas, déloadr quand price haut
        
        Args:
            prices: Dictionary {bus_id: lmp_eur_per_mwh} with the prices locaux
            timestep: Pas de temps actuel
            dt_hours: Durée du pas de temps en heures
            
        Returns:
            Dictionary {bus_id: p_mw} avec dispatch du stockage
            (positif = déload, négatif = load)
        """
        storage_dispatch = {}
        
        for bus_id, storage in self.storage_units.items():
            price = prices.get(bus_id, 0.0)
            soc = storage['soc']
            e_nom = storage['e_nom_mwh']
            p_nom = storage['p_nom_mw']
            efficiency = storage['efficiency']
            
            # Prix moyen pour décision (simplifié - pourrait utiliser prévisions)
            avg_price = price  # Dans une version avancée, utiliser prévisions
            
            # Stratégie simple: déloadr si price > seuil, loadr si price < seuil
            price_threshold = 30.0  # €/MWh
            
            if price > price_threshold and soc > 0.1:  # Déloadr si price élevé et batterie pas vide
                # Déloadr au maximum possible
                max_disload = min(p_nom, storage['energy_mwh'] / dt_hours)
                p_dispatch = max_disload
                # Mettre à jour l'énergie stockée
                energy_disloadd = p_dispatch * dt_hours
                storage['energy_mwh'] -= energy_disloadd
                storage['soc'] = storage['energy_mwh'] / e_nom
            
            elif price < price_threshold and soc < 0.9:  # Charger si price bas et batterie pas pleine
                # Charger au maximum possible
                max_load = min(p_nom, (e_nom - storage['energy_mwh']) / dt_hours)
                p_dispatch = -max_load  # Négatif pour load
                # Mettre à jour l'énergie stockée (avec efficacité)
                energy_loadd = abs(p_dispatch) * dt_hours * efficiency
                storage['energy_mwh'] += energy_loadd
                storage['soc'] = storage['energy_mwh'] / e_nom
            
            else:
                p_dispatch = 0.0
            
            storage_dispatch[bus_id] = p_dispatch
        
        return storage_dispatch
    
    def get_storage_state(self) -> pd.DataFrame:
        """
        Get the state actuel of all unités de stockage
        
        Returns:
            DataFrame with columns: bus_id, soc, energy_mwh, e_nom_mwh, p_nom_mw
        """
        states = []
        for bus_id, storage in self.storage_units.items():
            states.append({
                'bus_id': bus_id,
                'soc': storage['soc'],
                'energy_mwh': storage['energy_mwh'],
                'e_nom_mwh': storage['e_nom_mwh'],
                'p_nom_mw': storage['p_nom_mw'],
                'efficiency': storage['efficiency']
            })
        return pd.DataFrame(states)
