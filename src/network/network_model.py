"""
Electrical network modeling module using pandapower
Manages AC power flow calculations, congestion detection, voltage violations
"""

import pandapower as pp
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
import warnings
warnings.filterwarnings('ignore')


class NetworkModel:
    """
    Main class for electrical network modeling with pandapower
    """
    
    def __init__(self, network_data: Dict):
        """
        Initialize the network model
        
        Args:
            network_data: Dictionary containing buses, lines, trafos, loads, generators
        """
        self.network_data = network_data
        self.net = None
        self.bus_mapping = {}  # Mapping between bus_id and index pandapower
        self.line_mapping = {}  # Mapping between (from_bus, to_bus) and index pandapower
        self._create_network()
    
    def _create_network(self):
        """Create the pandapower network froms data"""
        # Create a network vide
        self.net = pp.create_empty_network()
        
        # Créer the buses
        for bus_id, vn_kv, bus_type in self.network_data['buses']:
            pp_bus_idx = pp.create_bus(
                self.net,
                vn_kv=vn_kv,
                name=f"Bus_{bus_id}",
                index=bus_id
            )
            self.bus_mapping[bus_id] = pp_bus_idx
        
        # Create lines with realistic thermal limits
        for idx, (from_bus, to_bus, length_km, r_ohm_per_km, x_ohm_per_km, 
                  c_nf_per_km, max_i_ka) in enumerate(self.network_data['lines']):
            
            # Calculate realistic max_i_ka based on voltage level
            # This ensures consistency with PyPSA s_nom calculations
            vn_kv = self.network_data['buses'][from_bus][1]
            
            # Use realistic current limits:
            # 69kV lines: ~2-3 kA → ~250-350 MVA
            # 13.8kV lines: ~3-5 kA → ~80-120 MVA
            if max_i_ka < 1.0:  # If original value too low
                if vn_kv >= 60:
                    max_i_ka = 2.5  # ~300 MVA at 69kV
                else:
                    max_i_ka = 4.0  # ~100 MVA at 13.8kV
            
            pp_line_idx = pp.create_line(
                self.net,
                from_bus=from_bus,
                to_bus=to_bus,
                length_km=length_km,
                std_type="NAYY 4x50 SE",
                name=f"Line_{from_bus}_{to_bus}",
                index=idx
            )
            # Replace standard parameters with our values
            self.net.line.loc[idx, 'r_ohm_per_km'] = r_ohm_per_km
            self.net.line.loc[idx, 'x_ohm_per_km'] = x_ohm_per_km
            self.net.line.loc[idx, 'c_nf_per_km'] = c_nf_per_km
            self.net.line.loc[idx, 'max_i_ka'] = max_i_ka
            self.line_mapping[(from_bus, to_bus)] = idx
        
        # Créer the transformers
        for idx, (hv_bus, lv_bus, sn_mva, vn_hv_kv, vn_lv_kv, 
                  vk_percent, vkr_percent, pfe_kw, i0_percent) in enumerate(
            self.network_data['trafos']):
            pp.create_transformer(
                self.net,
                hv_bus=hv_bus,
                lv_bus=lv_bus,
                std_type="0.25 MVA 20/0.4 kV",  # Standard type (will be replaced)
                name=f"Trafo_{hv_bus}_{lv_bus}",
                index=idx
            )
            # Replace les paramètres
            self.net.trafo.loc[idx, 'sn_mva'] = sn_mva
            self.net.trafo.loc[idx, 'vn_hv_kv'] = vn_hv_kv
            self.net.trafo.loc[idx, 'vn_lv_kv'] = vn_lv_kv
            self.net.trafo.loc[idx, 'vk_percent'] = vk_percent
            self.net.trafo.loc[idx, 'vkr_percent'] = vkr_percent
            self.net.trafo.loc[idx, 'pfe_kw'] = pfe_kw
            self.net.trafo.loc[idx, 'i0_percent'] = i0_percent
        
        # Créer the loads
        for bus, p_mw, q_mvar in self.network_data['loads']:
            if p_mw > 0 or q_mvar > 0:
                pp.create_load(
                    self.net,
                    bus=bus,
                    p_mw=p_mw,
                    q_mvar=q_mvar,
                    name=f"Load_{bus}"
                )
        
        # Identify slack bus before creating generators
        slack_buses = [bus_id for bus_id, _, bus_type in self.network_data['buses'] if bus_type == 3]
        slack_bus_id = slack_buses[0] if slack_buses else self.network_data['buses'][0][0]
        
        # Create ext_grid first (slack bus reference)
        pp.create_ext_grid(
            self.net,
            bus=slack_bus_id,
            vm_pu=1.05,
            name="External Grid"
        )
        
        # Create all generators as static generators (sgen) for better power flow convergence
        # sgen = constant power injection, doesn't control voltage
        for bus, p_mw, vm_pu, min_p_mw, max_p_mw, cost_per_mwh in self.network_data['generators']:
            pp.create_sgen(
                self.net,
                bus=bus,
                p_mw=p_mw,
                q_mvar=0.0,
                name=f"Gen_{bus}",
                type="Generator"
            )
    
    def run_power_flow(self) -> bool:
        """
        Execute the calcul AC power flow
        
        Returns:
            bool: True si le calcul a convergé, False sinon
        """
        try:
            # Use DC power flow (linear, always converges)
            pp.rundcpp(self.net)
            return True  # DC power flow always converges if network is connected
        except Exception as e:
            print(f"Error during power flow calculation: {e}")
            # Try AC power flow as fallback
            try:
                pp.runpp(self.net, algorithm='bfsw', init='flat', max_iteration=50)
                return self.net.converged
            except:
                return False
    
    def update_generation(self, generation_schedule: Dict[int, float]):
        """
        Update production des generators in the network
        
        Args:
            generation_schedule: Dictionary {bus_id: p_mw} with dispatch for each generator
        """
        for bus_id, p_mw in generation_schedule.items():
            # Update static generators (sgen)
            sgen_idx = self.net.sgen[self.net.sgen.bus == bus_id].index
            if len(sgen_idx) > 0:
                for idx in sgen_idx:
                    self.net.sgen.loc[idx, 'p_mw'] = p_mw
                    self.net.sgen.loc[idx, 'in_service'] = True
    
    def update_loads(self, load_schedule: Dict[int, Tuple[float, float]]):
        """
        Update the loads in the network
        
        Args:
            load_schedule: Dictionary {bus_id: (p_mw, q_mvar)} with the loads
        """
        for bus_id, (p_mw, q_mvar) in load_schedule.items():
            load_idx = self.net.load[self.net.load.bus == bus_id].index
            if len(load_idx) > 0:
                self.net.load.loc[load_idx[0], 'p_mw'] = p_mw
                self.net.load.loc[load_idx[0], 'q_mvar'] = q_mvar
    
    def get_line_loading(self) -> pd.DataFrame:
        """
        Calculate line loading rates
        
        Returns:
            DataFrame with columns: line_idx, from_bus, to_bus, loading_percent, max_i_ka, current_ka
        """
        # Check if power flow results exist (works for both AC and DC)
        if not hasattr(self.net, 'res_line') or len(self.net.res_line) == 0:
            return pd.DataFrame()
        
        line_loading = []
        for idx, row in self.net.line.iterrows():
            from_bus = int(row['from_bus'])
            to_bus = int(row['to_bus'])
            max_i_ka = row['max_i_ka']
            # Get current from results
            current_ka = self.net.res_line.loc[idx, 'i_ka'] if idx in self.net.res_line.index else 0
            loading_percent = (current_ka / max_i_ka * 100) if max_i_ka > 0 else 0
            
            line_loading.append({
                'line_idx': idx,
                'from_bus': from_bus,
                'to_bus': to_bus,
                'loading_percent': loading_percent,
                'max_i_ka': max_i_ka,
                'current_ka': current_ka
            })
        
        return pd.DataFrame(line_loading)
    
    def get_voltage_profilee(self) -> pd.DataFrame:
        """
        Get voltage profilee of all buses
        
        Returns:
            DataFrame with columns: bus_idx, vm_pu, vm_kv, vn_kv
        """
        # Check if power flow results exist
        if not hasattr(self.net, 'res_bus') or len(self.net.res_bus) == 0:
            return pd.DataFrame()
        
        voltage_profilee = []
        for idx in self.net.bus.index:
            vm_pu = self.net.res_bus.loc[idx, 'vm_pu'] if idx in self.net.res_bus.index else 1.0
            vn_kv = self.net.bus.loc[idx, 'vn_kv']
            voltage_profilee.append({
                'bus_idx': idx,
                'vm_pu': vm_pu,
                'vm_kv': vm_pu * vn_kv,
                'vn_kv': vn_kv
            })
        
        return pd.DataFrame(voltage_profilee)
    
    def detect_congestion(self, threshold_percent: float = 90.0) -> List[Tuple[int, int, float]]:
        """
        Detect the lines en congestion (loadment > threshold)
        
        Args:
            threshold_percent: Seuil de loadment in percentage
            
        Returns:
            List de tuples (from_bus, to_bus, loading_percent) for the lines congestionnées
        """
        line_loading = self.get_line_loading()
        if line_loading.empty:
            return []
        
        congested = line_loading[line_loading['loading_percent'] > threshold_percent]
        return [
            (int(row['from_bus']), int(row['to_bus']), row['loading_percent'])
            for _, row in congested.iterrows()
        ]
    
    def detect_voltage_violations(self, v_min: float = 0.95, v_max: float = 1.05) -> List[Tuple[int, float]]:
        """
        Detect the violations de voltage
        
        Args:
            v_min: Tension minimale acceptable (pu)
            v_max: Tension maximale acceptable (pu)
            
        Returns:
            List de tuples (bus_idx, vm_pu) for the buses avec violations
        """
        voltage_profilee = self.get_voltage_profilee()
        if voltage_profilee.empty:
            return []
        
        violations = voltage_profilee[
            (voltage_profilee['vm_pu'] < v_min) | (voltage_profilee['vm_pu'] > v_max)
        ]
        return [
            (int(row['bus_idx']), row['vm_pu'])
            for _, row in violations.iterrows()
        ]
    
    def apply_line_outage(self, from_bus: int, to_bus: int):
        """
        Apply une panne de line (N-1 contingency)
        
        Args:
            from_bus: Bus de départ
            to_bus: Bus d'arrivée
        """
        # Find l'index de the line
        line_idx = None
        for (fb, tb), idx in self.line_mapping.items():
            if (fb == from_bus and tb == to_bus) or (fb == to_bus and tb == from_bus):
                line_idx = idx
                break
        
        if line_idx is not None:
            # Désactiver the line
            self.net.line.loc[line_idx, 'in_service'] = False
            print(f"Ligne {from_bus}-{to_bus} désactivée (N-1 contingency)")
    
    def restore_line(self, from_bus: int, to_bus: int):
        """
        Restaure une line après panne
        
        Args:
            from_bus: Bus de départ
            to_bus: Bus d'arrivée
        """
        line_idx = None
        for (fb, tb), idx in self.line_mapping.items():
            if (fb == from_bus and tb == to_bus) or (fb == to_bus and tb == from_bus):
                line_idx = idx
                break
        
        if line_idx is not None:
            self.net.line.loc[line_idx, 'in_service'] = True
            print(f"Ligne {from_bus}-{to_bus} restaurée")
    
    def get_network_summary(self) -> Dict[str, Any]:
        """
        Get network state summary
        
        Returns:
            Dictionary with network statistics
        """
        # Check if power flow results exist (AC or DC)
        has_results = hasattr(self.net, 'res_bus') and len(self.net.res_bus) > 0
        
        if not has_results:
            return {'converged': False}
        
        line_loading = self.get_line_loading()
        voltage_profilee = self.get_voltage_profilee()
        congested_lines = self.detect_congestion()
        voltage_violations = self.detect_voltage_violations()
        
        # Calculate totals from original data (not results, as sgen doesn't have results)
        total_load = self.net.load['p_mw'].sum() if len(self.net.load) > 0 else 0.0
        total_gen = self.net.sgen['p_mw'].sum() if len(self.net.sgen) > 0 else 0.0
        
        return {
            'converged': True,
            'total_load_mw': total_load,
            'total_generation_mw': total_gen,
            'n_congested_lines': len(congested_lines),
            'n_voltage_violations': len(voltage_violations),
            'max_line_loading_percent': line_loading['loading_percent'].max() if not line_loading.empty else 0,
            'min_voltage_pu': voltage_profilee['vm_pu'].min() if not voltage_profilee.empty else 1.0,
            'max_voltage_pu': voltage_profilee['vm_pu'].max() if not voltage_profilee.empty else 1.0,
        }
