"""
Market Clearing Problem (MCP) modeling module with PyPSA
Implements economic optimization of generation dispatch
"""

import pypsa
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
import warnings
warnings.filterwarnings('ignore')


class MarketModel:
    """
    Main class for electricity market modeling with PyPSA
    Solves the Market Clearing Problem (cost minimization)
    """
    
    def __init__(self, network_data: Dict):
        """
        Initialize the market model
        
        Args:
            network_data: Dictionary containing buses, lines, trafos, loads, generators
        """
        self.network_data = network_data
        self.network = None
        self.bus_mapping = {}  # Mapping between bus_id and PyPSA bus name
        self.gen_mapping = {}  # Mapping between bus_id and PyPSA generator name
        self._create_network()
    
    def _create_network(self):
        """Create PyPSA network from data"""
        # Create a PyPSA network with snapshots for optimization
        self.network = pypsa.Network()
        
        # Configure PyPSA to use CBC by default if available
        # Note: PyPSA may use HiGHS by default, but CBC is more reliable
        try:
            # Check if CBC is available
            import subprocess
            result = subprocess.run(['which', 'cbc'], capture_output=True, text=True, timeout=2)
            if result.returncode == 0:
                # CBC is available, will use it explicitly
                pass
        except Exception as e:
            # CBC check failed, will try to use any available solver
            pass
        
        # Add a snapshot (required for PyPSA optimization)
        self.network.set_snapshots([0])
        
        # Créer the buses
        for bus_id, vn_kv, bus_type in self.network_data['buses']:
            bus_name = f"Bus_{bus_id}"
            self.network.add("Bus", bus_name, v_nom=vn_kv)
            self.bus_mapping[bus_id] = bus_name
        
        # Create the lines
        for idx, (from_bus, to_bus, length_km, r_ohm_per_km, x_ohm_per_km,
                  c_nf_per_km, max_i_ka) in enumerate(self.network_data['lines']):
            line_name = f"Line_{from_bus}_{to_bus}"
            # Calculate line parameters (impedances are already in ohm/km, multiply by length)
            r = r_ohm_per_km * length_km  # ohms
            x = x_ohm_per_km * length_km  # ohms

            # Calculate s_nom (apparent power rating) in MVA
            # For initial market clearing, use relaxed limits to allow economic dispatch
            # The coupling logic will enforce actual thermal limits iteratively
            vn_kv = self.network_data['buses'][from_bus][1]

            # Use generous initial limits - coupling will tighten them
            if vn_kv >= 60:
                s_nom = 250.0  # High voltage: generous initial capacity
            else:
                s_nom = 100.0  # Medium voltage: generous initial capacity
            
            self.network.add(
                "Line",
                line_name,
                bus0=self.bus_mapping[from_bus],
                bus1=self.bus_mapping[to_bus],
                r=r,
                x=x,
                s_nom=s_nom
            )
        
        # Create transformers
        for idx, (hv_bus, lv_bus, sn_mva, vn_hv_kv, vn_lv_kv,
                  vk_percent, vkr_percent, pfe_kw, i0_percent) in enumerate(
            self.network_data['trafos']):
            trafo_name = f"Trafo_{hv_bus}_{lv_bus}"
            # Calculate reactance (in ohms, referred to HV side)
            x = vn_hv_kv**2 / sn_mva * vk_percent / 100  # ohms
            # Calculate resistance (avoid r=0 which can cause problems)
            r = vn_hv_kv**2 / sn_mva * vkr_percent / 100  # ohms
            # If r is too small or zero, use minimum value
            if r < 1e-6:
                r = max(1e-6, x * 0.01)  # At least 1% of reactance
            
            self.network.add(
                "Transformer",
                trafo_name,
                bus0=self.bus_mapping[hv_bus],
                bus1=self.bus_mapping[lv_bus],
                r=r,  # Résistance in ohms
                x=x,  # Réactance in ohms
                s_nom=sn_mva
            )
        
        # Create the generators
        slack_bus_found = False
        for bus, p_mw, vm_pu, min_p_mw, max_p_mw, cost_per_mwh in self.network_data['generators']:
            gen_name = f"Gen_{bus}"
            
            # Déterminer if it's un slack bus (premier generator ou bus de type 3)
            is_slack = False
            if not slack_bus_found:
                # Check if c'est un bus slack in the data
                for b_id, _, b_type in self.network_data['buses']:
                    if b_id == bus and b_type == 3:
                        is_slack = True
                        slack_bus_found = True
                        break
                if not slack_bus_found and bus == 0:
                    is_slack = True
                    slack_bus_found = True
            
            # Calculate p_min_pu et p_max_pu correctement
            p_min_pu = min_p_mw / max_p_mw if max_p_mw > 0 else 0.0
            p_max_pu = 1.0
            
            # Ensure that p_min_pu >= 0 et <= 1
            p_min_pu = max(0.0, min(1.0, p_min_pu))
            
            self.network.add(
                "Generator",
                gen_name,
                bus=self.bus_mapping[bus],
                p_nom=max_p_mw,
                p_min_pu=p_min_pu,
                p_max_pu=p_max_pu,
                marginal_cost=cost_per_mwh,  # Coût marginal en €/MWh
                control="PQ" if not is_slack else "Slack"
            )
            self.gen_mapping[bus] = gen_name
        
        # Addr un generator slack si no n'a été trouvé
        if not slack_bus_found and len(self.network_data['buses']) > 0:
            first_bus_id = self.network_data['buses'][0][0]
            first_bus_name = self.bus_mapping[first_bus_id]
            # Addr un generator slack au premier bus
            if f"Gen_{first_bus_id}" not in self.network.generators.index:
                self.network.add(
                    "Generator",
                    f"Gen_{first_bus_id}_slack",
                    bus=first_bus_name,
                    p_nom=1000.0,  # Grande capacity
                    p_min_pu=0.0,
                    p_max_pu=1.0,
                    marginal_cost=100.0,  # Coût élevé pour être used en dernier recours
                    control="Slack"
                )
        
        # Créer the loads
        for bus, p_mw, q_mvar in self.network_data['loads']:
            if p_mw > 0 or q_mvar > 0:
                load_name = f"Load_{bus}"
                # Use p_set et q_set for snapshot actuel
                self.network.add(
                    "Load",
                    load_name,
                    bus=self.bus_mapping[bus],
                    p_set=p_mw,
                    q_set=q_mvar
                )
        
        # Check que the network a au moins une load et un generator
        if len(self.network.loads) == 0:
            raise ValueError("Network must have at least one load")
        if len(self.network.generators) == 0:
            raise ValueError("Network must have at least one generator")
        
        # Check équilibre load-génération
        total_load = self.network.loads.p_set.sum()
        total_gen_capacity = self.network.generators.p_nom.sum()
        
        # Also check the capacity minimale available
        total_min_gen = 0.0
        for gen_name in self.network.generators.index:
            p_nom = self.network.generators.loc[gen_name, 'p_nom']
            p_min_pu = self.network.generators.loc[gen_name, 'p_min_pu']
            total_min_gen += p_nom * p_min_pu
        
        if total_gen_capacity < total_load:
            raise ValueError(f"Generation capacity ({total_gen_capacity:.2f} MW) < Load ({total_load:.2f} MW). Problem will be infeasible.")
        
        # Check qu'il y a au moins un generator slack pour équilibrer le système
        slack_gens = self.network.generators[self.network.generators.control == 'Slack']
        if len(slack_gens) == 0:
            # Addr automatiquement un generator slack si no n'existe
            first_bus_id = self.network_data['buses'][0][0]
            first_bus_name = self.bus_mapping[first_bus_id]
            self.network.add(
                "Generator",
                f"Gen_{first_bus_id}_slack",
                bus=first_bus_name,
                p_nom=max(1000.0, total_load * 1.5),  # Capacité suffisante
                p_min_pu=0.0,
                p_max_pu=1.0,
                marginal_cost=100.0,  # Coût élevé
                control="Slack"
            )
    
    def solve_market_clearing(self, additional_constraints: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Solve the problème Market Clearing (optimisation économique)
        
        Le problème minimise: Σ (cost_marginal_i × P_i)
        Sous contraintes:
        - Équilibre offre/demand: Σ P_gen = Σ P_load
        - Limites generators: P_min ≤ P_i ≤ P_max
        - Limites de lines (si spécifiées dans additional_constraints)
        
        Args:
            additional_constraints: Dictionary avec contraintes additionnelles
                (ex: {'line_limits': {(from_bus, to_bus): max_flow_mw}})
        
        Returns:
            Dictionary avec:
            - 'success': bool
            - 'generation_schedule': {bus_id: p_mw}
            - 'lmps': {bus_id: lmp_eur_per_mwh}
            - 'total_cost': float
            - 'objective_value': float
        """
        try:
            # Addr des contraintes de lines si nécessaire
            if additional_constraints and 'line_limits' in additional_constraints:
                for (from_bus, to_bus), max_flow_mw in additional_constraints['line_limits'].items():
                    line_name = f"Line_{from_bus}_{to_bus}"
                    if line_name in self.network.lines.index:
                        self.network.lines.loc[line_name, 's_nom'] = max_flow_mw
            
            # Check que the network a des snapshots
            if len(self.network.snapshots) == 0:
                self.network.set_snapshots([0])
            
            # Solve optimization
            # Note: PyPSA peut utiliser différents solveurs (cbc, glpk, highs)
            # On préfère CBC car il est plus fiable pour ce type de problème
            optimization_success = False
            solver_used = None
            optimization_error = None
            
            # Essayer différents solveurs dans l'ordre de préférence
            # On essaie CBC en premier car il est plus fiable pour ce type de problème
            # HiGHS peut parfois marquer des problèmes faisables comme infeasibles
            
            # Check d'abord si CBC est available
            import subprocess
            cbc_available = False
            try:
                result = subprocess.run(['which', 'cbc'], capture_output=True, text=True, timeout=2)
                cbc_available = (result.returncode == 0)
            except:
                pass
            
            if not cbc_available:
                optimization_error = "CBC solver not found. Please install it: brew install cbc (macOS) or sudo apt-get install coinor-cbc (Linux)"
                # Ne pas continuer si CBC n'est pas available
            else:
                # Essayer seulement CBC car GLPK n'est pas installed
                for solver_name in ['cbc']:
                    try:
                        # Supprimer les results précédents
                        if hasattr(self.network, 'results'):
                            self.network.results = None
                        
                        # Forcer l'utilisation du solveur spécifié
                        # Ne pas utiliser le solveur by default car il peut être HiGHS
                        # Use snapshots explicites pour éviter les problèmes
                        if len(self.network.snapshots) == 0:
                            self.network.set_snapshots([0])
                        
                        # Appeler optimize with the solveur explicite
                        # Note: PyPSA peut ignorer solver_name si le solveur n'est pas available
                        # On vérifie donc explicitement après optimization
                        import warnings
                        import io
                        from contextlib import redirect_stdout, redirect_stderr
                        
                        # Capturer la sortie pour diagnostic
                        stdout_capture = io.StringIO()
                        stderr_capture = io.StringIO()
                        network_status = None
                        stdout_text = ""
                        stderr_text = ""
                        
                        # Supprimer la sortie pour éviter le bruit mais capturer les erreurs
                        with warnings.catch_warnings():
                            warnings.simplefilter("ignore")
                            try:
                                with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
                                    # Forcer explicitement CBC en utilisant l'option solver_options
                                    self.network.optimize(solver_name=solver_name)
                            except Exception as opt_error:
                                # Capturer le message d'erreur exact
                                error_msg = str(opt_error)
                                stdout_text = stdout_capture.getvalue()
                                stderr_text = stderr_capture.getvalue()
                                
                                # If l'erreur mentionne GLPK, c'est que PyPSA essaie GLPK en fallback
                                if 'glpk' in error_msg.lower() or 'glpk' in stdout_text.lower() or 'glpk' in stderr_text.lower():
                                    optimization_error = f"PyPSA attempted to use GLPK (not installed) even though CBC was requested. "
                                    optimization_error += f"This suggests CBC may not be properly detected by PyPSA.\n"
                                    optimization_error += f"Original error: {error_msg}\n"
                                    optimization_error += f"Captured stdout: {stdout_text[:300]}\n"
                                    optimization_error += f"Captured stderr: {stderr_text[:300]}"
                                    break  # Sortir de la boucle car CBC n'est pas utilisable
                                else:
                                    # Autre erreur, la propager
                                    optimization_error = f"Error with solver '{solver_name}': {error_msg}"
                                    if stdout_text:
                                        optimization_error += f"\nCaptured stdout: {stdout_text[:300]}"
                                    if stderr_text:
                                        optimization_error += f"\nCaptured stderr: {stderr_text[:300]}"
                                    break
                        
                        # Capture output for diagnostics
                        if not stdout_text:
                            stdout_text = stdout_capture.getvalue()
                        if not stderr_text:
                            stderr_text = stderr_capture.getvalue()

                        # Simplified success detection: check objective and generation
                        success = False
                        infeasible_detected = False

                        # Method 1: Check if we have a valid objective and generation
                        if hasattr(self.network, 'objective') and self.network.objective is not None:
                            try:
                                obj_float = float(self.network.objective)
                                if not (np.isnan(obj_float) or obj_float == float('inf') or obj_float == float('-inf')):
                                    # Valid objective, check if we have generation
                                    if hasattr(self.network, 'generators_t') and hasattr(self.network.generators_t, 'p'):
                                        total_gen = self.network.generators_t.p.sum().sum()
                                        if total_gen > 0:
                                            success = True
                            except Exception as e:
                                pass

                        # Method 2: Check for infeasibility markers
                        if not success:
                            # Check solver output for "infeasible"
                            if 'infeasible' in stdout_text.lower() or 'infeasible' in stderr_text.lower():
                                infeasible_detected = True

                            # Check network status
                            if hasattr(self.network, 'status'):
                                status_str = str(self.network.status).lower()
                                if 'infeasible' in status_str:
                                    infeasible_detected = True

                        # Report results
                        if success:
                            optimization_success = True
                            solver_used = solver_name
                            break
                        elif infeasible_detected:
                            optimization_error = f"Problem is infeasible with solver '{solver_name}'. "
                            optimization_error += "This may indicate: generation capacity < load, or network constraints too restrictive."
                            break
                        else:
                            optimization_error = f"Optimization with solver '{solver_name}' did not produce valid results."
                            break
                    
                    except Exception as e:
                        # Gérer toute exception non prévue in the bloc try
                        optimization_error = f"Unexpected error with solver '{solver_name}': {str(e)}"
                        import traceback
                        optimization_error += f"\nTraceback: {traceback.format_exc()[:500]}"
                        break  # Sortir de la boucle
            
            # If no solveur n'a fonctionné
            if not optimization_success:
                # Diagnostic supplémentaire
                total_load = self.network.loads.p_set.sum() if len(self.network.loads) > 0 else 0.0
                total_gen_capacity = self.network.generators.p_nom.sum() if len(self.network.generators) > 0 else 0.0
                slack_gens = self.network.generators[self.network.generators.control == 'Slack'] if len(self.network.generators) > 0 else pd.DataFrame()
                
                error_msg = optimization_error or "Optimization failed with all solvers."
                error_msg += f"\nDiagnostics:"
                error_msg += f"\n  - Total Load: {total_load:.2f} MW"
                error_msg += f"\n  - Total Generation Capacity: {total_gen_capacity:.2f} MW"
                error_msg += f"\n  - Slack Generators: {len(slack_gens)}"
                error_msg += f"\n  - Total Generators: {len(self.network.generators)}"
                error_msg += "\n\nPlease ensure:"
                error_msg += "\n  (1) A solver is installed: brew install cbc (macOS) or sudo apt-get install coinor-cbc (Linux)"
                error_msg += "\n  (2) Generation capacity >= total load"
                error_msg += "\n  (3) Network is properly connected"
                error_msg += "\n  (4) At least one slack generator exists"
                
                return {
                    'success': False,
                    'error': error_msg,
                    'generation_schedule': {},
                    'lmps': {},
                    'total_cost': 0.0,
                    'objective_value': float('inf')
                }
            
            # Extraire le schedule de génération
            generation_schedule = {}
            for bus_id, gen_name in self.gen_mapping.items():
                if gen_name in self.network.generators.index:
                    try:
                        if hasattr(self.network, 'generators_t') and hasattr(self.network.generators_t, 'p'):
                            p_mw = float(self.network.generators_t.p[gen_name].iloc[0])
                        else:
                            # Fallback: utiliser p_set ou p_nom
                            p_mw = float(self.network.generators.loc[gen_name, 'p_set']) if 'p_set' in self.network.generators.columns else 0.0
                    except:
                        p_mw = 0.0
                    generation_schedule[bus_id] = max(0, p_mw)
            
            # Extraire les LMPs (Locational Marginal Prices)
            lmps = {}
            for bus_id, bus_name in self.bus_mapping.items():
                if bus_name in self.network.buses.index:
                    try:
                        if hasattr(self.network, 'buses_t') and hasattr(self.network.buses_t, 'marginal_price'):
                            lmp = float(self.network.buses_t.marginal_price[bus_name].iloc[0])
                        else:
                            # Fallback: utiliser the cost marginal moyen des generators connectés
                            connected_gens = self.network.generators[self.network.generators.bus == bus_name]
                            if len(connected_gens) > 0:
                                lmp = float(connected_gens['marginal_cost'].mean())
                            else:
                                lmp = 30.0  # Prix by default
                    except:
                        lmp = 30.0  # Prix by default en cas d'erreur
                    lmps[bus_id] = lmp
            
            # Calculate the cost total
            # Format des generators: [bus, p_mw, vm_pu, min_p_mw, max_p_mw, cost_per_mwh]
            total_cost = sum(
                gen_data[5] * generation_schedule.get(gen_data[0], 0)  # cost_per_mwh * generation
                for gen_data in self.network_data['generators']
            )
            
            objective_value = self.network.objective if hasattr(self.network, 'objective') else total_cost
            
            return {
                'success': True,
                'generation_schedule': generation_schedule,
                'lmps': lmps,
                'total_cost': total_cost,
                'objective_value': objective_value
            }
        
        except Exception as e:
            print(f"Erreur lors de la résolution of the market: {e}")
            return {
                'success': False,
                'error': str(e),
                'generation_schedule': {},
                'lmps': {},
                'total_cost': 0.0,
                'objective_value': float('inf')
            }
    
    def update_loads(self, load_schedule: Dict[int, Tuple[float, float]]):
        """
        Update the loads in the network PyPSA
        
        Args:
            load_schedule: Dictionary {bus_id: (p_mw, q_mvar)} with the loads
        """
        for bus_id, (p_mw, q_mvar) in load_schedule.items():
            load_name = f"Load_{bus_id}"
            if load_name in self.network.loads.index:
                self.network.loads.loc[load_name, 'p_set'] = p_mw
                self.network.loads.loc[load_name, 'q_set'] = q_mvar
    
    def add_renewable_generator(self, bus_id: int, p_nom: float, 
                                p_available: float, cost_per_mwh: float = 0.0):
        """
        Add un generator renouvelable (éolien ou solaire)
        
        Args:
            bus_id: Bus où connecter the generator
            p_nom: Puissance nominale in MW
            p_available: Puissance available actuelle in MW
            cost_per_mwh: Coût marginal (généralement 0 pour renouvelables)
        """
        gen_name = f"Renewable_{bus_id}"
        if bus_id in self.bus_mapping:
            self.network.add(
                "Generator",
                gen_name,
                bus=self.bus_mapping[bus_id],
                p_nom=p_nom,
                p_min_pu=0.0,
                p_max_pu=1.0,
                marginal_cost=cost_per_mwh,
                control="PQ"
            )
            # Fixer production available
            self.network.generators.loc[gen_name, 'p_set'] = min(p_available, p_nom)
    
    def add_storage(self, bus_id: int, e_nom: float, p_nom: float, 
                   soc_initial: float = 0.5, efficiency: float = 0.9):
        """
        Add a unité de stockage (batterie)
        
        Args:
            bus_id: Bus où connecter le stockage
            e_nom: Capacité énergétique nominale in MWh
            p_nom: Puissance nominale in MW
            soc_initial: État de load initial (0-1)
            efficiency: Efficacité de load/déload
        """
        storage_name = f"Storage_{bus_id}"
        if bus_id in self.bus_mapping:
            self.network.add(
                "Store",
                storage_name,
                bus=self.bus_mapping[bus_id],
                e_nom=e_nom,
                e_cyclic=False,
                e_min_pu=0.0,
                e_max_pu=1.0,
                e_initial=e_nom * soc_initial
            )
            self.network.add(
                "Link",
                f"{storage_name}_loadr",
                bus0=self.bus_mapping[bus_id],
                bus1=self.bus_mapping[bus_id],
                p_nom=p_nom,
                efficiency=efficiency,
                p_min_pu=-1.0,  # Peut loadr
                p_max_pu=1.0    # Peut déloadr
            )
    
    def get_market_summary(self) -> Dict[str, Any]:
        """
        Get un résumé des results of the market
        
        Returns:
            Dictionary avec statistiques of the market
        """
        if not hasattr(self.network, 'results') or self.network.results is None:
            return {'solved': False}
        
        total_load = sum(p_mw for _, p_mw, _ in self.network_data['loads'])
        total_gen = sum(
            self.network.generators_t.p[gen_name].iloc[0] 
            if hasattr(self.network.generators_t, 'p') and gen_name in self.network.generators_t.p.columns
            else 0.0
            for gen_name in self.network.generators.index
        )
        
        return {
            'solved': True,
            'total_load_mw': total_load,
            'total_generation_mw': total_gen,
            'n_generators': len(self.network.generators),
            'n_loads': len(self.network.loads),
            'n_buses': len(self.network.buses)
        }
