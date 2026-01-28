"""
Module for créer et gérer the data network électrique
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional


class NetworkDataGenerator:
    """
    Générateur data network électrique pour pandapower
    Create networkx réalistes avec buses, lines, transformateurs, loads
    """
    
    def __init__(self):
        """Initialize the generator data"""
        self.bus_data = []
        self.line_data = []
        self.trafo_data = []
        self.load_data = []
        self.gen_data = []
    
    def create_ieee_14_bus_network(self) -> Dict:
        """
        Create a network basé on the système IEEE 14 bus
        Return a dictionnaire avec toutes the data nécessaires
        
        Returns:
            Dict: Dictionary containing buses, lines, trafos, loads, generators
        """
        # Buses (nœuds)
        # Format: [bus_id, vn_kv, type (1=PQ, 2=PV, 3=slack)]
        buses = [
            [0, 69.0, 3],   # Slack bus
            [1, 69.0, 1],
            [2, 69.0, 2],   # PV bus avec generator
            [3, 69.0, 1],
            [4, 69.0, 1],
            [5, 69.0, 1],
            [6, 13.8, 2],   # PV bus avec generator
            [7, 13.8, 1],
            [8, 13.8, 1],
            [9, 13.8, 1],
            [10, 13.8, 1],
            [11, 13.8, 1],
            [12, 13.8, 1],
            [13, 13.8, 1],
        ]
        
        # Lignes de transmission
        # Format: [from_bus, to_bus, length_km, r_ohm_per_km, x_ohm_per_km, c_nf_per_km, max_i_ka]
        lines = [
            [0, 1, 50.0, 0.0576, 0.185, 0.0, 0.5],   # Ligne 0-1
            [1, 2, 30.0, 0.0576, 0.185, 0.0, 0.5],   # Ligne 1-2
            [2, 3, 40.0, 0.0576, 0.185, 0.0, 0.5],   # Ligne 2-3
            [1, 4, 35.0, 0.0576, 0.185, 0.0, 0.5],   # Ligne 1-4
            [2, 5, 45.0, 0.0576, 0.185, 0.0, 0.5],   # Ligne 2-5
            [3, 4, 25.0, 0.0576, 0.185, 0.0, 0.5],   # Ligne 3-4
            [4, 5, 30.0, 0.0576, 0.185, 0.0, 0.5],   # Ligne 4-5
            [5, 6, 20.0, 0.0576, 0.185, 0.0, 0.5],   # Ligne 5-6
            [6, 7, 15.0, 0.0576, 0.185, 0.0, 0.5],   # Ligne 6-7
            [6, 8, 18.0, 0.0576, 0.185, 0.0, 0.5],   # Ligne 6-8
            [6, 9, 22.0, 0.0576, 0.185, 0.0, 0.5],   # Ligne 6-9
            [9, 10, 12.0, 0.0576, 0.185, 0.0, 0.5],  # Ligne 9-10
            [9, 11, 14.0, 0.0576, 0.185, 0.0, 0.5],  # Ligne 9-11
            [9, 12, 16.0, 0.0576, 0.185, 0.0, 0.5],  # Ligne 9-12
            [9, 13, 18.0, 0.0576, 0.185, 0.0, 0.5],  # Ligne 9-13
            [10, 11, 10.0, 0.0576, 0.185, 0.0, 0.5], # Ligne 10-11
            [12, 13, 12.0, 0.0576, 0.185, 0.0, 0.5], # Ligne 12-13
        ]
        
        # Transformateurs
        # Format: [hv_bus, lv_bus, sn_mva, vn_hv_kv, vn_lv_kv, vk_percent, vkr_percent, pfe_kw, i0_percent]
        trafos = [
            [4, 6, 25.0, 69.0, 13.8, 10.0, 0.4, 10.0, 0.2],  # Trafo 4-6
            [5, 7, 25.0, 69.0, 13.8, 10.0, 0.4, 10.0, 0.2],  # Trafo 5-7
        ]
        
        # Charges (demand)
        # Format: [bus, p_mw, q_mvar]
        loads = [
            [1, 21.7, 12.7],   # Charge at bus 1
            [2, 94.2, 19.0],   # Charge at bus 2
            [3, 47.8, -3.9],   # Charge at bus 3
            [4, 7.6, 1.6],     # Charge at bus 4
            [5, 11.2, 7.5],    # Charge at bus 5
            [6, 0.0, 0.0],     # Pas de load (generator)
            [7, 0.0, 0.0],     # Pas de load
            [8, 29.5, 16.6],   # Charge at bus 8
            [9, 0.0, 0.0],     # Pas de load
            [10, 9.0, 5.8],    # Charge at bus 10
            [11, 3.5, 1.8],    # Charge at bus 11
            [12, 6.1, 1.6],    # Charge at bus 12
            [13, 13.5, 5.8],   # Charge at bus 13
        ]
        
        # Générateurs
        # Format: [bus, p_mw, vm_pu, min_p_mw, max_p_mw, cost_per_mwh]
        generators = [
            [0, 0.0, 1.06, 0.0, 300.0, 30.0],   # Slack generator (référence)
            [2, 40.0, 1.045, 0.0, 100.0, 35.0], # Générateur PV bus 2
            [6, 0.0, 1.07, 0.0, 50.0, 40.0],    # Générateur PV bus 6
        ]
        
        return {
            'buses': buses,
            'lines': lines,
            'trafos': trafos,
            'loads': loads,
            'generators': generators
        }
    
    def create_simple_5_bus_network(self) -> Dict:
        """
        Create a network simple à 5 buses pour tests rapides
        
        Returns:
            Dict: Dictionary containing buses, lines, trafos, loads, generators
        """
        buses = [
            [0, 110.0, 3],  # Slack bus
            [1, 110.0, 1],
            [2, 110.0, 1],
            [3, 110.0, 2],  # PV bus
            [4, 110.0, 1],
        ]
        
        lines = [
            [0, 1, 50.0, 0.05, 0.15, 0.0, 0.4],
            [1, 2, 40.0, 0.05, 0.15, 0.0, 0.4],
            [1, 3, 30.0, 0.05, 0.15, 0.0, 0.4],
            [2, 4, 35.0, 0.05, 0.15, 0.0, 0.4],
            [3, 4, 25.0, 0.05, 0.15, 0.0, 0.4],
        ]
        
        loads = [
            [1, 50.0, 20.0],
            [2, 80.0, 30.0],
            [4, 60.0, 25.0],
        ]
        
        generators = [
            [0, 0.0, 1.05, 0.0, 200.0, 25.0],
            [3, 0.0, 1.04, 0.0, 150.0, 30.0],
        ]
        
        return {
            'buses': buses,
            'lines': lines,
            'trafos': [],
            'loads': loads,
            'generators': generators
        }
    
    def create_ieee_30_bus_network(self) -> Dict:
        """
        Create a network IEEE 30-bus plus complexe pour tests avancés
        
        Returns:
            Dict: Dictionary containing buses, lines, trafos, loads, generators
        """
        # Buses (30 buses)
        buses = []
        for i in range(30):
            if i == 0:
                bus_type = 3  # Slack
            elif i in [1, 4, 7, 12, 21]:
                bus_type = 2  # PV (avec generator)
            else:
                bus_type = 1  # PQ
            vn_kv = 132.0 if i < 20 else 33.0
            buses.append([i, vn_kv, bus_type])
        
        # Lignes (plus de connexions pour network maillé)
        lines = [
            [0, 1, 25, 0.04, 0.12, 0, 0.6], [0, 2, 30, 0.05, 0.15, 0, 0.5],
            [1, 3, 20, 0.04, 0.13, 0, 0.6], [1, 4, 35, 0.06, 0.17, 0, 0.5],
            [2, 5, 28, 0.05, 0.14, 0, 0.55], [3, 4, 15, 0.03, 0.10, 0, 0.7],
            [4, 6, 40, 0.07, 0.19, 0, 0.45], [5, 6, 22, 0.04, 0.12, 0, 0.6],
            [6, 7, 18, 0.04, 0.11, 0, 0.65], [7, 8, 26, 0.05, 0.14, 0, 0.55],
            [8, 9, 32, 0.06, 0.16, 0, 0.5], [9, 10, 24, 0.04, 0.13, 0, 0.6],
            [10, 11, 20, 0.04, 0.12, 0, 0.6], [11, 12, 28, 0.05, 0.15, 0, 0.55],
            [12, 13, 35, 0.06, 0.18, 0, 0.45], [13, 14, 22, 0.04, 0.13, 0, 0.6],
            [14, 15, 26, 0.05, 0.14, 0, 0.55], [15, 16, 30, 0.05, 0.16, 0, 0.5],
            [16, 17, 20, 0.04, 0.12, 0, 0.6], [17, 18, 24, 0.04, 0.13, 0, 0.6],
            [18, 19, 28, 0.05, 0.15, 0, 0.55], [19, 20, 32, 0.06, 0.17, 0, 0.5],
            [20, 21, 18, 0.03, 0.11, 0, 0.65], [21, 22, 25, 0.05, 0.14, 0, 0.55],
            [22, 23, 30, 0.05, 0.16, 0, 0.5], [23, 24, 22, 0.04, 0.13, 0, 0.6],
            [24, 25, 26, 0.05, 0.14, 0, 0.55], [25, 26, 20, 0.04, 0.12, 0, 0.6],
            [26, 27, 28, 0.05, 0.15, 0, 0.55], [27, 28, 24, 0.04, 0.13, 0, 0.6],
            [28, 29, 30, 0.05, 0.16, 0, 0.5], [2, 4, 45, 0.07, 0.20, 0, 0.4],
            [5, 8, 38, 0.06, 0.18, 0, 0.45], [10, 13, 42, 0.07, 0.19, 0, 0.4],
            [15, 19, 50, 0.08, 0.22, 0, 0.35], [20, 24, 46, 0.07, 0.20, 0, 0.4],
        ]
        
        # Transformateurs (connexions HV-MV)
        trafos = [
            [6, 20, 50.0, 132.0, 33.0, 8.0, 0.3, 15.0, 0.2],
            [12, 25, 50.0, 132.0, 33.0, 8.0, 0.3, 15.0, 0.2],
        ]
        
        # Charges réparties on the network
        loads = []
        for i in range(1, 30):
            if i not in [0, 1, 4, 7, 12, 21]:  # Pas de load sur buses avec generators
                p_base = np.random.uniform(10, 50)
                q = p_base * 0.3  # Facteur de power ~0.95
                loads.append([i, p_base, q])
        
        # Générateurs avec différents costs
        generators = [
            [0, 0.0, 1.06, 0.0, 400.0, 28.0],   # Slack - charbon
            [1, 50.0, 1.05, 20.0, 200.0, 32.0], # Charbon
            [4, 40.0, 1.04, 15.0, 150.0, 35.0], # Gaz naturel
            [7, 30.0, 1.05, 10.0, 120.0, 38.0], # Gaz naturel
            [12, 20.0, 1.04, 0.0, 100.0, 42.0], # Pétrole
            [21, 15.0, 1.05, 0.0, 80.0, 45.0],  # Pétrole
        ]
        
        return {
            'buses': buses,
            'lines': lines,
            'trafos': trafos,
            'loads': loads,
            'generators': generators
        }
    
    def create_renewable_profilees(self, n_hours: int = 24, seed: Optional[int] = None,
                                  season: str = 'summer') -> pd.DataFrame:
        """
        Generate profiles de production renouvelable réalistes (éolien et solaire)
        
        Args:
            n_hours: Nombre d'heures à générer
            seed: Graine for reproductibilité
            season: Saison ('summer', 'winter', 'spring', 'fall')
            
        Returns:
            DataFrame with columns: hour, wind_pu, solar_pu
            (pu = per unit, values between 0 et 1)
        """
        if seed is not None:
            np.random.seed(seed)
        
        hours = np.arange(n_hours)
        
        # Profil éolien: plus fort la nuit, variations selon saison
        wind_seasonal_factor = {
            'winter': 0.75,  # Vent plus fort en hiver
            'spring': 0.65,
            'summer': 0.45,  # Vent plus faible en été
            'fall': 0.70
        }.get(season, 0.6)
        
        wind_base = wind_seasonal_factor * (0.5 + 0.4 * np.sin(2 * np.pi * hours / 24 + np.pi))
        wind_noise = np.random.normal(0, 0.12, n_hours)
        wind_pu = np.clip(wind_base + wind_noise, 0, 1)
        
        # Profil solaire: zéro la nuit, pic à midi, dépend de la saison
        solar_seasonal_factor = {
            'winter': 0.5,   # Ensoleillement plus faible
            'spring': 0.75,
            'summer': 1.0,   # Ensoleillement maximum
            'fall': 0.7
        }.get(season, 0.75)
        
        # Heures de jour varient selon la saison
        sunrise = {'winter': 8, 'spring': 6, 'summer': 5, 'fall': 7}.get(season, 6)
        sunset = {'winter': 17, 'spring': 19, 'summer': 21, 'fall': 18}.get(season, 18)
        
        solar_pu = np.zeros(n_hours)
        for h in hours:
            if sunrise <= h <= sunset:
                # Courbe sinusoïdale pendant la journée
                daylight_position = (h - sunrise) / (sunset - sunrise)
                solar_pu[h] = solar_seasonal_factor * np.sin(np.pi * daylight_position)
        
        # Addr variabilité (nuages)
        solar_noise = np.random.normal(0, 0.08, n_hours)
        solar_pu = np.clip(solar_pu + solar_noise, 0, 1)
        
        return pd.DataFrame({
            'hour': hours,
            'wind_pu': wind_pu,
            'solar_pu': solar_pu,
            'season': season
        })
    
    def create_demand_profilee(self, n_hours: int = 24, base_demand: float = 100.0, 
                             seed: Optional[int] = None, day_type: str = 'weekday',
                             season: str = 'summer') -> pd.DataFrame:
        """
        Generate a profile de demand horaire réaliste avec variations saisonnières
        
        Args:
            n_hours: Nombre d'heures
            base_demand: Demande de base in MW
            seed: Graine for reproductibilité
            day_type: Type de jour ('weekday', 'weekend', 'holiday')
            season: Saison ('winter', 'spring', 'summer', 'fall')
            
        Returns:
            DataFrame with columns: hour, demand_mw, demand_pu
        """
        if seed is not None:
            np.random.seed(seed)
        
        hours = np.arange(n_hours)
        
        # Facteur saisonnier (demand plus élevée en hiver/été)
        seasonal_factor = {
            'winter': 1.3,   # Chauffage électrique
            'spring': 0.9,
            'summer': 1.2,   # Climatisation
            'fall': 0.95
        }.get(season, 1.0)
        
        # Profil journalier selon le type de jour
        if day_type == 'weekday':
            # Pic le matin (7-9h) et soir (18-21h)
            morning_peak = 0.2 * np.exp(-((hours - 8)**2) / 8)
            evening_peak = 0.25 * np.exp(-((hours - 19)**2) / 10)
            daily_pattern = 0.65 + morning_peak + evening_peak
            
        elif day_type == 'weekend':
            # Profil plus plat, pic en milieu de journée
            daily_pattern = 0.7 + 0.2 * np.sin(2 * np.pi * (hours - 12) / 24)
            
        else:  # holiday
            # Demande réduite, profile très plat
            daily_pattern = 0.6 + 0.15 * np.sin(2 * np.pi * (hours - 12) / 24)
        
        # Minimum nocturne (2-5h)
        night_reduction = np.where((hours >= 2) & (hours <= 5), -0.15, 0)
        daily_pattern = daily_pattern + night_reduction
        
        # Applyr facteur saisonnier
        daily_pattern = daily_pattern * seasonal_factor
        
        # Addr variabilité aléatoire
        noise = np.random.normal(0, 0.04, n_hours)
        demand_pu = np.clip(daily_pattern + noise, 0.5, 1.5)
        
        demand_mw = base_demand * demand_pu
        
        return pd.DataFrame({
            'hour': hours,
            'demand_mw': demand_mw,
            'demand_pu': demand_pu,
            'day_type': day_type,
            'season': season
        })
    
    def create_weekly_demand_profilee(self, base_demand: float = 100.0, 
                                    seed: Optional[int] = None) -> pd.DataFrame:
        """
        Generate a profile de demand pour une semaine complète (7 jours × 24h = 168h)
        
        Args:
            base_demand: Demande de base in MW
            seed: Graine for reproductibilité
            
        Returns:
            DataFrame with columns: hour, day, demand_mw
        """
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        all_data = []
        
        for day_idx, day_name in enumerate(days):
            day_type = 'weekday' if day_idx < 5 else 'weekend'
            daily_profilee = self.create_demand_profilee(
                n_hours=24, 
                base_demand=base_demand,
                seed=seed + day_idx if seed else None,
                day_type=day_type
            )
            daily_profilee['day'] = day_name
            daily_profilee['day_idx'] = day_idx
            daily_profilee['hour_of_week'] = daily_profilee['hour'] + day_idx * 24
            all_data.append(daily_profilee)
        
        return pd.concat(all_data, ignore_index=True)
    
    def create_yearly_demand_profilee(self, base_demand: float = 100.0,
                                    n_days: int = 365, seed: Optional[int] = None) -> pd.DataFrame:
        """
        Generate a profile de demand annuel (365 jours)
        
        Args:
            base_demand: Demande de base in MW
            n_days: Nombre de jours à générer
            seed: Graine for reproductibilité
            
        Returns:
            DataFrame with profile annuel complet
        """
        all_data = []
        
        for day in range(n_days):
            # Déterminer la saison
            if day < 80 or day >= 355:
                season = 'winter'
            elif day < 172:
                season = 'spring'
            elif day < 264:
                season = 'summer'
            else:
                season = 'fall'
            
            # Type de jour (simplifié : weekday vs weekend)
            day_type = 'weekday' if day % 7 < 5 else 'weekend'
            
            daily_profilee = self.create_demand_profilee(
                n_hours=24,
                base_demand=base_demand,
                seed=seed + day if seed else None,
                day_type=day_type,
                season=season
            )
            daily_profilee['day'] = day
            daily_profilee['hour_of_year'] = daily_profilee['hour'] + day * 24
            all_data.append(daily_profilee)
        
        return pd.concat(all_data, ignore_index=True)
    
    def create_generator_mix(self, total_capacity: float = 500.0) -> List:
        """
        Create a mix de generators réaliste par technologie
        
        Args:
            total_capacity: Capacité totale souhaitée in MW
            
        Returns:
            List de generators avec différentes technologies
        """
        # Mix énergétique réaliste
        mix = {
            'nuclear': {'share': 0.30, 'cost': 45.0, 'min_p_pu': 0.7, 'co2': 6},
            'coal': {'share': 0.25, 'cost': 35.0, 'min_p_pu': 0.4, 'co2': 820},
            'gas_ccgt': {'share': 0.20, 'cost': 55.0, 'min_p_pu': 0.3, 'co2': 370},
            'gas_ocgt': {'share': 0.10, 'cost': 75.0, 'min_p_pu': 0.0, 'co2': 550},
            'hydro': {'share': 0.10, 'cost': 15.0, 'min_p_pu': 0.2, 'co2': 10},
            'wind': {'share': 0.03, 'cost': 0.0, 'min_p_pu': 0.0, 'co2': 0},
            'solar': {'share': 0.02, 'cost': 0.0, 'min_p_pu': 0.0, 'co2': 0},
        }
        
        generators = []
        bus_id = 0
        
        for tech, params in mix.items():
            capacity = total_capacity * params['share']
            if capacity > 5.0:
                min_p = capacity * params['min_p_pu']
                generators.append({
                    'bus': bus_id,
                    'technology': tech,
                    'p_nom': capacity,
                    'min_p_mw': min_p,
                    'max_p_mw': capacity,
                    'cost_per_mwh': params['cost'],
                    'co2_kg_per_mwh': params['co2'],
                    'efficiency': 0.35 if 'coal' in tech else (0.58 if 'ccgt' in tech else 0.90)
                })
                bus_id += 1
        
        return generators
    
    def create_fuel_price_scenarios(self) -> pd.DataFrame:
        """
        Crée différents scénarios de price de combustibles
        
        Returns:
            DataFrame with scénarios de price (€/MWh équivalent)
        """
        scenarios = {
            'base': {'coal': 20, 'gas': 35, 'oil': 60, 'uranium': 8},
            'high_gas': {'coal': 20, 'gas': 65, 'oil': 80, 'uranium': 8},
            'low_gas': {'coal': 20, 'gas': 20, 'oil': 50, 'uranium': 8},
            'high_all': {'coal': 35, 'gas': 70, 'oil': 100, 'uranium': 12},
            'low_all': {'coal': 15, 'gas': 25, 'oil': 45, 'uranium': 6},
            'gas_crisis': {'coal': 25, 'gas': 120, 'oil': 95, 'uranium': 8},
        }
        
        df = pd.DataFrame(scenarios).T
        df.index.name = 'scenario'
        return df
    
    def create_emission_factors(self) -> pd.DataFrame:
        """
        Create ae table de facteurs d'émission CO2 par technologie
        
        Returns:
            DataFrame with facteurs d'émission (kg/MWh)
        """
        emissions = {
            'technology': ['coal', 'gas_ccgt', 'gas_ocgt', 'oil', 'nuclear', 
                          'hydro', 'wind', 'solar', 'biomass', 'geothermal'],
            'co2_kg_per_mwh': [820, 370, 550, 650, 6, 10, 0, 0, 45, 15],
            'nox_g_per_mwh': [1200, 180, 350, 800, 5, 2, 0, 0, 150, 10],
            'so2_g_per_mwh': [2400, 5, 15, 1200, 2, 1, 0, 0, 40, 5],
            'pm_g_per_mwh': [180, 2, 5, 120, 1, 1, 0, 0, 25, 2],
        }
        
        return pd.DataFrame(emissions)
    
    def create_storage_profilees(self, n_units: int = 5, total_capacity_mwh: float = 200.0) -> List:
        """
        Create profiles de stockage (batteries) réalistes
        
        Args:
            n_units: Nombre d'unités de stockage
            total_capacity_mwh: Capacité totale d'énergie in MWh
            
        Returns:
            List de dictionnaires décrivant les batteries
        """
        storage_units = []
        capacity_per_unit = total_capacity_mwh / n_units
        
        for i in range(n_units):
            bus_id = i + 5
            
            # Différents types de batteries
            if i % 3 == 0:
                tech_type = 'Lithium-Ion'
                efficiency = 0.92
                power_to_energy = 0.5
            elif i % 3 == 1:
                tech_type = 'Flow Battery'
                efficiency = 0.75
                power_to_energy = 0.25
            else:
                tech_type = 'Compressed Air'
                efficiency = 0.70
                power_to_energy = 0.3
            
            storage_units.append({
                'bus_id': bus_id,
                'technology': tech_type,
                'e_nom_mwh': capacity_per_unit,
                'p_nom_mw': capacity_per_unit * power_to_energy,
                'efficiency': efficiency,
                'soc_initial': 0.5,
                'soc_min': 0.1,
                'soc_max': 0.95,
                'load_cost_per_mwh': 2.0,
            })
        
        return storage_units
    
    def create_multi_timestep_loads(self, n_buses: int = 14, n_timesteps: int = 96,
                                   base_demand_per_bus: float = 20.0) -> pd.DataFrame:
        """
        Create profiles de load multi-temporels (ex: 96 timesteps = 24h en pas de 15min)
        
        Args:
            n_buses: Nombre de buses avec loads
            n_timesteps: Nombre de pas de temps
            base_demand_per_bus: Demande moyenne par bus
            
        Returns:
            DataFrame with columns: timestep, bus_id, p_mw, q_mvar
        """
        data = []
        
        for bus_id in range(1, n_buses + 1):
            bus_factor = np.random.uniform(0.7, 1.3)
            
            hours = np.linspace(0, 24, n_timesteps)
            demand_profilee = self.create_demand_profilee(n_hours=n_timesteps, 
                                                        base_demand=base_demand_per_bus * bus_factor)
            
            for t in range(n_timesteps):
                p_mw = demand_profilee.loc[t, 'demand_mw']
                q_mvar = p_mw * 0.3
                
                data.append({
                    'timestep': t,
                    'bus_id': bus_id,
                    'p_mw': p_mw,
                    'q_mvar': q_mvar
                })
        
        return pd.DataFrame(data)
    
    def create_contingency_scenarios(self, network_data: Dict) -> List[Dict]:
        """
        Create scénarios N-1 (panne d'une line ou generator à la fois)
        
        Args:
            network_data: Données network de base
            
        Returns:
            List de scénarios de contingence
        """
        scenarios = []
        
        # Pannes de lines
        for line in network_data['lines']:
            from_bus, to_bus = line[0], line[1]
            scenario = {
                'name': f'N-1: Line {from_bus}-{to_bus} Outage',
                'description': f'Contingency: Transmission line {from_bus} to {to_bus} out of service',
                'outage_type': 'line',
                'outage_element': (from_bus, to_bus),
                'severity': 'high' if line[6] > 0.5 else 'medium'
            }
            scenarios.append(scenario)
        
        # Pannes de generators
        for gen in network_data['generators']:
            bus_id, _, _, _, max_p, _ = gen
            scenario = {
                'name': f'N-1: Generator Bus {bus_id} Outage',
                'description': f'Contingency: Generator at bus {bus_id} ({max_p:.0f} MW) out of service',
                'outage_type': 'generator',
                'outage_element': bus_id,
                'severity': 'critical' if max_p > 200 else 'high'
            }
            scenarios.append(scenario)
        
        return scenarios
    
    def create_price_duration_curve(self, lmp_data: pd.DataFrame) -> pd.DataFrame:
        """
        Create ae courbe de durée des price (LMP) pour analysis
        
        Args:
            lmp_data: DataFrame with LMPs temporels
            
        Returns:
            DataFrame trié par price décroissant
        """
        sorted_prices = lmp_data.sort_values('lmp', ascending=False).reset_index(drop=True)
        sorted_prices['duration_hours'] = range(len(sorted_prices))
        sorted_prices['percentile'] = sorted_prices['duration_hours'] / len(sorted_prices) * 100
        return sorted_prices
